# 模拟剧情智能体 · Shadow Garden

基于大语言模型的多轮剧情演出系统。用户以邮箱验证码登录后创建角色，系统用 Neo4j 知识图谱约束人物关系、用 MySQL 保存对话历史、用 Redis 缓存会话，再由 DashScope 上的 Qwen 模型流式生成剧情。

前端是 Vue 3 + Vite，后端是 FastAPI。

> 想部署到服务器 / VPS / 局域网另一台机器，请看 **[DEPLOY.md](DEPLOY.md)**：建表 SQL、.env 逐项说明、systemd 与 NSSM 常驻、Nginx 反向代理（含 SSE 配置）、常见故障排查都在里面。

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

### 4. 开始一段剧情

前端登录后**第一次发消息会自动创建剧情**。直接用 API 的话，先建剧情再对话：

```bash
# 1) 开启剧情，拿到 historyId
curl -X POST http://localhost:8002/role/create \
  -H "Content-Type: application/json" \
  -d '{"username":"你的用户名","role_name":"席德·卡盖诺","romance_enabled":true}'

# 2) 用上一条返回的 historyId 作为 parent_id 推进
curl -N "http://localhost:8002/chat?question=2&username=你的用户名&parent_id=123"
```

`question` 就是你这一轮说的话，可以是选项编号（`2`），也可以是一段完整的动作描写。

## 怎么玩：提示词与对话规则

模型在这里同时扮演**旁白、系统、世界裁判**三个角色，玩家就是席德·卡盖诺（暗影）本人。所以关键一点：

> **你写的是「席德做了什么、说了什么」，不是给 AI 下指令。**

一个有效的提示词包含三件事：**在哪 + 做什么 + 怎么做/说什么**。

- ✔「我合上课本，趁课间溜到走廊尽头的楼梯口，靠在墙边听那两个贵族学生聊天。」
- ✘「帮我推动剧情，让我变强。」——这是元指令，不是角色的行动，会被判为无效。

### 可直接复制的提示词

| 想干什么 | 提示词 |
|---|---|
| 开场（第 1 天白天） | `白天，教室窗边。我是席德，学园里那个存在感为零的路人，趴在桌上假装睡觉，耳朵却在听周围人的对话。` |
| 选系统给的选项 | `2`（回一个数字就行） |
| 自由行动、换地点 | `我起身离开教室，往旧校舍方向走，边走边把黑袍塞进包里。` |
| 念台词 / 耍帅登场（暗影剧场） | `我换上黑袍，从屋顶跃下落在教团干部面前，压低嗓音念出那句话。` |
| 切换身份 | `白天我继续装路人；入夜之后，我以暗影的身份在据点召集七影。` |
| 中二加码 | `再补一句更狂的台词，然后收刀、转身，让黑袍下摆扬起来。` |
| 查关系网 | `克莱尔和暗影庭园是什么关系？`（后端也会走 `GET /role/graph?name=克莱尔`） |
| 看状态面板 | `现在第几天、什么身份、物资还剩多少？`（或 `GET /role/state`） |
| 关闭外部恋爱线 | 创建剧情时把 `romance_enabled` 设为 `false`，只保留七影绝对忠诚与主线 |

### 输出结构

每一幕固定三块：**旁白描写 → 2~4 个选项 → 一行结算块**。

```
<<<SETTLE>>>{"day_delta":0,"phase":"night","identity":"shadow","hp_delta":-5,...}<</SETTLE>>>
```

结算块是给程序读的，玩家不用管它；前端会自动解析它来更新状态面板（天数、身份、生命/饱食/体力、金币/史莱姆/伤药/魔道具/情报、羁绊好感）。

### 六条实用建议

1. **一回合只做一件事。** 模型每幕只推进一小步，写太长它只会截取其中一件。
2. **危险要具名。** 「我去查是谁在学园里活捉〈恶魔附体者〉」比「我想变强」有用得多。
3. **想耍帅就直说。** 提到「换黑袍」「现身」「念台词」，模型必须给足静场、压低嗓音、完整台词、旁观者反应、谢幕这五拍。
4. **这个项目没有等级、经验、觉醒值。** 席德本来就强，你要争取的是情报、伪装和退路，不是刷数值。
5. **不许瞬移。** 换地点要写清「怎么走、走哪条路、花了多久、到了看到什么」，否则场景不会切换。
6. **七影的忠诚恒为 100**，不用讨好；外部羁绊要靠并肩作战、兑现承诺慢慢累积（装阶梯：≥60 触发「生死与共」，≥85 进入羁绊结局分支）。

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
