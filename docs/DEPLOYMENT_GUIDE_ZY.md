# Egg-Relay-ZY 保姆级部署与无痛迁机手册

本手册面向小白，按顺序照做即可在 **Altare 免费 Ubuntu 26.04 服务器** 上 24 小时托管你的公益发鸡蛋站，并在未来 **GitHub 教育包（DigitalOcean / Azure）** 审批通过后 **5 分钟零感知迁机**。

---

## 第一步：在 Altare 服务器上一键部署（原生模式，免 Docker）

1. 使用 SSH 连接你的 Altare 服务器：
   ```bash
   ssh root@<你的Altare节点域名> -p <你的SSH端口>
   ```
2. 把项目上传（或 `git clone`）到服务器目录，例如 `/opt/Egg-Relay-ZY`，进入目录并运行一键安装脚本：
   ```bash
   cd /opt/Egg-Relay-ZY
   bash scripts/linux/install_altare_native.sh
   ```
   脚本会自动完成：
   - 建立 Python 虚拟环境并安装全部依赖
   - 下载单文件 `mihomo`（**强制 `allow-lan: false` 仅监听 `127.0.0.1:7890`，100% 遵守 Altare 禁止公开代理条款**）与 `cloudflared`
   - 自动生成随机管理员密码与私密入口令牌并写入 `.env`
   - 编译配置上游 `aistudio-api` 的 Linux 原生 `waa-signer`
3. 一键启动全栈服务：
   ```bash
   bash scripts/linux/run_stack.sh start
   ```
   终端会直接打印出：
   - **临时公网公益门户**：`https://xxxx.trycloudflare.com/portal`
   - **管理员私密登录入口**：`https://xxxx.trycloudflare.com/portal-<随机令牌>`
   - 查看管理员密码：`grep GATEWAY_ADMIN_PASSWORD .env`

---

## 第二步：配置 500G Clash YAML 订阅出口（纯网页点鼠标）

1. 打开上面打印的 **管理员私密登录入口**，输入密码进入 `/admin` 控制台。
2. 点击左侧 **「🌐 Mihomo 500G 出口」**：
   - 把你的 **500G 机场 Clash YAML 订阅链接** 粘贴到输入框，点击 **「拉取并热重载」**。
   - 点击 **「⚡ 对 Google AI Studio 测速」**，挑一个延迟低、纯净的节点点击 **「切到此节点」**（或直接选 **`AI-AUTO`** 自动选优与故障转移）。
   - 该代理仅向本机 `127.0.0.1:7890` 的 `aistudio-api` 提供出站，外网完全不可访问。

---

## 第三步：导入 Pro / Ultra Google 账号池（已默认开启按模型比例均衡）

1. 在 `/admin` 点击左侧 **「🤖 上游 Google 账号池」**。
2. 导入你的 **Pro / Ultra** 个人 Google AI Studio Cookie（可手动粘贴，也可用仓库内 `extension/edge-cookie-sync/` 浏览器扩展一键同步；**同步完即可关闭本地电脑，平时 24h 全由 VPS 运行**）。
3. 回到 **「📊 概览 & VPS 监控」**，即可实时看到 **「账号 × 模型 额度均衡矩阵」**：
   - 默认调度策略已设为 **`quota_balanced`（比例均衡）**，系统会根据每个 Pro/Ultra 账号在 `4C / 4N / 4H` 上各自的剩余额度比例同步消耗，杜绝单一账号某个模型被先吃空。
   - 某个账号的某个模型触发 429 时，仅隔离该账号的该单个模型，自动切往下一个健康账号重试，群友零感知且不扣群友次数。

---

## 第四步：配置 Discord（类脑服务器）登录领鸡蛋（无需拉 Bot！）

1. 打开 [Discord Developer Portal](https://discord.com/developers/applications) → 点击 **New Application** 创建一个应用（如 `Egg-Relay-ZY`）。
2. 左侧进入 **OAuth2**：
   - 复制 **Client ID** 和 **Client Secret**。
   - 在 **Redirects** 里添加回调地址：
     - 固定域名时填：`https://你的域名/auth/discord/callback`
     - 临时测试期填：`https://xxxx.trycloudflare.com/auth/discord/callback`
3. 获取目标社区服务器（如类脑服务器）的 **Guild ID**：
   - 在 Discord 设置 → 高级 → 打开「开发者模式」→ 右键点击类脑服务器图标 → **复制服务器 ID**。
4. 回到 `/admin` → **「⚙️ Discord 与站点配置」**：
   - 填入 **Client ID**、**Client Secret**、**允许领取的服务器 Guild ID**、**服务器展示名** → 点击 **「保存全部设置」**。
   - 默认群友配额已预置为：**`4C` 25 次/天、`4N` 25 次/天、`4H` 25 次/天**（太平洋时间 00:00 自动刷新），可在 **「🔑 Discord & 分 Key 管控」** 随时调整全站默认桶或对单人覆写额度/RPM/封禁。
5. 群友打开 `/portal` 用 Discord 登录后，即可一键复制 Key 并照着内置的 **SillyTavern（酒馆）专属指南** 直接开聊！

---

## 第五步：拿到域名后 30 秒切换固定公益域名

拿到免费二级域名 / 便宜 `.xyz` / 或 **GitHub 教育包免费送的 `.me` 域名** 并托管到 Cloudflare 后：
1. 在 Cloudflare Zero Trust → **Networks → Tunnels** 新建一个 Tunnel，复制 **Tunnel Token**。
2. 在该 Tunnel 的 **Public Hostname** 添加一条路由：你的域名（如 `egg.yourdomain.me`）→ 指向 `http://127.0.0.1:3001`（Docker 模式指向 `http://gateway:3001`）。
3. 将 `CLOUDFLARE_TUNNEL_TOKEN=...` 和 `PUBLIC_BASE_URL=https://egg.yourdomain.me` 写入 `.env`，重启服务：
   ```bash
   bash scripts/linux/run_stack.sh restart
   ```
4. 别忘了同步把 `https://egg.yourdomain.me/auth/discord/callback` 加进 Discord OAuth2 Redirects！

---

## 第六步：未来无痛迁机到 GitHub 教育包 VPS（DigitalOcean / Azure）

当你申请到 GitHub 教育包的 DigitalOcean / Azure VPS 后，**5 分钟完成零感知迁移**：

1. **在旧机（Altare）导出完整迁移包**：
   - 方式 A（网页）：打开 `/admin` → **「🧳 一键迁机 & 服务日志」** → 点击 **「⬇️ 一键导出迁移包 (.tar.gz)」** 下载到本地电脑。
   - 方式 B（命令）：`bash scripts/linux/migrate.sh export`
2. **在新机（DO / Azure）拉起 Docker 全栈**：
   ```bash
   git clone <你的仓库> Egg-Relay-ZY && cd Egg-Relay-ZY
   cp .env.example .env
   # 把旧机 .env 的密码、CLOUDFLARE_TUNNEL_TOKEN、PUBLIC_BASE_URL 填进去
   # Docker 模式中确保 AISTUDIO_PROXY=http://mihomo:7890
   docker compose --profile tunnel up -d --build
   ```
3. **在新机导入迁移包**：
   - 网页后台上传刚下载的 `.tar.gz`，或执行 `bash scripts/linux/migrate.sh import egg-relay-zy-migration-*.tar.gz` 并 `docker compose restart`。
4. **停掉旧机隧道**：在 Altare 执行 `bash scripts/linux/run_stack.sh stop`。
5. **完成！** 因为公网走 Cloudflare Tunnel，**公益站域名、HTTPS、所有群友的 Discord 绑定、个人 Key、酒馆配置、Google Cookie 100% 原封不动，群友完全无感！**
