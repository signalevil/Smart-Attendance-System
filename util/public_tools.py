"""
公共工具模块
提供通用工具函数
"""

import random
import datetime
from entity import organizations as o


def randomNumber(length):
    """生成指定长度的随机数字字符串"""
    first = str(random.randint(1, 9))
    last = "".join(random.sample("1234567890", length - 1))
    return first + last


def randomCode():
    """生成特征码"""
    return randomNumber(o.CODE_LEN)


def valid_time(time_str):
    """验证时间格式（HH:MM:SS）"""
    try:
        datetime.datetime.strptime(time_str, "%H:%M:%S")
        return True
    except ValueError:
        return False


def valid_year_month(date_str):
    """验证年月格式（YYYY-MM）"""
    try:
        datetime.datetime.strptime(date_str, "%Y-%m")
        return True
    except ValueError:
        return False


def valid_date(date_str):
    """验证日期格式（YYYY-MM-DD）"""
    try:
        datetime.datetime.strptime(date_str, "%Y-%m-%d")
        return True
    except ValueError:
        return False