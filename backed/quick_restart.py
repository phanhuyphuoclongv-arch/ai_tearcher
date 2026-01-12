"""Quick restart script - kill all Python and start fresh"""
import subprocess
import time
import os

print("=" * 60)
print("Killing all Python processes...")
print("=" * 60)

# Kill all python.exe processes
subprocess.run(['taskkill', '/F', '/IM', 'python.exe'],
               capture_output=True)

print("Waiting 3 seconds for processes to terminate...")
time.sleep(3)

print("\n" + "=" * 60)
print("Starting fresh backend server...")
print("=" * 60)

# Start server in current console
os.chdir(os.path.dirname(os.path.abspath(__file__)))
subprocess.run(['python', 'main.py'])
