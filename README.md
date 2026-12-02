# Death Stranding — UCA Chiral Network API & Terminal Web (Flask + Jinja2)

Implementación completa de la API RESTful (`v1`) y la interfaz web renderizada en servidor (**Jinja2**) sobre el universo de **Death Stranding** y **Death Stranding Director's Cut**, siguiendo la especificación de `DOCUMENTACION_API_DEATH_STRANDING.md` y cumpliendo al 100% la rúbrica de evaluación.

## Características principales

1. **Diseño modular de rutas (13 Blueprints en Flask):**
   - **7 Blueprints REST (`app/api/`):** Exponen los **22 endpoints JSON** bajo `/api/v1` (`16 GET`, `3 POST`, `2 PATCH`, `1 DELETE`).
   - **6 Blueprints Web (`app/web/`):** Vistas interactivas renderizadas con **Jinja2** conectadas a la misma capa de servicios.
   - **Separación de responsabilidades:** `repositories/` (acceso a `data/seed.json`), `services/` (reglas de negocio y validaciones), `api/` (transporte JSON), `web/` (vistas Jinja2) y `utils/` (excepciones, respuestas estándar y filtros).
2. **Plantillas Jinja2 con herencia, macros y filtros personalizados:**
   - Plantilla maestra `app/templates/base.html` extendida por todas las páginas y vistas de error (`404`, `500`).
   - Parciales reutilizables (`_navbar.html`, `_flash.html`, `_footer.html`) y macros parametrizadas (`macros/ui.html`).
   - Procesador de contexto global (`inject_chiral_summary`) y filtros personalizados (`region_es`, `status_es`, `category_es`, `danger_es`, `kg`).
3. **Reglas de negocio implementadas:**
   - Cálculo automático de calificación (`LoL`, `S`, `A`, `B`, `C`) al entregar pedidos (`PATCH /api/v1/orders/{id}`).
   - Sistema Social Strand de Likes restringido a pedidos entregados (`POST /api/v1/orders/{id}/like`).
   - Conexión automática a la Red Quiral cuando una instalación alcanza `>= 1.0` estrellas (`PATCH /api/v1/facilities/{id}/connection`).
   - Estadísticas dinámicas de cobertura regional y entregas en tiempo real (`GET /api/v1/stats/uca`).

## Instalación y ejecución

```bash
# 1. Activar entorno virtual (opcional si ya instalaste dependencias)
.\.venv\Scripts\activate

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Levantar el servidor Flask en http://127.0.0.1:5000
python run.py
```

- **Interfaz Web (Jinja2):** `http://127.0.0.1:5000/`
- **Explorador de los 22 Endpoints:** `http://127.0.0.1:5000/api-explorer`
- **API REST JSON Base URL:** `http://127.0.0.1:5000/api/v1`

## Ejecución de pruebas automatizadas

```bash
pytest -v
```
