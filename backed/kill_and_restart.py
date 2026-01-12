"""
Kill all Python processes running main.py and restart the server
"""
import os
import signal
import subprocess
import time
import sys

def kill_main_py_processes():
    """Kill all Python processes running main.py"""
    try:
        # Find all Python processes running main.py
        result = subprocess.run(
            ['wmic', 'process', 'where', 'name="python.exe"', 'get', 'processid,commandline'],
            capture_output=True,
            text=True
        )

        lines = result.stdout.strip().split('\n')
        killed_count = 0

        for line in lines:
            if 'main.py' in line:
                # Extract PID from the line
                parts = line.strip().split()
                if parts:
                    try:
                        pid = int(parts[-1])
                        print(f"Killing process {pid}: {line[:80]}...")
                        subprocess.run(['taskkill', '/F', '/PID', str(pid)],
                                     capture_output=True)
                        killed_count += 1
                    except (ValueError, IndexError):
                        continue

        print(f"\nKilled {killed_count} backend processes")
        time.sleep(2)
        return killed_count

    except Exception as e:
        print(f"Error killing processes: {e}")
        return 0

def start_server():
    """Start the backend server"""
    print("\nStarting fresh backend server...")
    os.system('start cmd /k python main.py')
    print("Backend server started in new window")

if __name__ == "__main__":
    print("=" * 60)
    print("Restarting Backend Server")
    print("=" * 60)

    killed = kill_main_py_processes()

    if killed > 0:
        print("\nWaiting for ports to be released...")
        time.sleep(3)

    start_server()

    print("\n" + "=" * 60)
    print("Server restart complete!")
    print("Please wait 5-10 seconds for the server to fully start")
    print("=" * 60)
