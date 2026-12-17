#!/bin/sh
# Opens a quick tunnel to the API, then registers its address with the Worker (infra/cloudflare).
# A quick tunnel gets a new address on every start, so the Worker keeps the stable address.
# Exit codes: 0 = not configured (docker does not restart), 1 = failed or ended (docker restarts).

if [ -z "$WORKER_URL" ] || [ -z "$REGISTER_SECRET" ]; then
  echo "tunnel off: set WORKER_URL and REGISTER_SECRET in .env to put the site online"
  exit 0
fi

LOG=/tmp/cloudflared.log
# http2 (TCP): the default QUIC (UDP) often fails through Docker Desktop's network on Windows.
cloudflared tunnel --no-autoupdate --protocol http2 --url "$TUNNEL_TARGET" >"$LOG" 2>&1 &
TUNNEL_PID=$!
tail -f "$LOG" & # so `docker logs` shows the tunnel's own messages

ADDRESS=""
for _ in $(seq 1 60); do
  ADDRESS=$(grep -o 'https://[a-z0-9-]*\.trycloudflare\.com' "$LOG" | head -1)
  [ -n "$ADDRESS" ] && break
  sleep 1
done
if [ -z "$ADDRESS" ]; then
  echo "no tunnel address after 60 s (is outbound port 7844 open?):"
  cat "$LOG"
  exit 1
fi

# The Worker may be briefly unreachable; the tunnel is useless until it is registered.
until curl -fsS -X PUT "$WORKER_URL/_register" \
  -H "x-register-secret: $REGISTER_SECRET" \
  -H "content-type: application/json" \
  -d "{\"url\":\"$ADDRESS\"}"; do
  echo "register failed, retry in 5 s"
  sleep 5
done
echo "tunnel $ADDRESS is registered at $WORKER_URL"

wait "$TUNNEL_PID"
echo "cloudflared ended; docker restarts this service"
exit 1
