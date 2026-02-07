"""
激活码生成工具（开发者专用）
运行此脚本为用户生成激活码
"""
import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.auth_manager import AuthManager

def main():
    print("\n" + "=" * 60)
    print("          Ps出图助手Pro - 激活码生成工具")
    print("=" * 60)
    print()
    
    while True:
        print("\n请选择操作：")
        print("1. 生成激活码")
        print("2. 查看本机HWID")
        print("3. 退出")
        
        choice = input("\n请输入选项 (1-3): ").strip()
        
        if choice == '1':
            generate_code()
        elif choice == '2':
            show_local_hwid()
        elif choice == '3':
            print("\n再见！")
            break
        else:
            print("❌ 无效选项，请重新选择")

def generate_code():
    """为用户生成激活码"""
    print("\n" + "-" * 60)
    user_hwid = input("请输入用户的识别码 (HWID): ").strip()
    
    if not user_hwid:
        print("❌ 错误: 识别码不能为空")
        return
    
    # 验证格式
    if len(user_hwid.replace('-', '')) != 16:
        print("❌ 错误: 识别码格式不正确")
        return
    
    # 生成激活码
    activation_code = AuthManager.generate_key(user_hwid)
    
    print("\n" + "=" * 60)
    print("✅ 激活码生成成功！")
    print("=" * 60)
    print(f"\n用户识别码: {user_hwid}")
    print(f"激    活    码: {activation_code}")
    print("\n请将激活码发送给用户。")
    print("=" * 60)
    
    # 保存记录
    save_record(user_hwid, activation_code)

def show_local_hwid():
    """显示本机HWID"""
    hwid = AuthManager.get_hwid()
    print("\n" + "=" * 60)
    print(f"本机识别码: {hwid}")
    print("=" * 60)

def save_record(hwid, code):
    """保存激活记录"""
    try:
        record_file = "activation_records.txt"
        with open(record_file, "a", encoding="utf-8") as f:
            from datetime import datetime
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            f.write(f"\n时间: {timestamp}\n")
            f.write(f"识别码: {hwid}\n")
            f.write(f"激活码: {code}\n")
            f.write("-" * 60 + "\n")
        print(f"\n✅ 记录已保存到 {record_file}")
    except:
        pass

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n操作已取消")
    except Exception as e:
        print(f"\n❌ 发生错误: {e}")
    finally:
        input("\n按Enter键退出...")
