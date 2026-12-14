# Talent Market Scout frontend

This folder contains the complete Vite frontend. The backend remains in the
sibling `backend/` folder.

## Run locally

From the repository root, start the backend as usual. Then open a second
terminal and run:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

The React app calls `/api/v1` through the Vite development proxy, which forwards
requests to `http://localhost:8000`. For a deployed frontend or a different API,
create `frontend/.env` and set:

```text
VITE_API_BASE=https://your-api.example.com/api/v1
```

The UI now uses the real API for clarification, plan approval, report retrieval,
job postings, compensation, skills, and hiring outlook.

`frontend/index.html` is only the Vite HTML shell. The application itself is
written in React in `src/main.jsx`, with the globe in `src/market-globe.jsx` and
the visual styling in `src/styles.css`.

## Verify the frontend

```powershell
cd frontend
npm run build
```
