# 部署指南

从零把「模拟剧情智能体」跑起来的完整步骤。开发机本地跑最快只要两条命令，部署到服务器要额外处理**建表、跨域、SSE 反向代理**三件事，下面按顺序写。

## 0. 架构与端口

```
浏览器 ──► Nginx (:80/:443) ──┬── 静态文件  frontend/dist
                              └── /api/ 反代 ──► FastAPI (uvicorn :8002)
                                                     ├── MySQL    :3306  对话历史、用户、角色状态
                                                     ├── Redis    :6379  邮箱验证码（60 秒过期）
                                                     ├── Neo4j    :7687  小说关系网（可选，不可用会降级）
                                                     └── DashScope 阿里云百炼（外网，Qwen 模型）
```

| 服务 | 端口 | 是否必需 |
|---|---|---|
| FastAPI | 8002 | 必需 |
| MySQL | 3306 | 必需（不建表聊天直接 500） |
| Redis | 6379 | 必需（验证码存这里，没有就登录不了） |
| Neo4j | 7687 | 可选（连不上只是关系网为空，不影响剧情） |
| DashScope | 外网 | 必需（不填 key 模型调用会失败） |

## 1. 环境要求

| 组件 | 版本 | 说明 |
|---|---|---|
| Python | 3.10+ | 代码里用了 `str \| None` 类型标注 |
| Node.js | 18+ / 20 LTS | 前端构建 |
| MySQL | 8.0 | 字符集必须 `utf8mb4` |
| Redis | 6+ | 兼容 RESP2，不需要密码也可以 |
| Neo4j | 5.x | 用 `bolt://` 直连，可选 |
| Nginx | 1.18+ | 生产环境建议，配 SSE 反代 |

## 2. 准备数据库

### 2.1 MySQL：建库 + 建表

**代码不会自动建 `stu_history` 和 `users`**，只有 `role_state` 会在调用 `/role/create` 时自动建。所以首次部署必须先执行下面这段 SQL：

```sql
CREATE DATABASE IF NOT EXISTS stu_mysql
  DEFAULT CHARSET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE stu_mysql;

-- 对话历史：每轮问答一行，parent_id 串成一条剧情链
CREATE TABLE IF NOT EXISTS stu_history (
  history_id  INT AUTO_INCREMENT PRIMARY KEY,
  username    VARCHAR(64)  NOT NULL,
  question    TEXT         NOT NULL,
  answer      MEDIUMTEXT   NOT NULL,
  summary     VARCHAR(255) DEFAULT NULL,
  parent_id   INT          NOT NULL DEFAULT 0,   -- 0 = 剧情链头
  create_time DATETIME     DEFAULT CURRENT_TIMESTAMP,
  KEY idx_user_parent (username, parent_id),
  KEY idx_parent (parent_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 用户：验证码登录后按 email 反查 username
CREATE TABLE IF NOT EXISTS users (
  id       INT AUTO_INCREMENT PRIMARY KEY,
  username VARCHAR(64)  NOT NULL,
  email    VARCHAR(128) NOT NULL,
  UNIQUE KEY uk_email (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 角色状态：首次 /role/create 会自动建，这里贴出来方便手动初始化或核对
CREATE TABLE IF NOT EXISTS role_state (
  id          INT AUTO_INCREMENT PRIMARY KEY,
  username    VARCHAR(64) NOT NULL,
  history_id  INT NOT NULL,
  state_json  TEXT NOT NULL,
  create_time DATETIME DEFAULT CURRENT_TIMESTAMP,
  update_time DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uk_user_story (username, history_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

**准备一个可用账号。** 登录流程是「邮箱验证码 → 用邮箱查 `users` 表拿 username」，表里没有这条记录时会把邮箱本身当用户名，所以要么先插一行：

```sql
INSERT INTO users (username, email) VALUES ('Shadow', 'you@example.com')
  ON DUPLICATE KEY UPDATE username = VALUES(username);
```

要么接受用邮箱当用户名（多设备时不好看，但不影响功能）。

建议单独建一个业务账号，别用 root：

```sql
CREATE USER 'story_agent'@'%' IDENTIFIED BY '换成强密码';
GRANT SELECT, INSERT, UPDATE, DELETE ON stu_mysql.* TO 'story_agent'@'%';
FLUSH PRIVILEGES;
```

### 2.2 Neo4j：建库 + 导入关系网

```cypher
// 在 Neo4j Browser 里执行，与默认的 neo4j 库隔离开
CREATE DATABASE shadowgarden;
```

然后把 `.env` 里的 `NEO4J_DATABASE` 设为 `shadowgarden`，再导入图谱：

```bash
python Role/data/import_novel_graph.py
```

> ⚠️ 这个脚本开头会执行 `MATCH (n) DETACH DELETE n`，**只清空它自己连的那个库**。所以务必确认 `NEO4J_DATABASE=shadowgarden`，别指向你别的业务库。

没导入也能跑：`Role/service/novel_graph.py` 捕获异常后返回空子图，剧情照常生成，只是模型拿不到人物关系上下文。

## 3. 部署后端

### 3.1 装依赖

```bash
git clone https://github.com/DAN-WANs/simulated-story-agent.git
cd simulated-story-agent

python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux / macOS
source .venv/bin/activate

pip install -r requirements.txt
```

### 3.2 配置 .env

```bash
cp .env.example .env      # Windows: copy .env.example .env
```

逐项说明，**只有标「必需」的不填就跑不起来**：

| 变量 | 必需 | 取值要点 |
|---|---|---|
| `DASHSCOPE_API_KEY` | ✅ | 阿里云百炼的 `sk-` key，不填则 `/chat` 直接报错 |
| `SENDER_EMAIL` | ✅ | 发信邮箱，如你的 QQ 邮箱 |
| `SENDER_EMAIL_PASSWORD` | ✅ | **SMTP 授权码，不是邮箱登录密码**，QQ 邮箱在「设置 → 账户」里生成 |
| `SMTP_HOST` / `SMTP_PORT` | ✅ | QQ 邮箱为 `smtp.qq.com` / `465`（465 走 SSL，587 走 STARTTLS） |
| `REDIS_HOST` / `REDIS_PORT` | ✅ | 默认 `localhost` / `6379` |
| `REDIS_PASSWORD` | | 无密码留空 |
| `MYSQL_HOST` / `MYSQL_PORT` / `MYSQL_USER` / `MYSQL_PASSWORD` / `MYSQL_DATABASE` | ✅ | 库名默认 `stu_mysql` |
| `NEO4J_URI` / `NEO4J_USER` / `NEO4J_PASSWORD` / `NEO4J_DATABASE` | | 不填则关系网为空，不影响主流程 |
| `SECRET_KEY` / `ALGORITHM` / `ACCESS_TOKEN_EXPIRE_MINUTES` | | 当前版本代码未使用（登录只校验 Redis 里的验证码），保留兼容 |
| `GAODE_API_KEY` | | 当前版本代码未使用，保留兼容 |

`.env` 已在 `.gitignore` 中排除，**永远不要提交**。生产机上把权限收紧到只有运行用户可读：

```bash
chmod 600 .env
```

### 3.3 启动

**开发 / 本机自测：**

```bash
python main.py          # http://localhost:8002/docs
```

注意 `main.py` 里 `host="localhost"` 是写死的，**只有本机能访问**。局域网或服务器上要用 uvicorn 显式指定：

```bash
uvicorn main:app --host 0.0.0.0 --port 8002 --workers 2
```

### 3.4 常驻运行

Linux（systemd）`/etc/systemd/system/story-agent.service`：

```ini
[Unit]
Description=Simulated Story Agent API
After=network.target mysql.service redis-server.service

[Service]
Type=simple
User=www-data
WorkingDirectory=/opt/simulated-story-agent
Environment="PATH=/opt/simulated-story-agent/.venv/bin"
ExecStart=/opt/simulated-story-agent/.venv/bin/uvicorn main:app --host 127.0.0.1 --port 8002 --workers 2
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload && sudo systemctl enable --now story-agent
sudo systemctl status story-agent
```

Windows（NSSM 注册成服务）：

```powershell
nssm install StoryAgent "C:\path\to\\.venv\Scripts\python.exe" "C:\path\to\main.py"
nssm set StoryAgent AppDirectory "C:\path\to"
nssm start StoryAgent
```

## 4. 部署前端

```bash
cd frontend
npm ci
```

**关键一步：构建前必须告诉前端后端在哪。** 仓库里已给了模板 `frontend/.env.production.example`，复制一份改名：

```bash
cp frontend/.env.production.example frontend/.env.production   # Windows: copy
```

内容按部署形态二选一：

```ini
# 同源反代（推荐，能免掉 CORS）
VITE_API_BASE=/api
# 或者直连后端
# VITE_API_BASE=https://api.your-domain.com
```

```bash
npm run build      # 产物在 frontend/dist
```

把 `dist/` 里的内容拷到 Nginx 站点根目录即可。

> `.env.production` 被 `.gitignore` 的 `.env.*` 规则忽略了，不会进仓库，这是故意的。每台机器的后端地址自己写。

## 5. Nginx 反向代理

```nginx
server {
    listen 80;
    server_name your-domain.com;

    root /var/www/simulated-story-agent;   # dist 内容
    index index.html;

    # vue-router 是 history 模式，刷新 /chat 必须回落到 index.html
    location / {
        try_files $uri $uri/ /index.html;
    }

    # 反代后端。注意 proxy_pass 结尾带 /，会把 /api 前缀剥掉
    location /api/ {
        proxy_pass http://127.0.0.1:8002/;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;

        # ↓↓↓ 流式输出（SSE）必配，否则前端一直转圈不出字
        proxy_set_header Connection '';
        proxy_buffering off;
        proxy_cache off;
        chunked_transfer_encoding off;
        proxy_read_timeout 600s;
        proxy_send_timeout 600s;
    }
}
```

`/chat` 是 `text/event-stream`，Nginx 默认会缓冲响应体，表现为「等很久然后一次性蹦出一大段」。上面四个参数就是解决这个的。

## 6. 部署前必须改的三处

| 位置 | 现状 | 服务器上怎么办 |
|---|---|---|
| `main.py` 的 `allow_origins` | 只允许 `localhost:5173` / `8080` | 用上面 `/api` 同源反代则不必改（同源无 CORS）；若前后端分离部署，把域名加进列表，**不要用 `["*"]` 配 `allow_credentials=True`** |
| `main.py` 的 `host="localhost"` | 只监听本机 | 用 `uvicorn --host 0.0.0.0` 启动，或直接把这一行改成 `0.0.0.0` |
| `frontend/.env.production` | 仓库里只有模板 `.env.production.example` | 复制成 `.env.production`，写 `VITE_API_BASE=/api` 或后端完整地址，改完必须重新 `npm run build` |

另外 `main.py` 里 `/` 返回的 `docs` 链接写死了 `localhost:8002`，只是提示文字，可改可不改。

## 7. 上线安全清单

- [ ] `.env` 不进仓库、权限 600，密钥只用环境变量注入
- [ ] 六个凭据都不要复用日常密码，DashScope / 高德 key 按需设置额度上限
- [ ] 开 HTTPS（Let's Encrypt 即可），SSE 在 HTTP/2 下也正常
- [ ] 前端只暴露静态文件，MySQL / Redis / Neo4j **不要对外开放端口**（Neo4j 尤其别暴露 7474/7687）
- [ ] MySQL 用独立业务账号，别用 root
- [ ] 备份 `stu_history`、`role_state`、`users` 三张表；`mysqldump` 定时任务即可
- [ ] `uvicorn --workers` 别开太大，每个 worker 都是独立进程，同时对话多会撞模型限流

## 8. 常见问题

| 现象 | 原因与处理 |
|---|---|
| 聊天第一次就 500，日志报 `Table 'stu_mysql.stu_history' doesn't exist` | 没执行 2.1 的建表 SQL |
| 点「发送验证码」提示「邮件配置缺失」 | `.env` 里 `SENDER_EMAIL`/`SENDER_EMAIL_PASSWORD`/`SMTP_HOST`/`SMTP_PORT` 有空的 |
| 验证码填了却提示失效 | 有效期只有 **60 秒**（`userservice.py` 的 `CODE_TTL`），超时要重新发 |
| SMTP 登录失败 `535` | 用了邮箱登录密码，要换成**授权码** |
| 前端控制台报 CORS | 前后端不同源，且域名不在 `allow_origins` 里；改用 `/api` 同源反代最省事 |
| 回复「卡住」半天才整段出现 | Nginx 没关 `proxy_buffering`，见第 5 节 |
| 刷新 `/chat` 页面 404 | 缺 `try_files $uri $uri/ /index.html` |
| 关系网查询一直空 | Neo4j 没建 `shadowgarden` 库、没跑导入脚本，或密码错（会静默降级） |
| 别的电脑访问不了 8002 | `main.py` 里 `host="localhost"`，用 `uvicorn --host 0.0.0.0` |
| Windows 上 `pip install` 编译报错 | 用 3.10~3.12 的官方安装包；`cryptography` 缺轮子时先升级 pip |

## 9. 可选：用 Docker 起中间件

仓库根目录已经放了 `docker-compose.yml`，只容器化 MySQL / Redis / Neo4j 三个存储服务，后端和前端仍在本机跑：

```bash
cp .env.example .env      # 先填好口令，compose 会自动读取同目录的 .env 做变量替换
docker compose up -d
docker compose ps         # 等 mysql / neo4j 变成 healthy
```

口令是联动的，不用改两处：

- MySQL 的 root 口令取 `.env` 里的 `MYSQL_PASSWORD`
- Neo4j 的口令取 `.env` 里的 `NEO4J_PASSWORD`
- 库名取 `.env` 里的 `MYSQL_DATABASE`

没填 `.env` 时会退回 compose 里的默认值（仅供本机自测）。

容器起来之后仍要按 **2.1 建表**、按 **2.2 建库并导入图谱**。

> 公网部署记得把 `docker-compose.yml` 里 `3306:3306`、`6379:6379`、`7474:7474`、`7687:7687` 的端口映射删掉，或改成只绑 `127.0.0.1:...`，这些端口不该直接暴露在公网。

---

跑通顺序小结：**建表 → 填 `.env` → 起后端（`/docs` 能打开）→ 发一次验证码确认 Redis 和 SMTP 通 → 前端 build 指向后端 → Nginx 配 SSE → 打开页面开剧情**。哪一步失败，对照第 8 节。
