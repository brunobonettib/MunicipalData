# MunicipalData frontend

Responsive administration SPA built with React, TypeScript, Vite, Tailwind CSS,
TanStack Query, Recharts, Radix Dialog, and Lucide.

## Development

Start the API on `127.0.0.1:8000`, then:

```powershell
npm ci
npm run dev
```

Vite serves <http://127.0.0.1:5173> and proxies `/api`, `/health`, and `/ready`.
Set `VITE_API_URL` only for a deliberately different API origin.

The SPA contains no fixed operational dataset. Authentication, dashboard metrics,
lists, mutations, permissions, imports, and reports all use the backend API.

## Quality

```powershell
npm run format:check
npm run lint
npm test
npm run build
npm audit --audit-level=high
```

## End-to-end tests

Create synthetic ANALYST and VIEWER accounts in the target backend, install the
browser once, then provide passwords only through the environment:

```powershell
npx playwright install chromium
$env:E2E_ANALYST_EMAIL = "analyst.e2e@municipaldata.invalid"
$env:E2E_ANALYST_PASSWORD = "<synthetic local password>"
$env:E2E_VIEWER_EMAIL = "viewer.e2e@municipaldata.invalid"
$env:E2E_VIEWER_PASSWORD = "<synthetic local password>"
$env:E2E_ADMIN_EMAIL = "admin.e2e@municipaldata.invalid"
$env:E2E_ADMIN_PASSWORD = "<synthetic local password>"
$env:E2E_BASE_URL = "http://127.0.0.1:8080"
npm run test:e2e
```

Set `CAPTURE_SCREENSHOTS=1` to refresh the two portfolio captures in
`../docs/screenshots/`. The suite uses unique synthetic identifiers and covers
login, municipality lookup, reports, financial creation, imports, idempotency,
RBAC, ADMIN user/audit operations, logout revocation, mobile focus behavior, and
automated axe WCAG A/AA checks. The final local run passed 8 Chromium journeys.

## Production image

The multi-stage Dockerfile builds static assets with Node 24 and serves them from
non-root Nginx on port 8080. The root Compose file supplies API proxying, security
headers, SPA fallback, and health checks.
