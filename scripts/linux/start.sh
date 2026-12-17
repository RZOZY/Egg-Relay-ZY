#!/usr/bin/env bash
# Linux / InstaBox 一键拉起与保活恢复脚本
# - 在仓库根目录或 /data/relay 下均可直接执行
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" && pwd)"
if [ -f "$SCRIPT_DIR/gateway/gateway.py" ] || [ -f "$SCRIPT_DIR/keepalive-gateway/gateway.py" ]; then
  DEFAULT_RELAY_DIR="$SCRIPT_DIR"
elif [ -f "$SCRIPT_DIR/../../gateway/gateway.py" ]; then
  DEFAULT_RELAY_DIR="$(cd "$SCRIPT_DIR/../.." && pwd)"
else
  DEFAULT_RELAY_DIR="/data/relay"
fi

RELAY_DIR="${RELAY_DIR:-$DEFAULT_RELAY_DIR}"

if [ -f "$RELAY_DIR/.env" ]; then
  while IFS= read -r line || [ -n "$line" ]; do
    line="${line%$'\r'}"
    case "$line" in
      ''|\#*) continue ;;
    esac
    if [[ "$line" == *=* ]]; then
      key="${line%%=*}"
      val="${line#*=}"
      key="${key#"${key%%[![:space:]]*}"}"
      key="${key%"${key##*[![:space:]]}"}"
      if [[ "$key" =~ ^[A-Za-z_][A-Za-z0-9_]*$ ]] && [ -z "${!key+x}" ]; then
        val="${val#\"}" ; val="${val%\"}"
        val="${val#\'}" ; val="${val%\'}"
        export "$key=$val"
      fi
    fi
  done < "$RELAY_DIR/.env"
fi

DOMAIN="${RELAY_DOMAIN:-example.com}"
TUNNEL_NAME="${CF_TUNNEL_NAME:-egg-relay}"
GW_PORT="${GATEWAY_PORT:-3001}"
AI_PORT="${AISTUDIO_PORT:-8080}"

if [ -d "$RELAY_DIR/gateway" ]; then
  GW_DIR="$RELAY_DIR/gateway"
elif [ -d "$RELAY_DIR/keepalive-gateway" ]; then
  GW_DIR="$RELAY_DIR/keepalive-gateway"
else
  echo "[start] 未找到 gateway/ 目录: $RELAY_DIR" >&2
  exit 1
fi

if [ -x "$RELAY_DIR/.venv/bin/python" ]; then
  VENV_PY="$RELAY_DIR/.venv/bin/python"
elif [ -x "$RELAY_DIR/venv/bin/python" ]; then
  VENV_PY="$RELAY_DIR/venv/bin/python"
else
  echo "[start] 初始化 Python 虚拟环境 ($RELAY_DIR/.venv)..."
  python3 -m venv "$RELAY_DIR/.venv"
  "$RELAY_DIR/.venv/bin/pip" install -q -r "$RELAY_DIR/requirements.txt"
  VENV_PY="$RELAY_DIR/.venv/bin/python"
fi

if ! "$VENV_PY" -c "import fastapi, uvicorn, httpx" >/dev/null 2>&1; then
  "$VENV_PY" -m pip install -q -r "$RELAY_DIR/requirements.txt"
fi

if [ "${ENABLE_TAILSCALE:-1}" != "0" ] && command -v tailscaled >/dev/null 2>&1; then
  if ! pgrep -x tailscaled >/dev/null 2>&1; then
    mkdir -p "$RELAY_DIR/tailscale-state"
    if [ "$(id -u)" -eq 0 ]; then
      mkdir -p /run/tailscale
      nohup tailscaled \
        --state="$RELAY_DIR/tailscale-state/tailscaled.state" \
        --socket=/run/tailscale/tailscaled.sock \
        >"$RELAY_DIR/tailscale-state/tailscaled.log" 2>&1 &
      sleep 2
      tailscale up --hostname="${TS_HOSTNAME:-egg-relay}" >/dev/null 2>&1 || true
    elif command -v sudo >/dev/null 2>&1; then
      sudo mkdir -p /run/tailscale
      sudo nohup tailscaled \
        --state="$RELAY_DIR/tailscale-state/tailscaled.state" \
        --socket=/run/tailscale/tailscaled.sock \
        >"$RELAY_DIR/tailscale-state/tailscaled.log" 2>&1 &
      sleep 2
      sudo tailscale up --hostname="${TS_HOSTNAME:-egg-relay}" >/dev/null 2>&1 || true
    fi
  fi
fi

GW_UPSTREAM="${GATEWAY_UPSTREAM:-http://127.0.0.1:${AI_PORT}}"
LOCAL_AISTUDIO_ENABLED=0
if [ -d "$RELAY_DIR/aistudio-api" ] && { [ "${START_AISTUDIO:-0}" = "1" ] || [[ "$GW_UPSTREAM" == *"127.0.0.1:${AI_PORT}"* ]] || [[ "$GW_UPSTREAM" == *"localhost:${AI_PORT}"* ]]; }; then
  LOCAL_AISTUDIO_ENABLED=1
  mkdir -p "$RELAY_DIR/aistudio-api/data"
  if [ -z "${AISTUDIO_WEB_PASSWORD:-}" ]; then
    WEB_PW_FILE="$RELAY_DIR/aistudio-api/data/.web_password"
    if [ -s "$WEB_PW_FILE" ]; then
      AISTUDIO_WEB_PASSWORD="$(tr -d ' \r\n' < "$WEB_PW_FILE")"
    else
      AISTUDIO_WEB_PASSWORD="$("$VENV_PY" -c "import secrets; print(secrets.token_urlsafe(12))")"
      (umask 077 && printf '%s\n' "$AISTUDIO_WEB_PASSWORD" > "$WEB_PW_FILE")
    fi
    export AISTUDIO_WEB_PASSWORD
  fi
  if ! curl -sf "http://127.0.0.1:${AI_PORT}/health" >/dev/null 2>&1; then
    echo "[start] 正在启动本地上游 aistudio-api (:$AI_PORT)..."
    nohup bash "$RELAY_DIR/aistudio-api/start.sh" --port "$AI_PORT" \
      >"$RELAY_DIR/aistudio-api/aistudio.out.log" 2>"$RELAY_DIR/aistudio-api/aistudio.err.log" &
    for _ in $(seq 1 20); do
      if curl -sf "http://127.0.0.1:${AI_PORT}/health" >/dev/null 2>&1; then
        break
      fi
      sleep 0.5
    done
  fi
  if [ -z "${GATEWAY_UPSTREAM_API_KEY:-}" ]; then
    AI_PY="$RELAY_DIR/aistudio-api/.venv/bin/python"
    GW_KEY_FILE="$RELAY_DIR/aistudio-api/data/.gateway_api_key"
    if [ -s "$GW_KEY_FILE" ]; then
      GATEWAY_UPSTREAM_API_KEY="$(tr -d ' \r\n' < "$GW_KEY_FILE")"
    elif [ -x "$AI_PY" ]; then
      GATEWAY_UPSTREAM_API_KEY="$("$VENV_PY" -c "import secrets; print('sk-aistudio-' + secrets.token_hex(16))")"
      (umask 077 && printf '%s\n' "$GATEWAY_UPSTREAM_API_KEY" > "$GW_KEY_FILE")
    fi
    if [ -n "${GATEWAY_UPSTREAM_API_KEY:-}" ] && [ -x "$AI_PY" ]; then
      AISTUDIO_DATA_DIR="$RELAY_DIR/aistudio-api/data" \
      AISTUDIO_CONFIG_FILE="$RELAY_DIR/aistudio-api/data/config.yaml" \
      "$AI_PY" -c "
import os, yaml
from pathlib import Path
from datetime import datetime, timezone
p = Path(os.environ['AISTUDIO_CONFIG_FILE'])
p.parent.mkdir(parents=True, exist_ok=True)
data = yaml.safe_load(p.read_text(encoding='utf-8')) if p.is_file() else {}
if not isinstance(data, dict):
    data = {}
keys = data.get('api_keys') if isinstance(data.get('api_keys'), list) else []
target = '''${GATEWAY_UPSTREAM_API_KEY}'''
existing = {item.get('key') if isinstance(item, dict) else str(item) for item in keys}
if target and target not in existing:
    keys.append({'name': 'egg-gateway-inference', 'key': target, 'created_at': datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')})
    data['api_keys'] = keys
    tmp = p.with_suffix('.yaml.tmp')
    fd = os.open(str(tmp), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        os.write(fd, yaml.dump(data, allow_unicode=True, sort_keys=False).encode('utf-8'))
    finally:
        os.close(fd)
    os.replace(tmp, p)
" >/dev/null 2>&1 || true
    fi
  fi
fi

if [ ! -f "$RELAY_DIR/cloudflared/config.yml" ]; then
  DEFAULT_GW_HOST="0.0.0.0"
else
  DEFAULT_GW_HOST="127.0.0.1"
fi
GW_BIND_HOST="${GATEWAY_HOST:-$DEFAULT_GW_HOST}"

mkdir -p "$RELAY_DIR/cloudflared"
QUICK_URL_FILE="${GATEWAY_QUICK_URL_FILE:-$RELAY_DIR/cloudflared/current-url.txt}"
QUICK_LOG_FILE="${GATEWAY_QUICK_LOG_FILE:-$RELAY_DIR/cloudflared/quick-gw.log}"

if ! pgrep -f "$GW_DIR/gateway.py" >/dev/null 2>&1; then
  echo "[start] 正在启动 Egg Relay 网关 (${GW_BIND_HOST}:$GW_PORT -> $GW_UPSTREAM)..."
  cd "$GW_DIR"
  GATEWAY_HOST="$GW_BIND_HOST" \
  GATEWAY_PORT="$GW_PORT" \
  GATEWAY_UPSTREAM="$GW_UPSTREAM" \
  GATEWAY_UPSTREAM_API_KEY="${GATEWAY_UPSTREAM_API_KEY:-}" \
  GATEWAY_UPSTREAM_ADMIN_PASSWORD="${GATEWAY_UPSTREAM_ADMIN_PASSWORD:-${AISTUDIO_WEB_PASSWORD:-}}" \
  GATEWAY_QUICK_ALLOW_ADMIN="${GATEWAY_QUICK_ALLOW_ADMIN:-0}" \
  GATEWAY_QUICK_URL_FILE="$QUICK_URL_FILE" \
  GATEWAY_QUICK_LOG_FILE="$QUICK_LOG_FILE" \
  GATEWAY_DOMAIN_SUFFIX="${GATEWAY_DOMAIN_SUFFIX:-.${DOMAIN}}" \
  nohup "$VENV_PY" "$GW_DIR/gateway.py" \
    >"$GW_DIR/gw.out.log" 2>"$GW_DIR/gw.err.log" &
fi

CF_BIN=""
if [ -x "$RELAY_DIR/bin/cloudflared" ]; then
  CF_BIN="$RELAY_DIR/bin/cloudflared"
elif command -v cloudflared >/dev/null 2>&1; then
  CF_BIN="$(command -v cloudflared)"
fi

if [ -n "$CF_BIN" ] && [ -f "$RELAY_DIR/cloudflared/config.yml" ]; then
  rm -f "$QUICK_URL_FILE"
  if ! pgrep -f "run $TUNNEL_NAME" >/dev/null 2>&1; then
    rm -f "$RELAY_DIR/cloudflared/named.log"
    nohup "$CF_BIN" tunnel \
      --config "$RELAY_DIR/cloudflared/config.yml" \
      --logfile "$RELAY_DIR/cloudflared/named.log" \
      run "$TUNNEL_NAME" >/dev/null 2>&1 &
  fi
elif [ -n "$CF_BIN" ] && [ "${AUTO_QUICK_TUNNEL:-1}" != "0" ]; then
  if ! pgrep -f "tunnel --url http://127.0.0.1:${GW_PORT}" >/dev/null 2>&1; then
    echo "[start] 未检测到自定义域名隧道，自动拉起 Cloudflare Quick Tunnel..."
    rm -f "$QUICK_LOG_FILE" "$QUICK_URL_FILE"
    nohup "$CF_BIN" tunnel \
      --url "http://127.0.0.1:${GW_PORT}" \
      --logfile "$QUICK_LOG_FILE" \
      --protocol http2 \
      --edge-ip-version 4 \
      --no-autoupdate >/dev/null 2>&1 &
    for _ in $(seq 1 24); do
      qurl="$(grep -oE 'https://[a-z0-9-]+\.trycloudflare\.com' "$QUICK_LOG_FILE" 2>/dev/null | head -n1 || true)"
      if [ -n "$qurl" ]; then
        printf '%s\n' "$qurl" > "$QUICK_URL_FILE"
        break
      fi
      sleep 0.5
    done
    if [ ! -s "$QUICK_URL_FILE" ]; then
      (
        for _ in $(seq 1 40); do
          qurl="$(grep -oE 'https://[a-z0-9-]+\.trycloudflare\.com' "$QUICK_LOG_FILE" 2>/dev/null | head -n1 || true)"
          if [ -n "$qurl" ]; then
            printf '%s\n' "$qurl" > "$QUICK_URL_FILE"
            break
          fi
          sleep 0.5
        done
      ) >/dev/null 2>&1 &
    fi
  elif [ ! -s "$QUICK_URL_FILE" ] && [ -f "$QUICK_LOG_FILE" ]; then
    qurl="$(grep -oE 'https://[a-z0-9-]+\.trycloudflare\.com' "$QUICK_LOG_FILE" 2>/dev/null | head -n1 || true)"
    [ -n "$qurl" ] && printf '%s\n' "$qurl" > "$QUICK_URL_FILE"
  fi
elif ! pgrep -f "tunnel --url http://127.0.0.1:${GW_PORT}" >/dev/null 2>&1; then
  rm -f "$QUICK_URL_FILE"
fi

for _ in $(seq 1 10); do
  if curl -sf "http://127.0.0.1:${GW_PORT}/healthz" >/dev/null 2>&1; then
    break
  fi
  sleep 0.5
done

PORTAL_TOKEN="${GATEWAY_ADMIN_PORTAL_TOKEN:-}"
if [ -z "$PORTAL_TOKEN" ] && [ -f "$GW_DIR/cache/.admin_portal_token" ]; then
  PORTAL_TOKEN="$(tr -d ' \r\n' < "$GW_DIR/cache/.admin_portal_token")"
fi

TS_IP=""
if command -v tailscale >/dev/null 2>&1; then
  TS_IP="$(tailscale ip -4 2>/dev/null | head -n1 || true)"
fi

QUICK_URL=""
if [ -f "$QUICK_URL_FILE" ]; then
  QUICK_URL="$(tr -d ' \r\n' < "$QUICK_URL_FILE")"
fi

echo "------------------------------------------------------------"
echo "[start] Egg Relay 已就绪 (监听 ${GW_BIND_HOST}:${GW_PORT})"
if [ -n "$TS_IP" ]; then
  echo "[start] Tailscale 统一管理面板: http://${TS_IP}:${GW_PORT}/admin"
fi
if [ -f "$RELAY_DIR/cloudflared/config.yml" ] && [ "$DOMAIN" != "example.com" ]; then
  echo "[start] 自定义域名管理面板: https://admin.${DOMAIN}/admin"
fi
if [ -n "$QUICK_URL" ]; then
  echo "[start] 朋友 API 地址: ${QUICK_URL}/v1"
  if [ -n "$PORTAL_TOKEN" ]; then
    if [ -t 1 ]; then
      echo "[start] 私密公网管理入口: ${QUICK_URL}/portal-${PORTAL_TOKEN}"
    else
      echo "[start] 私密公网管理入口已生成，可执行查看: printf '%s/portal-%s\n' \"$QUICK_URL\" \"\$(cat \"$GW_DIR/cache/.admin_portal_token\")\""
    fi
  elif [ -f "$GW_DIR/cache/.admin_portal_token" ]; then
    echo "[start] 私密入口令牌文件: $GW_DIR/cache/.admin_portal_token"
  fi
fi
echo "[start] 本机/端口转发入口: http://127.0.0.1:${GW_PORT}/login (InstaBox 端口预览域名也可直接打开 /login)"
if [ -n "${GATEWAY_ADMIN_PASSWORD:-}" ]; then
  echo "[start] 管理员密码: 已由 .env GATEWAY_ADMIN_PASSWORD 指定"
elif [ -f "$GW_DIR/cache/.admin_password" ]; then
  echo "[start] 自动生成管理员密码文件: $GW_DIR/cache/.admin_password (查看: cat \"$GW_DIR/cache/.admin_password\")"
fi
echo "------------------------------------------------------------"
