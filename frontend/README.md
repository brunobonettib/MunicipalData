# MunicipalData frontend

Administrative interface built with React, TypeScript, Vite, Tailwind CSS,
TanStack Query, Recharts, Radix Dialog, and Lucide icons.

## Local development

Start the backend on `127.0.0.1:8000`, then:

```powershell
npm install
npm run dev
```

Vite serves `http://127.0.0.1:5173` and proxies `/api`, `/health`, and `/ready`
to the backend. Set `VITE_API_URL` only when the API uses a different origin.

## Quality commands

```powershell
npm run lint
npm test
npm run build
npm audit --audit-level=high
```

The interface has no embedded operational data. Dashboard values, tables,
permissions, import results, and reports are obtained from the authenticated API.
