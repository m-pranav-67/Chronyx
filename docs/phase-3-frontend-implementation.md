# Chronyx (AstraQ) — Phase 3 Frontend Implementation (M6)

## Pages & Routes
- **`/incidents`** ([src/pages/Incidents/IncidentsPage.tsx](file:///home/pranav/Project/Chronyx/src/pages/Incidents/IncidentsPage.tsx)): Lists incidents, supports severity/status filtering, triggers `POST /api/v1/incidents/detect`, and starts RCA investigations via `POST /api/v1/rca/investigate`.
- **`/investigations`** ([src/pages/Investigations/InvestigationsPage.tsx](file:///home/pranav/Project/Chronyx/src/pages/Investigations/InvestigationsPage.tsx)): Lists persisted RCA investigations with status filtering.
- **`/investigations/:id`** ([src/pages/Investigations/InvestigationDetailPage.tsx](file:///home/pranav/Project/Chronyx/src/pages/Investigations/InvestigationDetailPage.tsx)): Displays investigation summary, ranked root-cause candidates, probable propagation paths, filterable evidence explorer, and chronological timeline, with bounded 3s polling while `RUNNING` or `PENDING`.

## Build Verification
- `npm run build` (`tsc -b && vite build`) verified with zero TypeScript or bundling errors.
