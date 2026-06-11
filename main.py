"""
MR智能视频打卡系统 - 主入口
"""

from util import camera
from util import public_tools as tool
from service import hr_service as hr
from util.logger import get_logger
logger = get_logger("main")

ADMIN_LOGIN = False


def login():
    """管理员登录"""
    while True:
        username = input("请输入管理员账号(输入0取消)：")
        if username == "0":
            return
        password = input("请输入管理员密码：")

        if hr.valid_user(username.strip(), password.strip()):
            global ADMIN_LOGIN
            ADMIN_LOGIN = True
            print(f"{username}登录成功！")
            break
        else:
            print("账号或密码错误！")


def employee_management():
    """员工管理菜单"""
    menu = """+-------------------------------------------------+
|                员工管理功能菜单                 |
+-------------------------------------------------+
  ①录入新员工  ②删除员工  ③修改员工信息  ④返回上级菜单
---------------------------------------------------"""
    while True:
        print(menu)
        option = input("请输入菜单序号：")

        if option == "1":
            name = input("请输入新员工姓名(输入0取消)：").strip()
            if name != "0":
                code = hr.add_new_employee(name)
                print("请面对摄像头，按三次回车键拍照！")
                camera.register(code)
                print("录入成功！")

        elif option == "2":
            print(hr.get_employee_report())
            emp_id = int(input("请输入要删除的员工编号(输入0取消)："))
            if emp_id > 0:
                if hr.check_id(emp_id):
                    verif = tool.randomNumber(4)
                    input_verif = input(f"[{verif}] 请输入验证码：")
                    if str(verif) == input_verif.strip():
                        hr.remove_employee(emp_id)
                        print(f"{emp_id}号员工已删除！")
                    else:
                        print("验证码有误！")
                else:
                    print("无此员工！")

        elif option == "3":   # 新增修改员工信息
            print(hr.get_employee_report())
            emp_id = int(input("请输入要修改的员工编号(输入0取消)："))
            if emp_id > 0:
                if hr.check_id(emp_id):
                    new_name = input("请输入新的员工姓名：").strip()
                    if new_name:
                        hr.update_employee_name(emp_id, new_name)
                    else:
                        print("姓名不能为空！")
                else:
                    print("无此员工！")

        elif option == "4":
            return
        else:
            print("输入有误，请重试！")


def check_record():
    """查看记录菜单"""
    menu = """+-------------------------------------------------+
|                 查看记录功能菜单                |
+-------------------------------------------------+
  ①查看员工列表  ②查看打卡记录  ③返回上级菜单
---------------------------------------------------"""
    while True:
        print(menu)
        option = input("请输入菜单序号：")

        if option == "1":
            print(hr.get_employee_report())
        elif option == "2":
            print(hr.get_record_all())
        elif option == "3":
            return
        else:
            print("输入有误，请重试！")


def report_config():
    """报表设置菜单"""
    menu = """+-------------------------------------------------+
|                报表设置功能菜单                 |
+-------------------------------------------------+
①作息时间设置  ②返回上级菜单
---------------------------------------------------"""
    while True:
        print(menu)
        option = input("请输入菜单序号：")

        if option == "1":
            while True:
                work_time = input("请设置上班时间(08:00:00)：")
                if tool.valid_time(work_time):
                    break
                print("格式错误！")

            while True:
                close_time = input("请设置下班时间(23:59:59)：")
                if tool.valid_time(close_time):
                    break
                print("格式错误！")

            hr.save_work_time(work_time, close_time)
            print(f"设置完成：上班{work_time}，下班{close_time}")

        elif option == "2":
            return
        else:
            print("输入有误，请重试！")


def check_report():
    """考勤报表菜单"""
    menu = """+-------------------------------------------------+
|                考勤报表功能菜单                 |
+-------------------------------------------------+
   ①日报  ②月报  ③报表设置  ④返回上级菜单
---------------------------------------------------"""
    while True:
        print(menu)
        option = input("请输入菜单序号：")

        if option == "1":
            while True:
                date = input("输入日期(YYYY-MM-DD)，输入0查询今天：")
                if date == "0":
                    hr.get_today_report()
                    break
                elif tool.valid_date(date):
                    hr.get_day_report(date)
                    break
                print("格式错误！")

        elif option == "2":
            while True:
                date = input("输入月份(YYYY-MM)，输入0查询上月：")
                if date == "0":
                    hr.get_pre_month_report()
                    break
                elif tool.valid_year_month(date):
                    hr.get_month_report(date)
                    break
                print("格式错误！")

        elif option == "3":
            report_config()

        elif option == "4":
            return
        else:
            print("输入有误，请重试！")


def face_clock():
    print("请正面对准摄像头")
    name = camera.clock_in()
    if name:
        hr.add_lock_record(name)
        logger.info(f"员工打卡成功: {name}")
        print(f"{name} 打卡成功！")
    else:
        logger.warning("打卡失败：未识别到人脸或识别超时")


def start():
    logger.info("系统启动")
    finish = False
    menu = """
+--------------------------------------------------+
|                   主功能菜单                     |
+--------------------------------------------------+
 ①打卡  ②查看记录  ③员工管理  ④考勤报表  ⑤密码管理  ⑥请假管理  ⑦退出
---------------------------------------------------"""

    while not finish:
        print(menu)
        option = input("请输入菜单序号：")

        if option == "1":
            face_clock()
        elif option == "2":
            check_record() if ADMIN_LOGIN else login()
        elif option == "3":
            employee_management() if ADMIN_LOGIN else login()
        elif option == "4":
            check_report() if ADMIN_LOGIN else login()
        elif option == "5":
            if not ADMIN_LOGIN:
                print("请先登录管理员账号！")
                login()
                if not ADMIN_LOGIN:
                    continue
            manage_password()
        elif option == "6":
            if not ADMIN_LOGIN:
                print("请先登录管理员账号！")
                login()
                if not ADMIN_LOGIN:
                    continue
            leave_management()
        elif option == "7":
            finish = True
        else:
            print("输入有误，请重试！")
    logger.info("系统退出")
    print("Bye Bye !")


def manage_password():
    """密码管理：修改当前登录的管理员密码"""
    print("\n========== 密码修改 ==========")
    username = input("请输入管理员账号：")
    old_pwd = input("请输入原密码：")
    new_pwd = input("请输入新密码：")
    confirm_pwd = input("请再次输入新密码：")

    if new_pwd != confirm_pwd:
        print("两次输入的新密码不一致！")
        return

    success, msg = hr.change_password(username, old_pwd, new_pwd)
    print(msg)
    if success:
        global ADMIN_LOGIN
        ADMIN_LOGIN = False   # 修改密码后需要重新登录
        print("请重新登录")

def leave_management():
    """请假管理菜单"""
    menu = """
+--------------------------------------------------+
|                   请假管理                       |
+--------------------------------------------------+
 ①登记请假  ②查看所有请假记录  ③删除请假记录  ④返回上级菜单
---------------------------------------------------"""
    while True:
        print(menu)
        opt = input("请输入菜单序号：")

        if opt == "1":
            # 显示员工列表
            print(hr.get_employee_report())
            emp_id = input("请输入员工编号：")
            if not emp_id.isdigit():
                print("编号错误")
                continue
            start_date = input("请假开始日期（YYYY-MM-DD）：")
            end_date = input("请假结束日期（YYYY-MM-DD）：")
            reason = input("请假原因：")
            success, msg = hr.add_leave(int(emp_id), start_date, end_date, reason)
            print(msg)

        elif opt == "2":
            print(hr.get_all_leave_records())

        elif opt == "3":
            print(hr.get_all_leave_records())
            rec_id = input("请输入要删除的请假记录ID：")
            if rec_id.isdigit():
                success, msg = hr.delete_leave(int(rec_id))
                print(msg)
            else:
                print("无效ID")

        elif opt == "4":
            return
        else:
            print("输入有误，请重试！")


if __name__ == "__main__":
    hr.load_emp_data()
    from util import io_tools as io
    io.load_leave_records()   # 加载请假记录
    print("""
***************************************************
*                MR智能视频打卡系统               *
***************************************************""")
    start()
