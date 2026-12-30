import json
from fastapi import APIRouter
from starlette.responses import StreamingResponse
from chat.service import chatservice
from chat.entity.ConversationEntity import ConversationEntity

chat_router = APIRouter()


@chat_router.get(
    path="/chat",
    summary="聊天",
    description="""
        聊天（流式输出，回答结束后自动把 输入+回答 存入 mysql 的 stu_history 表）
        访问路径：http://localhost:8002/chat
        请求参数：
            question：玩家本轮行动或选项编号
            username：登录用户名，默认 cc
            parent_id：剧情链头 ID；先调 POST /role/create 获得 historyId，再传进来
        返回值：
            流式输出 sse；结束前会额外发送 {"state": 更新后的状态面板} 与 {"historyId": 本次保存的记录ID}
    """
)
def chat(question: str, username: str = "cc", parent_id: int = 0):
    def generator():
        history_id = None
        state = None
        summary = None
        for chunk in chatservice.chat(question, username=username, parent_id=parent_id):
            if isinstance(chunk, dict):
                if "_summary" in chunk:
                    summary = chunk["_summary"]
                if "_saved_history_id" in chunk:
                    history_id = chunk["_saved_history_id"]
                if "_state" in chunk:
                    state = chunk["_state"]
                if chunk.get("_save_error"):
                    yield f"data: {json.dumps({'saveError': chunk['_save_error']}, ensure_ascii=False)}\n\n"
                continue
            yield f"data: {json.dumps({'content': chunk}, ensure_ascii=False)}\n\n"
        if summary:
            yield f"data: {json.dumps({'summary': summary}, ensure_ascii=False)}\n\n"
        if state is not None:
            yield f"data: {json.dumps({'state': state}, ensure_ascii=False)}\n\n"
        if history_id is not None:
            yield f"data: {json.dumps({'historyId': history_id}, ensure_ascii=False)}\n\n"
        yield f"data: {json.dumps({'content': '[DONE]'}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        content=generator(),
        media_type="text/event-stream; charset=utf-8",
    )


@chat_router.post(
    path="/saveConversationResult",
    summary="保存对话历史记录",
    description="""
        保存历史记录
        访问路径：http://localhost:8002/saveConversationResult
        请求体 JSON：{"question": "...", "username": "cc", "answer": "...", "parent_id": 0}
    """
)
def save_conversation_result(conversationEntity: ConversationEntity):
    return chatservice.save_conversation_result(conversationEntity)
