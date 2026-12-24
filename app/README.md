# Speak10 · 每日英语

把 `PLAN.md` 里的学习计划做成了一个可自部署的 Web 应用：每天 10 分钟学习闭环 + 整句卡片 SRS + 每周测试 + 进度统计 + 语块收件箱。手机和 PC 都能用，支持添加到主屏幕（PWA）。

- 技术栈：React + Vite（前端）/ FastAPI + SQLite（后端）/ 浏览器自带 TTS + MediaRecorder 录音
- 单用户 + 密码登录，数据全部存在你自己的服务器
- 无外部 API 依赖

## 功能

| 页面 | 内容 |
|---|---|
| 今日 `/` | 4 步 10 分钟流程：听 3′ → 收语块 3′ → 跟读 2′ → 自言自语 2′；计时器、朗读、录音、打卡、连续天数、底部语块收件箱 |
| 复习 `/review` | 整句卡片看中文说英文，4 档自评（忘记/困难/良好/简单），简化 SM-2 调度，连续忘记 3 次自动归档 |
| 周测 `/weekly` | 听 3 + 说 8（60 秒录音 + 四项自评）+ 记 5 + 用 4（自动检测语块使用）= 20 分；判定后一键进入下一模块 |
| 进度 `/progress` | 周测总分柱状图（通过线 14）、历史记录表、周测口语录音跨周对比 |
| 模块 `/modules` | 领域模块地图（软件/硬件/AI/商务谈判），查看/添加/归档语块，修改材料与任务 |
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
│   │   ├── seed.py        # 首次启动写入模块路线与 G1 语块
│   │   └── config.py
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

打开 http://localhost:5173 ，密码是 `APP_PASSWORD`。`localhost` 属于安全上下文，麦克风录音可直接用。

运行测试：

```bash
cd backend && .venv/Scripts/python -m pytest -q
```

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
| `APP_PASSWORD` | `changeme` | 登录密码，**务必修改** |
| `COOKIE_SECURE` | `0` | HTTPS 访问时设为 `1` |
| `HOST_PORT` | `8000` | compose 映射到宿主机的端口 |
| `DATA_DIR` | `backend/data` | SQLite 与录音存放目录（容器内 `/data`） |
| `FRONTEND_DIST` | `frontend/dist` | 前端构建产物目录 |

## 数据与备份

- SQLite：`data/app.db`（模块、语块、卡片状态、每日打卡、周测记录、收件箱）
- 录音：`data/recordings/*.webm|m4a`
- 迁移/备份：直接复制 `data/` 目录

## 后续可扩展

- 把 G2–N4 的语块清单补全（可在“模块”页直接添加，或扩展 `seed.py`）
- 录音回听对比页（同一周测题目跨周 A/B 播放）
- 模块学完后第 4/12 周自动提醒回炉
- 可选接入 LLM 做口语评分或角色扮演（当前刻意不接外部 API）
