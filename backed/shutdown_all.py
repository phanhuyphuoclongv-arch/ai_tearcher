"""Terminate all AI teacher project processes"""
import subprocess
import sys

print("=" * 60)
print("Terminating all AI teacher project processes...")
print("=" * 60)

# Main process PID
main_pid = 236692

print(f"\nStopping main process PID {main_pid}...")
try:
    result = subprocess.run(
        ['taskkill', '/F', '/PID', str(main_pid)],
        capture_output=True,
        text=True,
        timeout=5
    )
    if result.returncode == 0:
        print(f"[OK] Successfully stopped PID {main_pid}")
    else:
        print(f"[SKIP] PID {main_pid} may already be stopped")
except Exception as e:
    print(f"[ERROR] Failed to stop PID {main_pid}: {e}")

# Check if port 8000 is still in use
print("\nChecking port 8000 status...")
try:
    result = subprocess.run(
        ['netstat', '-ano'],
        capture_output=True,
        text=True,
        timeout=5
    )
    lines = result.stdout.split('\n')
    port_8000_found = False

    for line in lines:
        if ':8000' in line and 'LISTENING' in line:
            port_8000_found = True
            parts = line.split()
            if len(parts) >= 5:
                pid = parts[-1]
                print(f"WARNING: Port 8000 still in use by PID {pid}")
                # Try to stop it
                try:
                    subprocess.run(['taskkill', '/F', '/PID', pid], timeout=5)
                    print(f"[OK] Stopped PID {pid}")
                except:
                    pass

    if not port_8000_found:
        print("[OK] Port 8000 is now free")
except Exception as e:
    print(f"[ERROR] Failed to check port: {e}")

print("\n" + "=" * 60)
print("All processes terminated")
print("=" * 60)
