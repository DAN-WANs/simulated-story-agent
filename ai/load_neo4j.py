import os

from dotenv import load_dotenv
from langchain_neo4j import Neo4jGraph

load_dotenv()


def get_neo4j_conn():
    """建立 Neo4j 图连接，连接参数全部来自环境变量（见项目根目录 .env.example）。"""
    graph = Neo4jGraph(
        url=os.getenv("NEO4J_URI", "bolt://127.0.0.1:7687"),
        username=os.getenv("NEO4J_USER", "neo4j"),
        password=os.getenv("NEO4J_PASSWORD", ""),
        database=os.getenv("NEO4J_DATABASE", "neo4j"),
        refresh_schema=False,
    )
    return graph
