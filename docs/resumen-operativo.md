# ProSoft - Resumen Operativo

## Estado actual

El proyecto ya cuenta con un MVP funcional para:

- cargar estudios desde archivo real (`curve` o `image`);
- procesar el archivo y generar densitograma;
- calcular fracciones proteicas;
- persistir estudios en PostgreSQL;
- registrar auditoria;
- cargar calibracion experta por estudio;
- consolidar resumen agregado de validacion;
- exportar ese resumen en `CSV` y `PDF`.

No esta cerrado todavia como producto clinico final. El flujo sirve para desarrollo, pruebas internas y primera tanda de validacion con casos reales.

## Stack implementado

- Frontend: `React + TypeScript + Tailwind + Plotly`
- Backend: `FastAPI`
- Analisis: `Python + NumPy + SciPy + OpenCV`
- Base de datos: `PostgreSQL`
- Reportes: `CSV + PDF` en backend
- Deploy local: `Docker Compose`

## Modulos ya implementados

### Backend

- API FastAPI con endpoints de salud, estudios, auditoria, calibracion y resumen de validacion.
- Persistencia relacional con:
  - `patients`
  - `samples`
  - `studies`
  - `fraction_results`
  - `study_artifacts`
  - `audit_events`
- Migraciones con Alembic.
- Carga real de archivos por `multipart/form-data`.
- Extraccion de señal desde:
  - curvas `CSV/TXT/JSON`
  - imagenes procesadas con OpenCV
- Calibracion por referencia experta con:
  - `case_label`
  - `reference_method`
  - `profile_category`
- Resumen agregado de validacion:
  - por tipo de entrada
  - por categoria de perfil
  - por fraccion
  - ultimas calibraciones
- Export del resumen en `CSV` y `PDF`.

### Frontend

- Formulario de carga de estudio.
- Visualizacion de densitograma con segmentacion por fracciones.
- Tabla de fracciones y alertas tecnicas.
- Panel de calibracion por estudio.
- Dashboard de validacion agregada.
- Botones de export:
  - `Exportar CSV`
  - `Exportar PDF`

## Flujo operativo actual

1. Levantar el stack con Docker.
2. Abrir la UI en `http://localhost:5173`.
3. Crear un estudio nuevo cargando:
   - datos del paciente
   - datos de muestra
   - proteinas totales
   - tipo de entrada (`curve` o `image`)
   - archivo fuente
4. Revisar el resultado:
   - densitograma
   - fracciones
   - alertas
5. Cargar calibracion experta para ese estudio:
   - actor
   - caso
   - metodo de referencia
   - categoria de perfil
   - porcentajes/concentraciones de referencia
6. Revisar el dashboard de validacion agregado.
7. Exportar resumen en `CSV` o `PDF`.

## URLs operativas

- Frontend: `http://localhost:5173`
- Backend docs: `http://localhost:8000/docs`
- Health: `http://localhost:8000/api/v1/health`

## Endpoints principales

### Estudios

- `GET /api/v1/studies`
- `GET /api/v1/studies/{study_id}`
- `POST /api/v1/studies/analyze`

### Auditoria

- `GET /api/v1/studies/{study_id}/audit`

### Calibracion

- `GET /api/v1/studies/{study_id}/calibration`
- `POST /api/v1/studies/{study_id}/calibration`

### Validacion agregada

- `GET /api/v1/studies/validation/summary`
- `GET /api/v1/studies/validation/summary/export.csv`
- `GET /api/v1/studies/validation/summary/export.pdf`

## Modelo operativo de validacion

La validacion actual se apoya en calibraciones por estudio. Cada calibracion guarda:

- referencia por fraccion;
- error porcentual;
- error de concentracion;
- cantidad de fracciones dentro de `+/-2 pts`;
- cantidad de fracciones dentro de `+/-5 pts`;
- categoria del caso (`normal`, `monoclonal`, `polyclonal`, `hypogammaglobulinemia`, `inflammatory`, `other`);
- metodo de referencia;
- etiqueta de caso.

Esto permite empezar a cargar una tanda real de estudios y observar desvio del algoritmo por tipo de perfil.

## Archivos y ubicaciones importantes

### Backend

- API: [backend/app/api/routes/studies.py](e:/GitHub/ProSoft/ProSoft/backend/app/api/routes/studies.py)
- Repositorio: [backend/app/repositories/study_repository.py](e:/GitHub/ProSoft/ProSoft/backend/app/repositories/study_repository.py)
- Esquemas: [backend/app/schemas/studies.py](e:/GitHub/ProSoft/ProSoft/backend/app/schemas/studies.py)
- Analisis: [backend/app/services/analysis.py](e:/GitHub/ProSoft/ProSoft/backend/app/services/analysis.py)
- Reportes de validacion: [backend/app/services/validation_reports.py](e:/GitHub/ProSoft/ProSoft/backend/app/services/validation_reports.py)
- Config Docker: [compose.yaml](e:/GitHub/ProSoft/ProSoft/compose.yaml)

### Frontend

- App principal: [frontend/src/App.tsx](e:/GitHub/ProSoft/ProSoft/frontend/src/App.tsx)
- Formulario: [frontend/src/components/StudyForm.tsx](e:/GitHub/ProSoft/ProSoft/frontend/src/components/StudyForm.tsx)
- Tarjeta de estudio: [frontend/src/components/StudyCard.tsx](e:/GitHub/ProSoft/ProSoft/frontend/src/components/StudyCard.tsx)
- Calibracion: [frontend/src/components/StudyCalibrationPanel.tsx](e:/GitHub/ProSoft/ProSoft/frontend/src/components/StudyCalibrationPanel.tsx)
- Dashboard de validacion: [frontend/src/components/ValidationSummaryPanel.tsx](e:/GitHub/ProSoft/ProSoft/frontend/src/components/ValidationSummaryPanel.tsx)
- Cliente API: [frontend/src/lib/api.ts](e:/GitHub/ProSoft/ProSoft/frontend/src/lib/api.ts)

## Como levantar el proyecto

Desde la raiz:

```powershell
docker compose up --build -d
```

Ver servicios:

```powershell
docker compose ps
```

Rebuild puntual:

```powershell
docker compose up --build -d backend frontend
```

## Estado verificado

Quedo verificado en Docker:

- `frontend` respondiendo en `5173`;
- `backend` respondiendo en `8000`;
- `postgres` arriba y saludable;
- carga real de estudio por API;
- calibracion real por API;
- resumen agregado devolviendo datos reales;
- export `CSV` funcionando;
- export `PDF` funcionando;
- build de frontend pasando.

## Limitaciones actuales

- El flujo `curve` esta mas estable que `image`.
- La rama `image` necesita calibracion con imagenes reales del laboratorio.
- No hay todavia:
  - gestion completa de usuarios y permisos;
  - correccion manual avanzada en UI;
  - reporte clinico final por estudio en PDF;
  - integracion LIS;
  - validacion analitica formal;
  - cierre regulatorio.

## Proximo paso recomendado

Empezar una tanda controlada de validacion con 3 a 5 casos reales:

- normales;
- monoclonales;
- policlonales;
- hipogammaglobulinemia;
- inflamatorios.

Para cada caso:

1. cargar archivo real;
2. cargar referencia experta;
3. clasificar `profile_category`;
4. revisar error por fraccion;
5. exportar resumen consolidado.

## Nota final

Este resumen sirve como punto de retomada operativa. Si se trabaja desde otra PC, alcanza con abrir este repo, levantar Docker y usar este documento como guia de estado.
