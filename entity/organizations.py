"""
组织结构模块
定义员工数据模型和全局数据存储结构
"""


class Employee:
    """员工实体类，存储员工基本信息"""

    def __init__(self, id, name, code):
        """
        :param id: 员工编号
        :param name: 员工姓名
        :param code: 员工特征码（用于人脸识别）
        """
        self.id = id  # 员工编号
        self.name = name  # 员工姓名
        self.code = code  # 员工特征码


# 全局数据存储
LOCK_RECORD = dict()  # 打卡记录: {姓名: [时间1, 时间2, ...]}
EMPLOYEES = list()  # 全体员工列表
MAX_ID = 0  # 当前最大员工ID
CODE_LEN = 6  # 特征码长度
WORK_TIME = "09:00:00"  # 默认上班时间
CLOSING_TIME = "17:00:00"  # 默认下班时间
USERS = dict()  # 管理员账号密码


def add(e: Employee):
    """添加新员工到全局列表"""
    EMPLOYEES.append(e)


def remove(id):
    """根据员工ID删除员工及打卡记录"""
    for emp in EMPLOYEES:
        if str(id) == str(emp.id):
            EMPLOYEES.remove(emp)
            if emp.name in LOCK_RECORD.keys():
                del LOCK_RECORD[emp.name]
            break


def get_new_id():
    """生成新员工ID（自动递增）"""
    global MAX_ID
    MAX_ID += 1
    return MAX_ID

def update_employee_name(emp_id, new_name):
    """更新员工姓名，同时更新打卡记录的键名"""
    global EMPLOYEES, LOCK_RECORD
    for emp in EMPLOYEES:
        if str(emp.id) == str(emp_id):
            old_name = emp.name
            emp.name = new_name
            # 如果该员工有打卡记录，需要将键名从 old_name 改为 new_name
            if old_name in LOCK_RECORD:
                LOCK_RECORD[new_name] = LOCK_RECORD.pop(old_name)
            return True
    return False

# 在文件末尾添加以下内容

class LeaveRecord:
    """请假记录实体类"""
    def __init__(self, emp_id, emp_name, start_date, end_date, reason, status='approved'):
        self.id = None  # 自动生成ID
        self.emp_id = emp_id
        self.emp_name = emp_name
        self.start_date = start_date   # 格式 "YYYY-MM-DD"
        self.end_date = end_date
        self.reason = reason
        self.status = status  # 'approved', 'pending', 'rejected'
        self.apply_time = None

# 全局请假记录列表
LEAVE_RECORDS = []
LEAVE_ID_COUNTER = 0

def add_leave_record(record):
    """添加请假记录并自动分配ID"""
    global LEAVE_ID_COUNTER
    LEAVE_ID_COUNTER += 1
    record.id = LEAVE_ID_COUNTER
    LEAVE_RECORDS.append(record)

def remove_leave_record(record_id):
    """删除请假记录"""
    global LEAVE_RECORDS
    for i, rec in enumerate(LEAVE_RECORDS):
        if rec.id == record_id:
            del LEAVE_RECORDS[i]
            return True
    return False

def get_leave_record_by_id(record_id):
    for rec in LEAVE_RECORDS:
        if rec.id == record_id:
            return rec
    return None

def get_leave_records_by_emp_id(emp_id):
    return [rec for rec in LEAVE_RECORDS if rec.emp_id == emp_id]