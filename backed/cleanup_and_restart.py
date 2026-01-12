"""清理所有后端进程并重新启动"""
import psutil
import time
import subprocess
import sys

def kill_backend_processes():
    """停止所有运行main.py的Python进程"""
    killed = []
    for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            cmdline = proc.info['cmdline']
            if cmdline and 'python' in proc.info['name'].lower():
                # 检查是否在运行main.py或restart_server.py
                if any('main.py' in str(arg) or 'restart_server.py' in str(arg) for arg in cmdline):
                    print(f"Killing process {proc.info['pid']}: {' '.join(cmdline)}")
                    proc.kill()
                    killed.append(proc.info['pid'])
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            pass

    if killed:
        print(f"\nKilled {len(killed)} processes: {killed}")
        time.sleep(2)  # 等待进程完全停止
    else:
        print("No backend processes found to kill")

    return killed

def check_port_8000():
    """检查8000端口是否被占用"""
    for conn in psutil.net_connections():
        if conn.laddr.port == 8000 and conn.status == 'LISTEN':
            return conn.pid
    return None

def start_backend():
    """启动后端服务器"""
    print("\nStarting backend server...")
    subprocess.Popen(
        [sys.executable, "main.py"],
        cwd=r"C:\人工智能答辩项目\ai-teacher-main\backed"
    )
    print("Backend server started!")

if __name__ == "__main__":
    print("=" * 50)
    print("Cleaning up backend processes...")
    print("=" * 50)

    # 停止所有后端进程
    kill_backend_processes()

    # 检查端口是否已释放
    pid = check_port_8000()
    if pid:
        print(f"\nWarning: Port 8000 still occupied by PID {pid}")
    else:
        print("\nPort 8000 is now free")

    # 启动新的后端服务器
    start_backend()

    print("\n" + "=" * 50)
    print("Done! Backend server is starting...")
    print("Please wait a few seconds for it to fully start")
    print("=" * 50)
