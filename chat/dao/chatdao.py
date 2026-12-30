from ai.load_mysql import get_mysql_conn, close_mysql_conn

TABLE = "stu_history"


def save_conversation_result(question, username, answer, parent_id, summary=None):
    conn = None
    cursor = None
    try:
        conn = get_mysql_conn()
        cursor = conn.cursor()

        sql = "INSERT INTO stu_history (username, question, answer, summary, parent_id, create_time) VALUES (%s, %s, %s, %s, %s, NOW())"
        cursor.execute(sql, (username, question, answer, summary, parent_id))
        history_id = cursor.lastrowid  # 必须在 execute 之后、关连接之前取
        conn.commit()
        return history_id

    except Exception as e:
        if conn:
            conn.rollback()
        print(f"[save_conversation_result] 失败: {e}")
        return 0

    finally:
        if cursor and conn:
            close_mysql_conn(cursor, conn)


if __name__ == '__main__':
    hid = save_conversation_result("测试问题", "cc", "测试答案", 0)
    print("新增 history_id =", hid)