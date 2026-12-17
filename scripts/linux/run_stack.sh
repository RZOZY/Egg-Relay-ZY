#!/usr/bin/env bash
# Egg-Relay-ZY 全栈后台启停与守护脚本（兼容无 systemd 的容器 VPS，如 Altare）
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT_DIR"
set -a
[ -f "$ROOT_DIR/.env" ] && source "$ROOT_DIR/.env"
set +a

LOG_DIR="$ROOT_DIR/data/logs"
PID_DIR="$ROOT_DIR/data/pids"
mkdir -p "$LOG_DIR" "$PID_DIR"

export EGG_DATA_DIR="$ROOT_DIR/data"
export AISTUDIO_DATA_DIR="$ROOT_DIR/data/aistudio"
export AISTUDIO_ACCOUNTS_DIR="$ROOT_DIR/data/aistudio/accounts"
export AISTUDIO_STATS_FILE="$ROOT_DIR/data/aistudio/stats.json"
export AISTUDIO_ROTATOR_STATE_FILE="$ROOT_DIR/data/aistudio/rotator_state.json"
export AISTUDIO_CONFIG_FILE="$ROOT_DIR/data/aistudio/config.yaml"
export AISTUDIO_PORT="${AISTUDIO_PORT:-8080}"
export AISTUDIO_HOST="127.0.0.1"
export GATEWAY_PORT="${GATEWAY_PORT:-3001}"
export GATEWAY_HOST="127.0.0.1"
export GATEWAY_UPSTREAM="http://127.0.0.1:${AISTUDIO_PORT}"

start_one() {
  local name="$1"; shift
  local pidfile="$PID_DIR/${name}.pid"
  if [ -f "$pidfile" ] && kill -0 "$(cat "$pidfile")" 2>/dev/null; then
    echo "  [跳过] $name 已在运行 (PID $(cat "$pidfile"))"
    return 0
  fi
  nohup "$@" </dev/null >> "$LOG_DIR/${name}.log" 2>&1 &
  echo $! > "$pidfile"
  echo "  [启动] $name (PID $!)"
}

stop_one() {
  local name="$1"
  local pidfile="$PID_DIR/${name}.pid"
  if [ -f "$pidfile" ]; then
    local pid; pid="$(cat "$pidfile")"
    if kill -0 "$pid" 2>/dev/null; then
      kill "$pid" 2>/dev/null || true
      for _w in 1 2 3 4 5 6 7 8 9 10; do
        kill -0 "$pid" 2>/dev/null || break
        sleep 0.5
      done
      kill -0 "$pid" 2>/dev/null && kill -9 "$pid" 2>/dev/null || true
      echo "  [停止] $name (PID $pid)"
    fi
    rm -f "$pidfile"
  fi
}

status_one() {
  local name="$1"
  local pidfile="$PID_DIR/${name}.pid"
  if [ -f "$pidfile" ] && kill -0 "$(cat "$pidfile")" 2>/dev/null; then
    echo "  ✅ $name: RUNNING (PID $(cat "$pidfile"))"
  else
    echo "  ❌ $name: STOPPED"
  fi
}

cmd="${1:-status}"
case "$cmd" in
  start)
    echo "=== 启动 Egg-Relay-ZY 全栈 ==="
    if [ ! -f "$ROOT_DIR/data/aistudio/config.yaml" ] && [ -f "$ROOT_DIR/aistudio-api/config.yaml" ]; then
      cp "$ROOT_DIR/aistudio-api/config.yaml" "$ROOT_DIR/data/aistudio/config.yaml"
    fi
    if [ -x "$ROOT_DIR/bin/mihomo" ]; then
      start_one mihomo "$ROOT_DIR/bin/mihomo" -d "$ROOT_DIR/data/mihomo"
    fi
    if [ -f "$ROOT_DIR/aistudio-api/main.py" ]; then
      AI_PY="$ROOT_DIR/aistudio-api/.venv/bin/python"
      [ -x "$AI_PY" ] || AI_PY="$ROOT_DIR/.venv/bin/python"
      start_one aistudio bash -c "cd '$ROOT_DIR/aistudio-api' && exec '$AI_PY' main.py server --port '${AISTUDIO_PORT}'"
    fi
    start_one gateway "$ROOT_DIR/.venv/bin/python" "$ROOT_DIR/gateway/gateway.py"
    if [ -x "$ROOT_DIR/bin/cloudflared" ]; then
      if [ -n "${CLOUDFLARE_TUNNEL_TOKEN:-}" ]; then
        start_one cloudflared "$ROOT_DIR/bin/cloudflared" tunnel --no-autoupdate --protocol http2 run --token "$CLOUDFLARE_TUNNEL_TOKEN"
      else
        : > "$LOG_DIR/cloudflared.log"
        start_one cloudflared "$ROOT_DIR/bin/cloudflared" tunnel --no-autoupdate --protocol http2 --url "http://127.0.0.1:${GATEWAY_PORT}"
        QURL=""
        for _i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15; do
          sleep 1
          QURL="$(grep -Eo 'https://[a-z0-9-]+\.trycloudflare\.com' "$LOG_DIR/cloudflared.log" | tail -n 1 || true)"
          if [ -n "$QURL" ]; then
            break
          fi
        done
        if [ -n "$QURL" ]; then
          mkdir -p "$ROOT_DIR/cloudflared"
          echo "$QURL" > "$ROOT_DIR/cloudflared/current-url.txt"
          echo ""
          echo "🎉 临时公网门户地址: $QURL/portal"
          echo "🔐 管理员私密登录入口: $QURL/portal-${GATEWAY_ADMIN_PORTAL_TOKEN:-}"
          echo "🔑 管理员初始密码见 .env 中的 GATEWAY_ADMIN_PASSWORD"
        fi
      fi
    fi
    ;;
  stop)
    echo "=== 停止 Egg-Relay-ZY 全栈 ==="
    stop_one cloudflared
    stop_one gateway
    stop_one aistudio
    stop_one mihomo
    ;;
  restart)
    bash "$0" stop
    sleep 1
    bash "$0" start
    ;;
  status)
    echo "=== Egg-Relay-ZY 运行状态 ==="
    status_one mihomo
    status_one aistudio
    status_one gateway
    status_one cloudflared
    ;;
  *)
    echo "用法: $0 {start|stop|restart|status}"
    exit 1
    ;;
esac
