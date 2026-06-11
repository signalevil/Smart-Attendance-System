"""
文件IO工具模块
负责所有数据的读写操作
"""
import os
import cv2
import numpy as np
from entity import organizations as o
from service import hr_service as hr   # 仅用于 get_code_with_id 等

# 路径配置
PATH = os.getcwd() + "\\data\\"
PIC_PATH = PATH + "faces\\"
DATA_FILE = PATH + "employee_data.txt"
WORK_TIME = PATH + "work_time.txt"
USER_PASSWORD = PATH + "user_password.txt"
RECORD_FILE = PATH + "lock_record.txt"
LEAVE_FILE = PATH + "leave_records.txt"


IMG_WIDTH = 640
IMG_HEIGHT = 480


def checking_data_files():
    """数据文件自检，缺失则自动创建"""
    if not os.path.exists(PATH):
        os.mkdir(PATH)
    if not os.path.exists(PIC_PATH):
        os.mkdir(PIC_PATH)

    sample1 = PIC_PATH + "1000000000.png"
    if not os.path.exists(sample1):
        sample_img_1 = np.zeros((IMG_HEIGHT, IMG_WIDTH, 3), np.uint8)
        sample_img_1[:, :, 0] = 255
        cv2.imwrite(sample1, sample_img_1)

    sample2 = PIC_PATH + "2000000000.png"
    if not os.path.exists(sample2):
        sample_img_2 = np.zeros((IMG_HEIGHT, IMG_WIDTH, 3), np.uint8)
        sample_img_2[:, :, 1] = 255
        cv2.imwrite(sample2, sample_img_2)

    for file in [DATA_FILE, RECORD_FILE]:
        if not os.path.exists(file):
            open(file, "a+").close()

    if not os.path.exists(USER_PASSWORD):
        with open(USER_PASSWORD, "a+", encoding="utf-8") as f:
            f.write(str({"mr": "yqsoft"}))

    if not os.path.exists(WORK_TIME):
        with open(WORK_TIME, "a+", encoding="utf-8") as f:
            f.write("09:00:00/17:00:00")


def load_employee_info():
    """加载员工信息（从 employee_data.txt）"""
    max_id = 1
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        for line in f.readlines():
            if line.strip():
                id, name, code = line.rstrip().split(",")
                o.add(o.Employee(id, name, code))
                if int(id) > max_id:
                    max_id = int(id)
    o.MAX_ID = max_id


def load_employee_pic():
    """
    加载员工照片（仅用于兼容，深度识别不需要训练 LBPH）
    原 LBPH 训练已移除，改为由 deep_face_service 独立管理特征向量。
    """
    # 深度识别模式下，照片文件仅用于备份，不进行 LBPH 训练
    # 如果需要保留原有 LBPH 识别器作为备用，可以取消注释下面代码
    # 但推荐完全依赖深度识别。
    pass


def save_employee_all():
    """保存员工信息到 employee_data.txt"""
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        info = ""
        for emp in o.EMPLOYEES:
            info += f"{emp.id},{emp.name},{emp.code}\n"
        f.write(info)


def remove_pics(id):
    """删除员工照片（根据特征码）"""
    code = str(hr.get_code_with_id(id))
    for file_name in os.listdir(PIC_PATH):
        if file_name.startswith(code):
            os.remove(PIC_PATH + file_name)


def load_lock_record():
    """加载打卡记录"""
    with open(RECORD_FILE, "r", encoding="utf-8") as f:
        text = f.read()
        if text:
            o.LOCK_RECORD = eval(text)


def save_lock_record():
    """保存打卡记录"""
    with open(RECORD_FILE, "w", encoding="utf-8") as f:
        f.write(str(o.LOCK_RECORD))


def save_work_time_config():
    """保存上下班时间配置"""
    with open(WORK_TIME, "w", encoding="utf-8") as f:
        f.write(f"{o.WORK_TIME}/{o.CLOSING_TIME}")


def load_work_time_config():
    """加载上下班时间配置"""
    with open(WORK_TIME, "r", encoding="utf-8") as f:
        times = f.read().rstrip().split("/")
        o.WORK_TIME, o.CLOSING_TIME = times[0], times[1]


def load_users():
    """加载管理员账号"""
    with open(USER_PASSWORD, "r", encoding="utf-8") as f:
        text = f.read()
        if text:
            o.USERS = eval(text)


def create_CSV(file_name, text):
    """生成CSV报表"""
    with open(PATH + file_name + ".csv", "w", encoding="gbk") as f:
        f.write(text)

def save_users():
    """保存管理员账号密码到文件"""
    with open(USER_PASSWORD, "w", encoding="utf-8") as f:
        f.write(str(o.USERS))

def save_leave_records():
    """保存请假记录到文件"""
    import json
    data = []
    for rec in o.LEAVE_RECORDS:
        data.append({
            'id': rec.id,
            'emp_id': rec.emp_id,
            'emp_name': rec.emp_name,
            'start_date': rec.start_date,
            'end_date': rec.end_date,
            'reason': rec.reason,
            'status': rec.status,
        })
    with open(LEAVE_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def load_leave_records():
    """从文件加载请假记录"""
    import json
    if not os.path.exists(LEAVE_FILE):
        return
    with open(LEAVE_FILE, 'r', encoding='utf-8') as f:
        data = json.load(f)
    o.LEAVE_RECORDS.clear()
    max_id = 0
    for item in data:
        rec = o.LeaveRecord(
            item['emp_id'], item['emp_name'],
            item['start_date'], item['end_date'],
            item['reason'], item['status']
        )
        rec.id = item['id']
        o.LEAVE_RECORDS.append(rec)
        if item['id'] > max_id:
            max_id = item['id']
    o.LEAVE_ID_COUNTER = max_id