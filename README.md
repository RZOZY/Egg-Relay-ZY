# Sumo Relay（开箱即用混合架构 AI 中转站 + 原生控制台 + 托盘守护）

一套将 **本地住宅上游（抗风控）** 与 **云端沙盒中转站（公网高可用）** 结合的开源中转解决方案，支持 **Docker Compose 一键开箱即用** 与 **Windows 单文件托盘软件**。

---

## 快速开始（3 步开箱即用）

### 1. 克隆并准备配置
```bash
git clone https://github.com/sumoyunran/egg-relay.git
cd egg-relay
cp .env.example .env
```

### 2. 一键启动中转站（New API + 原生保活网关）
```bash
docker compose up -d
```
启动后浏览器访问 **`http://127.0.0.1:3001`** 即可直接进入原生精简控制台：
- **首次登录默认账号**：用户名 `root`，初始密码 `<GATEWAY_ADMIN_PASSWORD>`（登录后可在左下角「切换到 New API 原页」修改密码与添加上游渠道）。
- 只有 New API 管理员账号（`role >= 10`）可登录控制台，普通用户无法越权进入。

### 3. 本地托盘守护与浏览器扩展（可选）
- **Windows 托盘软件**：直接双击 `dist/SumoRelayTray.exe`（或运行 `.\desktop\build_exe.ps1` 自行打包），右键托盘图标即可编辑 `.env`、打开控制台或重启守护。
- **Edge 自动导 Cookie 扩展**：在 Edge 扩展管理开启「开发者模式」→「加载解压缩的扩展」，选择 `extension/edge-cookie-sync/` 即可一键同步 Cookie。

---

## 核心特性
1. **原生精简控制台 (`gateway/admin_ui.py`)**：
   - `/login` 与 `/admin` 完全接管入口，保留「概览 / API 密钥 / 模型次数配额 / 调用日志 / 朋友地址 / 响应缓存」6 个核心模块；
   - Cloudflare 100s 防 524 心跳保活、按 `(API Key, 模型)` 隔离缓存、7 周期调用日志与 Token 统计。
2. **InstaBox 守护与内网转发 (`keeper/`)**：
   - `instabox_keepalive.py`：每 10 分钟探活防 30 分钟休眠，动态读取 `runStartedAt + maxRunMinutes` 在到期前自动 `pause → resume → start.sh` 续期；
   - `ts_forward.py`：用户态异步端口转发，无需管理员权限。
3. **AI 自动复现蓝图**：[docs/AI_DEPLOY_SPEC.md](docs/AI_DEPLOY_SPEC.md)
