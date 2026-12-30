from ai.load_mysql import get_mysql_conn, close_mysql_conn


# 验证邮箱是否存在
def check_email(email):
    conn = None
    cur = None
    try:
        # 获取连接
        conn = get_mysql_conn()
        # 获取游标对象
        cur = conn.cursor()
        # 编写SQL语句
        sql = "SELECT * FROM users WHERE email=%s;"
        # 执行SQL语句
        cur.execute(sql, [email])
        # 获取查询结果
        return cur.fetchall()
    except Exception as e:
        print(f"查询邮箱失败：{e}")
        return []
    finally:
        # 关闭连接
        close_mysql_conn(cur, conn)
