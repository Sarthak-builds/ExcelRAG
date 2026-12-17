# A free Cloudflare quick tunnel to the API. It starts with the stack and tells the Worker its address.
# The official image has no shell, so only its binary is copied into a small image that has one.
FROM cloudflare/cloudflared:2026.12.1 AS cloudflared

FROM alpine:3.20
RUN apk add --no-cache curl
COPY --from=cloudflared /usr/local/bin/cloudflared /usr/local/bin/cloudflared
COPY run.sh /run.sh
ENTRYPOINT ["sh", "/run.sh"]
