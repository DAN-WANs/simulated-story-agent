import json
from ai.load_mysql import get_mysql_conn, close_mysql_conn

TABLE = "role_state"

CREATE_TABLE_SQL = f"""
CREATE TABLE IF NOT EXISTS {TABLE} (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(64) NOT NULL,
    history_id INT NOT NULL,
    state_json TEXT NOT NULL,
    create_time DATETIME DEFAULT NOW(),
    update_time DATETIME DEFAULT NOW() ON UPDATE NOW(),
    UNIQUE KEY uk_user_story (username, history_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
"""


def init_table():
    """首次运行时建表；MySQL 未启动时不抛错。"""
    conn = None
    cur = None
    try:
        conn = get_mysql_conn()
        cur = conn.cursor()
        cur.execute(CREATE_TABLE_SQL)
        conn.commit()
        return True
    except Exception as e:
        print(f"[RoleDao.init_table] 建表失败：{e}")
        return False
    finally:
        if cur and conn:
            close_mysql_conn(cur, conn)


def save_state(username, history_id, state: dict):
    """按 用户名 + 剧情链头ID 保存/更新整份状态。"""
    conn = None
    cur = None
    try:
        conn = get_mysql_conn()
        cur = conn.cursor()
        sql = f"""
            INSERT INTO {TABLE} (username, history_id, state_json)
            VALUES (%s, %s, %s)
            ON DUPLICATE KEY UPDATE state_json = VALUES(state_json)
        """
        cur.execute(sql, (username, int(history_id), json.dumps(state, ensure_ascii=False)))
        conn.commit()
        return True
    except Exception as e:
        if conn:
            conn.rollback()
        print(f"[RoleDao.save_state] 保存失败：{e}")
        return False
    finally:
        if cur and conn:
            close_mysql_conn(cur, conn)


def load_state(username, history_id):
    """读取指定剧情的角色状态，不存在返回 None。"""
    conn = None
    cur = None
    try:
        conn = get_mysql_conn()
        cur = conn.cursor()
        sql = f"SELECT state_json FROM {TABLE} WHERE username = %s AND history_id = %s"
        cur.execute(sql, (username, int(history_id)))
        row = cur.fetchone()
        if not row:
            return None
        # get_mysql_conn 使用 DictCursor，row 为 dict；同时兼容普通元组游标
        raw = row.get("state_json") if isinstance(row, dict) else row[0]
        return json.loads(raw) if isinstance(raw, str) else raw
    except Exception as e:
        print(f"[RoleDao.load_state] 读取失败：{e}")
        return None
    finally:
        if cur and conn:
            close_mysql_conn(cur, conn)
