# AI 中转站全栈复现蓝图（AI-Executable Deployment Spec）

> **用途**：本文档面向另一位 AI 工程代理，提供从零复现整套「本地住宅上游 + 云端中转站 + 内网穿透 + 抗截断 + 自动保活」系统的完整技术规格、文件结构、核心代码契约、避坑规则与验收清单。所有密钥、域名与设备 IP 均以 `<PLACEHOLDER>` 脱敏。

---

## 1. 系统拓扑与端口分配

```text
[Client / 酒馆]
   │ HTTPS
   ▼
[Cloudflare Edge] (免费版 100s 无字节超时限制)
   │ cloudflared (protocol: http2, edge-ip-version: 4)
   ▼
[Cloud Node: InstaBox Linux /data/relay]
   ├─ keepalive-gateway  127.0.0.1:3001  (CF 心跳保活 / 隔离缓存 / 7周期日志 / 配额)
   ├─ New API (Docker)   127.0.0.1:3002  (容器内 :3000，渠道与令牌管理)
   └─ tailscaled         <CLOUD_TS_IP>   (状态持久化于 /data/relay/tailscale-state)
   │
   │ Tailscale WireGuard 内网直连 (无 CF 100s 限制)
   ▼
[Home Node: Windows PC]
   ├─ tailscale          <HOME_TS_IP>    (--unattended 模式常驻)
   ├─ ts-forward-8080.py <HOME_TS_IP>:8080 ──▶ 127.0.0.1:8080
   ├─ instabox-keepalive.py               (Ping 防 30m 休眠 + 120m 上限前 pause/resume)
   └─ aistudio-api       127.0.0.1:8080
        ├─ Cookie 账号池 ──▶ 本地住宅代理 (如 http://127.0.0.1:17897) ──▶ Google AI Studio
        └─ 独立上游模块  ──▶ 直连/系统网络 (按前缀路由 + 独立并发信号量) ──▶ 第三方 OpenAI 上游
```

---

## 2. 本地上游层规格（`aistudio-api :8080`）

### 2.1 抗截断双模式（已彻底移除 `续写- / continuation`）
1. **`抗截断-<model>`**（Gemini 原生通道 `transport_tool.py`）：
   - 请求注入 `transport_text(content: string)`，设 `toolConfig.functionCallingConfig = { mode: "ANY", allowedFunctionNames: ["transport_text"] }`。
   - 若开启 `AISTUDIO_TRANSPORT_MARKER=1`，提示模型先输出纯文本标记 `[[AISTUDIO_GENERATING]]`，服务端用 `MarkerStripper` 剥离后再从 `functionCall.args.content` 还原正文。
2. **`流式扛截断-<model>`**（OpenAI 通道 `reply_tool.py` + `routes_openai.py`）：
   - **模型展开**：`/v1/models` 遍历所有基础模型（含本地 Cookie 模型和独立上游模型，跳过已带 `抗截断-` / `流式扛截断-` 前缀者），追加 `流式扛截断-<model>`。
   - **请求注入（`inject_reply_tool`）**：
     - 将 `body["model"]` 还原为真实模型名；
     - 当 `tool_choice != "none"` 且客户端未自带 `final` 工具时，注入 `final(idx: int, content: str, more: bool)` 工具（每段 `120–260` 字、硬上限 `320` 字、禁空行）、双语 `SYSTEM_RULES` 与 Depth-0 `TAIL_ANCHOR`。
   - **响应解包（`_wrap_segmented_response`）**：
     - **非流式**：调用 `unwrap_nonstream_response(raw_bytes, requested_model=orig_model)`；
     - **流式**：实例化 `SseSegmentedUnwrapper(requested_model=orig_model)`，对上游每个 `bytes` 分片调用 `unwrapper.feed(chunk_bytes)`，流结束调用 `unwrapper.finish()`；
     - **状态机约束**：`IncrementalContentExtractor` 逐字符解析跨分片 JSON（`SEEK_KEY → IN_KEY → SEEK_COLON → SEEK_VAL → IN_VAL / SKIP_VAL → DONE`），必须正确处理跨包转义（`\"`、`\\`、`\n`、`\uXXXX` 代理对）与 `final` / `default_api:final` / `defaultapi:final` 命名空间，非 `final` 工具调用原样透传，最后将 `finish_reason="tool_calls"` 改写为 `"stop"`。

### 2.2 多独立上游模块（完全解耦本地 Cookie 凭证）
- **持久化文件**：`data/independent_upstreams.json`
  ```json
  {
    "upstreams": [
      {
        "id": "moon",
        "name": "moon",
        "enabled": true,
        "base_url": "https://<UPSTREAM_HOST>",
        "api_key": "<UPSTREAM_API_KEY>",
        "prefix": "moon-",
        "max_concurrency": 1
      }
    ]
  }
  ```
- **路由与隔离约束**：
  1. 在 `chat_completions` 中解析 `real_model, mode = split_model_alias(raw_model)` 后、**执行 `Depends(get_client)` 与 `openai_to_gemini_request()` 之前**先匹配独立上游（按最长 `prefix` 匹配）。
  2. 命中独立上游后：
     - 调用 `request_log.set_request_account(f"upstream:{id}", f"{name}独立上游", tier=...)`，防止日志中间件回退显示本地 Cookie 账号名；
     - **禁止强制走 Google AI Studio 专用住宅代理（`settings.proxy_url`）**，避免第三方上游超时/降速；
     - 若请求为 `抗截断-<prefix><model>` 且未走 `流式扛截断-`，向第三方上游透传 `抗截断-<model>`；否则剥离 `<prefix>` 透传 `<model>`；
     - 使用按 `(event_loop, upstream_id)` 隔离的 `asyncio.Semaphore(max_concurrency)`：**流式请求必须在 `StreamingResponse` 生成器 `finally:` 中释放信号量**（不可在建连时释放）。
- **管理接口与前端面板**：
  - 受管理密码保护接口：`GET /api/upstreams`、`POST /api/upstreams`、`PUT /api/upstreams/{id}`、`DELETE /api/upstreams/{id}`、`POST /api/upstreams/{id}/refresh`。
  - 前端 SPA 路由：`/upstreams`（`UpstreamsView.vue`），支持在线新增、修改保存（`API Key` 留空保留原密钥）、单上游刷新拉取模型（自动过滤上游自带的 `流式扛截断-` / `抗截断-` 重复项）、删除与实时并发/耗时观测。
  - **SPA 刷新坑点**：后端 `spa_navigation_middleware` 仅对含 `Accept: text/html` 的浏览器请求返回 `index.html`，用 `curl`/PowerShell 验证 `/upstreams` 时必须显式带 `Accept: text/html`。

---

## 3. 内网组网与端口转发（Windows ↔ InstaBox）

1. **Windows 侧安装并无界面常驻 Tailscale**：
   ```powershell
   winget install --id Tailscale.Tailscale -e --accept-package-agreements --accept-source-agreements
   & 'C:\Program Files\Tailscale\tailscale.exe' up --unattended
   ```
   > **避坑**：若不加 `--unattended`，Windows 无交互桌面会话时 `tailscaled` 会停在 `unexpected state: NoState`。

2. **用户态端口转发（`ts-forward-8080.py`，无需管理员权限）**：
   监听 `<HOME_TS_IP>:8080` 并双向异步转发至 `127.0.0.1:8080`，使 `aistudio-api` 继续只绑定本地回环端口。
   ```python
   import asyncio, os
   LISTEN_HOST = os.getenv("TS_FORWARD_HOST", "<HOME_TS_IP>")
   LISTEN_PORT = int(os.getenv("TS_FORWARD_PORT", "8080"))
   TARGET_HOST, TARGET_PORT = "127.0.0.1", 8080

   async def pipe(r, w):
       try:
           while chunk := await r.read(65536):
               w.write(chunk)
               await w.drain()
       except Exception:
           pass
       finally:
           w.close()

   async def handle(cr, cw):
       try:
           ur, uw = await asyncio.open_connection(TARGET_HOST, TARGET_PORT)
       except Exception:
           cw.close()
           return
       await asyncio.gather(pipe(cr, uw), pipe(ur, cw), return_exceptions=True)

   async def main():
       srv = await asyncio.start_server(handle, LISTEN_HOST, LISTEN_PORT)
       async with srv:
           await srv.serve_forever()

   asyncio.run(main())
   ```

3. **Windows 无窗口独立进程拉起模板（脱离宿主 Job Object）**：
   所有本地常驻进程（`aistudio-api`、`ts-forward-8080.py`、`instabox-keepalive.py`）均用 `Win32_Process.Create` + `ShowWindow = 0` + `pythonw.exe` 启动，避免 IDE/终端重启连带杀掉子进程，且桌面无黑框：
   ```powershell
   $si = New-CimInstance -ClassName Win32_ProcessStartup -Property @{ ShowWindow = [uint16]0 } -ClientOnly
   Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{
       CommandLine = "`"$pyw`" `"<SCRIPT_PATH>`""
       CurrentDirectory = '<WORKDIR>'
       ProcessStartupInformation = $si
   }
   ```

---

## 4. InstaBox 云端部署规格（`/data/relay`）

> **InstaBox REST API 关键约束**：
> - 接口基址 `https://api.instabox.sh/v1`，鉴权头 `X-API-Key: <INSTABOX_API_KEY>`（变更操作带 `Idempotency-Key: <UUID>`）；
> - `POST /v1/machines/{id}/exec` 请求体为 `{"cmd": "..."}`，**单次 `cmd` 硬上限 `65536` 字节**——上传大文件（如数据库、打包代码）必须先 `base64` 后按 `<=55 KB` 分片 `printf '%s' >> /tmp/bundle.b64` 再解码；
> - 所有业务数据必须放在 `/data/relay/` 持久化目录。

### 4.1 安装基础环境与 Tailscale
```bash
mkdir -p /data/relay/{bin,new-api-data,keepalive-gateway/cache,cloudflared,tailscale-state}
curl -fsSL https://tailscale.com/install.sh | sh
curl -fsSL -o /data/relay/bin/cloudflared https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64
chmod +x /data/relay/bin/cloudflared
python3 -m venv /data/relay/venv && /data/relay/venv/bin/pip install -q fastapi uvicorn httpx

sudo mkdir -p /run/tailscale
sudo nohup tailscaled --state=/data/relay/tailscale-state/tailscaled.state --socket=/run/tailscale/tailscaled.sock >/data/relay/tailscale-state/tailscaled.log 2>&1 &
sleep 2
sudo tailscale up --hostname=instabox-relay
```

### 4.2 启动 `New API` 容器（`:3002`）
```bash
docker run -d --name new-api --restart unless-stopped \
  -p 127.0.0.1:3002:3000 \
  -v /data/relay/new-api-data:/data \
  -e TZ=Asia/Shanghai \
  -e SESSION_SECRET=<RANDOM_HEX_48> \
  -e CRYPTO_SECRET=<RANDOM_HEX_32> \
  -e GENERATE_DEFAULT_TOKEN=false \
  -e MEMORY_CACHE_ENABLED=true \
  calciumion/new-api:latest
```
- 渠道 #1 `base_url` 配置为 `http://<HOME_TS_IP>:8080`，`key` 为 `aistudio-api` 内部密钥。
- 若关闭 New API 内存过载误报：在 `one-api.db` 的 `options` 表将 `performance_setting` 设为 `monitor_enabled=false, monitor_memory_threshold=0`。

### 4.3 启动保活网关 `keepalive-gateway`（`:3001`）
```bash
cd /data/relay/keepalive-gateway
GATEWAY_UPSTREAM=http://127.0.0.1:3002 \
GATEWAY_NEWAPI_DB=/data/relay/new-api-data/one-api.db \
GATEWAY_DOMAIN_SUFFIX=.<YOUR_DOMAIN> \
nohup /data/relay/venv/bin/python /data/relay/keepalive-gateway/gateway.py >/data/relay/keepalive-gateway/gw.out.log 2>/data/relay/keepalive-gateway/gw.err.log &
```

### 4.4 配置 `cloudflared` 隧道
`/data/relay/cloudflared/config.yml`（**必须强制 `http2` 与 IPv4**）：
```yaml
tunnel: <TUNNEL_UUID>
credentials-file: /data/relay/cloudflared/<TUNNEL_UUID>.json
no-autoupdate: true
protocol: http2
edge-ip-version: "4"

ingress:
  - hostname: admin.<YOUR_DOMAIN>
    service: http://127.0.0.1:3001
  - hostname: <YOUR_DOMAIN>
    service: http://127.0.0.1:3001
  - hostname: "*.<YOUR_DOMAIN>"
    service: http://127.0.0.1:3001
  - service: http_status:404
```
> 若本机 Windows 有代理软件（Clash）且也在跑 `cloudflared`，启动前必须清空 `HTTP_PROXY`/`HTTPS_PROXY`/`ALL_PROXY` 并设 `NO_PROXY=*`，并将 `*.argotunnel.com` 与 `cloudflared.exe` 设为 `DIRECT` + 加入 `fake-ip-filter`。

### 4.5 云端一键启动脚本（`/data/relay/start.sh`）
每次 InstaBox 实例恢复运行后幂等检查并拉起 4 个组件：`tailscaled` → `docker start new-api` → `gateway.py` → `cloudflared run <tunnel>`。

---

## 5. InstaBox 免费版保活与上限自动续期（`instabox-keepalive.py`）

InstaBox 免费实例存在两条硬限制：`autoSuspendAfterSeconds: 1800`（30 分钟无活动休眠）与 `maxRunMinutes: 120`（单次最长运行 2 小时）。守护脚本逻辑：
1. **每 60 秒轮询 `GET /v1/machines/{id}`**：
   - 若 `state != "running"` 或 `runtime.ready != true`：按状态调用 `POST /resume`（`paused`/`suspended`）或 `POST /start`（`stopped`/`off`），等待 `ready=true` 后 `exec` 执行 `bash /data/relay/start.sh`；
   - 动态计算剩余时间：`remaining = (runStartedAt + maxRunMinutes) - now`；当 `remaining <= 360s`（提前 6 分钟），主动执行 **`POST /pause` → 等待 `paused` → `POST /resume`（重置 `runStartedAt`）→ `exec bash /data/relay/start.sh`**。
2. **每 600 秒（10 分钟）主动探活**：
   - 通过 `exec` 检查 `:3001/__gateway/health`、`:3002/api/status`、`cloudflared` 进程与 `tailscale status`（任一缺失即自动跑 `/data/relay/start.sh`）；
   - 请求 `https://admin.<YOUR_DOMAIN>/login` 验证公网链路并刷新活跃计时。

---

## 6. 自动化验收检查清单（AI 自检命令）

部署完成后，按以下 5 项顺序验收，全部命中即视为复现成功：

1. **本地反代健康与模型清单**：
   - `GET http://127.0.0.1:8080/health` → `200 {"status":"ok"}`
   - `GET http://127.0.0.1:8080/v1/models`（带内部 Key）→ 包含基础模型、`抗截断-*`、`流式扛截断-*` 及独立上游 `<prefix>*`（**不得出现 `续写-*`**）
   - `GET http://127.0.0.1:8080/upstreams`（带 `Accept: text/html`）→ `200`
2. **Tailscale 内网穿透**：
   - InstaBox 内执行 `curl -sf http://<HOME_TS_IP>:8080/health` → `200`
3. **InstaBox 本地端口**：
   - `curl -sf http://127.0.0.1:3002/api/status` → `200`
   - `curl -sf http://127.0.0.1:3001/__gateway/health` → `200`
4. **公网穿透**：
   - `GET https://admin.<YOUR_DOMAIN>/login` → `200`
   - `GET https://<ACTIVE_SLUG>.<YOUR_DOMAIN>/v1/models`（无鉴权）→ `401`（证明已穿透至 New API）
5. **端到端对话 & 独立上游隔离**：
   - 通过公网 `/v1/chat/completions` 调用非 `4a` 模型（如 `gemini-3.8-flash` 或 `流式扛截断-<prefix>gemini-4-neon`）正常返回正文；
   - 独立上游请求在 `aistudio-api` 请求明细的 `凭证` 列显示为 `<名称>独立上游`，且并发数不超过 `max_concurrency`。
