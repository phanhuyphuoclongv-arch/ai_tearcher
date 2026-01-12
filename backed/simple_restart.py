"""简单的进程清理脚本"""
import os
import signal
import time
import subprocess
import sys

# 已知的冲突进程ID
pids = [118496, 22888]

print("Stopping conflicting backend processes...")
for pid in pids:
    try:
        os.kill(pid, signal.SIGTERM)
        print(f"  Killed PID {pid}")
    except Exception as e:
        print(f"  PID {pid}: {e}")

print("\nWaiting 3 seconds for processes to stop...")
time.sleep(3)

print("\nStarting clean backend server...")
subprocess.Popen(
    [sys.executable, "main.py"],
    cwd=r"C:\人工智能答辩项目\ai-teacher-main\backed"
)

print("\nBackend server started!")
print("Please wait 5 seconds for it to fully initialize...")
