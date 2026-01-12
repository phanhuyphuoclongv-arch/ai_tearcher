"""
Force restart backend server - kill all Python processes on port 8000
"""
import subprocess
import time
import os

def kill_processes_on_port(port=8000):
    """Kill all processes listening on the specified port"""
    try:
        # Find processes on port 8000
        result = subprocess.run(
            ['netstat', '-ano'],
            capture_output=True,
            text=True
        )

        pids = set()
        for line in result.stdout.split('\n'):
            if f':{port}' in line and 'LISTENING' in line:
                parts = line.split()
                if parts:
                    pid = parts[-1]
                    if pid.isdigit():
                        pids.add(pid)

        print(f"Found {len(pids)} processes on port {port}: {pids}")

        # Kill each process
        for pid in pids:
            try:
                subprocess.run(['taskkill', '/F', '/PID', pid],
                             capture_output=True)
                print(f"Killed process {pid}")
            except Exception as e:
                print(f"Failed to kill {pid}: {e}")

        return len(pids)
    except Exception as e:
        print(f"Error: {e}")
        return 0

if __name__ == "__main__":
    print("=" * 60)
    print("Force Restarting Backend Server")
    print("=" * 60)

    killed = kill_processes_on_port(8000)

    if killed > 0:
        print(f"\nKilled {killed} processes. Waiting 3 seconds...")
        time.sleep(3)

    print("\nStarting fresh backend server...")
    subprocess.Popen(['python', 'main.py'],
                     creationflags=subprocess.CREATE_NEW_CONSOLE)

    print("\n" + "=" * 60)
    print("Server restart initiated!")
    print("Wait 10 seconds for server to start, then test the endpoint")
    print("=" * 60)
