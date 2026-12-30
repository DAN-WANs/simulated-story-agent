import os
import random
import smtplib
from email.mime.text import MIMEText

from dotenv import load_dotenv

from ai.load_redis import get_redis_conn, close_redis_conn
from user.dao import UserDao
from user.entity.CheckCodeEntity import CheckCodeEntity

load_dotenv()

CODE_TTL = 60  # 验证码有效期（秒）


# 发送邮件
def send_email(email):
    # 1、验证邮箱号是否注册过的用户
    result = UserDao.check_email(email)
    if not isinstance(result, list) or len(result) == 0:
        # 邮箱不存在时直接返回，避免 result[0] 越界
        return {
            "code": 500,
            "msg": "邮箱号不存在",
            "data": None,
        }
    username = result[0]['username']

    # 2、检查发信配置
    sender = os.getenv("SENDER_EMAIL")              # 发送方邮箱
    sender_pwd = os.getenv("SENDER_EMAIL_PASSWORD")  # 发送方授权码
    smtp_host = os.getenv("SMTP_HOST")
    smtp_port = os.getenv("SMTP_PORT")
    if not all([sender, sender_pwd, smtp_host, smtp_port]):
        return {
            "code": 500,
            "msg": "邮件配置缺失，请设置 SENDER_EMAIL、SENDER_EMAIL_PASSWORD、SMTP_HOST、SMTP_PORT",
            "data": None,
        }

    # 随机生成4位数验证码
    code = "".join(str(random.randint(0, 9)) for _ in range(4))
    subject = "你的验证码来咯~~~"
    content = f"你的验证码为：{code}, 过期时间为：{CODE_TTL}s"
    message = MIMEText(content, "plain", "utf-8")
    message["From"] = sender
    message["To"] = email
    message["Subject"] = subject

    smtp = None
    r = None
    try:
        # 构建发送邮件的对象：465 用 SSL 直连，587/25 用 STARTTLS
        port = int(smtp_port)
        if port == 465:
            smtp = smtplib.SMTP_SSL(host=smtp_host, port=port)
        else:
            smtp = smtplib.SMTP(host=smtp_host, port=port)
            smtp.starttls()
        # 验证发送方和发送方的授权码是否能对上
        smtp.login(sender, sender_pwd)
        # 发送邮件
        smtp.sendmail(sender, email, message.as_string())
        # 把验证码存入到 redis 中，60 秒过期
        r = get_redis_conn()
        r.setex(email, CODE_TTL, code)
        return {
            "code": 200,
            "msg": "发送成功",
            "data": username,
        }
    except Exception as e:
        print(f"邮件发送失败：{e}")
        return {
            "code": 500,
            "msg": "发送失败",
            "data": None,
        }
    finally:
        if smtp is not None:
            try:
                smtp.quit()
            except Exception:
                pass
        if r is not None:
            try:
                close_redis_conn(r)
            except Exception:
                pass


# 验证验证码（对应 /users/checkCode 接口）
def check_code(checkCodeEntity: CheckCodeEntity):
    email = checkCodeEntity.email
    code = checkCodeEntity.code
    r = get_redis_conn()
    try:
        redis_code = r.get(email)
        # 判断验证码是否过期
        if redis_code is None:
            return {
                "code": 500,
                "msg": "验证码已过期",
                "data": None,
            }
        # 进行验证码的比对
        if str(redis_code) != str(code):
            return {
                "code": 500,
                "msg": "验证码不正确",
                "data": None,
            }
        users = UserDao.check_email(email)
        username = users[0]['username'] if isinstance(users, list) and users else email
        return {
            "code": 200,
            "msg": "验证码正确",
            "data": {"username": username, "email": email},
        }
    finally:
        close_redis_conn(r)


def verify_email_code(email, code):
    """从 redis 校验验证码是否正确，校验成功即消费掉。"""
    r = get_redis_conn()
    try:
        saved = r.get(email)
        if saved is None or str(saved) != str(code):
            return False
        r.delete(email)
        return True
    finally:
        close_redis_conn(r)


if __name__ == '__main__':
    print(send_email("your_email@example.com"))
