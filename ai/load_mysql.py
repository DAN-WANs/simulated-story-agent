import os

import pymysql
from dotenv import load_dotenv

load_dotenv()


def get_mysql_conn():
    """建立 MySQL 连接，连接参数全部来自环境变量（见项目根目录 .env.example）。"""
    return pymysql.connect(
        host=os.getenv("MYSQL_HOST", "localhost"),
        port=int(os.getenv("MYSQL_PORT") or 3306),
        user=os.getenv("MYSQL_USER", "root"),
        password=os.getenv("MYSQL_PASSWORD", ""),
        database=os.getenv("MYSQL_DATABASE", "stu_mysql"),
        charset="utf8mb4",
        # 以 dict 的方式返回查询结果
        cursorclass=pymysql.cursors.DictCursor,
    )


def close_mysql_conn(cursor, conn):
    """用完数据库后关闭游标和连接，避免连接泄漏。"""
    if cursor is not None:
        cursor.close()
    if conn is not None:
        conn.close()


if __name__ == "__main__":
    conn = get_mysql_conn()
    print(conn)
    cursor = conn.cursor()
    close_mysql_conn(cursor, conn)
    print("连接已关闭")
