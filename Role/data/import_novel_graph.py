"""把《我想成为影之强者》核心设定导入 Neo4j 的 shadowgarden 库。

用法：
    python Role/data/import_novel_graph.py
说明：
    - 只操作 shadowgarden 库，不触碰医疗图谱所在的 neo4j 库。
    - 幂等：先清空本库再 MERGE 写入，可随时重跑。
"""
import os
import sys

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if PROJECT_DIR not in sys.path:
    sys.path.insert(0, PROJECT_DIR)

from dotenv import load_dotenv
from neo4j import GraphDatabase

load_dotenv()
from Role.data.novel_graph_data import NODES, RELATIONS

DB_NAME = os.getenv("NEO4J_DATABASE", "shadowgarden")
URI = os.getenv("NEO4J_URI", "bolt://127.0.0.1:7687")
USER = os.getenv("NEO4J_USER", "neo4j")
PASSWORD = os.getenv("NEO4J_PASSWORD", "")


def main():
    driver = GraphDatabase.driver(URI, auth=(USER, PASSWORD))
    id_map = {}
    try:
        with driver.session(database=DB_NAME) as session:
            session.run("MATCH (n) DETACH DELETE n")
            for label, items in NODES.items():
                for item in items:
                    props = {k: v for k, v in item.items() if k != "id"}
                    session.run(
                        f"MERGE (n:Novel:{label} {{key: $key}}) SET n += $props",
                        key=item["id"], props=props,
                    )
                    id_map[item["id"]] = label

            missing = []
            rel_count = 0
            for src, rel_type, dst, label, source in RELATIONS:
                if src not in id_map or dst not in id_map:
                    missing.append((src, rel_type, dst))
                    continue
                session.run(
                    f"MATCH (a {{key: $src}}), (b {{key: $dst}}) "
                    f"MERGE (a)-[r:{rel_type}]->(b) SET r.label = $label, r.source = $source",
                    src=src, dst=dst, label=label, source=source,
                )
                rel_count += 1

            node_count = session.run("MATCH (n:Novel) RETURN count(n) AS c").single()["c"]
            print(f"导入完成：{node_count} 个节点，{rel_count} 条关系")
            if missing:
                print("跳过无效关系：", missing)
    finally:
        driver.close()


if __name__ == "__main__":
    main()
