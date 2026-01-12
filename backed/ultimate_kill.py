"""终极进程清理脚本 - 停止所有Python后端进程"""
import subprocess
import sys
import time

def kill_all_python_backends():
    """查找并停止所有运行main.py的Python进程"""
    print("=" * 60)
    print("查找所有Python后端进程...")
    print("=" * 60)

    # 已知的PID列表
    known_pids = [196204, 202336, 118496, 22888]

    killed_count = 0
    for pid in known_pids:
        try:
            result = subprocess.run(
                ['taskkill', '/F', '/PID', str(pid)],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                print(f"✓ 成功停止进程 PID {pid}")
                killed_count += 1
            else:
                print(f"✗ 进程 PID {pid} 可能已经停止")
        except Exception as e:
            print(f"✗ 停止 PID {pid} 时出错: {e}")

    print(f"\n已停止 {killed_count} 个进程")
    print("\n等待5秒确保所有进程完全停止...")
    time.sleep(5)

    return killed_count

def check_port_8000():
    """检查8000端口是否仍被占用"""
    try:
        result = subprocess.run(
            ['netstat', '-ano'],
            capture_output=True,
            text=True,
            timeout=5
        )

        lines = result.stdout.split('\n')
        port_8000_processes = []

        for line in lines:
            if ':8000' in line and 'LISTENING' in line:
                parts = line.split()
                if len(parts) >= 5:
                    pid = parts[-1]
                    port_8000_processes.append(pid)

        return port_8000_processes
    except Exception as e:
        print(f"检查端口时出错: {e}")
        return []

def start_backend():
    """启动新的后端服务器"""
    print("\n" + "=" * 60)
    print("启动新的后端服务器...")
    print("=" * 60)

    subprocess.Popen(
        [sys.executable, "main.py"],
        cwd=r"C:\人工智能答辩项目\ai-teacher-main\backed",
        creationflags=subprocess.CREATE_NEW_CONSOLE
    )

    print("✓ 后端服务器已启动（新窗口）")
    print("\n请等待5-10秒让服务器完全启动...")

if __name__ == "__main__":
    # 步骤1: 停止所有已知进程
    killed = kill_all_python_backends()

    # 步骤2: 检查端口是否已释放
    remaining = check_port_8000()
    if remaining:
        print(f"\n警告: 端口8000仍被以下进程占用: {remaining}")
        print("尝试再次停止这些进程...")
        for pid in remaining:
            try:
                subprocess.run(['taskkill', '/F', '/PID', pid], timeout=5)
                print(f"✓ 停止了 PID {pid}")
            except:
                pass
        time.sleep(3)
    else:
        print("\n✓ 端口8000已释放")

    # 步骤3: 启动新的后端服务器
    start_backend()

    print("\n" + "=" * 60)
    print("完成！")
    print("=" * 60)
    print("\n测试账号:")
    print("1. 管理员: admin@aiteacher.com / admin123")
    print("2. 教师: teacher@aiteacher.com / teacher123")
    print("3. 学生: student@aiteacher.com / student123")
    print("\n请在浏览器中刷新页面并尝试登录")
