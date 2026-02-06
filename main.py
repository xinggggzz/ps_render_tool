"""Ps出图助手Pro - 主程序入口"""
import sys
import ctypes
import os
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QIcon
from ui.main_window import MainWindow
from core.auth_manager import AuthManager
from ui.activation_dialog import ActivationDialog


def main():
    """主程序入口"""
    # 设置 AppUserModelID，确保任务栏图标正确显示
    try:
        myappid = 'PsPro.RenderTool.Pro.2.1'
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)
    except (ImportError, AttributeError):
        pass

    app = QApplication(sys.argv)
    app.setApplicationName("Ps出图助手Pro")
    app.setApplicationVersion("2.1.0")
    app.setOrganizationName("PsPro")
    
    # 设置全局图标
    if os.path.exists("icon.ico"):
        app.setWindowIcon(QIcon("icon.ico"))
    
    # --- 授权校验逻辑 ---
    if not AuthManager.check_auth():
        dialog = ActivationDialog(AuthManager.get_hwid(), AuthManager)
        if dialog.exec() != ActivationDialog.Accepted:
            sys.exit(0) # 用户取消或校验失败，关闭程序
            
    # --- 在线更新检查 (已移除) ---
    # CURRENT_VERSION = "2.1.0"

    window = MainWindow()
    window.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()