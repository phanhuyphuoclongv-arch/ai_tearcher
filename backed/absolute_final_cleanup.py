"""Final solution - Kill all backend processes and start clean"""
import subprocess
import sys
import time

# All 5 conflicting PIDs
all_pids = [118496, 196204, 202336, 22888, 160904]

print("=" * 60)
print("FINAL CLEANUP - Stopping ALL backend processes")
print("=" * 60)

killed = 0
for pid in all_pids:
    try:
        # Use subprocess.call to avoid shell interpretation issues
        result = subprocess.call(['taskkill', '/F', '/PID', str(pid)],
                                stderr=subprocess.DEVNULL,
                                stdout=subprocess.DEVNULL)
        if result == 0:
            print(f"[OK] Stopped PID {pid}")
            killed += 1
        else:
            print(f"[SKIP] PID {pid} not running")
    except Exception as e:
        print(f"[ERROR] PID {pid}: {e}")

print(f"\nStopped {killed} processes")
print("Waiting 8 seconds for complete cleanup...")
time.sleep(8)

# Verify port is free
print("\nVerifying port 8000 is free...")
try:
    result = subprocess.run(['netstat', '-ano'],
                          capture_output=True,
                          text=True,
                          timeout=5)
    port_users = [line for line in result.stdout.split('\n')
                  if ':8000' in line and 'LISTENING' in line]

    if port_users:
        print(f"WARNING: Port still in use by {len(port_users)} processes")
        for line in port_users[:3]:
            print(f"  {line.strip()}")
    else:
        print("[OK] Port 8000 is FREE")
except:
    print("[SKIP] Could not verify port status")

print("\n" + "=" * 60)
print("Starting NEW backend server...")
print("=" * 60)

# Start backend in a new process
subprocess.Popen(
    [sys.executable, "main.py"],
    cwd=r"C:\人工智能答辩项目\ai-teacher-main\backed"
)

print("\n[OK] Backend server started!")
print("\nWait 10 seconds for initialization...")
print("\n" + "=" * 60)
print("TEST ACCOUNTS:")
print("=" * 60)
print("  Admin:   admin@aiteacher.com / admin123")
print("  Teacher: teacher@aiteacher.com / teacher123")
print("  Student: student@aiteacher.com / student123")
print("\n" + "=" * 60)
print("Please refresh your browser and try logging in!")
print("=" * 60)
