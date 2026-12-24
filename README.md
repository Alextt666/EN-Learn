# EN-Learn · Speak10 每日英语

把「每天 10 分钟、以语块为单位」的英语学习计划，做成一个可自部署的 Web 应用（手机 / PC 都能用，可添加到主屏幕）。面向软件工程师的真实工作场景：前端 / Electron 桌面端、AI 应用、跨端协作与商务谈判。

仓库里同时包含两部分：

- **学习计划与方法**：`PLAN.md`、`PROGRESS.md`、`INBOX.md`、`modules/`
- **可运行的 Web 应用**：`app/`（React + FastAPI + SQLite，Docker 单容器部署）

## 学习内容

- 29 个领域模块，共 291 条整句语块：通用职场（G1–G2）、软件工程（S1–S3）、AI（A1–A2）、硬件（H1–H2）、商务谈判（N1–N4）、日常兴趣（D1 健身动作 / D2 健身饮食 / D3 PS5）、旅行（T1 签证入境 / T2 值机登机 / T3 打车交通 / T4 订票 / T5 酒店 / T6 点餐 / T7 砍价）、运营（O1 用户访谈 / O2 体验反馈 / O3 用户回访）、生活（L1 超市买菜 / L2 奶茶饮品 / L3 日常饮食）
- 每个模块配 1 段约 1 分钟的范本听力（英文脚本 + 预生成音频）和 3 道听力理解题（附参考答案），共 29 段听力、87 道题
- G1 按个人简历定制（魔剪桌面编辑器 / Electron / Go·PHP / AI 创作）；G2–A2 围绕真实工作场景重写（时间轴重构、批量导出、Windows 文件锁、高光识别模型评测等）；H1–N4 为通用表达
- 所有内容集中在 `app/backend/content.json`，由本地导出后同步到服务器

## 应用功能

| 页面 | 内容 |
|---|---|
| 今日 `/` | 4 步 10 分钟流程：听 3′ → 收语块 3′ → 跟读 2′ → 自言自语 2′；计时器、音频播放、跟读录音、连续打卡、语块收件箱 |
| 复习 `/review` | 整句卡片看中文说英文，4 档自评（忘记 / 困难 / 良好 / 简单），简化 SM-2 调度，支持空格 / 1–4 快捷键 |
| 周测 `/weekly` | 听 3（材料 + 3 道理解题）+ 说 8（60 秒录音 + 四项自评）+ 记 5 + 用 4（自动检测语块使用），满分 20 判定并推进模块 |
| 进度 `/progress` | 连续打卡、活跃卡片、周测总分趋势、历史记录、口语录音跨周对比 |
| 模块 `/modules` | 模块路线、目标、听力材料原文与音频、语块清单；可把任意模块设为当前学习模块；管理员可添加 / 归档 |
| 收件箱 `/inbox` | 记录“想说但不会说”的表达，标记已转化或删除 |
| 用户管理 `/users` | 管理员添加用户、重置密码、删除账号；每个账号的学习进度相互独立 |
| 设置 | 明 / 暗主题切换（跟随系统，可记忆）、PWA 离线外壳、页面与步骤切换动效 |

## 技术栈

- **前端**：React 18 + TypeScript + Vite，纯 CSS 变量主题（shadcn 风格 token / 动效），无 UI 框架依赖
- **后端**：FastAPI + SQLite（标准库 `sqlite3`），PBKDF2 密码哈希，HMAC 签名 cookie 会话（记住登录 30 天、滑动续期）
- **多用户**：内容（模块 / 语块 / 音频）全局共享；卡片进度、打卡、周测、录音、收件箱、模块推进状态按 `user_id` 隔离
- **音频**：本地用 edge-tts 生成（失败自动回退 Kokoro-82M），按内容哈希命名上传到火山引擎 TOS，服务端 302 跳转 CDN 播放，不在服务器上生成
- **部署**：多阶段 Dockerfile（Node 构建前端 + Python 运行后端，FastAPI 同时托管静态资源），docker-compose 挂载数据目录

## 目录结构

```
.
├── PLAN.md                 # 学习方法、模块路线、周测规则
├── PROGRESS.md             # 周测记录表（可打印/手填）
├── INBOX.md                # 语块收件箱（线下记录）
├── modules/                # 模块文档模板与 G1 示例
└── app/
    ├── backend/
    │   ├── app/            # FastAPI 应用（api / auth / users / srs / tts / content / seed / materials）
    │   ├── content.json    # 内容源：29 个模块、语块、听力脚本、理解题、音频文件名
    │   ├── tests/          # pytest：SRS、周测计分、鉴权、多用户隔离、TTS 回退
    │   └── requirements.txt
    ├── frontend/
    │   ├── src/            # React 页面与 hooks（TTS 播放、录音、主题）
    │   └── public/         # manifest、service worker、图标
    ├── Dockerfile
    ├── docker-compose.yml
    └── README.md           # 应用详细文档（部署、内容更新流程、环境变量）
```

## 快速开始

### Docker 部署（推荐）

```bash
cd app
cp .env.example .env      # 修改 APP_PASSWORD（默认 alex）
docker compose up -d --build
```

访问 `http://<服务器IP>:8000`，首次启动自动创建管理员 `alex`（密码为 `APP_PASSWORD`）。手机录音需要 HTTPS，建议用 Caddy / Nginx 反代并设置 `COOKIE_SECURE=1`。

### 本地开发

```bash
# 后端（端口 8000）
cd app/backend
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
APP_PASSWORD=alex .venv/Scripts/python -m uvicorn app.main:app --reload --port 8000

# 前端（端口 5173，已代理 /api）
cd app/frontend
npm install
npm run dev
```

运行测试：

```bash
cd app/backend && .venv/Scripts/python -m pytest -q
```

## 内容与音频更新流程

本地是内容源，服务器只做托管与同步：

```bash
cd app/backend

python -m app.tts_cli init        # 首次：初始化本地库
python -m app.tts_cli export      # 本地库 → content.json（含 audio_file、quiz）
python -m app.tts_cli generate    # edge-tts 生成音频，失败回退 Kokoro-82M
python -m app.tts_cli upload      # 上传 tts_assets/ 到 TOS，CDN 回读校验 sha256
python -m app.tts_cli status      # 查看音频覆盖情况

git add app/backend/content.json && git commit && git push
```

服务器更新：`git pull && cd app && docker compose up -d --build`。启动时按 `content.json` 增量同步模块 / 语块 / 理解题 / 音频文件名：新语块进入待复习，已有语块保留各用户复习进度，被移除的语块自动归档。

## 更多文档

- 应用详细文档（环境变量、TOS 凭证方式、Docker 构建参数、HTTPS 配置）：[`app/README.md`](app/README.md)
- 学习计划与周测评分规则：[`PLAN.md`](PLAN.md)
