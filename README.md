# 模拟剧情智能体 · Shadow Garden

基于大语言模型的多轮剧情演出系统。用户以邮箱验证码登录后创建角色，系统用 Neo4j 知识图谱约束人物关系、用 MySQL 保存对话历史、用 Redis 缓存会话，再由 DashScope 上的 Qwen 模型流式生成剧情。

前端是 Vue 3 + Vite，后端是 FastAPI。

## 功能

- 邮箱验证码登录（SMTP 发送，验证码存 Redis 并带过期时间）
- 创建角色 / 推进剧情 / 回看与删除历史对话
- 关系网查询：`/role/graph` 查人物、势力、地点的关联，数据来自 Neo4j 独立库 `shadowgarden`
- 角色状态面板：`/role/state` 返回当前剧情的属性、事件与演出编排
- 流式输出：`/chat` 以 SSE 逐字返回，结束后自动落库

## 目录结构

```
.
├── main.py                   FastAPI 入口，注册 4 个路由
├── ai/
│   ├── LoadLLM.py            模型加载（DashScope OpenAI 兼容模式）
│   ├── load_mysql.py         MySQL 连接
│   ├── load_redis.py         Redis 连接
│   └── load_neo4j.py         Neo4j 连接
├── chat/                     聊天与历史记录
├── Role/                     角色、剧情状态、事件引擎、知识图谱
│   └── data/                 小说图谱数据与导入脚本
├── frontend/                 Vue 3 前端
├── requirements.txt
└── .env.example              环境变量模板
```

## 快速开始

### 1. 准备依赖服务

需要本地可用的 **MySQL 8**、**Redis**、**Neo4j 5**。MySQL 首次运行会自动建表；Neo4j 关系网需要手动导入一次：

```bash
python Role/data/import_novel_graph.py
```

### 2. 启动后端

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
copy .env.example .env      # macOS/Linux 用 cp
# 编辑 .env，填入自己的密钥

python main.py              # 接口文档 http://localhost:8002/docs
```

### 3. 启动前端

```bash
cd frontend
npm install
npm run dev                 # http://localhost:5173
```

前端后端地址默认 `http://localhost:8002`，需要改动时在 `frontend/.env` 里写 `VITE_API_BASE=http://你的地址:端口`。

## 接口一览

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/chat` | 流式聊天，按 `parent_id` 推进某段剧情 |
| POST | `/saveConversationResult` | 手动保存一条对话记录 |
| GET | `/queryHistoryMenu` | 查询历史会话列表 |
| GET | `/conversationLog` | 查询某段对话的详细内容 |
| GET | `/handleDelete` | 删除一段对话 |
| GET | `/users/sendEmail` | 发送邮箱验证码 |
| POST | `/users/checkCode` | 校验验证码并登录 |
| POST | `/role/create` | 创建角色，开启新剧情，返回 `historyId` |
| GET | `/role/state` | 查询当前角色状态面板 |
| GET | `/role/graph` | 查询小说关系网 |

## 环境变量

| 变量 | 说明 |
|---|---|
| `SENDER_EMAIL` / `SENDER_EMAIL_PASSWORD` | 发信邮箱与 SMTP 授权码（QQ 邮箱为授权码，不是登录密码） |
| `SMTP_HOST` / `SMTP_PORT` | SMTP 服务器，QQ 邮箱为 `smtp.qq.com:465` |
| `REDIS_HOST` / `REDIS_PORT` / `REDIS_PASSWORD` / `REDIS_DB` | Redis 连接 |
| `SECRET_KEY` / `ALGORITHM` / `ACCESS_TOKEN_EXPIRE_MINUTES` | JWT 签名与有效期 |
| `DASHSCOPE_API_KEY` | 阿里云百炼 API Key |
| `GAODE_API_KEY` | 高德地图 Key |
| `MYSQL_HOST` / `MYSQL_PORT` / `MYSQL_USER` / `MYSQL_PASSWORD` / `MYSQL_DATABASE` | MySQL 连接 |
| `NEO4J_URI` / `NEO4J_USER` / `NEO4J_PASSWORD` / `NEO4J_DATABASE` | Neo4j 连接 |

**本仓库不包含任何真实密钥**，所有凭据都必须通过 `.env` 提供，`.env` 已在 `.gitignore` 中排除。

## 说明与免责

- 角色名与剧情设定来自轻小说《我想要成为影之强者》，本项目仅作个人学习与技术演示，不得用于商业用途。
- `frontend/public/assets` 下的角色立绘与背景图版权归原作者所有，仅作占位展示；如需分发或商用，请替换为自己的素材。
- `Role/data` 下的图谱数据是根据原作整理的剧情线索，属于衍生数据，同样受上述限制。

## License

MIT，详见 [LICENSE](LICENSE)。
