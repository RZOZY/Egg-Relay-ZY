# 本地部署记录（Windows / 2026-11-19 实测）

## 0. 已同步到上游 3353d0d（2026-11-19 21:4x）

上游两个新提交把签名器从「HTTP 服务(8081)」改成了「**本地 stdio NDJSON IPC 子进程**」，
并统一了跨平台安装脚本。本机已完成更新：

| 项 | 变化 |
|---|---|
| HEAD | `fcdc53ee` → **`3353d0d`**（`dc8e951a` 重构 + `3353d0d` 构建修复） |
| 签名器通信 | HTTP `127.0.0.1:8081` → **stdio IPC 管道**，不再占端口 |
| `config.yaml` 的 `waa:` 段 | 上游已删除（`active_server` / `servers` 不再存在），合并后本机也已移除 |
| 新增脚本 | `install.bat` / `start.bat`（本机已改用 `start.bat`，删掉自建的 `start.cmd`） |
| `waa-signer` 二进制 | 用新 `build.ps1` 重新编译（52,363,264 字节，21:48），`-listen` 参数消失、新增 `-check` |
| 本地补丁 | 5 个已跟踪文件的改动 `git stash` 后 `git merge --ff-only` 再 `stash pop`，**零冲突自动合并**；9 个新增文件未受影响 |

更新后实测：

```
端口            : 只有 127.0.0.1:8080（8081 已不存在）
签名器进程      : PID 41564，14 MB，stdio 子进程
/health         : {"status":"ok"}
/v1beta/models  : 200        /v1/models : 200
OpenAI 六场景   : 6/6 PASS（用 gemini-flash-latest 跑）
工具调用        : get_weather({"city":"杭州"})  finish=tool_calls
分模型轮换      : gemini-3.5-flash-lite ×6 → 2/2/2
思考已关闭      : thoughtsTokenCount=0，单请求 1.6-9.8s
```

⚠️ 上游 `gemini-3.6-flash` 当前报 `503 This model is currently experiencing high demand`，
`gemini-3.8-flash` 偶发超时；**`gemini-3.5-flash-lite` / `gemini-3.1-pro-preview` /
`gemini-flash-latest` 正常**。换模型即可，与本机代码无关。

## 1. 运行架构（本机实际状态）

| 组件 | 路径 / 值 | 状态 |
|---|---|---|
| 主服务 (FastAPI) | `aistudio-api/` → `start.bat` 或 `uv run python main.py server --port 8080` | 运行中，**仅监听 `127.0.0.1`**，`GET /v1beta/models` = 200 |
| Python 环境 | `.venv`（CPython 3.12.12 + 25 个依赖，uv 管理） | 就绪 |
| 本地签名引擎 | `waa-signer/bin/waa-signer.exe`（52.4 MB，Go + 内嵌 SpiderMonkey 152） | 运行中，**stdio IPC 子进程**（无 8081 端口） |
| 管理控制台 | http://localhost:8080 | **已设密码**（`.env` 的 `AISTUDIO_WEB_PASSWORD`），`/auth/check` → `auth_enabled:true`，无 token 访问 `/api/*` = 401 |
| 账号池 | `data/accounts/` | **3 个 Pro 账号**，端到端生成已实测通过（见 §8） |

## 1.2 输出很短的根因（2026-11-19 19:3x 实测）

思考 token 会吃进 `maxOutputTokens` 预算，Gemini 3.x 默认思考占比 60-72%：

| 配置 | 正文 | finishReason | 思考 token |
|---|---|---|---|
| `maxOutputTokens=300` | **49 字** | MAX_TOKENS | 1142 |
| `maxOutputTokens=600` | **106 字** | MAX_TOKENS | 2294 |
| `maxOutputTokens=300` + `thinkingLevel=low` | **974 字** | STOP | **0** |
| `maxOutputTokens=600` + `thinkingLevel=low` | **894 字** | STOP | **0** |
| 不传上限（默认） | 811 字 | STOP | 1441（66.7%） |
| `thinkingBudget=0` | 974 字 | STOP | 1137（**无效**，被上游忽略） |

结论：**客户端把 maxOutputTokens 设小（SillyTavern 常见 300-600）时，思考先吃掉绝大部分预算，
正文只剩几十字。** 关思考要用 `thinkingLevel`，不是 `thinkingBudget`。

已在 `config.yaml` 的 `gemini_models` profile 落地（客户端显式传 `thinkingConfig` 仍优先）：

```yaml
    generation_config_defaults:
      thinking_config:
        level: low
```

重启后实测：

```
gemini-3.8-flash  maxOutputTokens=300                      → 964 字 STOP 思考=0
gemini-3.8-flash  maxOutputTokens=300 + thinkingLevel=high  → 135 字 MAX_TOKENS 思考=1144（客户端覆盖生效）
gemini-3.8-flash  默认                                      → 875 字 STOP 思考=0，14.8s
gemini-4-argon    maxOutputTokens=600                      → 1129 字 STOP 思考=0
```

想要某个模型保留深度思考，在 profile 列表更靠后加一条同格式的 `level: high` 覆盖即可。

模型自报上限（实测 `GET /v1beta/models`）：`gemini-3.8-flash` → `outputTokenLimit=65536`。

## 1.1 安全边界（2026-11-19 17:24 实测）

| 探测 | 结果 |
|---|---|
| `curl http://127.0.0.1:8080/health` | **200** |
| `curl http://192.0.2.10:8080/health`（本机以太网私网 IP） | **000 连接被拒绝** |
| `curl http://198.18.0.1:8080/health`（Clash TUN 虚拟网卡） | **000 连接被拒绝** |
| `GET /api/accounts` 无 token | **401** |
| `GET /api/accounts` + 正确密码 | **200** |
| `GET /api/accounts` + 错误密码 | **401** |
| 公网 | 机器本身在 `192.0.2.0/24` 私网 NAT 后，无端口映射；服务又只绑回环，操作系统直接丢弃非 loopback 报文，**不存在可被外部命中的端口** |

## 2. 启动 / 停止

### 推荐：开始菜单 / 桌面图标（已装好）

| 位置 | 文件 |
|---|---|
| 开始菜单（所有应用里可搜到） | `%APPDATA%\Microsoft\Windows\Start Menu\Programs\AI Studio Proxy.lnk` |
| 桌面 | `%USERPROFILE%\Desktop\AI Studio Proxy.lnk` |
| 实际启动脚本 | `aistudio-api\start-gui.bat` |
| 图标 | `aistudio-api\aistudio.ico`（`scripts/make_icon.py` 用 Pillow 生成） |

双击图标的行为：

1. 先探测 `http://127.0.0.1:8080/health`
2. **已在运行** → 直接打开浏览器控制台并退出（不会重复起进程）
3. **未运行** → 先起一个延时 12 秒的浏览器打开任务，再 `call start.bat` 正式启动

> Windows 11 屏蔽了程序化「固定到开始屏幕」（实测 `Shell.Application` 的 Verbs 里已无 Pin 动词），
> 所以要上开始屏幕需要手动两步：开始菜单 → 所有应用 → 右键 `AI Studio Proxy` → **固定到"开始"屏幕**。
> 或者直接搜 "AI Studio" 也能搜到。

### 命令行启动

```powershell
# 一键（带浏览器打开）
<PROJECT_DIR>\start-gui.bat

# 上游标准启动
<PROJECT_DIR>\start.bat

# 或手动
cd <PROJECT_DIR>
uv run python main.py server --port 8080
```

停止：该窗口按 `Ctrl+C`；或结束监听 8080 的进程。

`.env` 中现有关键项：

```ini
AISTUDIO_PORT=8080
AISTUDIO_HOST=127.0.0.1        # 只绑回环；改成 0.0.0.0 才会被局域网访问到
AISTUDIO_WEB_PASSWORD=<16 位随机串>   # 管理台密码，也是 /v1beta 的合法 token
```

`--host` / `AISTUDIO_HOST` 支持是本机新增的补丁（上游 `app.py` 里 `host` 硬编码为 `0.0.0.0`）：
`src/aistudio_api/api/app.py` 增加了 `import os`、`--host` 参数，并把 `uvicorn.run(host="0.0.0.0")` 改为 `host=args.host`。

> 注意：`.bat` 必须写成**纯 ASCII 内容**。cmd.exe 按 OEM 代码页（本机 936）解析批处理文件，
> UTF-8 中文会变成乱码并拆断命令（实测会把 `timeout /t` 拆成 `'/t' is not recognized`）。
> 同理 `.ps1` 里不要写中文路径，用参数或 `$PSScriptRoot` 推导。

## 2.1 想让手机/另一台电脑也能用时（默认关闭）

```ini
# .env
AISTUDIO_HOST=0.0.0.0
```
```yaml
# config.yaml —— 必须同时设 API Key，否则同网段任何人裸调你的 Pro 额度
api_keys:
  - sk-your-own-key-here
```
并放行防火墙入站 8080（仅 Private/家庭网络，别用 Public）。做完这三步，局域网设备用
`http://192.0.2.10:8080/v1beta` + `x-goog-api-key: sk-your-own-key-here` 即可。

## 2.2 请求列表页面（2026-11-20，Vue 原生页面）

左侧导航 **「运行监控」独立分组** → **请求列表**，或直接访问 `http://localhost:8080/requests`。

### 页面内容

**四个统计卡**：请求总数（含缓存上限）/ 成功率（成功+失败数）/ 平均耗时 / 平均首字延迟（附 Token 入出合计）

**按模型汇总表**（点任意行可筛选下方明细）：

| 列 | 说明 |
|---|---|
| 模型 | 从路径或请求体解析 |
| 请求 / 成功率 | 该模型在内存缓冲里的条数与成功率 |
| 平均耗时 / 平均首字 | 平均总耗时、平均 TTFT |
| 输入 Token / 输出 Token | 累加值（输出 = candidates + thoughts） |
| 流式 | 该模型流式请求条数 |

**请求明细表**（2 秒自动刷新，切后台标签页自动暂停）：

| 列 | 说明 |
|---|---|
| ▸ | 点开展开行内详情（记录号/方法/流式/状态/端点/凭证/错误原文） |
| 时间 / 模型 / 通道 | 通道标签 `PG`(蓝) / `OpenAI`(绿) |
| 端点 / 状态 | ✓200 绿 / ✗404 红 / 黄点脉冲 = 流式进行中 |
| 耗时 / 首字 | 首字延迟列可点表头排序 |
| 入 / 出 | token 数，可点表头排序 |
| 凭证 | 账号邮箱 + 等级 |

工具条：模型下拉筛选、全部/成功/失败切换、清空按钮。

### 后端

| 文件 | 作用 |
|---|---|
| `src/aistudio_api/application/request_log.py` | 环形缓冲（**300 条**）+ **磁盘持久化**，只存元数据，不存正文 |
| `src/aistudio_api/api/app.py` | 中间件三处打点（成功/异常/流式结束）+ `/api/requests` GET/DELETE + lifespan 加载/保存 |
| `web/src/views/RequestsView.vue` | 页面本体 |
| `web/src/components/layout/Sidebar.vue` | 「运行监控」独立分组 |
| `web/src/router/index.ts` | `/requests` 路由 |

**Token 与 TTFT 采集方式**：

- 非流式：响应体整段读出 → 正则抠 `promptTokenCount`/`candidatesTokenCount`/`thoughtsTokenCount`（Gemini）或 `prompt_tokens`/`completion_tokens`（OpenAI）→ 原样回放给客户端。
- 流式：只保留**尾部 64KB** 找 usage（避免长流吃内存）；TTFT = 第一个非空 SSE 分片的时刻。
- 输出 token = `candidatesTokenCount + thoughtsTokenCount`（思考也算输出）。

### 请求列表：错误捕获（2026-11-21）

**问题**：截图里 `抗截断-gemini-4-argon` 跑 4~6 分钟、显示 `✓ 200`、token 全 `-`，
但 Google 实际报错了，列表里看不到任何错误。

**根因有两个**：

1. **长请求走「保活流」**：`_do_generate_content` 超过 10 秒会切到 `_RequestStreamingResponse`
   先把 `200` 发出去，之后异常以 JSON 错误体回传。中间件原来只在 `status >= 400` 时读错误，
   于是 200 + 错误体的情况被当成成功。
2. **流式错误藏在 SSE 帧里**：`data: {"error": {...}}` 时 HTTP 状态早就是 200 了，
   中间件只从尾部抠 usage，没找 error 帧。

**修法**：

| 位置 | 改动 |
|---|---|
| `request_log.extract_error_info()` | 从文本里扫 `"error": {...}`（大括号配平、取最后一个），返回 `(简短描述, 完整报文)`；也识别 `finishReason: SAFETY/PROHIBITED_CONTENT/...` |
| `app.py` 非流式分支 | 无论状态码，都扫响应体；命中就记 `error` + `error_detail` |
| `app.py` 流式分支 | 在 `_log_tee_stream` 的 `finally` 里扫尾部 64KB，命中记 `error` + `error_detail` |
| `request_log.record()` | `ok` 改为 `200<=status<400 **且** 没有 error` —— 200 带错误也算失败 |

**新增 `error_detail` 字段**：存上游原始错误报文（最长 4000 字符），前端展开行时
格式化后显示，带「复制」按钮。

前端改动（`RequestsView.vue`）：

- 状态列：`✗ 200 · 上游报错`（红色，hover 显示简短错误）
- 展开行：红色错误框，第一行是简短描述 + 复制按钮，下面是格式化后的完整 JSON
- 历史遗留记录（`ok=false` 但无 error）会标注「未捕获到错误详情（该记录早于错误捕获功能上线）」

实测：

```
流式 404   → HTTP 200 + error 帧
           → 记录：status=200 ok=false error="[404] HTTP 404: Requested entity was not found."
                    error_detail='{"message": "HTTP 404: Requested entity was not found.", "type": "upstream_error", "code": 404}'
非流式 404 → 记录：status=404 ok=false error="[404] ..." error_detail='{"message":...,"type":"api_error","code":404}'
```

页面展开行实测显示：

```json
{
  "message": "HTTP 404: Requested entity was not found.",
  "type": "api_error",
  "code": 404
}
```

### 响应缓存 / 一键重放（2026-11-21）

**需求**：在请求明细里展开某条记录 → 把它的正文存为该模型「下一次的响应」。
之后下一次调用该模型**不再请求 Google**，直接返回缓存内容。

**用法**（页面 `http://localhost:8080/requests`）：

1. 页面新增「**响应缓存（每个模型最新一条）**」表，列出每个模型最近一次成功响应的字数与来源记录号。
2. 该表最右列 **「操作」** 直接有 **「武装」** 按钮（不用再展开明细）。
3. 武装后该模型下一次调用直接命中缓存（实测 **0.02s** 返回，正常要 6~8s）。
4. 命中后自动解除（**一次性**），30 分钟内未使用也会自动失效。
5. 「来源记录」列显示正文开头，**点击弹出悬浮窗**看完整文本（带「复制」，Esc 或点遮罩关闭）。

**页面区块顺序**（2026-11-21 调整）：统计概览 → 按模型汇总 → 响应缓存 → 请求明细 → **分模型号池（移到最底部）**。

### 分区折叠（2026-11-21）

页面上 5 个分区全部可折叠：

| 分区 key | 标题 |
|---|---|
| `stats` | 统计概览（折叠时显示「共 N 次，成功 X / 失败 Y」摘要） |
| `byModel` | 按模型汇总 |
| `cache` | 响应缓存 |
| `detail` | 请求明细 |
| `pool` | 分模型号池 |

- 点**整条标题栏**（任意空白处，含 `▶/▼` 箭头）都能切换折叠，不用瞄准文字。
- 标题栏 hover 会整条变灰底、鼠标变手型，提示可点。
- 标题栏里的交互控件（「清除筛选」、模型下拉、成功/失败筛选、清空）都加了 `@click.stop`，点它们**不会**误触折叠。
- 页面右上角有 **「全部展开 / 全部折叠」**。
- 折叠状态存 `localStorage` 的 `aistudio.requests.sections`，刷新后保持。
- 折叠只隐藏内容区（`v-show`），2 秒轮询照常跑，展开时数据立刻是最新的。

实测：`全部折叠 → tablesVisible: 0`；单独折叠响应缓存 → `cacheCollapsed: [true]`，localStorage
`{"stats":false,"byModel":false,"cache":true,"detail":false,"pool":false}`，刷新后仍保持折叠。

整条标题栏点击实测（点每条标题栏**最右侧空白处**）：

```
统计概览      beforeCollapsed=false → afterCollapsed=true  toggled ✓
按模型汇总    false → true  ✓
响应缓存      false → true  ✓
请求明细      false → true  ✓
分模型号池    false → true  ✓
```

工具栏误触检查：点「请求明细」里的「失败」筛选 → `toolbarClickToggled: false`（不会折叠）。

**前缀无关**：缓存键是**真实模型名**（剥掉 `抗截断-` 前缀），所以
`抗截断-gemini-3.5-flash-lite` 和 `gemini-3.5-flash-lite` 命中**同一份缓存**。实测：

```
武装 gemini-3.5-flash-lite
用 抗截断-gemini-3.5-flash-lite 调用 → 0.02s，len=103（缓存内容）
再武装，用 gemini-3.5-flash-lite 调用 → 0.02s，len=103（同一份）
```

**实现**：

| 位置 | 作用 |
|---|---|
| `application/response_cache.py` | 每模型缓存正文 + `arm/disarm/take`，落盘 `data/response_cache.json` |
| `api/app.py` 中间件 | 成功响应结束后 `extract_text()` 抠正文并 `save()`（非流式取整体 JSON，流式取累加 512KB 的 SSE） |
| `api/routes_gemini.py` / `routes_openai.py` | 进入上游前先 `take(model)`，命中就构造响应直接返回 |
| `GET /api/response-cache` | 列出每模型缓存状态 |
| `POST /api/response-cache/{model}/arm?entry_id=N` | 武装（一次性） |
| `DELETE /api/response-cache/{model}` | 取消武装 |

**关键设计**：

- 缓存键是**真实模型名**（剥掉 `抗截断-` 前缀），所以 `抗截断-gemini-4-argon` 与 `gemini-4-argon` 共用一份缓存。
- `arm(entry_id)` 会校验该记录确实是这个模型的最新一条，避免误用旧内容。
- 只有**成功且非空**的响应才写入缓存；失败响应不覆盖。
- 重启后缓存仍在（落盘），但 `armed` 受 TTL 约束。

实测：

```
UI 点「设为下次响应」→ 徽章变「已武装 · 下次命中」
再发一次请求         → 耗时 0.02s，正文 58 字（正是缓存内容）
消费后               → armed=false（自动解除）
流式同样命中         → 0.03s 返回 1387 字，finish=stop
```

### 单号单模型 429 → 移出该模型轮换池（2026-11-21）

**要求**：某个号在某个模型上 429 后，把它从**这个模型**的轮换池里剔除；
第二天额度刷新自动恢复；也可以手动恢复。

**三个环节都已具备**：

| 环节 | 实现 |
|---|---|
| 429 记录 | `record_rate_limited()` 给 `AccountStats.daily_models[model].cooldown_until` 设时间戳 |
| 冷却时长 | 优先用 Google 给的 `resets in X hours`；解析不到才用配置短冷却 |
| 移出轮换 | `_get_eligible_candidates()` 里 `if not stats.is_available(model): continue` |
| 自动恢复 | ① `cooldown_until` 到期自然失效；② 跨配额日 `_check_date_reset()` 清空 `daily_models` |
| 手动恢复 | `POST /rotation/clear-cooldown {account_id, model}`；页面上点红字即可 |

**粒度是「账号 × 模型」**，不是账号级。离线实测（3 个假号，给 acc_b 的 argon 设 12h 冷却）：

```
acc_b argon 冷却: 43199 秒
acc_b argon  可用: False
acc_b hydrogen 可用: True        ← 只在该模型失效，其他模型照用

argon 连调 6 次: acc_a, acc_c, acc_a, acc_c, acc_a, acc_c
是否派给 acc_b: 否 ✓ 已排除
```

**页面表现**（分模型号池表）：

- 正常号：白底 / 当前指针号：绿底高亮
- **冷却中的号：红底 + 删除线 + 剩余时间**（如 `user@example.com · 11h59m`）
- 鼠标悬停：`该号在 gemini-4-argon 上配额耗尽，已移出轮换池 / 剩余 11h59m / 点击手动恢复`
- **点击红色号** → 弹确认框 → 调 `/rotation/clear-cooldown` → 立刻恢复

实测（注入 12h 冷却后点红字）：

```
注入后: cooldown=43138s available=False，页面显示红底 + 11h59m
点击 confirm 并接受
结果:   cooldown=0s available=True，红色和剩余时间都消失
```



### 失败不重试（2026-11-21，默认行为）

**要求**：请求失败就直接返回错误，不要自动换号重试，由用户自己决定何时再发。

```ini
AISTUDIO_MAX_RETRIES=1    # 默认 1 = 只打一次，失败直接返回
                          # 设 2~5 才会自动换号重试
```

**关掉的重试路径**（全部由 `MAX_RETRIES` 统一控制）：

| 位置 | 原行为 | 现在（MAX_RETRIES=1） |
|---|---|---|
| 429 限流 | 换号重试 | 直接返回 429 |
| 传输中断 | 换号重试 | 直接返回 502 |
| 401 会话失效 | 换号重试 | 直接返回 401 |
| 403 权限拒绝 | 换号重试 | 直接返回 403 |
| 404 路由抖动 | 原地重试 | 直接返回 404 |
| 204 空响应 | 原地重试 | 直接返回 |
| 403 阶梯（重放/重签/切号） | 最多 5 次 | 只打 1 次 |
| OpenAI 非流式 | `range(2)` | `range(1)` |

**保留的行为**：

- `ensure_active_account()` 在**请求开始前**挑选可用账号（跳过冷却中/已失效的号）。
  这是「选号」不是「重试」，不会因为选号而多打上游请求。
- 分模型轮换（派号即推进）照常，每个请求只推进一次。

静态验证（`MAX_RETRIES=1`）：

```
401 会话失效 (L596)        → MR > 1 = False
403 权限拒绝 (L647)        → MR > 1 = False
429 限流 (L682)            → MR > 1 = False
传输错误 (L752)            → attempt(0) < MR-1 = False
404 路由抖动               → attempt(0) < MR-1 = False
204 空响应                 → attempt(0) < MR-1 = False
OpenAI 非流式循环           → range(1) 只跑 1 次
403 阶梯 (count==5)        → count 最大 1，永远不等于 5
```

**为什么这么改**：argon 这类模型是按**请求数**限量的（每号每天约 10 次），
自动换号重试会把「一次用户请求」变成「烧掉 4 个号各 1 次配额」，而最终还可能拿不到正文。
关掉之后，一次失败只花 1 次配额。

### 配额冷却：用 Google 给的恢复时间（2026-11-21）

**问题**：429 文案里 Google 明确说「resets in 11 hours, 56 minutes」，但代码用的是
`config.yaml` 里的固定冷却（60/300/600 秒）。于是 10 分钟后又把号派进去，又 429。

**修法**：新增 `parse_quota_reset_seconds()`，从 429 文案里解析真实恢复时间。

```python
"You've reached your usage limit ... (resets in 11 hours, 56 minutes)" → 42960 秒
```

`record_rate_limited()` 优先用它；解析不到（<2 分钟或无此字段）才回退到配置的短冷却。

解析用例：

```
"resets in 11 hours, 56 minutes" → 42960
"resets in 45 minutes"           →  2700
"resets in 2 hours"              →  7200
"resets in 30 seconds"           →  None（当瞬时限流）
无 reset 字段                     →  None
```

实测（离线）：

```
有 reset 信息 → 冷却 42960 秒（11.93 小时）
无 reset 信息 → 冷却    60 秒（短冷却）
```

### 观察到的模型配额差异（2026-11-21 实测）

同一批账号在两个模型上的表现差异极大：

| 模型 | 四号总请求 | 429 |
|---|---|---|
| `gemini-4-hydrogen` | 51 次 | **0 次，全成功** |
| `gemini-4-argon` | 46 次 | 3 次，全在 `acc_4d31bb43` |

同一个 `acc_4d31bb43`：hydrogen 上 12/12 全成功，argon 上 0/9 全失败。

三个正常号在 argon 上的成功次数分别停在 **10 / 8 / 8**，都没有超过 10 —— 推测
**argon 是每号每天 ≈10 次的请求数配额**（RPD 型），而不是 token 配额
（若是 token，9 万 × 9 = 81 万，远小于 1500 万）。

结论：**减少上下文长度不能解决 argon 的限流**，只能加号或换模型。

### 客户端收到空回复的排查（2026-11-21）



**现象**：后台 200、`out` 有几千 token，客户端（SillyTavern 非流式）却是空白气泡。

**根因**：`out = candidatesTokenCount + thoughtsTokenCount`，所以「输出几千 token」不等于「有可见正文」。
如果上游把输出全花在**思考**上（`thought: true` 的 part），可见正文就是 0 字，
`gemini_to_openai` 原来会输出 `"content": null`（或 `""`）→ 客户端显示空。

**修法**：

| 位置 | 改动 |
|---|---|
| `openai_compat.gemini_to_openai()` | 可见正文为空但有思考时，**把思考当正文兜底返回**（日志记一条 warn 级 info） |
| `AISTUDIO_THINKING_AS_CONTENT` | 开关，默认 `1`；设 `0` 关闭兜底 |
| `routes_openai` 非流式 | 日志打印 `正文 N 字（可见 X / 思考 Y）, 工具 Z, finish=...`，一眼看出是不是被思考吃光 |
| `gemini_to_openai()` | `content` 永远是字符串，不再是 `null` |

实测日志：

```
[aistudio.routes.openai] OpenAI 非流式响应: model=gemini-3.5-flash-lite,
                         正文 103 字（可见 103 / 思考 0）, 工具 0, finish=stop
```

如果下次再出现空白，先看这行日志：

- `可见 X > 0` → 服务端确实返回了正文，问题在客户端（超时 / 解析），不是网关
- `可见 0 / 思考 Y` → 上游只给了思考，兜底已生效（正文 = 思考内容）
- `正文 0 字` 且两者都 0 → 上游真空回复，会走 502 `empty_response`

### 请求历史持久化（2026-11-20）

**之前是纯内存，重启就清空。现在落盘，重启不丢。**

| 环境变量 | 默认 | 说明 |
|---|---|---|
| `AISTUDIO_REQUEST_LOG_PERSIST` | `1` | 是否写盘（`0` = 纯内存） |
| `AISTUDIO_REQUEST_LOG_MAX` | `300` | 保留条数上限（环形缓冲） |
| `AISTUDIO_REQUEST_LOG_FILE` | `data/requests.json` | 存储路径；设了 `AISTUDIO_DATA_DIR` 则自动跟随 |

实现要点：

- **写盘策略**：debounce 5 秒合并 + 临时文件原子替换（`requests.json.tmp` → `replace`），避免高频请求打满磁盘。
- **启动恢复**：`lifespan` 里调 `request_log.load()`，id 序列接着上次继续（不重头）。
- **关闭刷盘**：`lifespan` 收尾 `save(force=True)`，最后几秒的记录也不会丢。
- **崩溃残留**：重启前遗留的 `state="streaming"` 记录会被标成 `done` + `ok=false` + 错误「服务重启，流式请求被中断」，前端不会一直转圈。
- **清空**：`DELETE /api/requests` 同时清内存和磁盘。
- **只存元数据**：单条约 300 字节，300 条约 90KB。不存请求/响应正文（83k token 的上下文落盘会爆）。

实测（2026-11-20 13:2x）：

```
首次启动：请求历史文件不存在，从空开始
发 4 个请求 → data/requests.json 1530 字节，seq=4
重启      → 日志「已加载请求历史: path=data\requests.json, 条数=4, 下一个 id=5」
         → API 返回 4 条，id 1~4 全在
清空      → 磁盘 entries 0，seq 保留 4
再发 1 条 → 新记录 id=5（接续，不重头）
再重启    → 那条 id=5 仍在
```

页面上的提示也改了：统计卡显示「**已持久化 · 上限 300**」（或「仅内存」），明细标题下方显示
「**已持久化，重启不丢（data\requests.json）**」。

### 前端怎么构建

改 `web/` 源码后：

```powershell
cd <PROJECT_DIR>\web
npx vite build
```

产物输出到 `src/aistudio_api/static/`，服务按需读盘，**不用重启**。

三个坑（都已解决）：

1. **`@rollup/rollup-android-arm64` / `-linux-arm64-gnu` 装不上**：上游 `package.json` 把非本平台二进制写进了 devDependencies，npm 直接 `EBADPLATFORM`。已从 `web/package.json` 移除（不影响 Windows 构建）。
2. **PowerShell `Set-Content -Encoding utf8` 会写 BOM**，vite 读 `package.json` 报 `Unexpected token '\ufeff'`。所有改动用 `[System.IO.File]::WriteAllText(..., UTF8Encoding($false))`。
3. **不清理旧产物 → 改了代码看不到效果**：`vite.config.ts` 的 `outDir` 在项目根之外，`emptyOutDir` 不生效，旧的 `assets/index.js` 会一直留在磁盘上并被引用。已把输出改成带内容 hash（`assets/[name]-[hash].js`），彻底规避这份缓存。

实测（2026-11-20 06:4x）：

```
统计卡：总数 7 / 成功率 86% / 平均耗时 24.2s / 平均首字 44.5s / Token 入 106,185 出 8,017

按模型汇总：
  gemini-3.5-flash-lite   4   100%   4.9s   1.8s      718     314   2 流式
  gemini-4-argon          2   100%  1m15s   2m10s  105,467   7,703   1 流式
  gemini-nope             1     0%   794ms      -         0       0   0 流式

明细里三个账号交替出现（account_a / account_b / account_c），
说明分模型轮换在生效。
```


## 3. 本机工具链（编译本地签名器所需，已就位）

| 工具 | 路径 | 版本 |
|---|---|---|
| uv | `uv` | 0.9.18 |
| Go | `<TOOLS_DIR>\golang`（+ 自动下载的 toolchain） | go1.27.0 windows/amd64 |
| Zig | `<TOOLS_DIR>\zig-x86_64-windows-0.16.0` | 0.16.0 |
| SpiderMonkey 依赖 | `waa-signer/.deps/spidermonkey/windows-amd64` | v152.0.4-aistudio2api.1 |

## 4. 官方 build.ps1 在本机失败的原因（实测）

1. `go.mod` 要求 `go 1.27`，本机初始 Go 1.25.5 → 触发 toolchain 下载，`proxy.golang.org` 不可达（`unexpected EOF`）。解决：`GOPROXY=https://goproxy.cn,direct`。
2. 链接期 `lld-link: undefined symbol: __declspec(dllimport) _vsnwprintf`（libjs_static.a / icu_78::Win32NumberFormat 引用）。根因：Zig 0.16 的 mingw 已不含 msvcrt 导入库（`lib64` 只剩 478 个 `.def`，无 `msvcrt.def`），而 ICU 是 MSVC 导入声明编译的。官方 `build.ps1` 走 `zig cc -target x86_64-windows-gnu` 时必踩。
3. 修复方式（已落地）：在 `waa-signer/internal/waa/mozjs/crt_shim.c` 内提供 `void *__imp__vsnwprintf` 并转发到 `vswprintf`，让 cgo 把它作为包对象参与链接。`-Wl,/alternatename:`、`-Wl,<def 路径>` 均被 Zig driver 拒绝，不可用。

## 5. 可复现的手工编译命令（已验证通过）

```powershell
$t='<TOOLS_DIR>'
$env:GOROOT="$t\golang"; $env:GOPATH="$t\gopath"
$env:PATH="$t\golang\bin;$t\zig-x86_64-windows-0.16.0;$env:PATH"
$env:GOPROXY='https://goproxy.cn,direct'; $env:GOTOOLCHAIN='auto'; $env:GONOSUMDB='golang.org/toolchain'
cd <PROJECT_DIR>\waa-signer
$deps=((Resolve-Path '.deps/spidermonkey/windows-amd64').Path).Replace('\','/')
$env:CC='zig cc -target x86_64-windows-gnu'; $env:CXX='zig c++ -target x86_64-windows-gnu'
$env:CGO_ENABLED='1'; $env:GOOS='windows'; $env:GOARCH='amd64'
$env:CGO_CFLAGS="-I$deps/include"; $env:CGO_CXXFLAGS="-I$deps/include"; $env:CGO_LDFLAGS="-L$deps/lib"
go build -trimpath -tags "netgo,osusergo" -ldflags '-s -w -extldflags "-Wl,--strip-all"' -o bin/waa-signer.exe ./cmd/waa-signer
```

## 6. 网络绕行记录（国内环境）

- `scoop install go zig`：Scoop 自更新 `CRYPT_E_REVOCATION_OFFLINE`；`dl.google.com` 传输中断 → 放弃 scoop。
- `curl.exe`（schannel）：同样 `CRYPT_E_REVOCATION_OFFLINE` → 改用 .NET `Invoke-WebRequest`（不强制吊销检查）。
- Go 1.25.5 zip：`mirrors.aliyun.com/golang` 可取（67 MB / 363 s，约 190 KB/s）。
- Zig：`ziglang.org/download/0.16.0/...` 首次中断（截断 69.7 MB），用 HTTP Range 续传至完整 97,217,739 字节。
- Go 1.27 toolchain：`goproxy.cn` 可取（`GOSUMDB=off` 会报校验失败，须用 `GONOSUMDB=golang.org/toolchain`）。

## 6b. 抗截断（移植 ken050210/vertex-streaming-anti-truncation）

> **当前生效的是「工具包裹」模式**，见本节末尾的 §6b-2。下面是续写方案的记录，保留供对照。

上游项目机制（读源码确认，`src/anti-truncation.mjs` + `completion-integrity.mjs`）由四件东西组成：

| 件 | 作用 | 是否移植到本项目 |
|---|---|---|
| transport-tool（正文塞进函数参数） | 让正文走 function-call args 通道，绕开文本通道的截断 | **已实现**（见 §6b-2，`transport_tool.py`） |
| 流式 JSON 参数解码器 `ContentDecoder` | 把参数增量还原成文本 | 简化版（本链路上游整块给参数，见 §6b-2 实测） |
| `completion-integrity` 完整性守卫 | 拒绝「静默结束」的假成功 | **移植**（判定逻辑并入 `needs_continuation`） |
| `CONTINUATION_INSTRUCTION` + 续写 | 被截断后带着指令再要一段并拼接 | **移植**（Gemini 原生多轮语义改写） |

实测判决（本机，gemini-3.8-flash）：

| 实验 | 结果 |
|---|---|
| 带 transport tool 流式请求 | 全程只有 **2 个 SSE data 行**，functionCall 整块到达 → 无法逐字显示 |
| transport tool + maxOutputTokens=200 | parts 里 **既无 text 也无 functionCall**（思考吃掉 189/196 token）→ 比纯文本更差 |
| 纯文本 + maxOutputTokens=200 | 拿到 6 字 + `finishReason: MAX_TOKENS` |
| `thinkingConfig.thinkingBudget=0` | **被上游忽略**（thoughtsTokenCount 仍 188） |
| 流式 + maxOutputTokens=300 | 上游静默断流：`finishReason=STOP` 但 `usageMetadata` 全 0，断在句子中间 |

新增文件 `src/aistudio_api/application/anti_truncation.py`，接在路由层
（`api/routes_gemini.py`），不改原服务层：

- **非流式**：`generate_with_continuation()`，MAX_TOKENS 时把已生成文本作为 model 轮次回填 +
  追加续写指令再请求，最多 N 轮，正文尾部拼接、usage 累加。
- **流式**：`stream_with_continuation()` 包住 SSE 生成器。正文 chunk 原样透传（TTFT 不变）；
  收尾 chunk 被拦下判定，截断则续写并把新文本以标准 text chunk 补发，最后发合并 usage 的 STOP。
- **静默截断判定**：`finishReason ∈ {MAX_TOKENS, LENGTH}`，或 `usageMetadata.totalTokenCount == 0`
  且已有正文（上游提前断流时把 finishReason 兜底成 STOP 且 usage 全 0）。

开关（`.env`）：

```ini
AISTUDIO_ANTI_TRUNCATION=1        # 0 = 回原厂行为
AISTUDIO_ANTI_TRUNCATION_MAX_ROUNDS=3
```

验证记录（2026-11-19 17:53-17:57）：

| 用例 | 结果 |
|---|---|
| 正常非流式（不设上限） | `finishReason=STOP`，106 字，未触发续写 |
| 正常流式（不设上限） | 8 chunk，`finishReason=STOP`，158 字，未触发续写 |
| 流式 + maxOutputTokens=300 | 日志 `抗截断流式续写 1/3 → 2/3 → 3/3`，正文 11→25→35→45 字，收尾 `finishReason=STOP` |

已知限制：`maxOutputTokens=300` 这类极小上限下，思考 token 会吃掉 96% 预算，每轮只长
5-10 字；续写轮次走非流式，每轮额外 5-25 s。正常上限（8192）下不触发续写，无额外开销。

上游项目参考代码保留在 `../_antitrunc_ref/`（浅克隆，HEAD `d5e78b0`，MIT）。

## 6b-2. 抗截断方案 B：工具包裹 transport_tool（当前生效）

新增 `src/aistudio_api/application/transport_tool.py`，开关在 `.env`：

```ini
AISTUDIO_ANTI_TRUNCATION_MODE=transport_tool   # transport_tool | continuation | off
AISTUDIO_TRANSPORT_TOOL_NAME=transport_text    # 可选，默认 transport_text
```

### HTTP/2 PING 心跳：解决 125 秒空闲断连（2026-11-21）

**问题**：`RemoteProtocolError: Server disconnected`，19 次全部落在 120~140 秒。

**已确认是上游超时，不是代理**：

| 测试 | 结果 |
|---|---|
| `baidu.com` 空闲 | 60.0s 关闭 |
| `gstatic` 空闲（US 节点） | 125.0s 关闭 |
| `gstatic` 空闲（**JP 节点**） | **125.0s 关闭** |
| `akalimakersuite-pa.clients6.google.com` 空闲 | 126.0s 关闭 |

换国家、换运营商的节点给出**完全相同**的 125 秒 → 服务器端行为，与代理无关。

> 注：Clash 开着 TUN 模式（`enable: true`, `auto-route: true`, `stack: gVisor`），
> 所有流量都被虚拟网卡接管，所以「直连 vs 代理」的对比无效，必须用「换节点对比」。

**根因链**：

```
工具包裹把正文塞进 functionCall.args → 必须整体生成完才发
        ↓
等待期间上游零字节（实测 11/11 条 ttft == dur）
        ↓
大上下文时等待 90~135 秒，正好踩在 125 秒空闲超时上
        ↓
RemoteProtocolError
```

**解法：HTTP/2 PING 帧**

PING 是连接层控制帧，不属于任何请求流，不影响进行中的请求，但会产生 TCP 字节。

实验（同一 h2 连接，请求发出后空闲）：

```
不发 PING   →  126.0s 被关
每 30s PING →  撑满 200s 未断（6 个 PING 全收到 ACK）
每 60s PING →  撑满 200s 未断（3 个 PING 全收到 ACK）
```

**实现**（`infrastructure/gateway/h2_heartbeat.py`）：

httpx 不暴露手动发 PING 的接口，所以 patch `httpcore` 的 `AsyncHTTP2Connection`：

- `handle_async_request` 前确保连接上有心跳任务
- 每 30 秒：`h2_state.ping(b"aistudio")` → `data_to_send()` → `network_stream.write()`
- 写 PING 时复用 httpcore 自己的 `_write_lock`，避免和请求体写入交错
- `aclose` 时取消任务
- 在 `lifespan` 里 `install()`，启动即生效

环境变量：

```ini
AISTUDIO_H2_HEARTBEAT=1              # 0 关闭
AISTUDIO_H2_HEARTBEAT_INTERVAL=90    # 心跳间隔秒数（最小 5，必须 < 125）
```

`/rotation` 返回 `h2_heartbeat` 状态：`{installed, enabled, interval, pings_sent}`。

**实测（真实请求）**：

```
修复前：所有 >126 秒的抗截断请求 100% 失败（19 次）
修复后：抗截断-gemini-4-hydrogen 写 12958 字，耗时 155.6s  →  ✅ 成功
        期间发出 5 个 PING（pings_sent 3 → 8）
短请求回归：4/4 全部成功（14.6s / 12.7s / 1.4s / 13.5s）
```

**启动自检**（防止 httpcore 升级后补丁静默失效）：

安装前用 `AsyncHTTP2Connection.__init__.__code__.co_names` 静态校验三个内部字段是否还在
（读字节码比读源码可靠，不受注释和编译影响），再确认 `H2Connection` 有 `ping` / `data_to_send`。

- 全部通过 → 装补丁，日志 `HTTP/2 心跳自检通过: httpcore 1.0.9 / h2 结构校验通过`
- 字段缺失 → **拒绝安装**，日志 ERROR 指名缺哪个，请求照常走（只是回到会被断连的状态）

模拟改名验证：

```
把 __init__ 换成不设 _write_lock 的版本
→ selftest: {'ok': False, 'missing': ['_write_lock'],
             'message': 'httpcore 内部字段改名，缺少: _write_lock'}
→ install() 返回 False，日志 ERROR「HTTP/2 心跳自检失败，不安装补丁」
```

`/rotation` 的 `h2_heartbeat` 字段（运行时观测）：

```json
{
  "installed": true, "enabled": true, "interval": 30.0,
  "pings_sent": 1, "heartbeats_started": 1, "last_error": null,
  "selftest": {"ok": true, "checked": true, "missing": [], "message": "..."}
}
```

- `heartbeats_started` — 补丁是否真的挂上了连接（>0 才算生效）
- `pings_sent` — PING 是否真的写出去了
- `last_error` — 心跳最后一次失败原因（连接断开属正常）

实测（发一次请求后 40 秒）：`heartbeats_started=1, pings_sent=1, last_error=null`

**间隔怎么选**（必须小于上游 125 秒空闲超时）：

| 间隔 | 余量 | 实测 |
|---|---|---|
| 30s | 95s | 撑满 200s 未断 |
| 60s | 65s | 撑满 200s 未断 |
| **90s（当前）** | **35s** | **撑到 240.6s 才断**（不是空闲超时，是连接老化 GOAWAY） |

当前用 90 秒：省一点心跳流量，实测仍能安全跨过 125 秒。
代价是余量只剩 35 秒，网络抖动严重时风险比 30 秒高一些。

### 模型名前缀（2026-11-21 新增续写）

**三个前缀，三种抗截断策略**：

| 请求里的模型名 | 模式 | 交付方式 | 首字 | 断连风险 |
|---|---|---|---|---|
| `抗截断-gemini-4-argon` | transport_tool | `functionCall.args` **一次性** | 85–134s | 心跳已兜住（实测 155.6s 成功） |
| `续写-gemini-4-argon` | continuation | `text` part **逐字流式** | ~13s | 低 |
| `gemini-4-argon` | off | 逐字流式（会被截断） | ~13s | 低 |

ASCII 别名同样可用：`antitrunc-` / `continue-` / `continuation-`。

**为什么加「续写」**：实测同一次 800 字散文请求：

```
续写-gemini-3.5-flash-lite    首字 13.3s, 31 chunks, 886 字, 19.4s
抗截断-gemini-3.5-flash-lite   首字 16.7s,  1 chunks, 724 字, 16.7s
gemini-3.5-flash-lite         首字 12.7s, 31 chunks, 886 字, 16.2s
```

`chunks` 数量是关键：**续写/直连是 31 个分片陆续到达，抗截断是 1 个分片一次性到达**。
后者意味着等待期间连接**零字节**，链路空闲超过 125 秒就会被上游切断。

**模型列表**：`/v1/models` 与 `/v1beta/models` 现在每个模型展开 **3 个变体**
（36 模型 × 3 = 108 条），`parent` 都指向真实模型名，轮换共用同一个号池指针。

**什么时候用哪个**：

- 正文短（<~1500 字，生成 <100 秒）→ `抗截断-`，一次交付最干净
- 正文长 / 上下文大 → `续写-`，流式不断连
- 不需要抗截断 → 直连



**做法**（沿用上游设计）：

1. 往请求里追加合成工具 `transport_text`，schema 只有 `{content: string}`；
2. `toolConfig.functionCallingConfig = {mode: "ANY", allowedFunctionNames: ["transport_text"]}` 强制调用；
3. 追加一条 user 指令，要求把**整个回复**写进 `content`；
4. 响应侧 `restore_transport_response()` 把 `functionCall` part 换成 `text` part，
   `thoughtSignature` 原样保留，`finishReason: TOOL_CALLS → STOP`；
5. 流式侧 `stream_with_transport_tool()` 逐 chunk 改写，模型没调用包裹工具时该 chunk 原样透传。

**客户端自带 `functionDeclarations` 时自动跳过包裹**（否则会和它自己的工具选择打架），
此时该请求退化成普通调用，不会塞入合成工具。

### 实测（2026-11-19 23:2x，gemini-3.5-flash-lite）

| 场景 | 结果 |
|---|---|
| Gemini 非流式 | `finish=STOP`，parts 只剩 `text` + `thoughtSignature`，**无 functionCall 残留**，正文完整 |
| Gemini 流式 | 残留 functionCall **0**，`finishReason=STOP`，正文完整 |
| OpenAI 非流式 | `content` 正常，`tool_calls=false`，`finish=stop` |
| OpenAI 流式 | `finish` 帧 1 个、`tool_calls` 帧 0 个，正文完整 |
| 客户端自带工具 | 正确跳过包裹，返回真实 `get_weather({"city":"杭州"})`，`finish=tool_calls` |
| 截断参数抢救 | 7 个用例全 PASS（完整/截断/转义/`\uXXXX`/半转义/空串/`{}`） |

### 三个必须知道的实测事实

1. **`functionCall.args` 是整块到达的，不是增量流式**。一次响应只有 2 个 SSE data 行，
   第 1 行就带完整 args（实测 885 字符 JSON）。所以流式包裹的效果是
   **「最后一次性吐出全文」**，不是逐字。这是本链路（AI Studio Wire 协议）的限制。
2. **有额外 token 开销**：工具声明 + 强制调用指令会把 `prompt_tokens` 从约 20 抬到约 180。
3. **截断时 args 可能是不完整 JSON**：`_content_from_args()` 会从截断的
   `{"content": "...` 里把能拿到的部分抠出来（含转义与 `\uXXXX` 解码），不会整段丢弃。

### 与续写方案的关系

两套逻辑都在，用 `AISTUDIO_ANTI_TRUNCATION_MODE` 切换，互斥执行：

| 模式 | 行为 |
|---|---|
| `transport_tool` | 每次请求都包裹，正文走函数参数；**不续写** |
| `continuation` | 只有 `finishReason=MAX_TOKENS` 才续写 |
| `off` | 原样透传 |

## 6c. 自定义工具调用保障（tool_guard）

一手结论（来自本项目自己的协议文档 `docs/WIRE_SPECIFICATION.md` §6.4）：

> MakerSuite 协议无独立顶层工具控制字段，Gemini API 的 `toolConfig` 在网关层按语义映射：
> `AUTO` 保持 tools 原样下发；`NONE` 置空 tools 为 null；`ANY` 若配置 allowedFunctionNames，在网关层过滤候选工具列表。

即：`mode: ANY` 在本链路**只能裁掉候选工具，不能从协议层强制模型必须调用**。实测
（gemini-3.8-flash，`{"text":"随便说点什么。"}` + 两个工具 + ANY/get_time）模型直接回了正文，
一个 functionCall 都没有 —— 这就是"强制不生效"的真实原因，不是配置错。

新增 `src/aistudio_api/application/tool_guard.py`：`mode=ANY` 时在对话尾部注入一条
强制调用指令（只注入一次，幂等；AUTO/NONE 完全不动），把"必须调用"写进对话来换取等效效果。
接入点是 `api/routes_gemini.py` 的 `_with_forced_tool_hint()`，流式与非流式都覆盖。

另一个必须知道的协议约束（实测 400）：

```json
"HTTP 400: Function call is missing a thought_signature in functionCall parts."
```

客户端把 `functionCall` 回填为 model 轮次时，**必须同时带回该 part 的 `thoughtSignature`**，
否则上游直接 400。上游返回的 part 里本来就带这个字段，客户端照抄即可。

验证脚本：`scripts/verify_tools.py`（对 127.0.0.1:8080 跑六个场景）：

```
uv run python scripts/verify_tools.py
```

2026-11-19 19:1x 实测 **6/6 PASS**：

| # | 场景 | 结果 |
|---|---|---|
| 1 | AUTO 模式调用自定义工具 | `get_weather(city=杭州)` ✔ 带 thoughtSignature |
| 2 | 强制 ANY + allowedFunctionNames=[get_time] | 注入指令后 `get_time(city=北京)` ✔ |
| 3 | functionResponse 回填后续轮 | 带回签名后正常续答 ✔；不带签名 → 400 |
| 4 | 流式工具调用 | SSE 中出现 `functionCall: get_weather`，finish=STOP ✔ |
| 5 | 抗截断回归（无工具，上限 300） | usage 1575 > 300，续写仍触发 ✔ |
| 6 | 工具 + 极小上限（120） | 工具调用完整、未被续写污染 ✔ |

## 6d. OpenAI 兼容层（/v1/chat/completions）

上游原版**没有** OpenAI 协议，只做 Gemini 原生 `/v1beta/...`。已新增适配层：

| 文件 | 作用 |
|---|---|
| `application/openai_compat.py` | 双向翻译：OpenAI messages/tools/参数 ⇄ Gemini contents/functionDeclarations/generationConfig；响应与 SSE 流反向翻译 |
| `api/routes_openai.py` | `POST /v1/chat/completions`、`GET /v1/models`；错误按 OpenAI 形状返回 |
| `api/app.py` | 注册 `openai_router`，沿用 `require_api_key` 鉴权 |

内部完全复用 Gemini 服务层，所以账号轮换、WAA 签名、抗截断、强制工具保障全部生效。

### 客户端配置（SillyTavern / Cherry Studio / NextChat）

| 项 | 值 |
|---|---|
| 提供方类型 | **OpenAI 兼容 / Custom (OpenAI-compatible)** |
| Base URL | `http://127.0.0.1:8080/v1` |
| API Key | 即 `AISTUDIO_WEB_PASSWORD`（当前值见 `.env`），或 config.yaml 的 `api_keys` 任意一项 |
| 模型名 | `gemini-3.8-flash`（或 `GET /v1/models` 返回的任一 id） |

### 翻译规则

| OpenAI | Gemini |
|---|---|
| `system` / `developer` 消息 | `systemInstruction.parts[].text`（多条拼接） |
| `user` / `assistant` 消息 | `contents` 的 `user` / `model`（相邻同角色自动合并） |
| `assistant.tool_calls` | `functionCall` part（带回缓存的 `thoughtSignature`） |
| `tool` 消息（`tool_call_id`） | `functionResponse` part |
| `tools[].function` | `tools[].functionDeclarations` |
| `tool_choice`：none / required / {function} | `toolConfig.mode`：NONE / ANY / ANY+allowedFunctionNames |
| `max_tokens` / `max_completion_tokens` | `generationConfig.maxOutputTokens` |
| `temperature` / `top_p` / `top_k` / `seed` / `stop` | 对应 Gemini 字段 |
| `reasoning_effort` | `thinkingConfig.thinkingLevel` |
| `response_format=json_object/json_schema` | `responseMimeType=application/json`（+ `responseSchema`） |
| `image_url` 的 data URL | `inlineData`（http(s) 图片链接会被跳过） |
| `finish_reason` | STOP→stop、MAX_TOKENS→length、SAFETY 等→content_filter、有 tool_calls→tool_calls |

**thoughtSignature 缓存**：Gemini 回放工具历史时要求 `functionCall` 带 `thoughtSignature`，OpenAI 协议
没这个字段。适配层以 `tool_call_id` 为键在进程内缓存 `name + signature`（上限 2048 条，LRU），
客户端按标准 OpenAI 形状把 `tool_calls` + `tool` 消息送回来即可，无需关心签名。

`reasoning_content`：模型的思考段（`thought: true` 的 part）会放进 OpenAI 的 `reasoning_content`。
当前 config.yaml 默认 `thinkingLevel: low`，所以通常为空。

### 验证（`scripts/verify_openai.py`，2026-11-19 19:5x 实测 6/6 PASS）

| # | 场景 | 结果 |
|---|---|---|
| 1 | 非流式基础对话 | 200，84 字，`finish_reason=stop`，`usage={17,67,84}` |
| 2 | 流式对话 | 8 个 chunk，154 字，收到 `[DONE]` |
| 3 | 自定义工具调用 | `tool_calls=[call_13216…, get_weather, {"city":"杭州"}]` |
| 4 | 工具结果回填（签名缓存） | 200，模型答「杭州现在的天气是多云，气温约为 22℃。」 |
| 5 | SillyTavern 风格杂项参数（`frequency_penalty`/`stop`/`user`/`chat_completion_source` 等） | 200 正常出字 |
| 6 | 流式 + 工具 | `tool_calls` 分片出现，`finish_reason=tool_calls` |

回归：`/v1beta/models` 仍 200，`/v1beta/...:generateContent` 仍正常；错误形状 `{"error":{message,type,code}}`。

### 空回（空回复）修复（2026-11-19 21:1x 实测）

**症状**：用 OpenAI 兼容 URL 时，客户端显示空白回复。

**根因（实测复现）**：Gemini SSE 在出错时下发的是
`data: {"error":{"code":404,"message":"..."}}`，而旧版 `openai_stream` 只解析
`candidates`，把这个 error 帧当成「无内容」直接丢掉，最后照样发
`finish_reason=stop` + `[DONE]`。于是上游任何错误（404 / 429 / 503 / 鉴权失败）
在客户端看来都是 **HTTP 200 + 空回复**。

```
修复前： data: {...delta:{}, finish_reason:"stop"}   ← 空回，且 HTTP 200
修复后： data: {"error":{"message":"HTTP 404: ...","type":"upstream_error","code":404}}
```

**四处修复**：

| 位置 | 修复 |
|---|---|
| `openai_stream()` | 识别 `payload["error"]`，转成 OpenAI error 帧后再 `[DONE]`；不再静默吞掉 |
| `openai_stream()` | 全程没有正文也没有工具调用时，发 `empty_response` error 帧，而不是伪装成正常空回复 |
| `routes_openai.chat_completions()` 非流式 | 空回复 / 429 / 5xx 自动**重试一次**；仍为空则返回 HTTP 502 `empty_response` |
| `gemini_to_openai()` / `_usage_openai()` | 被安全策略拦截时返回 `content_filter`（不算空回，不重试）；`total_tokens` 改为 `prompt+completion`（上游 total 不含思考 token，会出现 total < completion） |

顺带修掉的另外两个问题：

- **重复 finish 帧**：旧版会连发两个 `finish_reason=stop`，现在只发一个。
- **SSE 分片类型**：新增 `_as_text()`，bytes/str 都能正确解析（旧版对 bytes 用 `str()` 会得到 `b'data: ...'`，解析必失败）。

回归结果：

```
流式 404   → data: {"error":{...,"code":404}} + [DONE]      （不再是空回）
非流式 404 → HTTP 404 {"error":{...,"code":404}}
正常流式   → 1 个 finish 帧，usage={7,1030,1037} 自洽
```

### 已知限制

- 仅支持 `n=1`；`logprobs`、`parallel_tool_calls`、`response_format.json_schema` 之外的复杂 schema 未做完整映射。
- `image_url` 只接受 data URL（base64），不抓取 http 图片。
- 签名缓存是**进程内**的：服务重启后，带历史 `tool_calls` 的旧对话再回放会缺 `thoughtSignature`，上游会 400。新会话不受影响。
- 流式总会附带一个 `usage` 帧（不管客户端有没有传 `stream_options.include_usage`），多数客户端会忽略。

## 1.3 输出长度「无限制」（2026-11-19 20:0x 实测）

两层叠加：

1. **顶掉客户端的小上限**（`application/output_policy.py`）：
   `AISTUDIO_MAX_OUTPUT_TOKENS=65536`（默认）会把请求里的 `maxOutputTokens` 抬到这个下限。
   客户端没设、设 0/负数、或设得比它小，都会被抬到 65536；客户端要得更大则保留客户端值。
   `AISTUDIO_MAX_OUTPUT_TOKENS=0` 可关闭该策略。
2. **被截断就继续续写**（`anti_truncation.py`）：`AISTUDIO_ANTI_TRUNCATION_MAX_ROUNDS=8`，
   每轮又是一次完整额度，理论上限 8 × 65536 token，实际文本场景够用。

实测（gemini-3.8-flash，思考已默认关）：

| 请求 | 改造前 | 改造后 |
|---|---|---|
| `max_tokens=300`（Gemini 协议） | 49 字 | **5006 字**，finish=STOP |
| `max_tokens=300`（OpenAI 协议） | ~50 字 | **6198 字**，usage 5505 |
| `max_tokens=300`（OpenAI 流式） | ~50 字 | **2443 字**，78 chunk |
| 要求 8000 字（不设上限） | — | **9310 字**，finish=STOP，结尾完整 |
| 要求 20000 字 | — | 触发续写；上游该时段 503 抖动，未跑完（未验证） |

## 1.4 账号轮换：每个模型一个独立号池指针（2026-11-20 重写）

`config.yaml`：

```yaml
rotator:
  strategy: round_robin    # 可选 sticky（黏住当前号）
```

### 正确语义（按用户要求）

**每个模型维护一个独立指针**，指向「下次该用哪个号」：

```
A 模型调用一次 → A 的指针从 1 号移到 2 号
B 模型没被调用 → B 的指针仍在 1 号
下次调 B      → 还走 1 号（不受 A 的进度影响）
```

### 实现

| 位置 | 作用 |
|---|---|
| `AccountRotator._model_cursor: dict[str, str]` | **{模型 → 下次该用的账号 id}**，每个模型一份 |
| `AccountRotator._model_pool: dict[str, list[str]]` | 该模型最近一次实际使用的池顺序（已按 tier/分组过滤），推进时用同一顺序避免错位 |
| `get_next_account(model)` | 取指针指向的号；若该号本次不可用（失败/冷却）则顺延到池里下一个可用号；指针不存在（新模型）→ 池第一个 |
| `advance_model_cursor(model, account_id)` | 由 `record_success` 调用，把**该模型**指针移到下一位。失败/重试**不推进** |
| `account_orchestrator.ensure_active_account()` | `attempt == 0` 时按指针切号（原逻辑「当前号可用就复用」会导致永远只用一个号）；重试路径不动，避免来回横跳 |

指针持久化在 `data/rotator_state.json` 的保留键 `__model_cursor__` 里，重启不丢：

```json
{
  "acc_xxx": { ...账号统计... },
  "__model_cursor__": {
    "gemini-3.5-flash-lite": "acc_923f595e",
    "gemini-3.6-flash": "acc_746ccd99"
  }
}
```

### 可视化

控制台 **请求列表** 页新增「**分模型号池**」区块：每个模型一行，按顺序列出池里所有账号，
**高亮框就是下次该用的号**。数据来自 `GET /rotation` 的 `model_cursors` / `pool` 字段。

### 实测（4 个 Pro 号，cursor 清空后干净验证）

号池顺序（按账号 id 排序）：`[wusumo, mosusu, w7193, suyimo]`

| 步骤 | 模型 | 本次指针 | 调用后指针 | 另一模型指针 |
|---|---|---|---|---|
| A#1 | gemini-3.5-flash-lite | (无) | → mosusu | 未受影响 ✓ |
| A#2 | gemini-3.5-flash-lite | mosusu | → w7193 | 未受影响 ✓ |
| **B#1** | gemini-3.1-pro-preview | **(无)** | → mosusu | 未受影响 ✓ |
| A#3 | gemini-3.5-flash-lite | w7193 | → suyimo | 未受影响 ✓ |
| B#2 | gemini-3.1-pro-preview | mosusu | → w7193 | 未受影响 ✓ |
| B#3 | gemini-3.1-pro-preview | w7193 | → suyimo | 未受影响 ✓ |

关键就在 **B#1**：B 模型从未调用，指针为空 → 从池头 `wusumo` 开始，
**完全不受 A 模型已走到 `w7193` 的影响**。

验证脚本：

```powershell
cd <PROJECT_DIR>
uv run python scripts/verify_rotation.py
```

### 修掉的一个 bug

第一版 `advance_model_cursor` 用**全量账号池**推进，而 `get_next_account` 用**按 tier 过滤后的池**
（比如付费模型只允许 Pro 号）。两者不一致时指针会落到该模型不可用的号上，表现为
「某个模型连续两次用同一个号」（实测 B#2 指针没前进）。已改为优先使用
`_model_pool` 里记录的、本次真实使用的池顺序，池失效时才回退全量。

### 2026-11-20 二次修复：指针靠 success 事件推进不可靠

**现象**：`gemini-4-argon` 连续 4 次都用 `account_c`，界面全是 200 成功，
但 `/rotation` 的 cursor 指向没变。

**根因**（查 `rotator_state.json` 实锤）：

```
acc_4d31bb43  gemini-4-argon: requests=1  success=0  errors=1
acc_923f595e  gemini-4-argon: requests=2  success=0  errors=2
acc_746ccd99  gemini-4-argon: requests=2  success=0  errors=2
acc_28b0845a  gemini-4-argon: requests=6  success=1  errors=5
```

**所有号在 argon 上 success 几乎都是 0**，但界面明明显示 200。说明
`_record_request_rotator_event("success", ...)` 的记录被丢弃了 ——
它内部有 `if not _is_request_generation_current(request_ctx): return` 的世代检查
（防止旧 Cookie 世代的结果污染新迁移账号）。而我为了强制轮换每次都用
`_ensure_bound_account(..., force_refresh=True)` 切号，令 cookie 世代与 request_ctx 不一致，
success 被这条检查全部丢掉 → `record_success` 不执行 → 指针永不前进 → **同一模型死磕同一个号**。

**修法**：改成**派号即推进**，不再依赖 success 事件：

```python
# get_next_account() 的 round_robin 分支，选中后立刻推进
next_id = pool[(pool.index(chosen.id) + 1) % len(pool)]
self._model_cursor[key] = next_id
logger.info("分模型轮换: model=%s 派给 %s → 下次 %s", key, chosen.id, next_id)
```

`record_success` 里移除 `advance_model_cursor` 调用（避免一次请求推进两格），
只保留统计。因为 `ensure_active_account` 只在 `attempt == 0` 调 `get_next_account`，
所以**每个用户请求恰好推进一次**，失败重试不会额外消耗号。

**实测**（账号 Cookie 已全失效的环境下，验证「派号即推进」是否生效）：

```
#1  HTTP401      cursor acc_4d31bb43 → acc_28b0845a  ✓推进
#2  HTTP503      cursor acc_28b0845a → acc_28b0845a  ✗未动   ← 无可用账号，不派号
```

第 1 次派号后 cursor 立刻前进 —— 说明 `ensure_active_account → get_next_account → 推进`
这条链路是通的。第 2 次起 503 是因为 4 个账号 Cookie 全部失效，候选池为空，
`get_next_account` 提前 return None（没有号可派，不推进，逻辑正确）。

**遗留**：`/rotation` 里按账号的 `success` 计数仍然偏少（同一个世代检查导致），
它只影响统计展示，不影响轮换。账号 Cookie 恢复后可用 `scripts/verify_rotation.py` 复查完整轮转。

## 1.5 每日配额重置改到本地 16:00（2026-11-20）

原来是按**美西太平洋时间午夜**划分配额日。现在改成**本地时区每天 16:00**：

```ini
# .env
AISTUDIO_QUOTA_RESET_HOUR=16    # 0-23，默认 16（下午 4 点）
```

实现（`account_rotator.py`）：

| 函数 | 作用 |
|---|---|
| `quota_reset_hour()` | 读 `AISTUDIO_QUOTA_RESET_HOUR`，非法值回退 16 |
| `_quota_day_start()` | 当前配额日起点；**16:00 之前算前一天** |
| `get_pacific_date_key()` | 返回配额日 `YYYY-MM-DD`（名字保留兼容，语义已改） |
| `get_seconds_until_pacific_midnight()` | 距下一次重置的秒数 |
| `next_quota_reset_at()` | 下一次重置的精确时刻 |

边界实测（本地时间 → 配额日）：

```
本地 15:30 → 配额日 2026-11-19     （还没到 16:00，算前一天）
本地 16:30 → 配额日 2026-11-20     （已过 16:00，算新一天）
本地 00:30 → 配额日 2026-11-19     （跨午夜但不跨 16:00，仍算前一天）
本地 09:30 → 配额日 2026-11-19
```

`/rotation` 新增三个字段，方便核对：

```json
{
  "quota_reset_hour": 16,
  "quota_reset_in_seconds": 65009,
  "quota_next_reset_at": "2026-11-21 16:00:00"
}
```

429 的「每日配额耗尽」冷却时长也走这个函数，所以现在会精确停在下一个 16:00。

**注意**：这改的是**本网关自己记账的配额日边界**，不影响 Google 侧真实的额度重置时间。
Google 的额度仍按它自己的规则刷新；这里改的只是本地统计与冷却计时的对齐方式。
## 7. 端到端实测（2026-11-19 17:20）

```powershell
curl -s --noproxy '*' -X POST 'http://127.0.0.1:8080/v1beta/models/gemini-3.8-flash:generateContent' `
  -H 'x-goog-api-key: aistudio-api' -H 'Content-Type: application/json' `
  --data-binary '@req.json'
```

请求 `{"contents":[{"role":"user","parts":[{"text":"只回复四个字：链路已通"}]}]}`，返回：

```json
{"candidates":[{"content":{"role":"model","parts":[{"text":"链路已通","thoughtSignature":"ErAE..."}]},
 "finishReason":"STOP","index":0}],
 "usageMetadata":{"promptTokenCount":9,"candidatesTokenCount":100,"thoughtsTokenCount":97,"totalTokenCount":109},
 "modelVersion":"models/gemini-3.8-flash"}
```

结论：Cookie 账号 → 本地 WAA 签名 → 上游 Wire 协议 → 响应解析，全链路打通。

## 8. 模型名会变（重要）

- `gemini-3.7-flash` 已从上游下线：实测返回 `404 {"code":404,"message":"HTTP 404: Requested entity was not found."}`。
- 当前 `GET /v1beta/models` 返回 **36 个**，可用示例：`gemini-3.8-flash`、`gemini-3.6-flash`、`gemini-3.1-pro-preview`、
  `gemini-4-neon|hydrogen|carbon|argon`、`gemini-nano-banana-2.1`、`gemini-3-pro-image`、`lyria-3.5`、`gemma-4-31b-it`、
  `gemini-omni-1.1/1.2-flash`、`gemini-decision-1`、`deep-research-*`。
- 客户端里不要写死型号，用 `models` 接口动态取。

## 9. 未验证项

- 公网可达性：未从外部节点反向扫描验证；但服务只绑 `127.0.0.1`，OS 层即丢弃非回环报文，且本机处于 `192.0.2.0/24` 私网 NAT 后、无端口映射，公网不存在可命中端口。
- WAA `/v1/proof/mint` 单接口直接调用：未单独测（端到端已隐式覆盖）。
- `windows-msvc` 编译目标：Zig 缺 Windows SDK 头（`LibCStdLibHeaderNotFound`），不适用。
- 图像/视频/TTS 端点：未测。
- 抗截断在**长文本真实场景**（8192 上限 + 4000 字回复）下的续写次数与耗时：未测；目前只在
  `maxOutputTokens=300` 的强制截断场景验证了机制会触发并拼接。
- 上游 `RemoteProtocolError: Server disconnected` 频发（17:54-17:56 连续两次掉线并触发账号轮换），
  这很可能是"静默截断"的根因之一；未做量化统计。
- `tests/` 全量 pytest：未跑（其中大量用例需要真实上游）。
