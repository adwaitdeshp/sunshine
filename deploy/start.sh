#!/bin/sh
# Start the FastAPI engine (private, inside the container) and the Next.js site
# (public, on $PORT). If either stops, stop the container so the host restarts it.
set -e
cd /app/backend
python -m uvicorn app.api.main:app --host 127.0.0.1 --port 8000 --workers 1 &
API_PID=$!

# Wait for the engine before opening the site.
i=0
until python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health')" 2>/dev/null; do
  i=$((i + 1))
  if [ "$i" -gt 60 ]; then echo "API did not start" >&2; exit 1; fi
  sleep 1
done

cd /app/web
node server.js &
WEB_PID=$!

trap 'kill $API_PID $WEB_PID 2>/dev/null' TERM INT
# Exit as soon as either process exits.
while kill -0 $API_PID 2>/dev/null && kill -0 $WEB_PID 2>/dev/null; do sleep 5; done
kill $API_PID $WEB_PID 2>/dev/null || true
exit 1
