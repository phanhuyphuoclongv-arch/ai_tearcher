"""强制停止所有后端进程"""
import subprocess
import sys

pids = [118496, 22888, 202336]

print("Forcefully stopping all backend processes...")
for pid in pids:
    try:
        # 使用 subprocess 调用 Windows taskkill 命令
        result = subprocess.run(
            ['taskkill', '/F', '/PID', str(pid)],
            capture_output=True,
            text=True
        )
        if result.returncode == 0:
            print(f"  Successfully killed PID {pid}")
        else:
            print(f"  Failed to kill PID {pid}: {result.stderr.strip()}")
    except Exception as e:
        print(f"  Error killing PID {pid}: {e}")

print("\nAll processes stopped. Starting clean backend server...")
import time
time.sleep(2)

# 启动新的后端服务器
subprocess.Popen(
    [sys.executable, "main.py"],
    cwd=r"C:\人工智能答辩项目\ai-teacher-main\backed"
)

print("Backend server started!")
print("\nTest accounts:")
print("1. Admin: admin@aiteacher.com / admin123")
print("2. Teacher: teacher@aiteacher.com / teacher123")
print("3. Student: student@aiteacher.com / student123")
