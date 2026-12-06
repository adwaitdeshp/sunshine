# Sunshine

**Created by Adwait Deshpande.** © 2026 Adwait Deshpande. Free software under the [GNU AGPL-3.0](LICENSE); see [NOTICE](NOTICE).

Vedic astrology (Jyotish) Kundli web app. Sidereal (Lahiri) Swiss Ephemeris engine, whole sign houses, true node by default.

- Architecture proposal (approved 2026-12-06): https://claude.ai/artifact/CbjGezzfJCv3nnKhvnpvBq
- `backend/` - calculation engine, Parashari interpreter, FastAPI service (see `backend/README.md`)
- `docs/samples/` - verification runs (New Delhi 1947)
- `frontend/` - Next.js 16 + Tailwind 4 UI: input form, North/South Indian SVG charts (D1, D9, Gochar), planet table, panchang, dasha timeline, prediction dashboard (see `frontend/README.md`)

## Put it online
See [DEPLOY.md](DEPLOY.md): one free Render service built from `Dockerfile` (`render.yaml`).

## Run locally
```bash
cd backend && python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
uvicorn app.api.main:app --port 8000          # terminal 1
cd frontend && pnpm install && pnpm dev        # terminal 2, open http://localhost:3000
```

Licence: Sunshine is AGPL-3.0, matching the Swiss Ephemeris AGPL licence. Anyone running a modified copy as a website must offer its source to visitors, and must keep the "Created by Adwait Deshpande" credit (NOTICE, section 7(b)).
