from fastapi import APIRouter

from chat.service import HistoryService

history_route = APIRouter()
@history_route.get(
    path = "/queryHistoryMenu",
    summary = "查询历史记录",
)
def query_history_menu(username:str):
    return HistoryService.query_history_menu(username)

#
@history_route.get(
    path = "/conversationLog",
    summary="查询对话记录信息"
)
def conversation_log(historyId:int):
    return HistoryService.conversation_log(historyId)

@history_route.get(
    path = "/handleDelete",
    summary="删除对话信息"
)
def handle_delete(historyId:int):
    return HistoryService.handle_delete(historyId)
