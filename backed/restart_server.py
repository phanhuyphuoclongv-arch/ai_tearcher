import os
import signal
import subprocess
import time

# 停止旧进程
try:
    os.kill(22888, signal.SIGTERM)
    print("已停止旧的后端进程")
    time.sleep(2)
except:
    print("无法停止进程，可能已经停止")

# 启动新进程
print("正在启动后端服务器...")
subprocess.Popen(["python", "main.py"], cwd=r"C:\人工智能答辩项目\ai-teacher-main\backed")
print("后端服务器已启动")
