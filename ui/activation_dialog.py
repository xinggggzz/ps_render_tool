"""
激活对话框 - 现代专业版UI
"""
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
                              QLineEdit, QPushButton, QMessageBox, QFrame, 
                              QApplication, QWidget)
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QIcon, QFont, QColor, QCursor
import os

class ActivationDialog(QDialog):
    def __init__(self, hwid, auth_manager):
        super().__init__()
        self.hwid = hwid
        self.auth_manager = auth_manager
        
        self.setWindowTitle("Ps出图助手Pro - 激活认证")
        self.setFixedSize(500, 420)
        
        # 显式显示系统的关闭、最小化按钮
        self.setWindowFlags(Qt.Dialog | Qt.WindowSystemMenuHint | Qt.WindowCloseButtonHint | Qt.WindowMinimizeButtonHint)
        
        if os.path.exists("icon.ico"):
            self.setWindowIcon(QIcon("icon.ico"))
            
        self.init_ui()

    def init_ui(self):
        # 设置窗口整体背景
        self.setStyleSheet("background-color: #ffffff;")
        
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # 1. 顶部艺术条
        top_bar = QFrame()
        top_bar.setFixedHeight(6)
        top_bar.setStyleSheet("background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #10b981, stop:1 #3b82f6);")
        main_layout.addWidget(top_bar)

        # 2. 内容容器
        content_container = QWidget()
        content_layout = QVBoxLayout(content_container)
        content_layout.setContentsMargins(40, 30, 40, 40)
        content_layout.setSpacing(20)

        # 标题区域
        title_v = QVBoxLayout()
        title_v.setSpacing(5)
        
        title_label = QLabel("软件激活认证")
        title_label.setStyleSheet("font-size: 24px; font-weight: 800; color: #1e293b;")
        title_v.addWidget(title_label)
        
        subtitle = QLabel("请激活您的授权以使用全部功能")
        subtitle.setStyleSheet("font-size: 13px; color: #64748b;")
        title_v.addWidget(subtitle)
        content_layout.addLayout(title_v)

        # 3. 机器识别码显示区
        hwid_box = QFrame()
        hwid_box.setStyleSheet("""
            QFrame {
                background-color: #f8fafc;
                border: 1px solid #e2e8f0;
                border-radius: 12px;
            }
        """)
        hwid_layout = QVBoxLayout(hwid_box)
        hwid_layout.setContentsMargins(15, 12, 15, 12)
        hwid_layout.setSpacing(8)

        hwid_tip = QLabel("您的机器识别码 (HWID):")
        hwid_tip.setStyleSheet("font-size: 12px; color: #475569; font-weight: 700; border: none;")
        hwid_layout.addWidget(hwid_tip)

        hwid_display_row = QHBoxLayout()
        self.hwid_edit = QLineEdit(self.hwid)
        self.hwid_edit.setReadOnly(True)
        self.hwid_edit.setStyleSheet("""
            QLineEdit {
                border: none;
                background: transparent;
                font-family: 'Consolas', monospace;
                font-size: 15px;
                color: #0f172a;
                font-weight: bold;
            }
        """)
        hwid_display_row.addWidget(self.hwid_edit)

        btn_copy = QPushButton("复制")
        btn_copy.setCursor(Qt.PointingHandCursor)
        btn_copy.setFixedSize(60, 28)
        btn_copy.setStyleSheet("""
            QPushButton {
                background-color: #1e293b;
                color: white;
                border-radius: 6px;
                font-size: 11px;
                font-weight: bold;
                border: none;
            }
            QPushButton:hover { background-color: #334155; }
        """)
        btn_copy.clicked.connect(self.copy_hwid)
        hwid_display_row.addWidget(btn_copy)
        hwid_layout.addLayout(hwid_display_row)
        content_layout.addWidget(hwid_box)

        # 4. 激活码输入区
        input_v = QVBoxLayout()
        input_v.setSpacing(10)
        
        input_tip = QLabel("请输入激活码 (Invitation Code):")
        input_tip.setStyleSheet("font-size: 13px; color: #1e293b; font-weight: 700;")
        input_v.addWidget(input_tip)

        self.key_input = QLineEdit()
        self.key_input.setPlaceholderText("XXXX-XXXX-XXXX-XXXX")
        self.key_input.setAlignment(Qt.AlignCenter)
        self.key_input.setFixedHeight(50)
        self.key_input.setStyleSheet("""
            QLineEdit {
                border: 2px solid #e2e8f0;
                border-radius: 10px;
                font-family: 'Consolas', monospace;
                font-size: 18px;
                color: #10b981;
                background-color: white;
            }
            QLineEdit:focus {
                border-color: #10b981;
            }
        """)
        input_v.addWidget(self.key_input)
        content_layout.addLayout(input_v)

        # 5. 底部按钮
        btn_layout = QVBoxLayout()
        btn_layout.setSpacing(10)
        
        self.btn_activate = QPushButton("立即激活")
        self.btn_activate.setCursor(Qt.PointingHandCursor)
        self.btn_activate.setFixedHeight(50)
        self.btn_activate.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #10b981, stop:1 #059669);
                color: white;
                border-radius: 10px;
                font-size: 16px;
                font-weight: 800;
                border: none;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #34d399, stop:1 #10b981);
            }
        """)
        self.btn_activate.clicked.connect(self.on_activate)
        btn_layout.addWidget(self.btn_activate)

        footer_text = QLabel("💡 提示：将识别码发送给开发者获取激活码。")
        footer_text.setWordWrap(True)
        footer_text.setAlignment(Qt.AlignCenter)
        footer_text.setStyleSheet("color: #94a3b8; font-size: 11px;")
        btn_layout.addWidget(footer_text)
        
        content_layout.addLayout(btn_layout)
        main_layout.addWidget(content_container)

    def copy_hwid(self):
        QApplication.clipboard().setText(self.hwid)
        QMessageBox.information(self, "成功", "识别码已复制！请发送给开发者获取激活。")

    def on_activate(self):
        code = self.key_input.text().strip()
        if not code:
            QMessageBox.warning(self, "提示", "请输入激活码后再点击激活")
            return
            
        if self.auth_manager.verify_license(code):
            self.auth_manager.save_license(code)
            QMessageBox.information(self, "成功", "激活成功！欢迎使用专业版功能。")
            self.accept()
        else:
            QMessageBox.critical(self, "失败", "激活码不正确或已过期。")
