import os
import sys
import subprocess
import shutil

def build():
    """使用 Nuitka 打包项目为单文件 EXE"""
    
    print("=" * 70)
    print("PsPro - Nuitka 打包工具")
    print("=" * 70)
    
    # 使用当前环境的 Python
    python_exe = sys.executable
    print(f"Python 路径: {python_exe}")
    print(f"工作目录: {os.getcwd()}")
    
    # 清理旧的构建文件
    print("\n清理旧文件...")
    for folder in ["dist", "build"]:
        if os.path.exists(folder):
            try:
                shutil.rmtree(folder, ignore_errors=True)
                print(f"  ✓ 已删除 {folder}/")
            except Exception as e:
                print(f"  ⚠ 删除 {folder}/ 失败: {e}")
    
    # 检查必要的资源文件
    print("\n检查资源文件...")
    required_resources = [
        ("jsx", "目录"),
        ("ui/assets", "目录"),
        ("ui/resources", "目录"),
        ("icon.ico", "文件")
    ]
    
    all_exist = True
    for resource, res_type in required_resources:
        if os.path.exists(resource):
            print(f"  ✓ {resource} ({res_type})")
        else:
            print(f"  ✗ {resource} ({res_type}) - 缺失")
            all_exist = False
    
    if not all_exist:
        print("\n⚠ 警告: 部分资源文件缺失，打包可能不完整")
        response = input("是否继续? (y/n): ")
        if response.lower() != 'y':
            print("打包已取消")
            return
    
    # Nuitka 打包命令
    print("\n" + "=" * 70)
    print("开始 Nuitka 编译...")
    print("=" * 70)
    
    cmd = [
        python_exe, "-m", "nuitka",
        "--standalone",              # 独立模式
        "--onefile",                 # 单文件
        "--enable-plugin=pyside6",   # PySide6 插件
        "--windows-disable-console", # 无控制台窗口
        "--windows-icon-from-ico=icon.ico",  # 图标
        
        # 包含数据文件
        "--include-data-dir=jsx=jsx",
        "--include-data-files=ui/*.svg=ui/",
        "--include-data-dir=ui/assets=ui/assets",
        "--include-data-dir=ui/resources=ui/resources",
        
        # 包含依赖包
        "--include-package=win32com",
        
        # 优化选项
        "--lto=yes",                 # 链接时优化
        "--assume-yes-for-downloads", # 自动下载依赖
        "--show-progress",           # 显示进度
        "--output-dir=dist",         # 输出目录
        "--output-filename=PsPro_Batch_Tool",  # 输出文件名
        "--remove-output",           # 清理中间文件
        
        "main.py"                    # 主程序
    ]
    
    print(f"\n执行命令:")
    print(" ".join(cmd))
    print("\n" + "-" * 70)
    
    try:
        # 执行 Nuitka 编译
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            encoding='utf-8',
            errors='replace'
        )
        
        # 实时输出编译信息
        for line in process.stdout:
            print(line, end='', flush=True)
        
        # 等待进程完成
        process.wait()
        
        print("\n" + "=" * 70)
        
        if process.returncode == 0:
            exe_path = os.path.join("dist", "PsPro_Batch_Tool.exe")
            if os.path.exists(exe_path):
                file_size = os.path.getsize(exe_path) / (1024 * 1024)  # MB
                print("✅ 打包成功!")
                print(f"文件位置: {os.path.abspath(exe_path)}")
                print(f"文件大小: {file_size:.2f} MB")
            else:
                print("⚠ 编译完成，但未找到输出文件")
        else:
            print(f"❌ 打包失败 (退出码: {process.returncode})")
            print("\n常见问题解决方案:")
            print("1. 如果提示 'Scons backend compilation' 错误:")
            print("   - 临时关闭杀毒软件")
            print("   - 确保路径中没有中文或特殊字符")
            print("2. 如果提示缺少模块:")
            print("   - 运行: pip install nuitka")
            print("   - 运行: pip install -r requirements.txt")
            print("3. 如果提示缺少 C 编译器:")
            print("   - Nuitka 会自动下载 MinGW64")
        
        print("=" * 70)
        
    except FileNotFoundError:
        print("\n❌ 错误: 未找到 Nuitka")
        print("请先安装 Nuitka:")
        print("  pip install nuitka")
        sys.exit(1)
        
    except KeyboardInterrupt:
        print("\n\n⚠ 用户中断打包")
        sys.exit(1)
        
    except Exception as e:
        import traceback
        print(f"\n❌ 发生错误: {e}")
        print("\n详细错误信息:")
        print(traceback.format_exc())
        sys.exit(1)

if __name__ == "__main__":
    try:
        build()
    except Exception as e:
        print(f"\n程序异常: {e}")
        import traceback
        traceback.print_exc()
        input("\n按回车键退出...")
