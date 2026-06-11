"""
监控看板服务
提供 Web 界面展示系统运行状态、打卡统计、员工信息等
"""
import sys
import os

# 添加项目根目录到路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from flask import Flask, render_template_string, jsonify
from entity import organizations as o
from util import io_tools as io
from service import hr_service as hr
from datetime import datetime, timedelta
import json
import glob

app = Flask(__name__)

# HTML 模板（使用 Bootstrap 简易风格）
HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>智能打卡系统监控看板</title>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0-alpha1/dist/css/bootstrap.min.css" rel="stylesheet">
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        body { padding: 20px; background-color: #f8f9fa; }
        .card { margin-bottom: 20px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
        .stat-number { font-size: 2rem; font-weight: bold; color: #0d6efd; }
    </style>
</head>
<body>
    <div class="container">
        <h1 class="mb-4">📊 智能视频打卡系统 - 监控看板</h1>

        <div class="row">
            <div class="col-md-3">
                <div class="card text-center">
                    <div class="card-body">
                        <h5 class="card-title">员工总数</h5>
                        <div class="stat-number">{{ stats.total_employees }}</div>
                    </div>
                </div>
            </div>
            <div class="col-md-3">
                <div class="card text-center">
                    <div class="card-body">
                        <h5 class="card-title">今日打卡人数</h5>
                        <div class="stat-number">{{ stats.today_clocked }}</div>
                    </div>
                </div>
            </div>
            <div class="col-md-3">
                <div class="card text-center">
                    <div class="card-body">
                        <h5 class="card-title">本月总打卡次数</h5>
                        <div class="stat-number">{{ stats.month_total_clocks }}</div>
                    </div>
                </div>
            </div>
            <div class="col-md-3">
                <div class="card text-center">
                    <div class="card-body">
                        <h5 class="card-title">活跃员工数</h5>
                        <div class="stat-number">{{ stats.active_employees }}</div>
                    </div>
                </div>
            </div>
        </div>

        <div class="row">
            <div class="col-md-6">
                <div class="card">
                    <div class="card-header">今日打卡趋势（最近7天）</div>
                    <div class="card-body">
                        <canvas id="dailyChart"></canvas>
                    </div>
                </div>
            </div>
            <div class="col-md-6">
                <div class="card">
                    <div class="card-header">系统日志（最近10条错误/警告）</div>
                    <div class="card-body" style="max-height: 300px; overflow-y: auto;">
                        <ul class="list-group">
                            {% for log in recent_logs %}
                            <li class="list-group-item list-group-item-{{ log.level_class }}">{{ log.time }} - {{ log.message }}</li>
                            {% endfor %}
                        </ul>
                    </div>
                </div>
            </div>
        </div>

        <div class="row">
            <div class="col-md-12">
                <div class="card">
                    <div class="card-header">最近打卡记录</div>
                    <div class="card-body">
                        <table class="table table-sm">
                            <thead>
                                <tr><th>姓名</th><th>打卡时间</th></tr>
                            </thead>
                            <tbody>
                                {% for record in recent_records %}
                                <tr><td>{{ record.name }}</td><td>{{ record.time }}</td></tr>
                                {% endfor %}
                            </tbody>
                        </table>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <script>
        // 绘制近7天打卡趋势图
        const ctx = document.getElementById('dailyChart').getContext('2d');
        new Chart(ctx, {
            type: 'line',
            data: {
                labels: {{ chart_labels|tojson }},
                datasets: [{
                    label: '打卡人数',
                    data: {{ chart_data|tojson }},
                    borderColor: 'rgb(13, 110, 253)',
                    fill: false
                }]
            }
        });
    </script>
</body>
</html>
"""


def get_stats():
    """获取统计指标"""
    total_employees = len(o.EMPLOYEES)
    today = datetime.now().strftime("%Y-%m-%d")
    today_clocked = 0
    month_total_clocks = 0
    active_employees = set()

    # 统计打卡数据
    for name, records in o.LOCK_RECORD.items():
        month_total_clocks += len(records)
        for r in records:
            if r.startswith(today):
                today_clocked += 1
            # 活跃员工：近30天有打卡
            if datetime.now() - datetime.strptime(r, "%Y-%m-%d %H:%M:%S") < timedelta(days=30):
                active_employees.add(name)

    return {
        "total_employees": total_employees,
        "today_clocked": today_clocked,
        "month_total_clocks": month_total_clocks,
        "active_employees": len(active_employees)
    }


def get_recent_logs(limit=10):
    """从日志文件中读取最近的错误和警告"""
    log_file = os.path.join("logs", "system.log")
    logs = []
    if os.path.exists(log_file):
        with open(log_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        for line in lines[-limit * 3:]:  # 多读一些以防过滤后不足
            if "ERROR" in line or "WARNING" in line:
                # 解析时间、内容
                parts = line.split(" - ", 3)
                if len(parts) >= 4:
                    time_str = parts[0]
                    msg = parts[3].strip()
                    level_class = "danger" if "ERROR" in line else "warning"
                    logs.append({"time": time_str, "message": msg, "level_class": level_class})
                    if len(logs) >= limit:
                        break
    return logs


def get_recent_records(limit=10):
    """获取最近打卡记录"""
    all_records = []
    for name, times in o.LOCK_RECORD.items():
        for t in times:
            all_records.append({"name": name, "time": t})
    all_records.sort(key=lambda x: x["time"], reverse=True)
    return all_records[:limit]


def get_last_7days_trend():
    """过去7天每日打卡人数"""
    trend = []
    labels = []
    for i in range(6, -1, -1):
        date = (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
        labels.append(date)
        count = 0
        for name, records in o.LOCK_RECORD.items():
            for r in records:
                if r.startswith(date):
                    count += 1
                    break  # 每人每天只计一次
        trend.append(count)
    return labels, trend


@app.route('/')
def dashboard():
    stats = get_stats()
    recent_logs = get_recent_logs()
    recent_records = get_recent_records()
    chart_labels, chart_data = get_last_7days_trend()
    return render_template_string(HTML_TEMPLATE,
                                  stats=stats,
                                  recent_logs=recent_logs,
                                  recent_records=recent_records,
                                  chart_labels=chart_labels,
                                  chart_data=chart_data)


@app.route('/api/stats')
def api_stats():
    return jsonify(get_stats())


def run():
    # 加载数据（需要先初始化）
    hr.load_emp_data()
    io.load_leave_records()
    app.run(host='0.0.0.0', port=5000, debug=False)


if __name__ == '__main__':
    run()