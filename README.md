# ProSoft

Base inicial del producto para analisis cuantitativo de proteinas en electroforesis de suero humano.

## Estructura

- `backend/`: API y motor analitico inicial con FastAPI.
- `frontend/`: interfaz web con React, TypeScript, Tailwind y Plotly.
- `docs/`: documentacion funcional y tecnica.
- `compose.yaml`: stack local con frontend, backend y PostgreSQL.

## Alcance del corte actual

Este scaffold implementa un flujo vertical funcional:

- chequeo de salud del backend;
- alta de un estudio con datos de paciente y muestra;
- carga real de archivo fuente por `multipart/form-data`;
- lectura real de imagen o curva para extraer un perfil densitometrico;
- suavizado, normalizacion e integracion inicial de fracciones `ALB`, `A1`, `A2`, `BET` y `GAM`;
- persistencia real en PostgreSQL con dominio normalizado: `patients`, `samples`, `studies`, `fraction_results`;
- almacenamiento de artefactos en `study_artifacts` para archivo fuente y densitograma;
- metadatos operativos de muestra;
- auditoria basica por paciente, muestra y estudio.

## Backend

```bash
cd backend
uv sync
uv run alembic upgrade head
uv run uvicorn app.main:app --reload --port 8000
```

Por defecto usa `sqlite` local. Para usar PostgreSQL fuera de Docker, definir `PROSOFT_DATABASE_URL`.

Variables utiles:

- `PROSOFT_DATABASE_URL`
- `PROSOFT_CORS_ORIGINS`
- `PROSOFT_STORAGE_DIR`

## Frontend

```bash
cd frontend
npm install
npm run dev
```

La app espera el backend en `http://localhost:8000`.

## Docker

```bash
docker compose up --build -d
```

El backend ejecuta `alembic upgrade head` al iniciar y monta almacenamiento persistente en `/app/data`.

URLs utiles:

- Frontend: `http://localhost:5173`
- Backend: `http://localhost:8000/docs`
- PostgreSQL: `localhost:5432`

## Auditoria

Endpoint disponible:

- `GET /api/v1/studies/{study_id}/audit`