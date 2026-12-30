from fastapi import APIRouter
from Role.entity.RoleStateEntity import RoleCreateEntity
from Role.service import role_state
from Role.service import novel_graph

role_router = APIRouter()


@role_router.post(
    path="/role/create",
    summary="开启一段新剧情（创建角色并绑定影之强者演算系统）",
    description="返回 historyId 作为该剧情的链头 ID，后续 /chat 用 parent_id=historyId 推进这段剧情。"
                "玩家即暗影本人，不设觉醒；七影忠诚恒为 100。"
                "romance_enabled 默认 True（开启外部羁绊线），设为 False 则只保留七影绝对忠诚与主线剧情。",
)
def create_role(entity: RoleCreateEntity):
    return role_state.create_role(entity.username, entity.role_name, entity.romance_enabled)


@role_router.get(
    path="/role/state",
    summary="查询当前剧情的角色状态面板",
)
def get_state(username: str, historyId: int = 0):
    return {
        "code": 200,
        "msg": "查询成功",
        "data": role_state.get_state(username, historyId),
    }


@role_router.get(
    path="/role/graph",
    summary="查询小说关系网（Neo4j shadowgarden 库）",
    description="name 为空时返回关系总览；传入人物/势力/地点名则查其关联。与医疗知识图谱 neo4j 库完全隔离。",
)
def get_graph(name: str = "", limit: int = 60):
    return novel_graph.query_relations(name or None, limit)

