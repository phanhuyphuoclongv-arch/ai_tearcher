"""Final cleanup script - ASCII only"""
import subprocess
import sys
import time

# All known conflicting PIDs
pids = [196204, 202336, 118496, 22888]

print("=" * 60)
print("Stopping all backend processes...")
print("=" * 60)

killed = 0
for pid in pids:
    try:
        result = subprocess.run(
            ['taskkill', '/F', '/PID', str(pid)],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            print(f"[OK] Killed PID {pid}")
            killed += 1
        else:
            print(f"[SKIP] PID {pid} not found or already stopped")
    except Exception as e:
        print(f"[ERROR] PID {pid}: {e}")

print(f"\nStopped {killed} processes")
print("\nWaiting 5 seconds for cleanup...")
time.sleep(5)

print("\n" + "=" * 60)
print("Starting new backend server...")
print("=" * 60)

subprocess.Popen(
    [sys.executable, "main.py"],
    cwd=r"C:\人工智能答辩项目\ai-teacher-main\backed"
)

print("\n[OK] Backend server started!")
print("\nWait 10 seconds for server to initialize...")
print("\nTest accounts:")
print("  Admin: admin@aiteacher.com / admin123")
print("  Teacher: teacher@aiteacher.com / teacher123")
print("  Student: student@aiteacher.com / student123")
print("\n" + "=" * 60)
