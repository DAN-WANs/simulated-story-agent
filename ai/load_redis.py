import os
from dotenv import load_dotenv
import redis

load_dotenv()

# 获取连接
def get_redis_conn():
    return redis.Redis(
        host=os.getenv("REDIS_HOST", "localhost"),
        port=int(os.getenv("REDIS_PORT") or 6379),
        password=os.getenv("REDIS_PASSWORD") or None,
        db=int(os.getenv("REDIS_DB") or 0),
        # 兼容老版 Redis（不支持 RESP3/HELLO），固定使用 RESP2
        protocol=2,
        # 设置返回数据为字符串而非字节
        decode_responses=True,
    )


# 关闭连接
def close_redis_conn(conn):
    conn.close()
