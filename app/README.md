# Speak10 · 每日英语

把 `PLAN.md` 里的学习计划做成了一个可自部署的 Web 应用：每天 10 分钟学习闭环 + 整句卡片 SRS + 每周测试 + 进度统计 + 语块收件箱。手机和 PC 都能用，支持添加到主屏幕（PWA）。

- 技术栈：React + Vite（前端）/ FastAPI + SQLite（后端）/ 本地预生成音频（edge-tts，回退 Kokoro-82M，上传 TOS）+ MediaRecorder 录音
- 单用户 + 密码登录，数据全部存在你自己的服务器
- 无外部 API Key 依赖；**内容和音频都在本地生成，音频静态资源放 TOS，服务器只托管/302 跳转不生成**

## 功能

| 页面 | 内容 |
|---|---|
| 今日 `/` | 4 步 10 分钟流程：听 3′ → 收语块 3′ → 跟读 2′ → 自言自语 2′；计时器、播放本地预生成的语块音频（缺失自动回退浏览器 TTS）、录音、打卡、连续天数、底部语块收件箱 |
| 复习 `/review` | 整句卡片看中文说英文，4 档自评（忘记/困难/良好/简单），简化 SM-2 调度；右上角「待复习」可展开列表并任选一张跳序复习；连续忘记 3 次移出该用户队列 |
| 周测 `/weekly` | 听 3 + 说 8（60 秒录音 + 四项自评）+ 记 5 + 用 4（自动检测语块使用）= 20 分；判定后一键进入下一模块 |
| 进度 `/progress` | 周测总分柱状图（通过线 14）、历史记录表、周测口语录音跨周对比 |
| 模块 `/modules` | 领域模块地图（软件/硬件/AI/商务谈判/日常兴趣/旅行/运营/生活），44 个模块均已预置 10–11 个语块，可查看语块、把任意模块设为当前学习模块；管理员可添加/归档 |
| 用户管理 `/users` | 管理员添加用户、重置密码、删除账号；每个账号的打卡、复习、周测、录音、收件箱相互独立 |
| 收件箱 `/inbox` | 记录“想说但不会说”的表达，标记已转化或删除 |

## 目录结构

```
app/
├── PLAN.md / PROGRESS.md / INBOX.md / modules/   # 学习计划（位于上一级 learn/）
├── backend/
│   ├── app/
│   │   ├── main.py        # FastAPI 入口 + 静态资源 + SPA fallback
│   │   ├── api.py         # 全部 /api 路由
│   │   ├── srs.py         # 间隔重复 + 周测计分规则（纯函数）
│   │   ├── auth.py        # 单用户密码 + HMAC 签名 cookie
│   │   ├── db.py          # SQLite schema
│   │   ├── seed.py        # 内置模块路线与 G1–N4 语块（无 content.json 时的兜底）
│   │   ├── content.py     # 启动时从 content.json 增量同步模块/语块
│   │   ├── tts.py         # edge-tts / Kokoro-82M 合成 + 本地音频查找（仅本地用）
│   │   ├── tts_cli.py     # 本地命令行：init / export / generate / upload / status / kokoro-setup
│   │   ├── tos_upload.py  # TOS 上传（凭证走 cli1.mobgi.com 的 STS 接口，同 magic-cut-v2）
│   │   └── config.py
│   ├── content.json       # 本地导出的内容（模块 + 语块 + audio_file），服务器启动时导入
│   ├── tts_assets/        # 本地预生成的语块音频（*.mp3 / *.wav，gitignore，生成后上传 TOS）
│   ├── tests/             # pytest：SRS 规则 + API 冒烟
│   └── requirements.txt
├── frontend/
│   ├── src/pages/         # Today / Review / Weekly / Progress / Modules / Inbox / More / Login
│   ├── src/hooks.ts       # TTS + 录音 hook
│   ├── public/            # manifest、sw.js、icon
│   └── package.json
├── Dockerfile
├── docker-compose.yml
└── .env.example
```

## 本地开发

后端（端口 8000）：

```bash
cd backend
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt   # macOS/Linux: .venv/bin/python
APP_PASSWORD=dev .venv/Scripts/python -m uvicorn app.main:app --reload --port 8000
```

前端（端口 5173，已代理 `/api` 到 8000）：

```bash
cd frontend
npm install
npm run dev
```

打开 http://localhost:5173 ，用户名 `alex`、密码 `APP_PASSWORD`（默认 `alex`）。`localhost` 属于安全上下文，麦克风录音可直接用。

运行测试：

```bash
cd backend && .venv/Scripts/python -m pytest -q
```

## 内容与音频更新流程（本地生成 → 上传 TOS → 推送服务器）

服务器不调用任何 TTS，也不接受在线内容编辑的“回写”；内容与音频都在本地准备好，音频静态资源传到 TOS，内容随仓库推送。

```bash
cd app/backend   # 仓库根目录下

# 1) 首次：初始化本地库（用 seed 写入 44 个模块、441 条语块）
.venv/Scripts/python -m app.tts_cli init

# 2) 本地改完语块/模块后（通过本地页面或直接改库），导出内容
.venv/Scripts/python -m app.tts_cli export      # → backend/content.json（含每条语块的 audio_file）

# 3) 为所有语块生成本地音频（默认 edge-tts，失败自动回退 Kokoro-82M）
.venv/Scripts/python -m app.tts_cli generate    # → backend/tts_assets/*.mp3
.venv/Scripts/python -m app.tts_cli status      # 查看覆盖情况

# 4) 上传音频到 TOS，并从 CDN 回读校验 sha256
.venv/Scripts/python -m app.tts_cli upload      # → tos_beijing/magic_cut/client-mixed-shear/audio/20261224en/

# 5) 推送内容
git add backend/content.json
git commit -m "content: ..." && git push
```

服务器更新：

```bash
git pull && cd app && docker compose up -d --build
```

**TOS 约定**

- 桶/区域：`chuangliang-tos` / `cn-beijing`（由凭证接口返回）；对象前缀默认 `tos_beijing/magic_cut/client-mixed-shear/audio/20261224en/`
- 凭证方式与 `magic-cut-v2` 一致：`GET https://cli1.mobgi.com/MagicClient/Login/getEncrypt` 拿 encrypt，再 `POST .../Common/getTosCredential`（Header `IgnoreToken`）拿 STS 临时凭证；不落盘、不打印
- 对象名 = 本地文件名 = `sha1(provider|音色|语速|文本).mp3|wav`，内容哈希命名，可安全覆盖/重复上传
- 公开 CDN：`https://mojian-tos.mobgi.com/<前缀>/<文件名>`

**服务器行为**：启动时若有 `content.json` 就增量同步模块/语块/`audio_file`（按模块 code、语块英文文本匹配；新语块进入待复习，已有语块保留复习进度，不删除）。`GET /api/chunks/{id}/audio` 先看本地 `tts_assets/`（本地开发用），没有就 **302 跳到 TOS CDN**；CDN 也没有则前端回退浏览器 TTS。镜像里不再打包音频文件。

### 生成引擎与回退

- 默认 `--provider auto`：先用 edge-tts（需要本地联网，无需 key），某条失败自动改用 Kokoro-82M 本地生成
- 强制指定：`--provider edge` 或 `--provider kokoro`；`--module G1` 只生成单个模块；`--force` 重新生成
- Kokoro-82M（完全离线，CPU 可跑，模型约 300MB）：
  ```bash
  .venv/Scripts/python -m pip install kokoro-onnx
  .venv/Scripts/python -m app.tts_cli kokoro-setup   # 下载到 backend/models/（已 gitignore）
  .venv/Scripts/python -m app.tts_cli generate --provider kokoro
  ```
- 音频文件名 = `sha1(provider|音色|语速|文本)`，所以换 `TTS_VOICE` / `TTS_RATE` / `KOKORO_VOICE` 后会生成新文件，不会误用旧音色

## 部署（Docker）

```bash
cd app
cp .env.example .env    # 修改 APP_PASSWORD
docker compose up -d --build
```

访问 `http://服务器IP:8000`。数据在 `./data/`（`app.db` + `recordings/`），备份这个目录即可。

### 重要：手机录音需要 HTTPS

浏览器只在 **HTTPS 或 localhost** 下允许麦克风（`getUserMedia`）。手机通过公网 IP/域名访问时，请套一层 HTTPS 反代，例如 Caddy：

```
speak.example.com {
    reverse_proxy 127.0.0.1:8000
}
```

并把 `.env` 里的 `COOKIE_SECURE` 设为 `1`。没有 HTTPS 时其余功能正常，只是录音不可用。

手机浏览器打开后选择“添加到主屏幕”，即可像 App 一样全屏使用。

## 环境变量

| 变量 | 默认 | 说明 |
|---|---|---|
| `APP_PASSWORD` | `alex` | 首次启动创建默认管理员 `alex` 时使用的密码 |
| `ADMIN_USERNAME` | `alex` | 默认管理员用户名（仅首次建库生效） |
| `ADMIN_PASSWORD` | 同 `APP_PASSWORD` | 默认管理员密码（仅首次建库生效） |
| `COOKIE_SECURE` | `0` | HTTPS 访问时设为 `1` |
| `RECORDING_RETENTION_DAYS` | `3` | 录音保留天数，超期自动清理数据库记录与文件 |
| `TTS_DIR` | `backend/tts_assets` | 本地生成/本地优先查找的音频目录 |
| `TTS_CDN_ORIGIN` | `https://mojian-tos.mobgi.com/` | 音频 CDN 域名 |
| `TTS_CDN_PREFIX` | `tos_beijing/magic_cut/client-mixed-shear/audio/20261224en/` | 音频在 TOS 上的前缀；设为空字符串则关闭 CDN 跳转 |
| `TOS_CRED_API` | `https://cli1.mobgi.com/MagicClient` | 获取 TOS STS 凭证的网关地址 |
| `TOS_ENDPOINT` | `tos-cn-beijing.volces.com` | TOS SDK endpoint（内网可用 `tos-cn-beijing.ivolces.com`） |
| `TTS_VOICE` | `en-US-AriaNeural` | 本地生成时的 edge-tts 音色，如 `en-US-GuyNeural`、`en-GB-SoniaNeural` |
| `TTS_RATE` | `+0%` | 本地生成时的语速，如 `-10%`、`+10%` |
| `KOKORO_VOICE` | `af_heart` | Kokoro 音色，如 `am_michael`、`af_bella` |
| `KOKORO_SPEED` | `1.0` | Kokoro 语速 |
| `KOKORO_MODEL` / `KOKORO_VOICES` | `backend/models/...` | Kokoro 模型文件路径 |
| `CONTENT_FILE` | `backend/content.json` | 启动时同步的内容文件 |
| `HOST_PORT` | `8000` | compose 映射到宿主机的端口 |
| `DATA_DIR` | `backend/data` | SQLite 与录音存放目录（容器内 `/data`） |
| `FRONTEND_DIST` | `frontend/dist` | 前端构建产物目录 |

## 数据与备份

- SQLite：`data/app.db`（用户、模块、语块；卡片状态、每日打卡、周测、录音、收件箱按 `user_id` 隔离）
- 多用户说明：内容（模块/语块/音频）全局共享；每个用户有自己的模块推进状态（`user_modules`）和卡片进度（`card_state`）。旧的单用户库启动时会自动迁移：进度类表重建（清空旧进度），管理员 `alex` 重新生成
- 录音：`data/recordings/*.webm|m4a`（上传到服务器，按用户隔离，默认保留 3 天自动清理）
- 预生成音频：本地 `backend/tts_assets/*.mp3|wav`（gitignore）+ TOS `audio/20261224en/`（线上播放源）
- 迁移/备份：直接复制 `data/` 目录；内容以 `content.json` 为准

> 服务端不做任何 TTS 生成：`GET /api/chunks/{id}/audio` 先查本地 `tts_assets/`，没有再 302 到 TOS CDN，都没有则前端回退浏览器自带朗读。`___` 占位符在生成时读作 "blank"。

## 后续可扩展

- 每周把 `INBOX.md` 里真实“想说不会说”的表达转成语块，加进对应模块
- 录音回听对比页（同一周测题目跨周 A/B 播放）
- 模块学完后第 4/12 周自动提醒回炉
- 可选接入 LLM 做口语评分或角色扮演（当前刻意不接外部 API）
