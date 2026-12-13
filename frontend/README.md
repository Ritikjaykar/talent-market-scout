# Talent Market Scout frontend

This folder contains the complete React/Vite frontend. The backend remains in
the sibling `backend/` folder.

## Run locally

From the repository root, start the backend as usual. Then open a second
terminal and run:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

The frontend calls the backend at `http://localhost:8000/api/v1` by default.
You can override that with `VITE_API_BASE` in `frontend/.env`.

## Verify the frontend

```powershell
cd frontend
npm run build
```
