from chat.dao import HistoryDao

def query_history_menu(username):

    results = HistoryDao.query_history_menu(username)
    #包装结果
    data_list = []

    for item in results:
        ct = item.get("create_time")
        data_list.append({
            "title": item.get("question") or "未命名对话",
            "historyId": item.get("history_id"),
            "time": ct.strftime("%Y-%m-%d %H:%M:%S") if ct else "",
            "active": False
        })
    return {
        "code":200,
        "msg":"查询成功",
        "data":data_list
    }


def conversation_log(historyId):
    results = HistoryDao.conversation_log(historyId)
    data_list = []
    last_id = int(historyId)
    for item in results:
        if item.get("question"):
            data_list.append({
                "role": "user",
                "content": item["question"],
            })
        if item.get("answer"):
            data_list.append({
                "role": "assistant",
                "content": item["answer"],
                "summary": item.get("summary") or "",
            })
        if item.get("history_id"):
            last_id = item["history_id"]
    return {
        "code": 200,
        "msg": "查询成功",
        "data": data_list,
        "lastHistoryId": last_id,   # 链尾 ID，前端继续对话时作为 parent_id
    }


def handle_delete(historyId):
    result = HistoryDao.handle_delete(historyId)
    if result > 0:
        return{
            "code":200,
            "msg" :"删除成功",
            "data": result
        }
    else:
        return{
            "code":500,
            "msg" :"删除失败",
            "data": None
        }


if __name__ == '__main__':
    print(query_history_menu('cc'))
    print(conversation_log('5'))