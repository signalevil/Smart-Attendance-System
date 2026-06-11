"""
日志工具模块
统一记录系统运行信息、错误、性能数据
"""
import os
import logging
from logging.handlers import RotatingFileHandler
from datetime import datetime

# 日志目录
LOG_DIR = "logs"
if not os.path.exists(LOG_DIR):
    os.makedirs(LOG_DIR)

# 日志格式
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

# 创建根日志记录器
root_logger = logging.getLogger("AttendanceSystem")
root_logger.setLevel(logging.DEBUG)

# 控制台处理器（输出到控制台）
console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)
console_handler.setFormatter(logging.Formatter(LOG_FORMAT, DATE_FORMAT))

# 文件处理器（按大小轮转，保留5个备份，每个10MB）
file_handler = RotatingFileHandler(
    os.path.join(LOG_DIR, "system.log"),
    maxBytes=10*1024*1024,
    backupCount=5,
    encoding='utf-8'
)
file_handler.setLevel(logging.DEBUG)
file_handler.setFormatter(logging.Formatter(LOG_FORMAT, DATE_FORMAT))

# 错误单独记录到 error.log
error_handler = RotatingFileHandler(
    os.path.join(LOG_DIR, "error.log"),
    maxBytes=10*1024*1024,
    backupCount=5,
    encoding='utf-8'
)
error_handler.setLevel(logging.ERROR)
error_handler.setFormatter(logging.Formatter(LOG_FORMAT, DATE_FORMAT))

root_logger.addHandler(console_handler)
root_logger.addHandler(file_handler)
root_logger.addHandler(error_handler)

def get_logger(name=None):
    """获取子日志记录器"""
    if name:
        return root_logger.getChild(name)
    return root_logger

# 便捷函数
def info(msg, *args, **kwargs):
    root_logger.info(msg, *args, **kwargs)

def error(msg, *args, **kwargs):
    root_logger.error(msg, *args, **kwargs)

def debug(msg, *args, **kwargs):
    root_logger.debug(msg, *args, **kwargs)

def warning(msg, *args, **kwargs):
    root_logger.warning(msg, *args, **kwargs)

def exception(msg, *args, **kwargs):
    root_logger.exception(msg, *args, **kwargs)