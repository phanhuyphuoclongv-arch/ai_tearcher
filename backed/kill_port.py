import os

# Kill all processes on port 8000
pids = [161696, 112664, 51040]
for pid in pids:
    try:
        os.system(f'taskkill /F /PID {pid}')
        print(f"Killed PID {pid}")
    except Exception as e:
        print(f"Error killing {pid}: {e}")

print("Done killing processes")
