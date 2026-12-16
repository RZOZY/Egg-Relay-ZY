#!/usr/bin/env bash
# InstaBox 云端一键拉起脚本（放置于 /data/relay/start.sh）
set -e

RELAY_DIR="${RELAY_DIR:-/data/relay}"
DOMAIN="${RELAY_DOMAIN:-example.com}"
TUNNEL_NAME="${CF_TUNNEL_NAME:-egg-relay}"

if ! pgrep -x tailscaled >/dev/null 2>&1; then
  sudo mkdir -p /run/tailscale "$RELAY_DIR/tailscale-state"
  sudo nohup tailscaled \
    --state="$RELAY_DIR/tailscale-state/tailscaled.state" \
    --socket=/run/tailscale/tailscaled.sock \
    >"$RELAY_DIR/tailscale-state/tailscaled.log" 2>&1 &
  sleep 2
  sudo tailscale up --hostname=instabox-relay >/dev/null 2>&1 || true
fi

if ! docker ps --format '{{.Names}}' | grep -qx 'new-api'; then
  docker start new-api >/dev/null 2>&1 || true
fi

if ! pgrep -f 'gateway.py' >/dev/null 2>&1; then
  cd "$RELAY_DIR/keepalive-gateway"
  GATEWAY_UPSTREAM="${GATEWAY_UPSTREAM:-http://127.0.0.1:3002}" \
  GATEWAY_NEWAPI_DB="${GATEWAY_NEWAPI_DB:-$RELAY_DIR/new-api-data/one-api.db}" \
  GATEWAY_DOMAIN_SUFFIX=".${DOMAIN}" \
  nohup "$RELAY_DIR/venv/bin/python" "$RELAY_DIR/keepalive-gateway/gateway.py" \
    >"$RELAY_DIR/keepalive-gateway/gw.out.log" 2>"$RELAY_DIR/keepalive-gateway/gw.err.log" &
fi

if [ -f "$RELAY_DIR/cloudflared/config.yml" ] && ! pgrep -f "run $TUNNEL_NAME" >/dev/null 2>&1; then
  rm -f "$RELAY_DIR/cloudflared/named.log"
  nohup "$RELAY_DIR/bin/cloudflared" tunnel \
    --config "$RELAY_DIR/cloudflared/config.yml" \
    --logfile "$RELAY_DIR/cloudflared/named.log" \
    run "$TUNNEL_NAME" >/dev/null 2>&1 &
fi
