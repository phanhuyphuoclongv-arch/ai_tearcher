"""停止所有后端进程"""
import os
import signal

pids = [118496, 22888, 27576]

for pid in pids:
    try:
        os.kill(pid, signal.SIGTERM)
        print(f"Killed process {pid}")
    except Exception as e:
        print(f"Failed to kill {pid}: {e}")
