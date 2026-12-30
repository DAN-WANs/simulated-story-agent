import pymysql
from ai.load_mysql import get_mysql_conn, close_mysql_conn

TABLE = "stu_history"


def query_history_menu(username):
    """查询该用户所有对话链的链头（parent_id = 0）"""
    conn = None
    cur = None
    try:
        conn = get_mysql_conn()
        cur = conn.cursor(pymysql.cursors.DictCursor)
        sql = f"""
            SELECT history_id, question, create_time
            FROM {TABLE}
            WHERE username = %s AND parent_id = 0
            ORDER BY history_id DESC
        """
        cur.execute(sql, [username])
        return cur.fetchall()
    except Exception as e:
        print("[query_history_menu] 异常:", repr(e))
        return []
    finally:
        if cur and conn:
            close_mysql_conn(cur, conn)


def get_context_chain(history_id):
    """
    从 history_id 沿 parent_id 向上回溯到根（parent_id=0）
    返回按时间正序的 list[dict]，用于拼多轮 LLM 上下文
    """
    conn = None
    cur = None
    try:
        conn = get_mysql_conn()
        cur = conn.cursor(pymysql.cursors.DictCursor)

        chain = []
        visited = set()
        current = int(history_id)
        depth = 0

        while current and current != 0 and depth < 50:
            if current in visited:
                break
            visited.add(current)

            cur.execute(
                f"""
                SELECT history_id, username, question, answer, parent_id
                FROM {TABLE}
                WHERE history_id = %s
                """,
                [current],
            )
            row = cur.fetchone()
            if not row:
                break

            chain.append(row)
            current = row["parent_id"]
            depth += 1

        chain.reverse()  # 老的在前面
        return chain
    except Exception as e:
        print("[get_context_chain] 异常:", repr(e))
        return []
    finally:
        if cur and conn:
            close_mysql_conn(cur, conn)


def conversation_log(historyId):
    """
    点击某条历史时，还原整条对话链：
    先向上找到根，再向下 BFS 找所有子节点
    """
    conn = None
    cur = None
    try:
        conn = get_mysql_conn()
        cur = conn.cursor(pymysql.cursors.DictCursor)

        # 1. 先向上找根节点
        root_id = int(historyId)
        visited = set()
        while root_id and root_id not in visited:
            visited.add(root_id)
            cur.execute(
                f"SELECT parent_id FROM {TABLE} WHERE history_id = %s",
                [root_id],
            )
            row = cur.fetchone()
            if not row or not row["parent_id"] or row["parent_id"] == 0:
                break
            root_id = row["parent_id"]

        # 2. 从根向下 BFS 收集整条链
        result = []
        queue = [root_id]
        visited.clear()

        while queue:
            current = queue.pop(0)
            if current in visited:
                continue
            visited.add(current)

            cur.execute(
                f"""
                SELECT history_id, question, answer, summary, parent_id
                FROM {TABLE}
                WHERE history_id = %s
                """,
                [current],
            )
            row = cur.fetchone()
            if not row:
                continue
            result.append(row)

            cur.execute(
                f"SELECT history_id FROM {TABLE} WHERE parent_id = %s",
                [current],
            )
            for child in cur.fetchall():
                if child["history_id"] not in visited:
                    queue.append(child["history_id"])

        result.sort(key=lambda x: x["history_id"])
        return result
    except Exception as e:
        print("[conversation_log] 异常:", repr(e))
        return []
    finally:
        if cur and conn:
            close_mysql_conn(cur, conn)


def handle_delete(historyId):
    """删除以 historyId 所在整条链"""
    conn = None
    cur = None
    try:
        conn = get_mysql_conn()
        cur = conn.cursor(pymysql.cursors.DictCursor)

        rows = conversation_log(historyId)
        ids = [r["history_id"] for r in rows] or [int(historyId)]
        placeholders = ",".join(["%s"] * len(ids))

        cur.execute(
            f"DELETE FROM {TABLE} WHERE history_id IN ({placeholders})",
            ids,
        )
        conn.commit()

        deleted = cur.rowcount  # 先取再关连接
        return deleted
    except Exception as e:
        if conn:
            conn.rollback()
        print("[handle_delete] 异常:", repr(e))
        return 0
    finally:
        if cur and conn:
            close_mysql_conn(cur, conn)