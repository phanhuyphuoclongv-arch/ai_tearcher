"""
彻底重启后端服务器 - 清理所有Python进程并启动新服务器
"""
import subprocess
import time
import sys
import os

def kill_all_python():
    """强制结束所有Python进程"""
    print("=" * 60)
    print("正在停止所有Python进程...")
    print("=" * 60)

    try:
        # 强制结束所有python.exe进程
        result = subprocess.run(
            ['taskkill', '/F', '/IM', 'python.exe'],
            capture_output=True,
            text=True
        )
        print(result.stdout)
        if result.returncode == 0:
            print("✓ 成功停止所有Python进程")
        else:
            print("⚠ 没有找到运行中的Python进程")

        # 等待进程完全结束
        time.sleep(3)

    except Exception as e:
        print(f"✗ 错误: {e}")
        return False

    return True

def check_port_8000():
    """检查8000端口是否被占用"""
    try:
        result = subprocess.run(
            ['netstat', '-ano'],
            capture_output=True,
            text=True
        )

        for line in result.stdout.split('\n'):
            if ':8000' in line and 'LISTENING' in line:
                return True
        return False
    except:
        return False

def start_server():
    """启动新的后端服务器"""
    print("\n" + "=" * 60)
    print("正在启动新的后端服务器...")
    print("=" * 60)

    try:
        # 在新窗口中启动服务器
        subprocess.Popen(
            ['python', 'main.py'],
            creationflags=subprocess.CREATE_NEW_CONSOLE,
            cwd=os.path.dirname(os.path.abspath(__file__))
        )

        print("✓ 后端服务器已在新窗口中启动")
        print("\n请等待10-15秒让服务器完全启动...")
        print("你会看到一个新的命令行窗口打开")

        return True

    except Exception as e:
        print(f"✗ 启动失败: {e}")
        return False

def main():
    print("\n" + "=" * 60)
    print("AI助教后端服务器 - 彻底重启工具")
    print("=" * 60)
    print()

    # 步骤1: 停止所有Python进程
    if not kill_all_python():
        print("\n⚠ 警告: 停止进程时出现问题，但继续尝试启动...")

    # 步骤2: 等待端口释放
    print("\n等待端口8000释放...")
    time.sleep(2)

    if check_port_8000():
        print("⚠ 警告: 端口8000仍被占用，但继续尝试启动...")
    else:
        print("✓ 端口8000已释放")

    # 步骤3: 启动新服务器
    if start_server():
        print("\n" + "=" * 60)
        print("重启完成！")
        print("=" * 60)
        print("\n下一步操作:")
        print("1. 等待10-15秒让服务器完全启动")
        print("2. 在新窗口中看到 'Application startup complete' 消息")
        print("3. 刷新浏览器页面")
        print("4. 测试概念地图和角色扮演功能")
        print("\n" + "=" * 60)
    else:
        print("\n✗ 重启失败，请手动启动服务器:")
        print("   cd C:\\人工智能答辩项目\\ai-teacher-main\\backed")
        print("   python main.py")

if __name__ == "__main__":
    main()
    input("\n按回车键退出...")
