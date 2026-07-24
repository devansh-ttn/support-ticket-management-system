# Support Ticket Frontend

React 19 + Vite + Tailwind CSS + Axios/React Query UI for the support ticket API.

## Docker Compose (preferred locally)

From the repository root:

```bash
cp .env.example .env
docker compose up --build
```

App URL: http://localhost:5173  
API URL: http://localhost:8000

`VITE_API_BASE_URL` should point at the **host-published** backend (default `http://localhost:8000/api/v1`). Host-only values like `http://localhost:8000` are also accepted — the client appends `/api/v1`.

## Screens

| Route | Purpose |
|-------|---------|
| `/` | Ticket list, filters, create modal, CSV export |
| `/tickets/:ticketId` | Detail, status transitions, comments, edit |

Acting user is selected in the navbar (seeded users) and stored in `localStorage`.

## Host-only Vite (optional)

```bash
cd src/frontend
npm install
npm run dev
```

Ensure the API is reachable at `VITE_API_BASE_URL`.
