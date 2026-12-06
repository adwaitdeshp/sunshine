# Sunshine — frontend

Next.js 16 (App Router) + React 19 + Tailwind 4. The UI only renders JSON from the backend; it never computes positions.

```bash
pnpm install
pnpm dev                 # http://localhost:3000, proxies /api/* to SUNSHINE_API_URL (default http://127.0.0.1:8000)
pnpm build && pnpm start
pnpm dev -H 0.0.0.0 -p 3000   # also reachable from a phone on the same Wi-Fi: http://<Mac IP>:3000
```

- `src/components/BirthForm.tsx` — DD/MM/YYYY date, HH:MM:SS with 24h/AM/PM, city autocomplete, chart style toggle, node/sunrise options
- `src/components/charts/` — SVG North Indian (diamond, fixed houses) and South Indian (square, fixed signs) charts, used for D1, D9 and Gochar from Chandra Lagna
- `src/components/DashaTimeline.tsx` — Mahadasha → Antardasha → Pratyantardasha bars with a "now" marker
- `src/components/Predictions.tsx` — Parashari sections with per-factor basis, yogas, strengths, optional LLM narrative
