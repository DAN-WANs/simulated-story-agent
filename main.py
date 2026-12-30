from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from chat.controller.chatcontroller import chat_router
from chat.controller.HistoryController import history_route
from user.controller.UsersController import users_router
from Role.controller.RoleController import role_router

app = FastAPI()

# ===== 跨域配置 =====
app.add_middleware(
    CORSMiddleware,
    # 通用前端开发端口（Vite 默认 5173、常见 8080）
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:8080",
        "http://127.0.0.1:8080",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 聊天相关：/chat、/saveConversationResult
app.include_router(chat_router)
# 历史记录相关：/queryHistoryMenu、/conversationLog、/handleDelete
app.include_router(history_route)
# 用户验证码登录相关：/users/sendEmail、/users/checkCode
app.include_router(users_router, prefix="/users")
# 角色与剧情状态相关：/role/create、/role/state
app.include_router(role_router)


@app.get("/", tags=["测试"], description="根路径，提示可用入口")
async def root():
    return {
        "message": "模拟剧情智能体服务已启动",
        "docs": "http://localhost:8002/docs",
    }


if __name__ == "__main__":
    import uvicorn as uv

    uv.run(
        app=app,
        host="localhost",
        port=8002,
        reload=False,
    )
