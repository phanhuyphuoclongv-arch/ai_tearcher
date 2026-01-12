"""Kill all Python processes running main.py"""
import psutil
import sys

killed = []
for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
    try:
        if proc.info['name'] == 'python.exe' and proc.info['cmdline']:
            cmdline = ' '.join(proc.info['cmdline'])
            if 'main.py' in cmdline:
                print(f"Killing PID {proc.info['pid']}: {cmdline}")
                proc.kill()
                killed.append(proc.info['pid'])
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        pass

if killed:
    print(f"\nKilled {len(killed)} processes: {killed}")
else:
    print("No main.py processes found")
