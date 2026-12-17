# Egg Relay（开箱即用 AI 中转网关 + 本地 AI Studio 反代）

一套将 **Google AI Studio 本地反代 (`aistudio-api`)** 与 **独立中转网关 (`gateway`)** 结合的开源解决方案：支持 **Docker Compose 一键全栈开箱即用**、**Windows / Linux / macOS / Termux 原生直接运行**，以及 **混合部署（本地住宅上游 + 云端/VPS/InstaBox 网关 + Tailscale + Cloudflare Tunnel）**。

---

## 快速开始

### 方式一：Docker Compose 一键全栈部署（推荐）

同时拉起 `aistudio-api`（`:8080`）与 `gateway`（`:3001`）：

```bash
git clone https://github.com/sumoyunran/egg-relay.git
cd egg-relay
cp .env.example .env
# 如需代理访问 Google（国内环境）：在 .env 设置 AISTUDIO_PROXY=http://host.docker.internal:7890
# 如需局域网/公网 IP 直接访问后台，将 AISTUDIO_BIND_HOST / GATEWAY_BIND_HOST 改为 0.0.0.0
docker compose up -d --build
```

启动完成后：
1. **配置上游账号池（`aistudio-api`）**：浏览器打开 **`http://127.0.0.1:8080`**（若在 `.env` 设置了 `AISTUDIO_WEB_PASSWORD` 则用该密码登录）。
   - 安装仓库自带 Edge 扩展 **`extension/edge-cookie-sync/`**（开启 Edge 开发者模式 →「加载解压缩的扩展」），即可全自动获取并保活 Google AI Studio 登录 Cookie（含 `HttpOnly` 凭据）；也可在「账号管理」手动粘贴 Cookie JSON。
2. **进入 Egg Relay 管理台（`gateway`）**：浏览器打开 **`http://127.0.0.1:3001/login`**。
   - **登录密码**：使用 `.env` 中设置的 `GATEWAY_ADMIN_PASSWORD`；若留空，首次启动会自动生成随机初始密码并写入 `gateway/cache/.admin_password`（同时打印在 `docker compose logs gateway` 中）。
   - 登录后即可在 `/admin` 创建分发给朋友的 `sk-...` API 密钥、配置每模型调用次数配额、查看 7 周期调用日志、一键生成 `*.trycloudflare.com` 临时公网地址或切换固定子域名前缀。

> **混合模式提示**：如果你希望把 `aistudio-api` 直接跑在本地电脑（住宅 IP 抗风控），只在 Docker 里运行网关，可在 `.env` 中配置 `GATEWAY_UPSTREAM=http://host.docker.internal:8080`（或 Tailscale IP），然后只启动网关：
> ```bash
> docker compose up -d --build gateway
> ```

---

### 方式二：原生运行（无 Docker / 本地直跑）

1. **准备配置**：
   ```bash
   git clone https://github.com/sumoyunran/egg-relay.git
   cd egg-relay
   cp .env.example .env
   ```
   国内环境请在 `.env`（或 `aistudio-api/.env`）中填写 `AISTUDIO_PROXY=http://127.0.0.1:7890`（按实际代理端口修改）。

2. **一键初始化并启动上游 `aistudio-api`（`:8080`）**：
   - **Windows**：直接运行 `.\aistudio-api\start.bat`（或双击 `aistudio-api\start-gui.bat` 自动打开控制台）。
   - **Linux / macOS / Android Termux**：
     ```bash
     cd aistudio-api && bash start.sh
     ```
   脚本会自动检查并配置 Python 3.11+、`uv`、Go、Zig 与 SpiderMonkey，编译本地 `waa-signer` 签名器后启动服务。

3. **启动 Egg Relay 网关（`:3001`）**：
   ```bash
   pip install -r requirements.txt
   python gateway/gateway.py
   ```
   Linux / InstaBox 环境也可使用后台一键脚本 `bash scripts/linux/start.sh`。

---

## 核心特性

1. **独立中转网关与原生控制台 (`gateway/`)**：
   - `/login` 与 `/admin` 单密码管理入口，支持本地回环、`admin.<域名>` 以及直连局域网 / Tailscale / VPS IP 登录管理；
   - 包含「概览 / 密钥与配额 / 调用日志 / 朋友地址 / 响应缓存」5 大模块，完全独立于 New API（`token_store.py` / `quota_store.py` / `cache_store.py` / `log_store.py`）；
   - Cloudflare 100s 防 524 心跳保活、按 `(API Key, 模型)` 隔离缓存与 `<模型>-缓存` 提取、按模型配额与 `查询额度` 模型 / `/my` 自助查询页、短时连续报错自动冷却熔断。
2. **本地反代上游 (`aistudio-api/`)**：
   - 兼容 Gemini 原生（`/v1beta`）与 OpenAI 协议（`/v1/chat/completions`、`/v1/models`），支持 `流式扛截断-` 与 `抗截断-` 防截断、多账号分模型独立轮换、思考深度与联网搜索控制、独立 OpenAI 兼容上游（`/upstreams`）。
3. **Edge Cookie 全自动同步扩展 (`extension/edge-cookie-sync/`)**：
   - 读取 `HttpOnly` 关键 Cookie，支持多账号探测导入、静默刷新与 90 分钟无冷却预保活。
4. **混合组网与 InstaBox 定时重启 (`keeper/` & `scripts/`)**：
   - `keeper/ts_forward.py`：用户态异步端口转发（默认 `TS_FORWARD_HOST=auto` 自动识别 Tailscale IPv4，无需管理员权限）；
   - `keeper/instabox_scheduler.py`：**固定时间重启与拉起沙箱**（替代持续 Ping / 高频轮询保活），支持每日固定时刻表（`INSTABOX_RESTART_TIMES`）、固定间隔（`INSTABOX_RESTART_INTERVAL`）或 `--once` 单次触发；非触发时段零轮询、零 Ping，允许免费沙盒自然空闲休眠以符合 InstaBox 服务条款。

---

## 相关文档

- **管理员搭建与运维手册**（混合架构 / Tailscale / Cloudflare Tunnel / InstaBox）：[docs/DEPLOY_AND_ADMIN_GUIDE.md](docs/DEPLOY_AND_ADMIN_GUIDE.md)
- **朋友 API 使用手册模板**：[docs/USER_GUIDE.md](docs/USER_GUIDE.md)
- **AI 自动复现规格蓝图**：[docs/AI_DEPLOY_SPEC.md](docs/AI_DEPLOY_SPEC.md)
- **Edge Cookie 自动同步扩展说明**：[extension/edge-cookie-sync/README.md](extension/edge-cookie-sync/README.md)
