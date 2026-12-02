# Documentación Técnica de API REST e Interfaz Web: Death Stranding — UCA Chiral Network API (v1)

> **Propósito del documento:** Especificación funcional y técnica completa para la creación y despliegue de la API REST e interfaz web temática de *Death Stranding* (incluyendo contenido de *Director's Cut*), implementada en **Python con Flask y motor de plantillas Jinja2** bajo una arquitectura modular de **Blueprints** con separación clara de responsabilidades.

---

## 1. Portada, Resumen Ejecutivo y Requisitos

| Elemento | Especificación |
| :--- | :--- |
| **Nombre del proyecto** | **Death Stranding API & Terminal Web — UCA Chiral Network** |
| **Versión** | `v1` |
| **Alcance del juego** | *Death Stranding* (2019) + *Death Stranding Director's Cut* (2021) |
| **Framework y renderizado** | **Python 3 + Flask** (Blueprints modulares) + **Plantillas Jinja2** (SSR con herencia y macros) |
| **Formato de intercambio API** | JSON (`Content-Type: application/json; charset=utf-8`) |
| **URL de la Interfaz Web (Jinja2)** | `http://localhost:5000/` |
| **Base URL de la API REST** | `http://localhost:5000/api/v1` |
| **Total de entidades** | **7 entidades principales** + **1 objeto de estadísticas calculadas (`UcaStats`)** |
| **Total de endpoints API REST** | **22 endpoints** (`16 GET`, `3 POST`, `2 PATCH`, `1 DELETE`) |
| **Idioma de la API** | Rutas y claves JSON en inglés estándar (`snake_case`); contenido, vistas Jinja2 y mensajes en español |

### 1.1 Verificación rápida frente a los requisitos de la actividad

1. **¿Qué entidades maneja y retorna la API?**
   - `GameInfo` (ficha técnica de *Death Stranding* y *Director's Cut*)
   - `Episode` (episodios de la campaña)
   - `Character` (personajes, reparto, facción y habilidades DOOMS)
   - `Facility` (Ciudades Knot, Centros de Distribución y Preppers de la Red Quiral)
   - `Order` (pedidos/entregas: carga, peso, fragilidad, origen, destino, peligros, estado y rango)
   - `Equipment` (equipamiento, herramientas, armas y vehículos)
   - `Threat` (Entes Varados / BTs y enemigos humanos: MULEs y Homo Demens)
   - `UcaStats` (objeto calculado dinámicamente con estadísticas de la UCA y la Red Quiral)
2. **¿Cuántos endpoints utiliza?**
   - Exactamente **22 endpoints** organizados en 7 módulos funcionales (ver Sección 3).
3. **¿Cómo retorna la información el JSON?**
   - Todas las respuestas utilizan envolventes JSON consistentes con claves en `snake_case`, códigos HTTP estándar y estructuras predecibles para objeto único, lista paginada y error.

### 1.2 Convenciones generales de respuesta JSON

#### Envolvente para recurso único (`200 OK` / `201 Created`)

```json
{
  "success": true,
  "data": {
    "id": "char-sam",
    "name": "Sam Porter Bridges"
  }
}
```

#### Envolvente para listados con paginación (`200 OK`)

```json
{
  "success": true,
  "data": [],
  "meta": {
    "page": 1,
    "limit": 10,
    "total_items": 25,
    "total_pages": 3
  }
}
```

- **Parámetros globales de paginación en listados:**
  - `page` *(entero, opcional, por defecto `1`, mínimo `1`)*
  - `limit` *(entero, opcional, por defecto `10`, mínimo `1`, máximo `50`)*

#### Envolvente estándar para errores (`4xx` / `5xx`)

```json
{
  "success": false,
  "error": {
    "code": "RESOURCE_NOT_FOUND",
    "message": "No se encontró el recurso solicitado en la Red Quiral.",
    "details": [
      {
        "field": "id",
        "issue": "El identificador proporcionado no existe."
      }
    ]
  }
}
```

### 1.3 Códigos de estado HTTP utilizados

| Código | Significado | Cuándo se utiliza en esta API |
| :--- | :--- | :--- |
| `200 OK` | Solicitud exitosa | Consultas `GET`, actualizaciones `PATCH`, envío de likes y cancelación `DELETE`. |
| `201 Created` | Recurso creado | Creación exitosa de un pedido (`POST /orders`) o equipo (`POST /equipment`). |
| `400 Bad Request` | Petición mal formada | JSON inválido, tipos de datos incorrectos o parámetros de consulta inválidos. |
| `404 Not Found` | Recurso no encontrado | Cuando un `{id}` en ruta o una clave foránea obligatoria no existe. |
| `409 Conflict` | Conflicto de estado o unicidad | Si se envía manualmente un `id` o `order_code` duplicado al crear un recurso. |
| `422 Unprocessable Entity` | Error de regla de negocio | Ej.: origen igual al destino en pedido, dar like a pedido no entregado, nivel de conexión fuera de `0.0–5.0`. |
| `500 Internal Server Error` | Error inesperado del servidor | Fallo no controlado en tiempo de ejecución o lectura de datos. |

---

## 2. Modelo de Entidades y Relaciones

### 2.1 Diagrama de Entidades y Relaciones

```text
+---------------+          1..N          +---------------+
|   GameInfo    | ---------------------> |    Episode    |
+---------------+                        +---------------+
                                                 ^
                                                 | first_episode_id
                                                 |
+---------------+  base_facility_id (N)  +---------------+
|   Facility    | <--------------------- |   Character   |
|               | ---------------------> |               |
+---------------+  contact_character_id  +---------------+
   |    |    ^         (0..1)               ^        ^
   |    |    |                              |        |
   |    |    +--- origin_facility_id -------+--------+-- requester_character_id (0..1)
   |    +-------- destination_facility_id --+----------- porter_character_id (0..1)
   |                                        |
   | unlock_facility_id (1..N)       +---------------+
   v                                 |     Order     |
+---------------+                    +---------------+
|   Equipment   |
+---------------+
        ^
        | effective_equipment_ids (N..N)
        v
+---------------+
|    Threat     |
+---------------+

[UcaStats] <--- Calculado dinámicamente a partir de Facility, Order, Episode, Character, Equipment y Threat
```

```mermaid
erDiagram
    GAME_INFO ||--o{ EPISODE : contiene
    EPISODE ||--o{ CHARACTER : introduce
    FACILITY ||--o{ CHARACTER : alberga
    CHARACTER ||--o{ FACILITY : contacta
    FACILITY ||--o{ ORDER : origina
    FACILITY ||--o{ ORDER : recibe
    CHARACTER ||--o{ ORDER : solicita
    CHARACTER ||--o{ ORDER : transporta
    FACILITY ||--o{ EQUIPMENT : desbloquea
    EQUIPMENT }o--o{ THREAT : contrarresta
```

### 2.2 Diccionario de datos por entidad

#### Entidad 1: `GameInfo` (Ficha del juego)

| Campo | Tipo | Obligatorio | Valores / Restricciones | Descripción |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `string` | Sí | `"ds-2019-dc"` | Identificador único del registro del juego. |
| `title` | `string` | Sí | Texto no vacío | Título original del videojuego. |
| `directors_cut_title` | `string` | Sí | Texto no vacío | Título de la edición expandida *Director's Cut*. |
| `developer` | `string` | Sí | `"Kojima Productions"` | Estudio desarrollador. |
| `director` | `string` | Sí | `"Hideo Kojima"` | Director, escritor y diseñador principal. |
| `engine` | `string` | Sí | `"Decima"` | Motor gráfico utilizado. |
| `original_release_date` | `string` | Sí | Formato `YYYY-MM-DD` | Fecha de lanzamiento original. |
| `directors_cut_release_date` | `string` | Sí | Formato `YYYY-MM-DD` | Fecha de lanzamiento de *Director's Cut*. |
| `platforms` | `string[]` | Sí | Arreglo no vacío | Plataformas disponibles. |
| `genre` | `string` | Sí | Texto no vacío | Género del videojuego. |
| `synopsis` | `string` | Sí | Texto descriptivo | Resumen de la trama y premisa principal. |
| `key_features` | `string[]` | Sí | Arreglo de textos | Mecánicas clave del juego base. |
| `directors_cut_additions` | `string[]` | Sí | Arreglo de textos | Novedades incorporadas en *Director's Cut*. |

#### Entidad 2: `Episode` (Episodios de la historia)

| Campo | Tipo | Obligatorio | Valores / Restricciones | Descripción |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `string` | Sí | Patrón `ep-00` a `ep-14` | Identificador único del episodio. |
| `number` | `integer` | Sí | `0` (Prólogo) a `14` | Número secuencial del capítulo. |
| `title` | `string` | Sí | Texto no vacío | Nombre oficial del episodio. |
| `summary` | `string` | Sí | Texto descriptivo | Sinopsis de los acontecimientos principales. |
| `featured_character_ids` | `string[]` | Sí | IDs de `Character` | Personajes protagonistas o clave en el episodio. |
| `has_boss` | `boolean` | Sí | `true` / `false` | Indica si el episodio incluye combate contra jefe. |
| `region_focus` | `string` | Sí | `"eastern"`, `"central"`, `"western"`, `"multiple"` | Región principal donde transcurre el episodio. |

#### Entidad 3: `Character` (Personajes)

| Campo | Tipo | Obligatorio | Valores / Restricciones | Descripción |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `string` | Sí | Ej. `"char-sam"` | Identificador único del personaje. |
| `name` | `string` | Sí | Texto no vacío | Nombre principal del personaje. |
| `alias` | `string` | Sí | Texto no vacío | Apodo, título o cargo conocido. |
| `actor` | `string` | Sí | Texto no vacío | Actor de captura de movimiento / voz original. |
| `faction` | `string` | Sí | `"Bridges"`, `"UCA"`, `"Fragile Express"`, `"Homo Demens"`, `"Independent"` | Facción u organización a la que pertenece. |
| `short_bio` | `string` | Sí | Texto descriptivo | Biografía resumida del personaje. |
| `has_dooms` | `boolean` | Sí | `true` / `false` | Indica si posee el síndrome DOOMS. |
| `dooms_level` | `integer \| null` | Sí | `1` a `10`, o `null` si `has_dooms` es `false` | Nivel estimado de DOOMS. |
| `dooms_abilities` | `string[]` | Sí | Arreglo vacío si no tiene DOOMS | Lista de habilidades derivadas del DOOMS. |
| `is_repatriate` | `boolean` | Sí | `true` / `false` | Indica si puede regresar de la Playa tras morir. |
| `has_chiral_allergy` | `boolean` | Sí | `true` / `false` | Indica si presenta reacción alérgica al quiralio. |
| `base_facility_id` | `string \| null` | Sí | ID de `Facility` o `null` | Instalación base principal del personaje. |
| `avatar_url` | `string` | Sí | URL válida | Ruta de imagen/retrato representativo. |
| `iconic_quote` | `string` | Sí | Texto no vacío | Frase icónica del personaje. |
| `first_episode_id` | `string` | Sí | ID de `Episode` | Episodio en el que aparece por primera vez. |

#### Entidad 4: `Facility` (Instalaciones y ubicaciones de la Red Quiral)

| Campo | Tipo | Obligatorio | Valores / Restricciones | Descripción |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `string` | Sí | Ej. `"fac-capital-knot"` | Identificador único de la instalación. |
| `name` | `string` | Sí | Texto no vacío | Nombre oficial de la ciudad, centro o prepper. |
| `type` | `string` | Sí | `"knot_city"`, `"distro_center"`, `"prepper"`, `"waystation"` | Clasificación de la instalación. |
| `region` | `string` | Sí | `"eastern"`, `"central"`, `"western"` | Región de las UCA donde se ubica. |
| `description` | `string` | Sí | Texto descriptivo | Detalles de la ubicación y su importancia. |
| `chiral_network_connected` | `boolean` | Sí | `true` / `false` | Estado de conexión a la Red Quiral. |
| `connection_level` | `number` | Sí | `0.0` a `5.0` | Nivel de estrellas de conexión con Bridges. |
| `contact_name` | `string` | Sí | Texto no vacío | Nombre del responsable o holograma de enlace. |
| `contact_character_id` | `string \| null` | Sí | ID de `Character` o `null` | Enlace a entidad `Character` si es personaje principal. |
| `chiral_bandwidth_provided` | `integer` | Sí | Entero `>= 0` | Ancho de banda quiral aportado al conectar. |
| `rewards` | `string[]` | Sí | Arreglo de textos | Planos o mejoras obtenidas al subir conexión. |

#### Entidad 5: `Order` (Pedidos y entregas)

| Campo | Tipo | Obligatorio | Valores / Restricciones | Descripción |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `string` | Sí | Ej. `"ord-001"` | Identificador único del pedido. |
| `order_code` | `string` | Sí | Patrón `ORD-XXX` único | Código visible en la terminal de entregas. |
| `title` | `string` | Sí | Texto no vacío | Título descriptivo del encargo. |
| `description` | `string` | Sí | Texto descriptivo | Detalles del contenido y condiciones de transporte. |
| `type` | `string` | Sí | `"story"`, `"standard"`, `"urgent"`, `"recovery"` | Categoría del pedido. |
| `cargo_weight_kg` | `number` | Sí | Número `> 0` | Peso total de la carga en kilogramos. |
| `cargo_units` | `integer` | Sí | Entero `>= 1` | Cantidad de cajas o contenedores de carga. |
| `fragility` | `string` | Sí | `"low"`, `"medium"`, `"high"`, `"extreme"` | Nivel de fragilidad de la carga. |
| `origin_facility_id` | `string` | Sí | ID de `Facility` | Instalación donde se recoge el pedido. |
| `destination_facility_id` | `string` | Sí | ID de `Facility` (distinto al origen) | Instalación de destino del pedido. |
| `region` | `string` | Sí | `"eastern"`, `"central"`, `"western"` | Región principal del trayecto. |
| `requester_character_id` | `string \| null` | Sí | ID de `Character` o `null` | Personaje que solicita la entrega, si aplica. |
| `porter_character_id` | `string \| null` | Sí | ID de `Character` o `null` | Portador asignado al pedido. |
| `route_hazards` | `object` | Sí | `{ timefall_risk, bt_zone, mule_or_terrorist_zone }` | Peligros presentes en la ruta. |
| `route_hazards.timefall_risk` | `string` | Sí | `"low"`, `"medium"`, `"high"` | Intensidad esperada de Declive (lluvia temporal). |
| `route_hazards.bt_zone` | `boolean` | Sí | `true` / `false` | Indica presencia de Entes Varados en la ruta. |
| `route_hazards.mule_or_terrorist_zone` | `boolean` | Sí | `true` / `false` | Indica paso por territorio de MULEs o Homo Demens. |
| `status` | `string` | Sí | `"pending"`, `"in_transit"`, `"delivered"`, `"failed"` | Estado actual del envío. |
| `damage_percent` | `number` | Sí | `0` a `100` | Porcentaje de daño sufrido por la carga. |
| `likes` | `integer` | Sí | Entero `>= 0` | Cantidad de Likes recibidos por el envío. |
| `rank` | `string \| null` | Sí | `"LoL"`, `"S"`, `"A"`, `"B"`, `"C"`, o `null` | Calificación final al entregar el pedido. |
| `created_at` | `string` | Sí | Fecha/hora ISO-8601 | Marca temporal de creación del pedido. |
| `delivered_at` | `string \| null` | Sí | Fecha/hora ISO-8601 o `null` | Marca temporal de finalización de entrega. |

#### Entidad 6: `Equipment` (Equipamiento y vehículos)

| Campo | Tipo | Obligatorio | Valores / Restricciones | Descripción |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `string` | Sí | Ej. `"eq-power-skeleton"` | Identificador único del equipo o vehículo. |
| `name` | `string` | Sí | Texto no vacío | Nombre del equipo, arma, herramienta o vehículo. |
| `category` | `string` | Sí | `"exoskeleton"`, `"hematic_weapon"`, `"non_lethal_weapon"`, `"tool"`, `"vehicle"` | Categoría funcional del ítem. |
| `level` | `integer` | Sí | `1`, `2`, `3` | Nivel tecnológico del plano. |
| `weight_kg` | `number \| null` | Sí | `> 0` para equipo, o `null` para vehículos | Peso que ocupa al equiparlo el portador. |
| `cargo_capacity_kg` | `number \| null` | Sí | `> 0` si amplía carga, o `null` si no aplica | Capacidad de transporte adicional. |
| `battery_or_ammo` | `string` | Sí | Texto descriptivo | Fuente de energía, autonomía o munición. |
| `unlock_facility_id` | `string` | Sí | ID de `Facility` | Instalación donde se obtiene el plano. |
| `unlock_connection_level` | `number` | Sí | `1.0` a `5.0` | Estrellas requeridas para desbloquearlo. |
| `is_directors_cut` | `boolean` | Sí | `true` / `false` | Indica si es contenido exclusivo de *Director's Cut*. |
| `description` | `string` | Sí | Texto descriptivo | Funcionamiento y utilidad táctica en ruta. |

#### Entidad 7: `Threat` (BTs / Entes Varados y Enemigos)

| Campo | Tipo | Obligatorio | Valores / Restricciones | Descripción |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `string` | Sí | Ej. `"thr-bt-gazer"` | Identificador único de la amenaza. |
| `name` | `string` | Sí | Texto no vacío | Nombre del tipo de BT o facción hostil. |
| `category` | `string` | Sí | `"bt_gazer"`, `"bt_catcher"`, `"bt_boss"`, `"mule"`, `"homo_demens"` | Clasificación de la amenaza. |
| `danger_level` | `string` | Sí | `"low"`, `"medium"`, `"high"`, `"extreme"` | Nivel de peligrosidad táctica. |
| `regions` | `string[]` | Sí | Subconjunto de `"eastern"`, `"central"`, `"western"` | Regiones donde aparece con mayor frecuencia. |
| `behavior` | `string` | Sí | Texto descriptivo | Patrón de ataque, detección y movimiento. |
| `weaknesses` | `string[]` | Sí | Arreglo no vacío | Métodos o condiciones para neutralizarla. |
| `effective_equipment_ids` | `string[]` | Sí | IDs de `Equipment` | Equipamiento recomendado del catálogo. |
| `chiral_crystal_reward` | `integer` | Sí | Entero `>= 0` | Cristales quirales promedio obtenidos al derrotarla. |

#### Objeto Calculado: `UcaStats` (Estadísticas globales dinámicas de la UCA)

| Campo | Tipo | Descripción |
| :--- | :--- | :--- |
| `chiral_network` | `object` | Contiene `connected_facilities`, `total_facilities`, `coverage_percent` y desglose `by_region` (`eastern`, `central`, `western`). |
| `orders_summary` | `object` | Contiene `total`, `pending`, `in_transit`, `delivered`, `failed`, `total_cargo_weight_kg_delivered`, `total_likes` y `s_or_lol_rank_count`. |
| `catalog_counts` | `object` | Conteo actual de `episodes`, `characters`, `facilities`, `equipment_and_vehicles` y `threats`. |

---

## 3. Tabla Maestra de Endpoints (22 Endpoints)

| # | Módulo | Método | Ruta | Descripción | Códigos HTTP |
| :---: | :--- | :---: | :--- | :--- | :--- |
| 1 | Juego | `GET` | `/api/v1/game` | Obtener ficha técnica de *Death Stranding* y *Director's Cut* | `200` |
| 2 | Episodios | `GET` | `/api/v1/episodes` | Listar episodios de la historia con filtros | `200` |
| 3 | Episodios | `GET` | `/api/v1/episodes/{id}` | Obtener detalle de un episodio específico | `200`, `404` |
| 4 | Personajes | `GET` | `/api/v1/characters` | Listar personajes con filtros y paginación | `200` |
| 5 | Personajes | `GET` | `/api/v1/characters/{id}` | Obtener ficha completa de un personaje | `200`, `404` |
| 6 | Personajes | `GET` | `/api/v1/characters/{id}/orders` | Listar pedidos asociados a un personaje | `200`, `404` |
| 7 | Instalaciones | `GET` | `/api/v1/facilities` | Listar instalaciones de las UCA con filtros y paginación | `200` |
| 8 | Instalaciones | `GET` | `/api/v1/facilities/{id}` | Obtener detalle de una instalación | `200`, `404` |
| 9 | Instalaciones | `GET` | `/api/v1/facilities/{id}/orders` | Listar pedidos de origen o destino de una instalación | `200`, `404` |
| 10 | Instalaciones | `PATCH` | `/api/v1/facilities/{id}/connection` | Actualizar estrellas de conexión y estado en Red Quiral | `200`, `400`, `404`, `422` |
| 11 | Pedidos | `GET` | `/api/v1/orders` | Listar pedidos con filtros, ordenamiento y paginación | `200` |
| 12 | Pedidos | `GET` | `/api/v1/orders/{id}` | Obtener detalle completo de un pedido | `200`, `404` |
| 13 | Pedidos | `POST` | `/api/v1/orders` | Crear un nuevo pedido en la terminal Bridges | `201`, `400`, `404`, `409`, `422` |
| 14 | Pedidos | `PATCH` | `/api/v1/orders/{id}` | Actualizar estado, daño y calcular rango del pedido | `200`, `400`, `404`, `422` |
| 15 | Pedidos | `POST` | `/api/v1/orders/{id}/like` | Enviar Likes (Social Strand System) a un pedido entregado | `200`, `400`, `404`, `422` |
| 16 | Pedidos | `DELETE` | `/api/v1/orders/{id}` | Cancelar y eliminar un pedido | `200`, `404` |
| 17 | Equipamiento | `GET` | `/api/v1/equipment` | Listar equipamiento y vehículos con filtros y paginación | `200` |
| 18 | Equipamiento | `GET` | `/api/v1/equipment/{id}` | Obtener detalle de un equipo o vehículo | `200`, `404` |
| 19 | Equipamiento | `POST` | `/api/v1/equipment` | Registrar un nuevo equipo o vehículo en el catálogo | `201`, `400`, `404`, `409`, `422` |
| 20 | Amenazas | `GET` | `/api/v1/threats` | Listar BTs y enemigos con filtros y paginación | `200` |
| 21 | Amenazas | `GET` | `/api/v1/threats/{id}` | Obtener ficha táctica de un BT o enemigo | `200`, `404` |
| 22 | Estadísticas | `GET` | `/api/v1/stats/uca` | Consultar estadísticas globales dinámicas de la UCA | `200` |

**Resumen de conteo:** **Total: 22 endpoints** (`16 GET`, `3 POST`, `2 PATCH`, `1 DELETE`).

---

## 4. Especificación Detallada de Endpoints y Ejemplos JSON

### Módulo 1: Información del Juego y Episodios

#### Endpoint 1: `GET /api/v1/game`
Retorna la ficha técnica oficial de *Death Stranding* y sus incorporaciones en *Director's Cut*.

- **Parámetros:** Ninguno.
- **Respuesta `200 OK`:**

```json
{
  "success": true,
  "data": {
    "id": "ds-2019-dc",
    "title": "Death Stranding",
    "directors_cut_title": "Death Stranding Director's Cut",
    "developer": "Kojima Productions",
    "director": "Hideo Kojima",
    "engine": "Decima",
    "original_release_date": "2019-11-08",
    "directors_cut_release_date": "2021-09-24",
    "platforms": [
      "PlayStation 4",
      "PlayStation 5",
      "PC (Windows)",
      "macOS",
      "iOS",
      "Xbox Series X|S"
    ],
    "genre": "Acción / Mundo abierto / Strand Game",
    "synopsis": "En unos Estados Unidos fragmentados tras el fenómeno del Death Stranding, Sam Porter Bridges debe cruzar el continente de este a oeste transportando suministros vitales y reconectando ciudades aisladas a la Red Quiral para reconstruir las Ciudades Unidas de América (UCA).",
    "key_features": [
      "Sistema físico de equilibrio, peso de carga y terreno realista",
      "Red Quiral y multijugador asíncrono (Social Strand System)",
      "Lluvia temporal (Declive) y enfrentamientos con Entes Varados (BTs)",
      "Conexión de Ciudades Knot, Centros de Distribución y Preppers"
    ],
    "directors_cut_additions": [
      "Pistola Máser y nuevas misiones en la Fábrica en Ruinas",
      "Esqueleto de apoyo, catapulta de carga y robot amigo",
      "Circuito de carreras con el vehículo Roadster",
      "Campo de tiro y repetición de batallas contra jefes"
    ]
  }
}
```

---

#### Endpoint 2: `GET /api/v1/episodes`
Lista los episodios de la campaña con paginación y filtros por región o presencia de jefe.

- **Query Params:**
  - `region_focus` *(opcional)*: `"eastern"`, `"central"`, `"western"`, `"multiple"`
  - `has_boss` *(opcional)*: `true` | `false`
  - `page`, `limit` *(opcionales, paginación)*
- **Ejemplo de solicitud:** `GET /api/v1/episodes?has_boss=true`
- **Respuesta `200 OK`:**

```json
{
  "success": true,
  "data": [
    {
      "id": "ep-02",
      "number": 2,
      "title": "Amelie",
      "summary": "Sam inicia la expansión de la Red Quiral en la Región Este y cruza hacia Port Knot City tras enfrentarse a un Ente Varado gigante invocado por Higgs.",
      "featured_character_ids": [
        "char-sam",
        "char-deadman",
        "char-die-hardman",
        "char-higgs"
      ],
      "has_boss": true,
      "region_focus": "eastern"
    },
    {
      "id": "ep-09",
      "number": 9,
      "title": "Higgs",
      "summary": "Sam alcanza Edge Knot City en la costa oeste, combate contra la Ballena Quiral invocada por Higgs y confronta al líder de los Homo Demens en la Playa.",
      "featured_character_ids": [
        "char-sam",
        "char-fragile",
        "char-higgs",
        "char-amelie"
      ],
      "has_boss": true,
      "region_focus": "western"
    }
  ],
  "meta": {
    "page": 1,
    "limit": 10,
    "total_items": 2,
    "total_pages": 1
  }
}
```

---

#### Endpoint 3: `GET /api/v1/episodes/{id}`
Retorna la información detallada de un episodio específico.

- **Path Params:**
  - `id` *(obligatorio)*: Identificador del episodio (ej. `ep-00`).
- **Respuesta `200 OK`:**

```json
{
  "success": true,
  "data": {
    "id": "ep-00",
    "number": 0,
    "title": "Prólogo: Porter",
    "summary": "Sam realiza una entrega en la Región Este cuando queda atrapado por el Declive y conoce a Fragile en una cueva mientras escapa de los Entes Varados.",
    "featured_character_ids": [
      "char-sam",
      "char-fragile"
    ],
    "has_boss": false,
    "region_focus": "eastern"
  }
}
```

- **Respuesta `404 Not Found` (ejemplo):**

```json
{
  "success": false,
  "error": {
    "code": "EPISODE_NOT_FOUND",
    "message": "No se encontró el episodio con id 'ep-99'.",
    "details": []
  }
}
```

---

### Módulo 2: Personajes

#### Endpoint 4: `GET /api/v1/characters`
Lista los personajes registrados con filtros por facción, DOOMS, condición de repatriado y búsqueda por texto.

- **Query Params:**
  - `faction` *(opcional)*: `"Bridges"`, `"UCA"`, `"Fragile Express"`, `"Homo Demens"`, `"Independent"`
  - `has_dooms` *(opcional)*: `true` | `false`
  - `is_repatriate` *(opcional)*: `true` | `false`
  - `search` *(opcional)*: Coincidencia parcial en `name`, `alias` o `actor`
  - `page`, `limit` *(opcionales)*
- **Ejemplo de solicitud:** `GET /api/v1/characters?has_dooms=true&limit=2&page=1`
- **Respuesta `200 OK`:**

```json
{
  "success": true,
  "data": [
    {
      "id": "char-sam",
      "name": "Sam Porter Bridges",
      "alias": "El Hombre que Entrega",
      "actor": "Norman Reedus",
      "faction": "Bridges",
      "short_bio": "Portador legendario y repatriado encargado de conectar las ciudades supervivientes de América a la Red Quiral.",
      "has_dooms": true,
      "dooms_level": 2,
      "dooms_abilities": [
        "Sentir la presencia de Entes Varados (BTs)",
        "Uso sincronizado de Bridge Baby (BB)"
      ],
      "is_repatriate": true,
      "has_chiral_allergy": true,
      "base_facility_id": "fac-capital-knot",
      "avatar_url": "https://cdn.uca-network.example/avatars/sam-porter-bridges.png",
      "iconic_quote": "Mi nombre es Sam.",
      "first_episode_id": "ep-00"
    },
    {
      "id": "char-fragile",
      "name": "Fragile",
      "alias": "Fundadora de Fragile Express",
      "actor": "Léa Seydoux",
      "faction": "Fragile Express",
      "short_bio": "Líder de la compañía independiente Fragile Express que colabora con Bridges para detener a Higgs y los Homo Demens.",
      "has_dooms": true,
      "dooms_level": 7,
      "dooms_abilities": [
        "Teletransporte a través de la Playa (Salto Frágil)",
        "Visión nítida de Entes Varados (BTs)"
      ],
      "is_repatriate": false,
      "has_chiral_allergy": true,
      "base_facility_id": "fac-lake-knot",
      "avatar_url": "https://cdn.uca-network.example/avatars/fragile.png",
      "iconic_quote": "Soy Fragile, pero no tan frágil.",
      "first_episode_id": "ep-00"
    }
  ],
  "meta": {
    "page": 1,
    "limit": 2,
    "total_items": 4,
    "total_pages": 2
  }
}
```

---

#### Endpoint 5: `GET /api/v1/characters/{id}`
Retorna el perfil completo de un personaje por su identificador.

- **Path Params:**
  - `id` *(obligatorio)*: Identificador del personaje (ej. `char-higgs`).
- **Respuesta `200 OK`:**

```json
{
  "success": true,
  "data": {
    "id": "char-higgs",
    "name": "Higgs Monaghan",
    "alias": "La Partícula de Dios",
    "actor": "Troy Baker",
    "faction": "Homo Demens",
    "short_bio": "Antiguo portador y líder militante del grupo separatista Homo Demens con un poder DOOMS amplificado por Amelie.",
    "has_dooms": true,
    "dooms_level": 9,
    "dooms_abilities": [
      "Invocación y control de Entes Varados gigantes",
      "Teletransporte mediante Playa",
      "Manipulación del Declive"
    ],
    "is_repatriate": false,
    "has_chiral_allergy": true,
    "base_facility_id": "fac-edge-knot",
    "avatar_url": "https://cdn.uca-network.example/avatars/higgs.png",
    "iconic_quote": "Soy la partícula de Dios que impregna toda la existencia.",
    "first_episode_id": "ep-02"
  }
}
```

---

#### Endpoint 6: `GET /api/v1/characters/{id}/orders`
Lista todos los pedidos en los que el personaje participa como solicitante (`requester_character_id`) o como portador (`porter_character_id`).

- **Path Params:**
  - `id` *(obligatorio)*: Identificador del personaje (ej. `char-deadman`).
- **Query Params:**
  - `role` *(opcional)*: `"requester"` | `"porter"` | `"all"` (por defecto `"all"`)
  - `status` *(opcional)*: `"pending"` | `"in_transit"` | `"delivered"` | `"failed"`
  - `page`, `limit` *(opcionales)*
- **Ejemplo de solicitud:** `GET /api/v1/characters/char-deadman/orders`
- **Respuesta `200 OK`:**

```json
{
  "success": true,
  "data": [
    {
      "id": "ord-001",
      "order_code": "ORD-001",
      "title": "Suministros médicos urgentes para Port Knot City",
      "description": "Transporte de vacunas, sangre sintética y estabilizadores de BB hacia el puerto de la Región Este.",
      "type": "story",
      "cargo_weight_kg": 45.0,
      "cargo_units": 3,
      "fragility": "high",
      "origin_facility_id": "fac-capital-knot",
      "destination_facility_id": "fac-port-knot",
      "region": "eastern",
      "requester_character_id": "char-deadman",
      "porter_character_id": "char-sam",
      "route_hazards": {
        "timefall_risk": "high",
        "bt_zone": true,
        "mule_or_terrorist_zone": false
      },
      "status": "delivered",
      "damage_percent": 0,
      "likes": 420,
      "rank": "LoL",
      "created_at": "2026-11-20T08:00:00Z",
      "delivered_at": "2026-11-20T09:35:00Z"
    }
  ],
  "meta": {
    "page": 1,
    "limit": 10,
    "total_items": 1,
    "total_pages": 1
  }
}
```

---

### Módulo 3: Instalaciones y Ubicaciones (Red Quiral)

#### Endpoint 7: `GET /api/v1/facilities`
Lista las instalaciones de la UCA con filtros por región, tipo o estado de conexión a la Red Quiral.

- **Query Params:**
  - `region` *(opcional)*: `"eastern"`, `"central"`, `"western"`
  - `type` *(opcional)*: `"knot_city"`, `"distro_center"`, `"prepper"`, `"waystation"`
  - `connected` *(opcional)*: `true` | `false`
  - `search` *(opcional)*: Coincidencia parcial en `name` o `contact_name`
  - `page`, `limit` *(opcionales)*
- **Ejemplo de solicitud:** `GET /api/v1/facilities?region=central`
- **Respuesta `200 OK`:**

```json
{
  "success": true,
  "data": [
    {
      "id": "fac-lake-knot",
      "name": "Lake Knot City",
      "type": "knot_city",
      "region": "central",
      "description": "Puerta de entrada portuaria a la Región Central y punto inicial de la autopista transcontinental.",
      "chiral_network_connected": true,
      "connection_level": 4.5,
      "contact_name": "William Lake",
      "contact_character_id": null,
      "chiral_bandwidth_provided": 15000,
      "rewards": [
        "Trike inverso",
        "Trike inverso de largo alcance",
        "Carretera central inicial"
      ]
    },
    {
      "id": "fac-craftsman",
      "name": "El Artesano",
      "type": "prepper",
      "region": "central",
      "description": "Refugio subterráneo cercano a las ruinas infestadas de Entes Varados al oeste de Lake Knot City.",
      "chiral_network_connected": false,
      "connection_level": 0.5,
      "contact_name": "El Artesano",
      "contact_character_id": null,
      "chiral_bandwidth_provided": 4500,
      "rewards": [
        "Boleadora Nv. 1",
        "Boleadora Nv. 2"
      ]
    }
  ],
  "meta": {
    "page": 1,
    "limit": 10,
    "total_items": 2,
    "total_pages": 1
  }
}
```

---

#### Endpoint 8: `GET /api/v1/facilities/{id}`
Obtiene el detalle completo de una instalación de la Red Quiral.

- **Path Params:**
  - `id` *(obligatorio)*: Identificador de la instalación (ej. `fac-capital-knot`).
- **Respuesta `200 OK`:**

```json
{
  "success": true,
  "data": {
    "id": "fac-capital-knot",
    "name": "Capital Knot City",
    "type": "knot_city",
    "region": "eastern",
    "description": "Sede principal de Bridges y capital provisional de la UCA en la costa este.",
    "chiral_network_connected": true,
    "connection_level": 5.0,
    "contact_name": "Die-Hardman",
    "contact_character_id": "char-die-hardman",
    "chiral_bandwidth_provided": 12000,
    "rewards": [
      "Acceso a terminal Bridges",
      "Esqueleto de apoyo (Director's Cut)"
    ]
  }
}
```

---

#### Endpoint 9: `GET /api/v1/facilities/{id}/orders`
Lista los pedidos donde la instalación participa como origen o destino.

- **Path Params:**
  - `id` *(obligatorio)*: Identificador de la instalación (ej. `fac-port-knot`).
- **Query Params:**
  - `direction` *(opcional)*: `"origin"` | `"destination"` | `"all"` (por defecto `"all"`)
  - `status` *(opcional)*: `"pending"` | `"in_transit"` | `"delivered"` | `"failed"`
  - `page`, `limit` *(opcionales)*
- **Ejemplo de solicitud:** `GET /api/v1/facilities/fac-port-knot/orders?direction=destination`
- **Respuesta `200 OK`:**

```json
{
  "success": true,
  "data": [
    {
      "id": "ord-001",
      "order_code": "ORD-001",
      "title": "Suministros médicos urgentes para Port Knot City",
      "description": "Transporte de vacunas, sangre sintética y estabilizadores de BB hacia el puerto de la Región Este.",
      "type": "story",
      "cargo_weight_kg": 45.0,
      "cargo_units": 3,
      "fragility": "high",
      "origin_facility_id": "fac-capital-knot",
      "destination_facility_id": "fac-port-knot",
      "region": "eastern",
      "requester_character_id": "char-deadman",
      "porter_character_id": "char-sam",
      "route_hazards": {
        "timefall_risk": "high",
        "bt_zone": true,
        "mule_or_terrorist_zone": false
      },
      "status": "delivered",
      "damage_percent": 0,
      "likes": 420,
      "rank": "LoL",
      "created_at": "2026-11-20T08:00:00Z",
      "delivered_at": "2026-11-20T09:35:00Z"
    },
    {
      "id": "ord-003",
      "order_code": "ORD-003",
      "title": "Células de combustible quiral para el muelle",
      "description": "Carga altamente sensible al impacto para mantener operativos los generadores de Port Knot City.",
      "type": "urgent",
      "cargo_weight_kg": 32.0,
      "cargo_units": 2,
      "fragility": "extreme",
      "origin_facility_id": "fac-distro-west-capital",
      "destination_facility_id": "fac-port-knot",
      "region": "eastern",
      "requester_character_id": "char-fragile",
      "porter_character_id": null,
      "route_hazards": {
        "timefall_risk": "high",
        "bt_zone": true,
        "mule_or_terrorist_zone": true
      },
      "status": "pending",
      "damage_percent": 0,
      "likes": 0,
      "rank": null,
      "created_at": "2026-11-22T18:00:00Z",
      "delivered_at": null
    }
  ],
  "meta": {
    "page": 1,
    "limit": 10,
    "total_items": 2,
    "total_pages": 1
  }
}
```

---

#### Endpoint 10: `PATCH /api/v1/facilities/{id}/connection`
Actualiza el nivel de estrellas de conexión de una instalación y su estado en la Red Quiral. Si `connection_level >= 1.0`, la API marca automáticamente `chiral_network_connected` como `true`.

- **Path Params:**
  - `id` *(obligatorio)*: Identificador de la instalación (ej. `fac-craftsman`).
- **Request Body:**

```json
{
  "connection_level": 2.5,
  "chiral_network_connected": true
}
```

- **Respuesta `200 OK`:**

```json
{
  "success": true,
  "data": {
    "id": "fac-craftsman",
    "name": "El Artesano",
    "type": "prepper",
    "region": "central",
    "description": "Refugio subterráneo cercano a las ruinas infestadas de Entes Varados al oeste de Lake Knot City.",
    "chiral_network_connected": true,
    "connection_level": 2.5,
    "contact_name": "El Artesano",
    "contact_character_id": null,
    "chiral_bandwidth_provided": 4500,
    "rewards": [
      "Boleadora Nv. 1",
      "Boleadora Nv. 2"
    ]
  }
}
```

- **Respuesta `422 Unprocessable Entity` (cuando el nivel está fuera de `0.0–5.0`):**

```json
{
  "success": false,
  "error": {
    "code": "INVALID_CONNECTION_LEVEL",
    "message": "El nivel de conexión debe estar comprendido entre 0.0 y 5.0 estrellas.",
    "details": [
      {
        "field": "connection_level",
        "issue": "Valor fuera de rango permitido (0.0 - 5.0)."
      }
    ]
  }
}
```

---

### Módulo 4: Pedidos y Entregas (Orders)

#### Endpoint 11: `GET /api/v1/orders`
Lista todos los pedidos con filtros combinables, ordenamiento y paginación.

- **Query Params:**
  - `type` *(opcional)*: `"story"`, `"standard"`, `"urgent"`, `"recovery"`
  - `status` *(opcional)*: `"pending"`, `"in_transit"`, `"delivered"`, `"failed"`
  - `region` *(opcional)*: `"eastern"`, `"central"`, `"western"`
  - `fragility` *(opcional)*: `"low"`, `"medium"`, `"high"`, `"extreme"`
  - `rank` *(opcional)*: `"LoL"`, `"S"`, `"A"`, `"B"`, `"C"`
  - `bt_zone` *(opcional)*: `true` | `false`
  - `sort_by` *(opcional)*: `"created_at"` | `"cargo_weight_kg"` | `"likes"` (por defecto `"created_at"`)
  - `order` *(opcional)*: `"asc"` | `"desc"` (por defecto `"desc"`)
  - `page`, `limit` *(opcionales)*
- **Ejemplo de solicitud:** `GET /api/v1/orders?status=pending&region=eastern`
- **Respuesta `200 OK`:**

```json
{
  "success": true,
  "data": [
    {
      "id": "ord-003",
      "order_code": "ORD-003",
      "title": "Células de combustible quiral para el muelle",
      "description": "Carga altamente sensible al impacto para mantener operativos los generadores de Port Knot City.",
      "type": "urgent",
      "cargo_weight_kg": 32.0,
      "cargo_units": 2,
      "fragility": "extreme",
      "origin_facility_id": "fac-distro-west-capital",
      "destination_facility_id": "fac-port-knot",
      "region": "eastern",
      "requester_character_id": "char-fragile",
      "porter_character_id": null,
      "route_hazards": {
        "timefall_risk": "high",
        "bt_zone": true,
        "mule_or_terrorist_zone": true
      },
      "status": "pending",
      "damage_percent": 0,
      "likes": 0,
      "rank": null,
      "created_at": "2026-11-22T18:00:00Z",
      "delivered_at": null
    }
  ],
  "meta": {
    "page": 1,
    "limit": 10,
    "total_items": 1,
    "total_pages": 1
  }
}
```

---

#### Endpoint 12: `GET /api/v1/orders/{id}`
Obtiene el detalle completo de un pedido específico.

- **Path Params:**
  - `id` *(obligatorio)*: Identificador del pedido (ej. `ord-002`).
- **Respuesta `200 OK`:**

```json
{
  "success": true,
  "data": {
    "id": "ord-002",
    "order_code": "ORD-002",
    "title": "Materiales de construcción para El Artesano",
    "description": "Contenedores de cerámica y metales destinados a reforzar el búnker del Artesano.",
    "type": "standard",
    "cargo_weight_kg": 120.5,
    "cargo_units": 6,
    "fragility": "medium",
    "origin_facility_id": "fac-lake-knot",
    "destination_facility_id": "fac-craftsman",
    "region": "central",
    "requester_character_id": null,
    "porter_character_id": "char-sam",
    "route_hazards": {
      "timefall_risk": "medium",
      "bt_zone": false,
      "mule_or_terrorist_zone": true
    },
    "status": "in_transit",
    "damage_percent": 4,
    "likes": 0,
    "rank": null,
    "created_at": "2026-11-22T14:15:00Z",
    "delivered_at": null
  }
}
```

---

#### Endpoint 13: `POST /api/v1/orders`
Crea un nuevo pedido en la terminal Bridges. El servidor asigna automáticamente `id`, `order_code`, `status: "pending"`, `damage_percent: 0`, `likes: 0`, `rank: null`, `created_at` y `delivered_at: null`.

- **Request Body:**

```json
{
  "title": "Placas de titanio para estación de Lake Knot",
  "description": "Entrega estándar de refuerzos estructurales para el muelle central.",
  "type": "standard",
  "cargo_weight_kg": 84.5,
  "cargo_units": 4,
  "fragility": "low",
  "origin_facility_id": "fac-craftsman",
  "destination_facility_id": "fac-lake-knot",
  "region": "central",
  "requester_character_id": "char-die-hardman",
  "porter_character_id": "char-sam",
  "route_hazards": {
    "timefall_risk": "medium",
    "bt_zone": false,
    "mule_or_terrorist_zone": true
  }
}
```

- **Respuesta `201 Created`:**

```json
{
  "success": true,
  "data": {
    "id": "ord-005",
    "order_code": "ORD-005",
    "title": "Placas de titanio para estación de Lake Knot",
    "description": "Entrega estándar de refuerzos estructurales para el muelle central.",
    "type": "standard",
    "cargo_weight_kg": 84.5,
    "cargo_units": 4,
    "fragility": "low",
    "origin_facility_id": "fac-craftsman",
    "destination_facility_id": "fac-lake-knot",
    "region": "central",
    "requester_character_id": "char-die-hardman",
    "porter_character_id": "char-sam",
    "route_hazards": {
      "timefall_risk": "medium",
      "bt_zone": false,
      "mule_or_terrorist_zone": true
    },
    "status": "pending",
    "damage_percent": 0,
    "likes": 0,
    "rank": null,
    "created_at": "2026-11-22T21:15:00Z",
    "delivered_at": null
  }
}
```

- **Respuesta `422 Unprocessable Entity` (si origen y destino son idénticos):**

```json
{
  "success": false,
  "error": {
    "code": "INVALID_ROUTE",
    "message": "La instalación de origen y la de destino no pueden ser la misma.",
    "details": [
      {
        "field": "destination_facility_id",
        "issue": "Debe ser diferente a origin_facility_id."
      }
    ]
  }
}
```

---

#### Endpoint 14: `PATCH /api/v1/orders/{id}`
Actualiza el estado de un pedido, su portador o porcentaje de daño. Al cambiar `status` a `"delivered"`, registra `delivered_at` y calcula automáticamente la calificación (`rank`) según las reglas de negocio (Sección 5.2).

- **Path Params:**
  - `id` *(obligatorio)*: Identificador del pedido (ej. `ord-002`).
- **Request Body:**

```json
{
  "status": "delivered",
  "damage_percent": 4
}
```

- **Respuesta `200 OK`:**

```json
{
  "success": true,
  "data": {
    "id": "ord-002",
    "order_code": "ORD-002",
    "title": "Materiales de construcción para El Artesano",
    "description": "Contenedores de cerámica y metales destinados a reforzar el búnker del Artesano.",
    "type": "standard",
    "cargo_weight_kg": 120.5,
    "cargo_units": 6,
    "fragility": "medium",
    "origin_facility_id": "fac-lake-knot",
    "destination_facility_id": "fac-craftsman",
    "region": "central",
    "requester_character_id": null,
    "porter_character_id": "char-sam",
    "route_hazards": {
      "timefall_risk": "medium",
      "bt_zone": false,
      "mule_or_terrorist_zone": true
    },
    "status": "delivered",
    "damage_percent": 4,
    "likes": 0,
    "rank": "S",
    "created_at": "2026-11-22T14:15:00Z",
    "delivered_at": "2026-11-22T21:20:00Z"
  }
}
```

---

#### Endpoint 15: `POST /api/v1/orders/{id}/like`
Implementa el **Social Strand System** para otorgar Likes a un pedido ya entregado.

- **Path Params:**
  - `id` *(obligatorio)*: Identificador del pedido (ej. `ord-001`).
- **Request Body:**

```json
{
  "amount": 25
}
```

- **Respuesta `200 OK`:**

```json
{
  "success": true,
  "data": {
    "id": "ord-001",
    "order_code": "ORD-001",
    "status": "delivered",
    "likes_added": 25,
    "total_likes": 445,
    "rank": "LoL"
  }
}
```

- **Respuesta `422 Unprocessable Entity` (si el pedido aún no está entregado):**

```json
{
  "success": false,
  "error": {
    "code": "ORDER_NOT_DELIVERED",
    "message": "Solo se pueden enviar Likes a pedidos con estado 'delivered'.",
    "details": []
  }
}
```

---

#### Endpoint 16: `DELETE /api/v1/orders/{id}`
Cancela y elimina un pedido existente del registro.

- **Path Params:**
  - `id` *(obligatorio)*: Identificador del pedido (ej. `ord-003`).
- **Respuesta `200 OK`:**

```json
{
  "success": true,
  "data": {
    "deleted": true,
    "id": "ord-003",
    "order_code": "ORD-003",
    "message": "Pedido cancelado y eliminado correctamente de la terminal Bridges."
  }
}
```

---

### Módulo 5: Equipamiento y Vehículos

#### Endpoint 17: `GET /api/v1/equipment`
Lista equipamiento, herramientas, armas y vehículos con filtros por categoría, nivel y exclusividad de *Director's Cut*.

- **Query Params:**
  - `category` *(opcional)*: `"exoskeleton"`, `"hematic_weapon"`, `"non_lethal_weapon"`, `"tool"`, `"vehicle"`
  - `level` *(opcional)*: `1`, `2`, `3`
  - `is_directors_cut` *(opcional)*: `true` | `false`
  - `unlock_facility_id` *(opcional)*: ID de instalación
  - `page`, `limit` *(opcionales)*
- **Ejemplo de solicitud:** `GET /api/v1/equipment?is_directors_cut=true`
- **Respuesta `200 OK`:**

```json
{
  "success": true,
  "data": [
    {
      "id": "eq-maser-gun",
      "name": "Pistola Máser",
      "category": "non_lethal_weapon",
      "level": 1,
      "weight_kg": 3.0,
      "cargo_capacity_kg": null,
      "battery_or_ammo": "Descarga eléctrica (batería recargable)",
      "unlock_facility_id": "fac-distro-west-capital",
      "unlock_connection_level": 1.0,
      "is_directors_cut": true,
      "description": "Arma no letal de descarga eléctrica de corto alcance capaz de neutralizar MULEs y desactivar vehículos temporalmente."
    },
    {
      "id": "eq-roadster",
      "name": "Roadster",
      "category": "vehicle",
      "level": 1,
      "weight_kg": null,
      "cargo_capacity_kg": 180.0,
      "battery_or_ammo": "Batería de alta velocidad sobre Red Quiral",
      "unlock_facility_id": "fac-lake-knot",
      "unlock_connection_level": 4.0,
      "is_directors_cut": true,
      "description": "Automóvil deportivo de alto rendimiento diseñado para recorrer autopistas reconstruidas a máxima velocidad."
    }
  ],
  "meta": {
    "page": 1,
    "limit": 10,
    "total_items": 2,
    "total_pages": 1
  }
}
```

---

#### Endpoint 18: `GET /api/v1/equipment/{id}`
Obtiene el detalle técnico de un equipo o vehículo específico.

- **Path Params:**
  - `id` *(obligatorio)*: Identificador del equipo o vehículo (ej. `eq-power-skeleton`).
- **Respuesta `200 OK`:**

```json
{
  "success": true,
  "data": {
    "id": "eq-power-skeleton",
    "name": "Esqueleto de potencia",
    "category": "exoskeleton",
    "level": 1,
    "weight_kg": 6.0,
    "cargo_capacity_kg": 230.0,
    "battery_or_ammo": "Batería de mochila (consumo proporcional a la carga)",
    "unlock_facility_id": "fac-lake-knot",
    "unlock_connection_level": 2.0,
    "is_directors_cut": false,
    "description": "Exoesqueleto motorizado para piernas que incrementa drásticamente la capacidad máxima de peso del portador."
  }
}
```

---

#### Endpoint 19: `POST /api/v1/equipment`
Registra un nuevo equipo, herramienta o vehículo en el catálogo de Bridges.

- **Request Body:**

```json
{
  "name": "Catapulta de carga",
  "category": "tool",
  "level": 1,
  "weight_kg": 8.0,
  "cargo_capacity_kg": 120.0,
  "battery_or_ammo": "1 unidad PCC Nv. 2 por despliegue",
  "unlock_facility_id": "fac-lake-knot",
  "unlock_connection_level": 3.0,
  "is_directors_cut": true,
  "description": "Estructura quiral portátil que permite lanzar contenedores con paracaídas a través de barrancos y zonas peligrosas."
}
```

- **Respuesta `201 Created`:**

```json
{
  "success": true,
  "data": {
    "id": "eq-cargo-catapult",
    "name": "Catapulta de carga",
    "category": "tool",
    "level": 1,
    "weight_kg": 8.0,
    "cargo_capacity_kg": 120.0,
    "battery_or_ammo": "1 unidad PCC Nv. 2 por despliegue",
    "unlock_facility_id": "fac-lake-knot",
    "unlock_connection_level": 3.0,
    "is_directors_cut": true,
    "description": "Estructura quiral portátil que permite lanzar contenedores con paracaídas a través de barrancos y zonas peligrosas."
  }
}
```

---

### Módulo 6: BTs (Entes Varados) y Enemigos

#### Endpoint 20: `GET /api/v1/threats`
Lista los tipos de Entes Varados (BTs) y facciones enemigas con filtros tácticos.

- **Query Params:**
  - `category` *(opcional)*: `"bt_gazer"`, `"bt_catcher"`, `"bt_boss"`, `"mule"`, `"homo_demens"`
  - `danger_level` *(opcional)*: `"low"`, `"medium"`, `"high"`, `"extreme"`
  - `region` *(opcional)*: `"eastern"`, `"central"`, `"western"`
  - `page`, `limit` *(opcionales)*
- **Ejemplo de solicitud:** `GET /api/v1/threats?danger_level=high`
- **Respuesta `200 OK`:**

```json
{
  "success": true,
  "data": [
    {
      "id": "thr-bt-catcher",
      "name": "Ente Varado Cazador (Catcher Cuadrúpedo)",
      "category": "bt_catcher",
      "danger_level": "high",
      "regions": [
        "eastern",
        "central",
        "western"
      ],
      "behavior": "Emerge de un cráter de alquitrán negro con forma felina cuando los BTs comunes atrapan a un portador. Embiste rápidamente y provoca vacíos si devora al objetivo.",
      "weaknesses": [
        "Impactos directos de granadas hemáticas",
        "Fuego continuo con armas hemáticas",
        "Terreno elevado"
      ],
      "effective_equipment_ids": [
        "eq-hematic-grenade"
      ],
      "chiral_crystal_reward": 550
    },
    {
      "id": "thr-homo-demens",
      "name": "Terrorista Homo Demens",
      "category": "homo_demens",
      "danger_level": "high",
      "regions": [
        "central",
        "western"
      ],
      "behavior": "Fuerza extremista armada con rifles letales que busca destruir la UCA e impedir la conexión de la Red Quiral, provocando vacíos intencionalmente.",
      "weaknesses": [
        "Neutralización no letal a distancia",
        "Inmovilización con Boleadora",
        "Vehículos blindados para cruce rápido"
      ],
      "effective_equipment_ids": [
        "eq-bola-gun",
        "eq-maser-gun",
        "eq-reverse-trike"
      ],
      "chiral_crystal_reward": 0
    }
  ],
  "meta": {
    "page": 1,
    "limit": 10,
    "total_items": 2,
    "total_pages": 1
  }
}
```

---

#### Endpoint 21: `GET /api/v1/threats/{id}`
Retorna la ficha táctica detallada de una amenaza específica.

- **Path Params:**
  - `id` *(obligatorio)*: Identificador de la amenaza (ej. `thr-bt-gazer`).
- **Respuesta `200 OK`:**

```json
{
  "success": true,
  "data": {
    "id": "thr-bt-gazer",
    "name": "Ente Varado Acechador (Gazer)",
    "category": "bt_gazer",
    "danger_level": "medium",
    "regions": [
      "eastern",
      "central",
      "western"
    ],
    "behavior": "Flota invisible unido al suelo por un cordón umbilical; solo es visible cuando el Odradek escanea o Sam permanece inmóvil. Al detectar ruido o respiración, arrastra a la víctima hacia el alquitrán.",
    "weaknesses": [
      "Granada hemática",
      "Armas con munición de sangre de Sam",
      "Sigilo manteniendo la respiración"
    ],
    "effective_equipment_ids": [
      "eq-hematic-grenade"
    ],
    "chiral_crystal_reward": 45
  }
}
```

---

### Módulo 7: Estadísticas Globales de la UCA

#### Endpoint 22: `GET /api/v1/stats/uca`
Calcula en tiempo real el progreso de conexión a la Red Quiral, el resumen operativo de entregas, Likes acumulados y conteo de catálogos a partir del estado actual de los datos.

- **Parámetros:** Ninguno.
- **Respuesta `200 OK` (calculada sobre los datos semilla iniciales de la Sección 6):**

```json
{
  "success": true,
  "data": {
    "chiral_network": {
      "connected_facilities": 4,
      "total_facilities": 6,
      "coverage_percent": 66.67,
      "by_region": {
        "eastern": {
          "connected": 3,
          "total": 3,
          "coverage_percent": 100.0
        },
        "central": {
          "connected": 1,
          "total": 2,
          "coverage_percent": 50.0
        },
        "western": {
          "connected": 0,
          "total": 1,
          "coverage_percent": 0.0
        }
      }
    },
    "orders_summary": {
      "total": 4,
      "pending": 1,
      "in_transit": 1,
      "delivered": 2,
      "failed": 0,
      "total_cargo_weight_kg_delivered": 113.0,
      "total_likes": 605,
      "s_or_lol_rank_count": 2
    },
    "catalog_counts": {
      "episodes": 6,
      "characters": 6,
      "facilities": 6,
      "equipment_and_vehicles": 6,
      "threats": 5
    }
  }
}
```

---

## 5. Reglas de Negocio y Validaciones

Las siguientes reglas definen el comportamiento interno exacto que debe implementar la API:

### 5.1 Creación de pedidos (`POST /api/v1/orders`)
1. `origin_facility_id` y `destination_facility_id` deben existir en la colección `facilities`; si alguno no existe, responder `404 Not Found`.
2. `origin_facility_id` y `destination_facility_id` deben ser distintos; si coinciden, responder `422 Unprocessable Entity` (`INVALID_ROUTE`).
3. Si se envían `requester_character_id` o `porter_character_id` distintos de `null`, deben existir en `characters`; de lo contrario, responder `404 Not Found`.
4. `cargo_weight_kg` debe ser `> 0` y `cargo_units` debe ser un entero `>= 1`; si no, responder `422 Unprocessable Entity`.
5. El servidor asigna obligatoriamente los valores iniciales:
   - `status = "pending"`
   - `damage_percent = 0`
   - `likes = 0`
   - `rank = null`
   - `created_at` = marca temporal actual en UTC (ISO-8601)
   - `delivered_at = null`
6. Generación de identificadores: si no se envía `id` / `order_code`, generar el siguiente consecutivo (ej. `ord-005` y `ORD-005`). Si se envían manualmente y ya existen, responder `409 Conflict`.

### 5.2 Actualización de pedido y cálculo automático de rango (`PATCH /api/v1/orders/{id}`)
1. Validar que el pedido exista (`404 Not Found` si no existe).
2. Si `damage_percent` se envía, debe estar entre `0` y `100` (`422` en caso contrario).
3. Si `status` cambia a `"delivered"`:
   - Asignar `delivered_at` con la fecha/hora actual ISO-8601 (si era `null`).
   - Si no se especifica `rank` manualmente, calcularlo automáticamente usando el `damage_percent` resultante:
     - `damage_percent === 0` **y** (`type === "urgent"` **o** `route_hazards.bt_zone === true`) -> `"LoL"` (*Legend of Legends*)
     - `damage_percent <= 5` -> `"S"`
     - `damage_percent <= 20` -> `"A"`
     - `damage_percent <= 50` -> `"B"`
     - `damage_percent > 50` -> `"C"`
4. Si `status` cambia a `"failed"`, asignar `rank = null` y `delivered_at = null`.

### 5.3 Sistema Social Strand / Likes (`POST /api/v1/orders/{id}/like`)
1. El pedido debe existir (`404 Not Found` si no existe).
2. Solo se permiten Likes en pedidos con `status === "delivered"`. Si tiene otro estado (`pending`, `in_transit`, `failed`), responder `422 Unprocessable Entity` con código `ORDER_NOT_DELIVERED`.
3. El campo `amount` es opcional (por defecto `1`) y debe ser un entero entre `1` y `100` (`422` fuera de rango).
4. Sumar `amount` a `order.likes` y retornar el nuevo total.

### 5.4 Conexión a la Red Quiral (`PATCH /api/v1/facilities/{id}/connection`)
1. La instalación debe existir (`404 Not Found` si no existe).
2. `connection_level` debe ser un número en el rango `0.0` a `5.0` (`422` con código `INVALID_CONNECTION_LEVEL` si está fuera de rango).
3. Si `connection_level >= 1.0`, establecer automáticamente `chiral_network_connected = true` aunque el cliente omita el campo booleano.

### 5.5 Registro de equipamiento y vehículos (`POST /api/v1/equipment`)
1. `unlock_facility_id` debe existir en `facilities` (`404 Not Found` si no existe).
2. `level` debe ser `1`, `2` o `3`, y `unlock_connection_level` debe estar entre `1.0` y `5.0` (`422` en caso contrario).
3. Si `category === "vehicle"`, `cargo_capacity_kg` es obligatorio (`> 0`) y `weight_kg` puede ser `null`.
4. Para cualquier otra categoría (`exoskeleton`, `hematic_weapon`, `non_lethal_weapon`, `tool`), `weight_kg` es obligatorio (`> 0`).

### 5.6 Estadísticas dinámicas (`GET /api/v1/stats/uca`)
1. Todos los totales, porcentajes de cobertura por región, pesos entregados, likes acumulados y conteos de catálogo se calculan al momento de cada petición sobre el estado actual en memoria/base de datos.
2. `coverage_percent` se redondea a 2 decimales (`0.0` si `total === 0`).

---

## 6. Dataset Semilla (`seed.json`) Listo para Usar en Clase

Este bloque JSON es 100% válido y todas sus claves foráneas (`first_episode_id`, `base_facility_id`, `contact_character_id`, `origin_facility_id`, `destination_facility_id`, `requester_character_id`, `porter_character_id`, `unlock_facility_id`, `effective_equipment_ids`, `featured_character_ids`) son íntegras entre sí.

> **Nota sobre episodios:** El videojuego completo posee 15 episodios (`ep-00` Prólogo a `ep-14` Lou). Este dataset semilla incluye 6 episodios clave para agilizar la implementación en clase, y puede ampliarse agregando los restantes siguiendo exactamente la misma estructura.

```json
{
  "game": {
    "id": "ds-2019-dc",
    "title": "Death Stranding",
    "directors_cut_title": "Death Stranding Director's Cut",
    "developer": "Kojima Productions",
    "director": "Hideo Kojima",
    "engine": "Decima",
    "original_release_date": "2019-11-08",
    "directors_cut_release_date": "2021-09-24",
    "platforms": [
      "PlayStation 4",
      "PlayStation 5",
      "PC (Windows)",
      "macOS",
      "iOS",
      "Xbox Series X|S"
    ],
    "genre": "Acción / Mundo abierto / Strand Game",
    "synopsis": "En unos Estados Unidos fragmentados tras el fenómeno del Death Stranding, Sam Porter Bridges debe cruzar el continente de este a oeste transportando suministros vitales y reconectando ciudades aisladas a la Red Quiral para reconstruir las Ciudades Unidas de América (UCA).",
    "key_features": [
      "Sistema físico de equilibrio, peso de carga y terreno realista",
      "Red Quiral y multijugador asíncrono (Social Strand System)",
      "Lluvia temporal (Declive) y enfrentamientos con Entes Varados (BTs)",
      "Conexión de Ciudades Knot, Centros de Distribución y Preppers"
    ],
    "directors_cut_additions": [
      "Pistola Máser y nuevas misiones en la Fábrica en Ruinas",
      "Esqueleto de apoyo, catapulta de carga y robot amigo",
      "Circuito de carreras con el vehículo Roadster",
      "Campo de tiro y repetición de batallas contra jefes"
    ]
  },
  "episodes": [
    {
      "id": "ep-00",
      "number": 0,
      "title": "Prólogo: Porter",
      "summary": "Sam realiza una entrega en la Región Este cuando queda atrapado por el Declive y conoce a Fragile en una cueva mientras escapa de los Entes Varados.",
      "featured_character_ids": [
        "char-sam",
        "char-fragile"
      ],
      "has_boss": false,
      "region_focus": "eastern"
    },
    {
      "id": "ep-01",
      "number": 1,
      "title": "Bridget",
      "summary": "Tras la muerte de la presidenta Bridget Strand, Sam recibe la misión de cruzar América conectado a su BB para rescatar a Amelie y unir las ciudades en la UCA.",
      "featured_character_ids": [
        "char-sam",
        "char-die-hardman",
        "char-deadman",
        "char-amelie"
      ],
      "has_boss": false,
      "region_focus": "eastern"
    },
    {
      "id": "ep-02",
      "number": 2,
      "title": "Amelie",
      "summary": "Sam inicia la expansión de la Red Quiral en la Región Este y cruza hacia Port Knot City tras enfrentarse a un Ente Varado gigante invocado por Higgs.",
      "featured_character_ids": [
        "char-sam",
        "char-deadman",
        "char-die-hardman",
        "char-higgs"
      ],
      "has_boss": true,
      "region_focus": "eastern"
    },
    {
      "id": "ep-03",
      "number": 3,
      "title": "Fragile",
      "summary": "Sam navega hasta Lake Knot City en la Región Central, expande la red hacia las ciudades y refugios centrales y descubre el pasado de Fragile y Higgs.",
      "featured_character_ids": [
        "char-sam",
        "char-fragile",
        "char-higgs"
      ],
      "has_boss": false,
      "region_focus": "central"
    },
    {
      "id": "ep-09",
      "number": 9,
      "title": "Higgs",
      "summary": "Sam alcanza Edge Knot City en la costa oeste, combate contra la Ballena Quiral invocada por Higgs y confronta al líder de los Homo Demens en la Playa.",
      "featured_character_ids": [
        "char-sam",
        "char-fragile",
        "char-higgs",
        "char-amelie"
      ],
      "has_boss": true,
      "region_focus": "western"
    },
    {
      "id": "ep-14",
      "number": 14,
      "title": "Lou",
      "summary": "Con la Red Quiral completada y la Sexta Extinción postergada, Sam realiza una última entrega personal junto a su BB, Lou.",
      "featured_character_ids": [
        "char-sam",
        "char-die-hardman",
        "char-deadman"
      ],
      "has_boss": false,
      "region_focus": "multiple"
    }
  ],
  "characters": [
    {
      "id": "char-sam",
      "name": "Sam Porter Bridges",
      "alias": "El Hombre que Entrega",
      "actor": "Norman Reedus",
      "faction": "Bridges",
      "short_bio": "Portador legendario y repatriado encargado de conectar las ciudades supervivientes de América a la Red Quiral.",
      "has_dooms": true,
      "dooms_level": 2,
      "dooms_abilities": [
        "Sentir la presencia de Entes Varados (BTs)",
        "Uso sincronizado de Bridge Baby (BB)"
      ],
      "is_repatriate": true,
      "has_chiral_allergy": true,
      "base_facility_id": "fac-capital-knot",
      "avatar_url": "https://cdn.uca-network.example/avatars/sam-porter-bridges.png",
      "iconic_quote": "Mi nombre es Sam.",
      "first_episode_id": "ep-00"
    },
    {
      "id": "char-fragile",
      "name": "Fragile",
      "alias": "Fundadora de Fragile Express",
      "actor": "Léa Seydoux",
      "faction": "Fragile Express",
      "short_bio": "Líder de la compañía independiente Fragile Express que colabora con Bridges para detener a Higgs y los Homo Demens.",
      "has_dooms": true,
      "dooms_level": 7,
      "dooms_abilities": [
        "Teletransporte a través de la Playa (Salto Frágil)",
        "Visión nítida de Entes Varados (BTs)"
      ],
      "is_repatriate": false,
      "has_chiral_allergy": true,
      "base_facility_id": "fac-lake-knot",
      "avatar_url": "https://cdn.uca-network.example/avatars/fragile.png",
      "iconic_quote": "Soy Fragile, pero no tan frágil.",
      "first_episode_id": "ep-00"
    },
    {
      "id": "char-deadman",
      "name": "Deadman",
      "alias": "Especialista médico de Bridges",
      "actor": "Guillermo del Toro / Jesse Corti",
      "faction": "Bridges",
      "short_bio": "Investigador y médico de Bridges experto en el mantenimiento de Bridge Babies y en la biología asociada al Death Stranding.",
      "has_dooms": false,
      "dooms_level": null,
      "dooms_abilities": [],
      "is_repatriate": false,
      "has_chiral_allergy": false,
      "base_facility_id": "fac-capital-knot",
      "avatar_url": "https://cdn.uca-network.example/avatars/deadman.png",
      "iconic_quote": "Un BB es un equipo, Sam. No te encariñes.",
      "first_episode_id": "ep-01"
    },
    {
      "id": "char-die-hardman",
      "name": "Die-Hardman",
      "alias": "Director de Bridges y Presidente de la UCA",
      "actor": "Tommie Earl Jenkins",
      "faction": "UCA",
      "short_bio": "Comandante operativo de Bridges que coordina las misiones de Sam desde Capital Knot City.",
      "has_dooms": false,
      "dooms_level": null,
      "dooms_abilities": [],
      "is_repatriate": false,
      "has_chiral_allergy": false,
      "base_facility_id": "fac-capital-knot",
      "avatar_url": "https://cdn.uca-network.example/avatars/die-hardman.png",
      "iconic_quote": "Sam, conecta América a la Red Quiral.",
      "first_episode_id": "ep-01"
    },
    {
      "id": "char-higgs",
      "name": "Higgs Monaghan",
      "alias": "La Partícula de Dios",
      "actor": "Troy Baker",
      "faction": "Homo Demens",
      "short_bio": "Antiguo portador y líder militante del grupo separatista Homo Demens con un poder DOOMS amplificado por Amelie.",
      "has_dooms": true,
      "dooms_level": 9,
      "dooms_abilities": [
        "Invocación y control de Entes Varados gigantes",
        "Teletransporte mediante Playa",
        "Manipulación del Declive"
      ],
      "is_repatriate": false,
      "has_chiral_allergy": true,
      "base_facility_id": "fac-edge-knot",
      "avatar_url": "https://cdn.uca-network.example/avatars/higgs.png",
      "iconic_quote": "Soy la partícula de Dios que impregna toda la existencia.",
      "first_episode_id": "ep-02"
    },
    {
      "id": "char-amelie",
      "name": "Amelie",
      "alias": "Entidad de Extinción / Presidenta electa de la UCA",
      "actor": "Lindsay Wagner / Emily O'Brien",
      "faction": "UCA",
      "short_bio": "Hija de Bridget Strand retenida simbólicamente en Edge Knot City cuyo vínculo con la Playa define el destino de la humanidad.",
      "has_dooms": true,
      "dooms_level": 10,
      "dooms_abilities": [
        "Conexión directa con la Playa superior",
        "Proyección de visiones apocalípticas"
      ],
      "is_repatriate": false,
      "has_chiral_allergy": false,
      "base_facility_id": "fac-edge-knot",
      "avatar_url": "https://cdn.uca-network.example/avatars/amelie.png",
      "iconic_quote": "No se trata de salvar el mundo, sino de conectar a las personas.",
      "first_episode_id": "ep-01"
    }
  ],
  "facilities": [
    {
      "id": "fac-capital-knot",
      "name": "Capital Knot City",
      "type": "knot_city",
      "region": "eastern",
      "description": "Sede principal de Bridges y capital provisional de la UCA en la costa este.",
      "chiral_network_connected": true,
      "connection_level": 5.0,
      "contact_name": "Die-Hardman",
      "contact_character_id": "char-die-hardman",
      "chiral_bandwidth_provided": 12000,
      "rewards": [
        "Acceso a terminal Bridges",
        "Esqueleto de apoyo (Director's Cut)"
      ]
    },
    {
      "id": "fac-distro-west-capital",
      "name": "Centro de Distribución al Oeste de Capital Knot",
      "type": "distro_center",
      "region": "eastern",
      "description": "Estación logística estratégica entre Capital Knot City y la ruta hacia el oeste de la Región Este.",
      "chiral_network_connected": true,
      "connection_level": 4.2,
      "contact_name": "Benjamin Hancock",
      "contact_character_id": null,
      "chiral_bandwidth_provided": 8500,
      "rewards": [
        "Pistola Máser (Director's Cut)",
        "Trike inverso (desbloqueo de recarga)"
      ]
    },
    {
      "id": "fac-port-knot",
      "name": "Port Knot City",
      "type": "knot_city",
      "region": "eastern",
      "description": "Ciudad portuaria rodeada de zonas de Entes Varados que enlaza por barco la Región Este con la Región Central.",
      "chiral_network_connected": true,
      "connection_level": 3.8,
      "contact_name": "Viktor Frank",
      "contact_character_id": null,
      "chiral_bandwidth_provided": 10000,
      "rewards": [
        "Granada hemática",
        "Bota Bridges Nv. 2"
      ]
    },
    {
      "id": "fac-lake-knot",
      "name": "Lake Knot City",
      "type": "knot_city",
      "region": "central",
      "description": "Puerta de entrada portuaria a la Región Central y punto inicial de la autopista transcontinental.",
      "chiral_network_connected": true,
      "connection_level": 4.5,
      "contact_name": "William Lake",
      "contact_character_id": null,
      "chiral_bandwidth_provided": 15000,
      "rewards": [
        "Trike inverso",
        "Trike inverso de largo alcance",
        "Carretera central inicial"
      ]
    },
    {
      "id": "fac-craftsman",
      "name": "El Artesano",
      "type": "prepper",
      "region": "central",
      "description": "Refugio subterráneo cercano a las ruinas infestadas de Entes Varados al oeste de Lake Knot City.",
      "chiral_network_connected": false,
      "connection_level": 0.5,
      "contact_name": "El Artesano",
      "contact_character_id": null,
      "chiral_bandwidth_provided": 4500,
      "rewards": [
        "Boleadora Nv. 1",
        "Boleadora Nv. 2"
      ]
    },
    {
      "id": "fac-edge-knot",
      "name": "Edge Knot City",
      "type": "knot_city",
      "region": "western",
      "description": "Último bastión occidental en la costa del Pacífico, bajo asedio de Higgs y los Homo Demens.",
      "chiral_network_connected": false,
      "connection_level": 0.0,
      "contact_name": "Amelie",
      "contact_character_id": "char-amelie",
      "chiral_bandwidth_provided": 14000,
      "rewards": [
        "Conexión transcontinental completa de la UCA"
      ]
    }
  ],
  "orders": [
    {
      "id": "ord-001",
      "order_code": "ORD-001",
      "title": "Suministros médicos urgentes para Port Knot City",
      "description": "Transporte de vacunas, sangre sintética y estabilizadores de BB hacia el puerto de la Región Este.",
      "type": "story",
      "cargo_weight_kg": 45.0,
      "cargo_units": 3,
      "fragility": "high",
      "origin_facility_id": "fac-capital-knot",
      "destination_facility_id": "fac-port-knot",
      "region": "eastern",
      "requester_character_id": "char-deadman",
      "porter_character_id": "char-sam",
      "route_hazards": {
        "timefall_risk": "high",
        "bt_zone": true,
        "mule_or_terrorist_zone": false
      },
      "status": "delivered",
      "damage_percent": 0,
      "likes": 420,
      "rank": "LoL",
      "created_at": "2026-11-20T08:00:00Z",
      "delivered_at": "2026-11-20T09:35:00Z"
    },
    {
      "id": "ord-002",
      "order_code": "ORD-002",
      "title": "Materiales de construcción para El Artesano",
      "description": "Contenedores de cerámica y metales destinados a reforzar el búnker del Artesano.",
      "type": "standard",
      "cargo_weight_kg": 120.5,
      "cargo_units": 6,
      "fragility": "medium",
      "origin_facility_id": "fac-lake-knot",
      "destination_facility_id": "fac-craftsman",
      "region": "central",
      "requester_character_id": null,
      "porter_character_id": "char-sam",
      "route_hazards": {
        "timefall_risk": "medium",
        "bt_zone": false,
        "mule_or_terrorist_zone": true
      },
      "status": "in_transit",
      "damage_percent": 4,
      "likes": 0,
      "rank": null,
      "created_at": "2026-11-22T14:15:00Z",
      "delivered_at": null
    },
    {
      "id": "ord-003",
      "order_code": "ORD-003",
      "title": "Células de combustible quiral para el muelle",
      "description": "Carga altamente sensible al impacto para mantener operativos los generadores de Port Knot City.",
      "type": "urgent",
      "cargo_weight_kg": 32.0,
      "cargo_units": 2,
      "fragility": "extreme",
      "origin_facility_id": "fac-distro-west-capital",
      "destination_facility_id": "fac-port-knot",
      "region": "eastern",
      "requester_character_id": "char-fragile",
      "porter_character_id": null,
      "route_hazards": {
        "timefall_risk": "high",
        "bt_zone": true,
        "mule_or_terrorist_zone": true
      },
      "status": "pending",
      "damage_percent": 0,
      "likes": 0,
      "rank": null,
      "created_at": "2026-11-22T18:00:00Z",
      "delivered_at": null
    },
    {
      "id": "ord-004",
      "order_code": "ORD-004",
      "title": "Recuperación de chips de memoria del campamento MULE",
      "description": "Cajas de componentes robadas por MULEs entre las ruinas centrales y devueltas a Lake Knot City.",
      "type": "recovery",
      "cargo_weight_kg": 68.0,
      "cargo_units": 4,
      "fragility": "low",
      "origin_facility_id": "fac-craftsman",
      "destination_facility_id": "fac-lake-knot",
      "region": "central",
      "requester_character_id": "char-die-hardman",
      "porter_character_id": "char-sam",
      "route_hazards": {
        "timefall_risk": "low",
        "bt_zone": false,
        "mule_or_terrorist_zone": true
      },
      "status": "delivered",
      "damage_percent": 3,
      "likes": 185,
      "rank": "S",
      "created_at": "2026-11-21T10:00:00Z",
      "delivered_at": "2026-11-21T11:20:00Z"
    }
  ],
  "equipment": [
    {
      "id": "eq-power-skeleton",
      "name": "Esqueleto de potencia",
      "category": "exoskeleton",
      "level": 1,
      "weight_kg": 6.0,
      "cargo_capacity_kg": 230.0,
      "battery_or_ammo": "Batería de mochila (consumo proporcional a la carga)",
      "unlock_facility_id": "fac-lake-knot",
      "unlock_connection_level": 2.0,
      "is_directors_cut": false,
      "description": "Exoesqueleto motorizado para piernas que incrementa drásticamente la capacidad máxima de peso del portador."
    },
    {
      "id": "eq-hematic-grenade",
      "name": "Granada hemática",
      "category": "hematic_weapon",
      "level": 1,
      "weight_kg": 1.0,
      "cargo_capacity_kg": null,
      "battery_or_ammo": "5 cargas por estuche (usa 50 ml de sangre por granada)",
      "unlock_facility_id": "fac-port-knot",
      "unlock_connection_level": 1.0,
      "is_directors_cut": false,
      "description": "Granada cargada con sangre de Sam que dispersa nubes hemáticas capaces de disolver o dañar gravemente a los Entes Varados."
    },
    {
      "id": "eq-bola-gun",
      "name": "Boleadora (Bola Gun)",
      "category": "non_lethal_weapon",
      "level": 1,
      "weight_kg": 2.5,
      "cargo_capacity_kg": null,
      "battery_or_ammo": "16 disparos por cargador",
      "unlock_facility_id": "fac-craftsman",
      "unlock_connection_level": 1.0,
      "is_directors_cut": false,
      "description": "Lanzador de cuerdas que envuelve e inmoviliza instantáneamente a MULEs, terroristas y frena temporalmente a los BTs."
    },
    {
      "id": "eq-maser-gun",
      "name": "Pistola Máser",
      "category": "non_lethal_weapon",
      "level": 1,
      "weight_kg": 3.0,
      "cargo_capacity_kg": null,
      "battery_or_ammo": "Descarga eléctrica (batería recargable)",
      "unlock_facility_id": "fac-distro-west-capital",
      "unlock_connection_level": 1.0,
      "is_directors_cut": true,
      "description": "Arma no letal de descarga eléctrica de corto alcance capaz de neutralizar MULEs y desactivar vehículos temporalmente."
    },
    {
      "id": "eq-reverse-trike",
      "name": "Trike inverso",
      "category": "vehicle",
      "level": 1,
      "weight_kg": null,
      "cargo_capacity_kg": 210.0,
      "battery_or_ammo": "Batería eléctrica recargable mediante generador o Red Quiral",
      "unlock_facility_id": "fac-lake-knot",
      "unlock_connection_level": 1.0,
      "is_directors_cut": false,
      "description": "Motocicleta eléctrica todoterreno de Bridges ágil para sortear terrenos rocosos y cruzar pendientes."
    },
    {
      "id": "eq-roadster",
      "name": "Roadster",
      "category": "vehicle",
      "level": 1,
      "weight_kg": null,
      "cargo_capacity_kg": 180.0,
      "battery_or_ammo": "Batería de alta velocidad sobre Red Quiral",
      "unlock_facility_id": "fac-lake-knot",
      "unlock_connection_level": 4.0,
      "is_directors_cut": true,
      "description": "Automóvil deportivo de alto rendimiento diseñado para recorrer autopistas reconstruidas a máxima velocidad."
    }
  ],
  "threats": [
    {
      "id": "thr-bt-gazer",
      "name": "Ente Varado Acechador (Gazer)",
      "category": "bt_gazer",
      "danger_level": "medium",
      "regions": [
        "eastern",
        "central",
        "western"
      ],
      "behavior": "Flota invisible unido al suelo por un cordón umbilical; solo es visible cuando el Odradek escanea o Sam permanece inmóvil. Al detectar ruido o respiración, arrastra a la víctima hacia el alquitrán.",
      "weaknesses": [
        "Granada hemática",
        "Armas con munición de sangre de Sam",
        "Sigilo manteniendo la respiración"
      ],
      "effective_equipment_ids": [
        "eq-hematic-grenade"
      ],
      "chiral_crystal_reward": 45
    },
    {
      "id": "thr-bt-catcher",
      "name": "Ente Varado Cazador (Catcher Cuadrúpedo)",
      "category": "bt_catcher",
      "danger_level": "high",
      "regions": [
        "eastern",
        "central",
        "western"
      ],
      "behavior": "Emerge de un cráter de alquitrán negro con forma felina cuando los BTs comunes atrapan a un portador. Embiste rápidamente y provoca vacíos si devora al objetivo.",
      "weaknesses": [
        "Impactos directos de granadas hemáticas",
        "Fuego continuo con armas hemáticas",
        "Terreno elevado"
      ],
      "effective_equipment_ids": [
        "eq-hematic-grenade"
      ],
      "chiral_crystal_reward": 550
    },
    {
      "id": "thr-bt-whale",
      "name": "Ente Varado Gigante (Ballena Quiral de Higgs)",
      "category": "bt_boss",
      "danger_level": "extreme",
      "regions": [
        "western"
      ],
      "behavior": "Coloso aéreo y marino invocado en Edge Knot City. Lanza proyectiles de alquitrán y genera olas de Declive con puntos débiles dorados.",
      "weaknesses": [
        "Ataques a la boca y núcleos dorados con armamento hemático",
        "Movilidad continua con exoesqueleto"
      ],
      "effective_equipment_ids": [
        "eq-hematic-grenade",
        "eq-power-skeleton"
      ],
      "chiral_crystal_reward": 1800
    },
    {
      "id": "thr-mule",
      "name": "MULA (MULE)",
      "category": "mule",
      "danger_level": "medium",
      "regions": [
        "eastern",
        "central"
      ],
      "behavior": "Antiguos portadores adictos al síndrome de entrega. Patrullan campamentos con escáneres de carga, lanzas eléctricas y camionetas para robar mercancía sin matar.",
      "weaknesses": [
        "Boleadora (inmoviliza al instante)",
        "Pistola Máser (aturdimiento eléctrico)",
        "Combate cuerpo a cuerpo con hebra"
      ],
      "effective_equipment_ids": [
        "eq-bola-gun",
        "eq-maser-gun",
        "eq-power-skeleton"
      ],
      "chiral_crystal_reward": 0
    },
    {
      "id": "thr-homo-demens",
      "name": "Terrorista Homo Demens",
      "category": "homo_demens",
      "danger_level": "high",
      "regions": [
        "central",
        "western"
      ],
      "behavior": "Fuerza extremista armada con rifles letales que busca destruir la UCA e impedir la conexión de la Red Quiral, provocando vacíos intencionalmente.",
      "weaknesses": [
        "Neutralización no letal a distancia",
        "Inmovilización con Boleadora",
        "Vehículos blindados para cruce rápido"
      ],
      "effective_equipment_ids": [
        "eq-bola-gun",
        "eq-maser-gun",
        "eq-reverse-trike"
      ],
      "chiral_crystal_reward": 0
    }
  ]
}
```

---

## 7. Arquitectura en Flask, Renderizado con Jinja2 y Cumplimiento de Rúbrica

### 7.1 Decisiones técnicas de implementación (Flask + Jinja2)
- **Framework backend:** **Python 3 + Flask** empleando el patrón *Application Factory* (`create_app()`) en `app/__init__.py`.
- **Diseño modular de rutas (Blueprints):** Separación estricta de responsabilidades entre:
  - **7 Blueprints REST (`app/api/`):** Exponen los **22 endpoints JSON** bajo `/api/v1` (`game`, `characters`, `facilities`, `orders`, `equipment`, `threats`, `stats`).
  - **6 Blueprints Web (`app/web/`):** Renderizan las vistas HTML del sistema mediante **Jinja2** (`dashboard`, `characters`, `facilities`, `orders`, `equipment`, `threats`).
  - **Capa de Servicios (`app/services/`):** Contiene las validaciones y reglas de negocio desacopladas de HTTP (cálculo de rango `LoL`/`S`/`A`/`B`/`C`, Social Strand Likes, conexión a la Red Quiral y métricas dinámicas `UcaStats`).
  - **Capa de Repositorio (`app/repositories/`):** Gestiona el almacenamiento en memoria inicializado desde `data/seed.json`.
- **Uso avanzado de plantillas Jinja2:**
  - **Herencia de plantillas:** Todas las páginas extienden `templates/base.html` sobrescribiendo bloques semánticos (`title`, `hero`, `content`, `scripts`).
  - **Inclusión de parciales (`include`) y Macros reutilizables (`import`):** Navegación, mensajes `flash`, pie de página con métricas globales inyectadas por `context_processor`, insignias de estado/peligro/rango, medidores de estrellas y controles de paginación.
  - **Estructuras de control y filtros personalizados:** Uso limpio de `{% for %}...{% else %}`, condicionales `{% if %}/{% elif %}/{% else %}`, variables `{% set %}` y filtros registrados en Flask (`region_es`, `status_es`, `category_es`, `fragility_es`, `danger_es`, `kg`).

### 7.2 Estructura real del proyecto

```text
c:\games\documentacion\
├── DOCUMENTACION_API_DEATH_STRANDING.md
├── README.md
├── requirements.txt
├── .gitignore
├── run.py                          # Punto de entrada para levantar el servidor Flask
├── data/
│   └── seed.json                   # Datos semilla íntegros de Death Stranding (Director's Cut)
├── app/
│   ├── __init__.py                 # Application Factory create_app() y manejadores de errores
│   ├── config.py                   # Configuración por entornos (Development, Testing)
│   ├── extensions.py               # Instancia compartida del repositorio de datos
│   ├── repositories/
│   │   └── chiral_store.py         # Acceso y persistencia en memoria sobre seed.json
│   ├── services/                   # Reglas de negocio puras por dominio (7 servicios)
│   ├── api/                        # 7 Blueprints REST JSON bajo /api/v1 (22 endpoints)
│   ├── web/                        # 6 Blueprints SSR renderizados con plantillas Jinja2
│   ├── utils/                      # Excepciones de dominio, envolventes JSON, validadores y filtros Jinja2
│   ├── templates/                  # base.html, partials/, macros/, vistas por módulo y errors/
│   └── static/
│       └── css/chiral.css          # Hoja de estilos inspirada en la terminal holográfica Bridges / UCA
└── tests/                          # Suite automatizada con pytest (22 endpoints API + vistas Jinja2)
```

### 7.3 Matriz de cumplimiento de la rúbrica (2.00 / 2.00 puntos)

| Criterio de rúbrica | Puntaje máx. | Implementación en el proyecto |
| :--- | :---: | :--- |
| **Diseño modular de rutas** | `0.50` | 13 Blueprints especializados (7 REST API + 6 Web Jinja2) desacoplados de `services/` y `repositories/`. |
| **Uso de plantillas Jinja2** | `0.50` | Herencia desde `base.html`, macros parametrizadas en `macros/ui.html`, parciales, `context_processor`, filtros propios y estructuras de control `for/else` e `if/elif/else`. |
| **Funcionalidad de la API/endpoints** | `0.50` | Los 22 endpoints documentados responden con los códigos HTTP y esquemas JSON exactos (`16 GET`, `3 POST`, `2 PATCH`, `1 DELETE`). |
| **Calidad y organización del código** | `0.50` | Patrón `create_app()`, PEP 8, tipado, manejo centralizado de errores JSON/HTML, `url_for()`, `flash()` y pruebas automatizadas con `pytest`. |

### 7.4 Comandos de ejecución y pruebas rápidas (`curl`)

```bash
# Levantar la aplicación Flask en http://localhost:5000
python run.py

# 1. Ficha técnica del juego
curl -s http://localhost:5000/api/v1/game

# 2. Listar personajes con DOOMS
curl -s "http://localhost:5000/api/v1/characters?has_dooms=true"

# 3. Consultar estadísticas globales dinámicas de la UCA
curl -s http://localhost:5000/api/v1/stats/uca

# 4. Crear un nuevo pedido en terminal Bridges
curl -s -X POST http://localhost:5000/api/v1/orders \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Placas de titanio para estación de Lake Knot",
    "description": "Entrega estándar de refuerzos estructurales.",
    "type": "standard",
    "cargo_weight_kg": 84.5,
    "cargo_units": 4,
    "fragility": "low",
    "origin_facility_id": "fac-craftsman",
    "destination_facility_id": "fac-lake-knot",
    "region": "central",
    "requester_character_id": "char-die-hardman",
    "porter_character_id": "char-sam",
    "route_hazards": {
      "timefall_risk": "medium",
      "bt_zone": false,
      "mule_or_terrorist_zone": true
    }
  }'

# 5. Entregar un pedido en tránsito y calcular rango automático
curl -s -X PATCH http://localhost:5000/api/v1/orders/ord-002 \
  -H "Content-Type: application/json" \
  -d '{"status": "delivered", "damage_percent": 4}'

# 6. Enviar Likes al pedido entregado ord-001
curl -s -X POST http://localhost:5000/api/v1/orders/ord-001/like \
  -H "Content-Type: application/json" \
  -d '{"amount": 25}'
```
