"""
智能视频打卡系统 - PyQt5 图形界面
深色主题 + 圆角设计 + 功能集成
"""
import sys
import os
from datetime import datetime
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QStackedWidget, QTableWidget, QTableWidgetItem,
    QHeaderView, QMessageBox, QLineEdit, QTextEdit, QComboBox, QDateEdit,
    QFormLayout, QGroupBox, QScrollArea, QSplitter
)
from PyQt5.QtCore import Qt, QTimer, QDate, QSize
from PyQt5.QtGui import QFont, QIcon, QPalette, QColor, QLinearGradient, QBrush
from PyQt5.QtWidgets import QInputDialog

# 导入后端模块
from util import camera, public_tools as tool
from service import hr_service as hr
from entity import organizations as o

# 全局变量记录登录状态
ADMIN_LOGIN = False
CURRENT_USER = ""


class ModernButton(QPushButton):
    """自定义圆角按钮"""
    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self.setFixedHeight(45)
        self.setStyleSheet("""
            QPushButton {
                background-color: #2c3e50;
                color: white;
                border: none;
                border-radius: 10px;
                font-size: 14px;
                font-weight: bold;
                padding: 8px 20px;
            }
            QPushButton:hover {
                background-color: #3498db;
            }
            QPushButton:pressed {
                background-color: #2980b9;
            }
        """)


class LoginDialog(QWidget):
    """登录弹窗（内嵌在主界面中）"""
    def __init__(self, on_success, parent=None):
        super().__init__(parent)
        self.on_success = on_success
        self.setWindowTitle("管理员登录")
        self.setFixedSize(400, 300)
        self.setStyleSheet("""
            QWidget {
                background-color: #1e1e2f;
                color: white;
            }
            QLineEdit {
                padding: 10px;
                border-radius: 8px;
                border: 1px solid #444;
                background-color: #2a2a3b;
                color: white;
                font-size: 14px;
            }
            QLabel {
                font-size: 14px;
            }
        """)
        layout = QVBoxLayout()
        layout.setSpacing(20)
        layout.setContentsMargins(30, 30, 30, 30)

        title = QLabel("🔐 管理员登录")
        title.setFont(QFont("Microsoft YaHei", 16, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("用户名")
        layout.addWidget(self.username_input)

        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("密码")
        self.password_input.setEchoMode(QLineEdit.Password)
        layout.addWidget(self.password_input)

        btn_layout = QHBoxLayout()
        self.login_btn = ModernButton("登录")
        self.login_btn.clicked.connect(self.do_login)
        self.cancel_btn = ModernButton("取消")
        self.cancel_btn.clicked.connect(self.close)
        btn_layout.addWidget(self.login_btn)
        btn_layout.addWidget(self.cancel_btn)
        layout.addLayout(btn_layout)

        self.setLayout(layout)

    def do_login(self):
        username = self.username_input.text().strip()
        password = self.password_input.text().strip()
        if hr.valid_user(username, password):
            global ADMIN_LOGIN, CURRENT_USER
            ADMIN_LOGIN = True
            CURRENT_USER = username
            QMessageBox.information(self, "成功", f"欢迎，{username}！")
            self.close()
            self.on_success()
        else:
            QMessageBox.warning(self, "错误", "用户名或密码错误")


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("MR 智能视频打卡系统")
        self.setMinimumSize(1200, 700)
        self.setStyleSheet("""
            QMainWindow {
                background-color: #1e1e2f;
            }
            QLabel {
                color: white;
            }
            QTableWidget {
                background-color: #2a2a3b;
                alternate-background-color: #323246;
                color: white;
                gridline-color: #444;
                border-radius: 10px;
            }
            QHeaderView::section {
                background-color: #2c3e50;
                color: white;
                padding: 8px;
                border: none;
            }
            QLineEdit, QTextEdit, QComboBox, QDateEdit {
                background-color: #2a2a3b;
                color: white;
                border: 1px solid #444;
                border-radius: 8px;
                padding: 8px;
                font-size: 14px;
            }
            QGroupBox {
                color: white;
                border: 1px solid #444;
                border-radius: 10px;
                margin-top: 10px;
                font-size: 14px;
                font-weight: bold;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
            QScrollArea {
                border: none;
                background-color: transparent;
            }
        """)

        # 初始化数据加载
        hr.load_emp_data()
        try:
            from util import io_tools as io
            io.load_leave_records()
        except:
            pass

        self.setup_ui()
        self.check_admin_status()

    def setup_ui(self):
        # 主布局：侧边栏 + 内容区
        main_widget = QWidget()
        main_layout = QHBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # 侧边栏
        sidebar = QWidget()
        sidebar.setFixedWidth(250)
        sidebar.setStyleSheet("background-color: #2c3e50; border-radius: 0px;")
        sidebar_layout = QVBoxLayout()
        sidebar_layout.setSpacing(15)
        sidebar_layout.setContentsMargins(10, 30, 10, 30)

        # 系统标题
        title_label = QLabel("📸 智能打卡系统")
        title_label.setFont(QFont("Microsoft YaHei", 16, QFont.Bold))
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("color: #ecf0f1; padding-bottom: 20px;")
        sidebar_layout.addWidget(title_label)

        # 菜单按钮
        menu_buttons = []
        menu_items = [
            ("📅 打卡", "clock"),
            ("📋 查看记录", "records"),
            ("👥 员工管理", "employee"),
            ("📊 考勤报表", "report"),
            ("🔑 密码管理", "password"),
            ("📝 请假管理", "leave"),
            ("🚪 退出", "exit")
        ]
        for text, name in menu_items:
            btn = QPushButton(text)
            btn.setFixedHeight(50)
            btn.setStyleSheet("""
                QPushButton {
                    text-align: left;
                    padding-left: 20px;
                    background-color: transparent;
                    color: #ecf0f1;
                    border: none;
                    border-radius: 10px;
                    font-size: 14px;
                }
                QPushButton:hover {
                    background-color: #3498db;
                }
                QPushButton:pressed {
                    background-color: #2980b9;
                }
            """)
            btn.clicked.connect(lambda checked, n=name: self.switch_page(n))
            sidebar_layout.addWidget(btn)
            menu_buttons.append(btn)

        sidebar_layout.addStretch()
        sidebar.setLayout(sidebar_layout)

        # 内容区（堆叠窗口）
        self.stack = QStackedWidget()
        self.stack.setStyleSheet("background-color: #1e1e2f; border-radius: 15px; padding: 20px;")

        # 创建各个页面
        self.pages = {}
        self.pages["clock"] = self.create_clock_page()
        self.pages["records"] = self.create_records_page()
        self.pages["employee"] = self.create_employee_page()
        self.pages["report"] = self.create_report_page()
        self.pages["password"] = self.create_password_page()
        self.pages["leave"] = self.create_leave_page()
        self.pages["exit"] = self.create_exit_page()

        for name, page in self.pages.items():
            self.stack.addWidget(page)

        main_layout.addWidget(sidebar)
        main_layout.addWidget(self.stack, 1)
        main_widget.setLayout(main_layout)
        self.setCentralWidget(main_widget)

        # 登录状态标签
        self.status_label = QLabel("未登录")
        self.status_label.setStyleSheet("color: #e74c3c; padding: 5px;")
        sidebar_layout.addWidget(self.status_label)

    def check_admin_status(self):
        """检查登录状态，未登录时显示登录按钮"""
        if not ADMIN_LOGIN:
            login_btn = QPushButton("🔑 管理员登录")
            login_btn.setFixedHeight(40)
            login_btn.setStyleSheet("""
                QPushButton {
                    background-color: #e67e22;
                    color: white;
                    border-radius: 8px;
                }
                QPushButton:hover {
                    background-color: #f39c12;
                }
            """)
            login_btn.clicked.connect(self.show_login_dialog)
            # 添加到侧边栏底部
            self.sidebar_layout().insertWidget(self.sidebar_layout().count()-1, login_btn)
            self.login_btn = login_btn
        else:
            self.status_label.setText(f"已登录: {CURRENT_USER}")
            self.status_label.setStyleSheet("color: #2ecc71; padding: 5px;")

    def sidebar_layout(self):
        return self.centralWidget().layout().itemAt(0).widget().layout()

    def show_login_dialog(self):
        self.login_dialog = LoginDialog(self.on_login_success)
        self.login_dialog.show()

    def on_login_success(self):
        global ADMIN_LOGIN, CURRENT_USER
        ADMIN_LOGIN = True
        # 刷新侧边栏
        self.status_label.setText(f"已登录: {CURRENT_USER}")
        self.status_label.setStyleSheet("color: #2ecc71; padding: 5px;")
        if hasattr(self, 'login_btn'):
            self.login_btn.setVisible(False)

    def switch_page(self, page_name):
        if page_name == "exit":
            self.close()
        elif page_name in self.pages:
            # 检查是否需要管理员权限
            if page_name in ["employee", "report", "password", "leave"] and not ADMIN_LOGIN:
                QMessageBox.warning(self, "权限不足", "请先以管理员身份登录")
                self.show_login_dialog()
                return
            self.stack.setCurrentWidget(self.pages[page_name])
            # 刷新动态内容
            if page_name == "records":
                self.refresh_records_table()
            elif page_name == "employee":
                self.refresh_employee_table()
            elif page_name == "leave":
                self.refresh_leave_table()

    # -------------------- 各个功能页面的创建 --------------------
    def create_clock_page(self):
        page = QWidget()
        layout = QVBoxLayout()
        layout.setSpacing(30)
        layout.setAlignment(Qt.AlignCenter)

        title = QLabel("📸 人脸打卡")
        title.setFont(QFont("Microsoft YaHei", 20, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        desc = QLabel("点击下方按钮，面对摄像头进行人脸识别打卡")
        desc.setAlignment(Qt.AlignCenter)
        desc.setStyleSheet("color: #bdc3c7; font-size: 14px;")
        layout.addWidget(desc)

        self.clock_btn = ModernButton("开始打卡")
        self.clock_btn.setFixedSize(200, 50)
        self.clock_btn.clicked.connect(self.do_clock)
        layout.addWidget(self.clock_btn, alignment=Qt.AlignCenter)

        self.clock_result = QLabel("")
        self.clock_result.setAlignment(Qt.AlignCenter)
        self.clock_result.setFont(QFont("Microsoft YaHei", 14))
        layout.addWidget(self.clock_result)

        layout.addStretch()
        page.setLayout(layout)
        return page

    def do_clock(self):
        self.clock_btn.setEnabled(False)
        self.clock_result.setText("⏳ 正在识别，请面对摄像头...")
        QApplication.processEvents()
        name = camera.clock_in()
        if name:
            hr.add_lock_record(name)
            self.clock_result.setText(f"✅ 打卡成功！ 员工：{name}\n时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            QMessageBox.information(self, "打卡成功", f"{name} 打卡成功")
        else:
            self.clock_result.setText("❌ 打卡失败，未识别到人脸或识别超时")
            QMessageBox.warning(self, "打卡失败", "未识别到人脸，请重试")
        self.clock_btn.setEnabled(True)

    def create_records_page(self):
        page = QWidget()
        layout = QVBoxLayout()
        title = QLabel("📋 打卡记录")
        title.setFont(QFont("Microsoft YaHei", 18, QFont.Bold))
        layout.addWidget(title)

        # 员工列表和打卡记录切换
        self.records_table = QTableWidget()
        self.records_table.setAlternatingRowColors(True)
        self.records_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.records_table)

        refresh_btn = ModernButton("刷新")
        refresh_btn.clicked.connect(self.refresh_records_table)
        layout.addWidget(refresh_btn, alignment=Qt.AlignRight)

        page.setLayout(layout)
        return page

    def refresh_records_table(self):
        # 获取所有打卡记录
        records = []
        for name, times in o.LOCK_RECORD.items():
            for t in times:
                records.append((name, t))
        records.sort(key=lambda x: x[1], reverse=True)
        self.records_table.setRowCount(len(records))
        self.records_table.setColumnCount(2)
        self.records_table.setHorizontalHeaderLabels(["员工姓名", "打卡时间"])
        for i, (name, t) in enumerate(records):
            self.records_table.setItem(i, 0, QTableWidgetItem(name))
            self.records_table.setItem(i, 1, QTableWidgetItem(t))

    def create_employee_page(self):
        page = QWidget()
        layout = QVBoxLayout()
        title = QLabel("👥 员工管理")
        title.setFont(QFont("Microsoft YaHei", 18, QFont.Bold))
        layout.addWidget(title)

        # 操作按钮区
        btn_layout = QHBoxLayout()
        self.add_emp_btn = ModernButton("➕ 录入新员工")
        self.add_emp_btn.clicked.connect(self.show_add_employee_dialog)
        self.del_emp_btn = ModernButton("🗑️ 删除员工")
        self.del_emp_btn.clicked.connect(self.show_delete_employee_dialog)
        self.mod_emp_btn = ModernButton("✏️ 修改员工姓名")
        self.mod_emp_btn.clicked.connect(self.show_modify_employee_dialog)
        btn_layout.addWidget(self.add_emp_btn)
        btn_layout.addWidget(self.del_emp_btn)
        btn_layout.addWidget(self.mod_emp_btn)
        layout.addLayout(btn_layout)

        self.employee_table = QTableWidget()
        self.employee_table.setAlternatingRowColors(True)
        self.employee_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.employee_table)

        refresh_btn = ModernButton("刷新")
        refresh_btn.clicked.connect(self.refresh_employee_table)
        layout.addWidget(refresh_btn, alignment=Qt.AlignRight)

        page.setLayout(layout)
        self.refresh_employee_table()
        return page

    def refresh_employee_table(self):
        employees = o.EMPLOYEES
        self.employee_table.setRowCount(len(employees))
        self.employee_table.setColumnCount(3)
        self.employee_table.setHorizontalHeaderLabels(["ID", "姓名", "特征码"])
        for i, emp in enumerate(employees):
            self.employee_table.setItem(i, 0, QTableWidgetItem(str(emp.id)))
            self.employee_table.setItem(i, 1, QTableWidgetItem(emp.name))
            self.employee_table.setItem(i, 2, QTableWidgetItem(emp.code))

    def show_add_employee_dialog(self):
        name, ok = QInputDialog.getText(self, "录入新员工", "请输入员工姓名：")
        if ok and name.strip():
            code = hr.add_new_employee(name.strip())
            # 调用摄像头注册
            camera.register(code)
            self.refresh_employee_table()
            QMessageBox.information(self, "成功", f"员工 {name} 录入成功！特征码: {code}")
        elif ok:
            QMessageBox.warning(self, "错误", "姓名不能为空")

    def show_delete_employee_dialog(self):
        emp_id, ok = QInputDialog.getInt(self, "删除员工", "请输入员工ID：")
        if ok and emp_id > 0:
            if hr.check_id(emp_id):
                # 验证码验证
                verif = tool.randomNumber(4)
                code, ok = QInputDialog.getText(self, "验证", f"请输入验证码：{verif}")
                if ok and code == str(verif):
                    hr.remove_employee(emp_id)
                    self.refresh_employee_table()
                    QMessageBox.information(self, "成功", f"员工 {emp_id} 已删除")
                else:
                    QMessageBox.warning(self, "错误", "验证码错误")
            else:
                QMessageBox.warning(self, "错误", "员工ID不存在")

    def show_modify_employee_dialog(self):
        emp_id, ok = QInputDialog.getInt(self, "修改员工姓名", "请输入员工ID：")
        if ok and emp_id > 0:
            if hr.check_id(emp_id):
                new_name, ok = QInputDialog.getText(self, "修改姓名", "请输入新的员工姓名：")
                if ok and new_name.strip():
                    hr.update_employee_name(emp_id, new_name.strip())
                    self.refresh_employee_table()
                    QMessageBox.information(self, "成功", f"员工 {emp_id} 姓名已修改为 {new_name}")
                elif ok:
                    QMessageBox.warning(self, "错误", "姓名不能为空")
            else:
                QMessageBox.warning(self, "错误", "员工ID不存在")

    def create_report_page(self):
        page = QWidget()
        layout = QVBoxLayout()
        title = QLabel("📊 考勤报表")
        title.setFont(QFont("Microsoft YaHei", 18, QFont.Bold))
        layout.addWidget(title)

        form_layout = QFormLayout()
        self.report_type = QComboBox()
        self.report_type.addItems(["日报", "月报"])
        form_layout.addRow("报表类型:", self.report_type)

        self.report_date = QDateEdit()
        self.report_date.setDate(QDate.currentDate())
        self.report_date.setCalendarPopup(True)
        form_layout.addRow("日期:", self.report_date)

        generate_btn = ModernButton("生成报表")
        generate_btn.clicked.connect(self.generate_report)
        layout.addLayout(form_layout)
        layout.addWidget(generate_btn)

        self.report_output = QTextEdit()
        self.report_output.setReadOnly(True)
        layout.addWidget(self.report_output)

        page.setLayout(layout)
        return page

    def generate_report(self):
        if self.report_type.currentText() == "日报":
            date_str = self.report_date.date().toString("yyyy-MM-dd")
            # 调用现有日报函数，它会打印，我们需要捕获输出
            # 简单起见，重定向标准输出或调用 get_day_report 内部逻辑
            # 这里直接调用 hr.get_day_report，它会打印到控制台，我们用 QTextEdit 显示替代
            # 临时重定向输出
            import io
            old_stdout = sys.stdout
            sys.stdout = io.StringIO()
            hr.get_day_report(date_str)
            output = sys.stdout.getvalue()
            sys.stdout = old_stdout
            self.report_output.setText(output)
        else:
            date_str = self.report_date.date().toString("yyyy-MM")
            import io
            old_stdout = sys.stdout
            sys.stdout = io.StringIO()
            hr.get_month_report(date_str)
            output = sys.stdout.getvalue()
            sys.stdout = old_stdout
            self.report_output.setText(output)

    def create_password_page(self):
        page = QWidget()
        layout = QVBoxLayout()
        title = QLabel("🔑 修改密码")
        title.setFont(QFont("Microsoft YaHei", 18, QFont.Bold))
        layout.addWidget(title)

        form = QFormLayout()
        self.old_pwd = QLineEdit()
        self.old_pwd.setEchoMode(QLineEdit.Password)
        self.new_pwd = QLineEdit()
        self.new_pwd.setEchoMode(QLineEdit.Password)
        self.confirm_pwd = QLineEdit()
        self.confirm_pwd.setEchoMode(QLineEdit.Password)
        form.addRow("原密码:", self.old_pwd)
        form.addRow("新密码:", self.new_pwd)
        form.addRow("确认新密码:", self.confirm_pwd)
        layout.addLayout(form)

        change_btn = ModernButton("修改密码")
        change_btn.clicked.connect(self.do_change_password)
        layout.addWidget(change_btn, alignment=Qt.AlignCenter)
        layout.addStretch()
        page.setLayout(layout)
        return page

    def do_change_password(self):
        username = CURRENT_USER
        old = self.old_pwd.text()
        new = self.new_pwd.text()
        confirm = self.confirm_pwd.text()
        if new != confirm:
            QMessageBox.warning(self, "错误", "两次输入的新密码不一致")
            return
        success, msg = hr.change_password(username, old, new)
        if success:
            QMessageBox.information(self, "成功", msg)
            self.old_pwd.clear()
            self.new_pwd.clear()
            self.confirm_pwd.clear()
        else:
            QMessageBox.warning(self, "失败", msg)

    def create_leave_page(self):
        page = QWidget()
        layout = QVBoxLayout()
        title = QLabel("📝 请假管理")
        title.setFont(QFont("Microsoft YaHei", 18, QFont.Bold))
        layout.addWidget(title)

        btn_layout = QHBoxLayout()
        self.add_leave_btn = ModernButton("➕ 登记请假")
        self.add_leave_btn.clicked.connect(self.show_add_leave_dialog)
        self.del_leave_btn = ModernButton("🗑️ 删除请假记录")
        self.del_leave_btn.clicked.connect(self.show_delete_leave_dialog)
        btn_layout.addWidget(self.add_leave_btn)
        btn_layout.addWidget(self.del_leave_btn)
        layout.addLayout(btn_layout)

        self.leave_table = QTableWidget()
        self.leave_table.setAlternatingRowColors(True)
        self.leave_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.leave_table)

        refresh_btn = ModernButton("刷新")
        refresh_btn.clicked.connect(self.refresh_leave_table)
        layout.addWidget(refresh_btn, alignment=Qt.AlignRight)

        page.setLayout(layout)
        self.refresh_leave_table()
        return page

    def refresh_leave_table(self):
        records = o.LEAVE_RECORDS
        self.leave_table.setRowCount(len(records))
        self.leave_table.setColumnCount(6)
        self.leave_table.setHorizontalHeaderLabels(["ID", "员工ID", "姓名", "开始日期", "结束日期", "原因"])
        for i, rec in enumerate(records):
            self.leave_table.setItem(i, 0, QTableWidgetItem(str(rec.id)))
            self.leave_table.setItem(i, 1, QTableWidgetItem(str(rec.emp_id)))
            self.leave_table.setItem(i, 2, QTableWidgetItem(rec.emp_name))
            self.leave_table.setItem(i, 3, QTableWidgetItem(rec.start_date))
            self.leave_table.setItem(i, 4, QTableWidgetItem(rec.end_date))
            self.leave_table.setItem(i, 5, QTableWidgetItem(rec.reason))

    def show_add_leave_dialog(self):
        from PyQt5.QtWidgets import QInputDialog
        emp_id, ok = QInputDialog.getInt(self, "登记请假", "请输入员工ID：")
        if not ok:
            return
        # 检查员工是否存在
        emp = None
        for e in o.EMPLOYEES:
            if str(e.id) == str(emp_id):
                emp = e
                break
        if not emp:
            QMessageBox.warning(self, "错误", "员工ID不存在")
            return
        start_date = QDateEdit()
        end_date = QDateEdit()
        # 简单起见，用文本输入
        start_str, ok = QInputDialog.getText(self, "请假开始日期", "开始日期 (YYYY-MM-DD):")
        if not ok:
            return
        end_str, ok = QInputDialog.getText(self, "请假结束日期", "结束日期 (YYYY-MM-DD):")
        if not ok:
            return
        reason, ok = QInputDialog.getText(self, "请假原因", "原因：")
        if not ok:
            return
        success, msg = hr.add_leave(emp_id, start_str, end_str, reason)
        if success:
            self.refresh_leave_table()
            QMessageBox.information(self, "成功", msg)
        else:
            QMessageBox.warning(self, "错误", msg)

    def show_delete_leave_dialog(self):
        rec_id, ok = QInputDialog.getInt(self, "删除请假记录", "请输入请假记录ID：")
        if ok:
            success, msg = hr.delete_leave(rec_id)
            if success:
                self.refresh_leave_table()
                QMessageBox.information(self, "成功", msg)
            else:
                QMessageBox.warning(self, "错误", msg)

    def create_exit_page(self):
        page = QWidget()
        layout = QVBoxLayout()
        layout.addStretch()
        label = QLabel("👋 感谢使用智能打卡系统")
        label.setFont(QFont("Microsoft YaHei", 18))
        label.setAlignment(Qt.AlignCenter)
        layout.addWidget(label)
        layout.addStretch()
        page.setLayout(layout)
        return page


if __name__ == "__main__":
    app = QApplication(sys.argv)
    # 设置全局样式
    app.setStyle("Fusion")
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())