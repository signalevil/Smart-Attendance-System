"""
人事管理服务模块
提供员工管理、报表生成等功能
"""

from util import public_tools as tool
from util import io_tools as io
from service.deep_face_service import DeepFaceRecognizer   # <--- 新增导入
import datetime
import calendar
from entity import organizations as o
from util.logger import get_logger
logger = get_logger("hr_service")



def add_new_employee(name):
    code = tool.randomCode()
    new_emp = o.Employee(o.get_new_id(), name, code)
    o.add(new_emp)
    io.save_employee_all()
    logger.info(f"新增员工: id={new_emp.id}, name={name}, code={code}")
    return code

def remove_employee(id):
    code = get_code_with_id(id)
    logger.info(f"删除员工: id={id}, code={code}")
    """删除员工（包括照片、打卡记录、深度特征）"""
    code = get_code_with_id(id)          # 获取特征码
    if code:
        # 删除深度人脸特征
        recognizer = DeepFaceRecognizer()
        recognizer.load_features()
        recognizer.remove_feature(code)
    io.remove_pics(id)                   # 删除照片文件
    o.remove(id)                         # 从全局列表删除
    io.save_employee_all()               # 保存员工信息
    io.save_lock_record()                # 保存打卡记录


# -------------------- 以下原有函数保持不变 --------------------
def get_employee_report():
    report = "###########################################\n"
    report += "员工名单如下：\n"
    i = 0
    for emp in o.EMPLOYEES:
        report += f"({emp.id}){emp.name}\t"
        i += 1
        if i == 4:
            report += "\n"
            i = 0
    return report.strip() + "\n###########################################"


def get_name_with_code(code):
    for emp in o.EMPLOYEES:
        if str(code) == str(emp.code):
            return emp.name


def get_code_with_id(id):
    for emp in o.EMPLOYEES:
        if str(id) == str(emp.id):
            return emp.code


def get_record_all():
    report = ""
    for name in o.LOCK_RECORD.keys():
        report += f"-----------------------------------\n{name} 打卡记录如下：\n"
        for date in o.LOCK_RECORD[name]:
            report += f"{date}\n"
    return report


def add_lock_record(name):
    now = datetime.datetime.now()
    if name in o.LOCK_RECORD and o.LOCK_RECORD[name]:
        last_time_str = o.LOCK_RECORD[name][-1]
        last_time = datetime.datetime.strptime(last_time_str, "%Y-%m-%d %H:%M:%S")
        if (now - last_time).total_seconds() < 300:
            logger.warning(f"防重复打卡拦截: {name}, 上次打卡 {last_time_str}")
            print(f"⏰ {name} 在5分钟内已打卡，本次跳过")
            return
    record_str = now.strftime("%Y-%m-%d %H:%M:%S")
    if name in o.LOCK_RECORD:
        o.LOCK_RECORD[name].append(record_str)
    else:
        o.LOCK_RECORD[name] = [record_str]
    io.save_lock_record()
    logger.info(f"打卡成功: {name} at {record_str}")



def valid_user(username, password):
    return o.USERS.get(username) == password if username in o.USERS else False


def get_today_report():
    date = datetime.datetime.now().strftime("%Y-%m-%d")
    get_day_report(date)


def get_day_report(date):
    io.load_work_time_config()
    earliest = datetime.datetime.strptime(f"{date} 00:00:00", "%Y-%m-%d %H:%M:%S")
    noon = datetime.datetime.strptime(f"{date} 12:00:00", "%Y-%m-%d %H:%M:%S")
    latest = datetime.datetime.strptime(f"{date} 23:59:59", "%Y-%m-%d %H:%M:%S")
    work = datetime.datetime.strptime(f"{date} {o.WORK_TIME}", "%Y-%m-%d %H:%M:%S")
    close = datetime.datetime.strptime(f"{date} {o.CLOSING_TIME}", "%Y-%m-%d %H:%M:%S")
    late, early, absent = [], [], []
    for emp in o.EMPLOYEES:
        if emp.name in o.LOCK_RECORD:
            is_absent = True
            for time_str in o.LOCK_RECORD[emp.name]:
                lock_time = datetime.datetime.strptime(time_str, "%Y-%m-%d %H:%M:%S")
                if earliest < lock_time < latest:
                    is_absent = False
                    if work < lock_time <= noon:
                        late.append(emp.name)
                    elif noon < lock_time < close:
                        early.append(emp.name)
            if is_absent:
                absent.append(emp.name)
        else:
            absent.append(emp.name)
    print(f"--------{date}--------")
    print(f"应到人数：{len(o.EMPLOYEES)}")
    print(f"缺席人数：{len(absent)}")
    print(f"缺席名单：{' '.join(absent) if absent else '(空)'}")
    print(f"迟到人数：{len(late)}")
    print(f"迟到名单：{' '.join(late) if late else '(空)'}")
    print(f"早退人数：{len(early)}")
    print(f"早退名单：{' '.join(early) if early else '(空)'}")


def get_pre_month_report():
    today = datetime.date.today()
    first_day = datetime.date(today.year, today.month - 1, 1)
    get_month_report(first_day.strftime("%Y-%m"))


def get_month_report(month):
    io.load_work_time_config()
    date = datetime.datetime.strptime(month, "%Y-%m")
    last_day = calendar.monthrange(date.year, date.month)[1]
    month_first = datetime.date(date.year, date.month, 1)
    month_last = datetime.date(date.year, date.month, last_day)
    lock_report = {}
    for emp in o.EMPLOYEES:
        emp_data = []
        if emp.name in o.LOCK_RECORD:
            records = o.LOCK_RECORD[emp.name]
            day = month_first
            while day <= month_last:
                is_absent = True
                status = ""
                earliest = datetime.datetime.strptime(f"{day} 00:00:00", "%Y-%m-%d %H:%M:%S")
                noon = datetime.datetime.strptime(f"{day} 12:00:00", "%Y-%m-%d %H:%M:%S")
                latest = datetime.datetime.strptime(f"{day} 23:59:59", "%Y-%m-%d %H:%M:%S")
                work = datetime.datetime.strptime(f"{day} {o.WORK_TIME}", "%Y-%m-%d %H:%M:%S")
                close = datetime.datetime.strptime(f"{day} {o.CLOSING_TIME}", "%Y-%m-%d %H:%M:%S")
                for time_str in records:
                    lock_time = datetime.datetime.strptime(time_str, "%Y-%m-%d %H:%M:%S")
                    if earliest < lock_time < latest:
                        is_absent = False
                        if lock_time <= work:
                            status += "I"
                        elif lock_time >= close:
                            status += "O"
                        elif work < lock_time <= noon:
                            status += "L"
                        else:
                            status += "E"
                emp_data.append("A" if is_absent else status)
                day += datetime.timedelta(days=1)
        else:
            day = month_first
            while day <= month_last:
                emp_data.append("A")
                day += datetime.timedelta(days=1)
        lock_report[emp.name] = emp_data
    report = "\"姓名/日期\""
    day = month_first
    while day <= month_last:
        report += f",\"{day}\""
        day += datetime.timedelta(days=1)
    report += "\n"
    for name, data in lock_report.items():
        report += f"\"{name}\""
        for status in data:
            text = ""
            if status == "A":
                text = "【缺席】"
            elif "I" in status and "O" in status:
                text = ""
            else:
                if "L" in status and "I" not in status:
                    text += "【迟到】"
                if "E" in status and "O" not in status:
                    text += "【早退】"
                if "O" not in status and "E" not in status:
                    text += "【下班未打卡】"
                if "I" not in status and "L" not in status:
                    text += "【上班未打卡】"
            report += f",\"{text}\""
        report += "\n"
    title = month_first.strftime("%Y年%m月")
    io.create_CSV(f"{title}考勤月报", report)


def check_id(id):
    return any(str(emp.id) == str(id) for emp in o.EMPLOYEES)


def save_work_time(work_time, close_time):
    o.WORK_TIME = work_time
    o.CLOSING_TIME = close_time
    io.save_work_time_config()


def load_emp_data():
    """初始化加载数据（原有文件数据 + 深度特征会自动在 camera 模块加载）"""
    io.checking_data_files()
    io.load_users()
    io.load_lock_record()
    io.load_employee_info()
    io.load_employee_pic()
    # 深度特征会在首次调用 camera 时加载，无需在此额外加载

def update_employee_name(id, new_name):
    """修改员工姓名"""
    if not check_id(id):
        print("员工 ID 不存在")
        return False
    if not new_name or new_name.strip() == "":
        print("姓名不能为空")
        return False
    success = o.update_employee_name(id, new_name.strip())
    if success:
        io.save_employee_all()      # 保存员工信息文件
        io.save_lock_record()       # 保存打卡记录（因为键名变了）
        print(f"员工 {id} 姓名已修改为 {new_name}")
    return success

def change_password(username, old_password, new_password):
    """
    修改管理员密码
    :return: (是否成功, 提示信息)
    """
    if not valid_user(username, old_password):
        return False, "原密码错误"
    if not new_password or new_password.strip() == "":
        return False, "新密码不能为空"
    # 更新全局字典中的密码
    o.USERS[username] = new_password
    # 保存到文件
    io.save_users()
    return True, "密码修改成功，请使用新密码重新登录"

def save_users():
    """保存管理员账号密码（调用 io_tools 中的函数）"""
    io.save_users()

def add_leave(emp_id, start_date, end_date, reason):
    """添加请假记录（管理员代登记）"""
    from util import io_tools as io
    # 检查员工是否存在
    emp = None
    for e in o.EMPLOYEES:
        if str(e.id) == str(emp_id):
            emp = e
            break
    if not emp:
        return False, f"员工ID {emp_id} 不存在"
    # 验证日期格式
    try:
        start = datetime.datetime.strptime(start_date, "%Y-%m-%d")
        end = datetime.datetime.strptime(end_date, "%Y-%m-%d")
        if start > end:
            return False, "开始日期不能晚于结束日期"
    except ValueError:
        return False, "日期格式错误，请使用 YYYY-MM-DD"
    # 创建请假记录
    record = o.LeaveRecord(emp.id, emp.name, start_date, end_date, reason, status='approved')
    o.add_leave_record(record)
    io.save_leave_records()
    return True, f"已为 {emp.name} 登记请假 {start_date} 至 {end_date}"

def delete_leave(record_id):
    """删除请假记录"""
    from util import io_tools as io
    if o.remove_leave_record(record_id):
        io.save_leave_records()
        return True, "请假记录已删除"
    return False, "未找到该请假记录"

def get_all_leave_records():
    """获取所有请假记录（返回字符串报表）"""
    if not o.LEAVE_RECORDS:
        return "暂无请假记录"
    report = "========== 请假记录 ==========\n"
    report += "ID\t员工ID\t姓名\t开始日期\t结束日期\t原因\t状态\n"
    for rec in o.LEAVE_RECORDS:
        report += f"{rec.id}\t{rec.emp_id}\t{rec.emp_name}\t{rec.start_date}\t{rec.end_date}\t{rec.reason}\t{rec.status}\n"
    return report