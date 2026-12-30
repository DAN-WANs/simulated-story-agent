"""《我想成为影之强者》Neo4j 关系网查询服务（独立库 shadowgarden）。

职责：
1. 每轮按当前地点、已认识角色与玩家输入抽取相关子图，注入 SystemMessage；
2. 提供 /role/graph 接口查询某人物/势力的关系；
3. 提供只读 Cypher 工具，供模型在用户明确追问关系时调用。
Neo4j 不可用时一律优雅降级，不阻断剧情生成。
"""
import os
import re

from dotenv import load_dotenv
from neo4j import GraphDatabase

load_dotenv()

DB_NAME = os.getenv("NEO4J_DATABASE", "shadowgarden")
URI = os.getenv("NEO4J_URI", "bolt://127.0.0.1:7687")
USER = os.getenv("NEO4J_USER", "neo4j")
PASSWORD = os.getenv("NEO4J_PASSWORD", "")

_driver = None
_FORBIDDEN = re.compile(r"\b(CREATE|MERGE|DELETE|DETACH|SET|REMOVE|DROP|LOAD\s+CSV|CALL\s+db\.|ALTER|GRANT|REVOKE)\b", re.I)


def get_driver():
    global _driver
    if _driver is None:
        _driver = GraphDatabase.driver(URI, auth=(USER, PASSWORD))
    return _driver


def _session():
    return get_driver().session(database=DB_NAME)


def query_relations(name: str | None = None, limit: int = 60) -> dict:
    """查某实体（人物/势力/地点/事件）的一跳关系；name 为空时返回关系总览。"""
    try:
        with _session() as session:
            if name:
                rows = session.run(
                    "MATCH (a:Novel)-[r]->(b:Novel) "
                    "WHERE a.name CONTAINS $name OR b.name CONTAINS $name "
                    "RETURN a.name AS src, labels(a) AS src_labels, type(r) AS rel, "
                    "r.label AS label, b.name AS dst, r.source AS source LIMIT $limit",
                    name=name, limit=limit,
                ).data()
            else:
                rows = session.run(
                    "MATCH (a:Novel)-[r]->(b:Novel) "
                    "RETURN a.name AS src, labels(a) AS src_labels, type(r) AS rel, "
                    "r.label AS label, b.name AS dst, r.source AS source LIMIT $limit",
                    limit=limit,
                ).data()
        return {"code": 200, "count": len(rows), "data": rows}
    except Exception as e:
        return {"code": 500, "msg": f"图谱查询失败：{e}", "data": []}


def query_novel_cypher(cql: str) -> dict:
    """只读 Cypher 查询工具：仅允许 MATCH / RETURN / OPTIONAL MATCH 等只读语句。"""
    text = (cql or "").strip()
    if not text or _FORBIDDEN.search(text):
        return {"error": "只允许只读查询（MATCH / OPTIONAL MATCH / RETURN），禁止写入或修改图谱"}
    try:
        with _session() as session:
            rows = session.run(text).data()
        return {"result": rows[:50]}
    except Exception as e:
        return {"error": f"Cypher 执行失败：{e}"}


def _keywords(state: dict, question: str) -> list[str]:
    """从当前地点、已认识人物、玩家输入中挑出图谱里真实存在的实体名。"""
    candidates = []
    if state.get("scene"):
        candidates.append(state["scene"])
    candidates += list((state.get("relationships") or {}).keys())
    candidates.append("席德·卡盖诺")
    candidates.append("暗影庭园")
    candidates.append("迪亚布罗斯教团")
    # 从玩家输入中找出 2~8 字的中文专名，稍后交由图库筛选
    for token in re.findall(r"[\u4e00-\u9fff]{2,8}", question or ""):
        candidates.append(token)
    return candidates[:30]


def subgraph_context(state: dict, question: str = "", max_chars: int = 900) -> str:
    """拼出与当前幕最相关的一小段关系网事实，注入 SystemMessage。"""
    try:
        with _session() as session:
            names = _keywords(state, question)
            rows = session.run(
                "MATCH (a:Novel)-[r]->(b:Novel) "
                "WHERE a.name IN $names OR b.name IN $names "
                "RETURN a.name AS src, r.label AS label, type(r) AS rel, b.name AS dst, "
                "b.role AS role, b.desc AS desc LIMIT 40",
                names=names,
            ).data()
            if not rows:
                return ""
            # 优先展示人物/组织之间的直接关系，再补充实体简介
            lines = ["【关系网档案（来自 Neo4j shadowgarden，剧情必须与此一致）】"]
            seen = set()
            for row in rows:
                key = (row["src"], row["rel"], row["dst"])
                if key in seen:
                    continue
                seen.add(key)
                lines.append(f"- {row['src']} —{row['label'] or row['rel']}→ {row['dst']}")
                if len("\n".join(lines)) > max_chars:
                    break
        return "\n".join(lines)
    except Exception:
        return ""
