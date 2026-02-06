import sys
import os
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                               QHBoxLayout, QListWidget, QStackedWidget, QLabel, QPushButton)
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtCore import Qt, QSize, QByteArray
from PySide6.QtGui import QIcon, QPainter, QPixmap, QColor

# Ensure project root is in sys.path
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(current_dir))
if project_root not in sys.path:
    sys.path.append(project_root)

from ui.pages.watermark_page import WatermarkPage
from ui.pages.watermark_batch_page import WatermarkBatchPage
from ui.pages.renamer_page import RenamerPage
from ui.pages.font_page import FontPage
from ui.pages.email_page import EmailPage
from ui.theme_manager import ThemeManager
from ui.components import IconButton

def resource_path(relative_path):
    """ 获取资源绝对路径，兼容开发环境和打包环境 (PyInstaller & Nuitka) """
    if getattr(sys, 'frozen', False):
        if hasattr(sys, '_MEIPASS'): base_path = sys._MEIPASS
        else: base_path = os.path.dirname(sys.executable)
    else: base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

# --- SVG Icon Data ---
ICON_LOGO = """<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="m12 3-1.912 5.813a2 2 0 0 1-1.275 1.275L3 12l5.813 1.912a2 2 0 0 1 1.275 1.275L12 21l1.912-5.813a2 2 0 0 1 1.275-1.275L21 12l-5.813-1.912a2 2 0 0 1-1.275-1.275L12 3Z"/><path d="M5 3v4"/><path d="M19 17v4"/><path d="M3 5h4"/><path d="M17 19h4"/></svg>"""
ICON_RENDER = """<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m12.83 2.18a2 2 0 0 0-1.66 0L2.6 6.27a2 2 0 0 0 0 3.66l8.57 4.09a2 2 0 0 0 1.66 0l8.57-4.09a2 2 0 0 0 0-3.66Z"/><path d="m2.6 13.94 8.57 4.09a2 2 0 0 0 1.66 0l8.57-4.09"/><path d="m2.6 17.83 8.57 4.09a2 2 0 0 0 1.66 0l8.57-4.09"/></svg>"""
ICON_WATERMARK = """<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect width="18" height="18" x="3" y="3" rx="2"/><path d="M7 7h10"/><path d="M10 7v10"/><path d="M16 17a2 2 0 0 1-2 2H10a2 2 0 0 1-2-2V7"/></svg>"""
ICON_RENAME = """<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/></svg>"""
ICON_FONT = """<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 7V4h16v3"/><path d="M9 20h6"/><path d="M12 4v16"/></svg>"""
ICON_MAIL = """<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect width="20" height="16" x="2" y="4" rx="2"/><path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/></svg>"""

def create_svg_icon(svg_xml, color="#000000", size=32):
    svg_xml = svg_xml.replace('currentColor', color)
    renderer = QSvgRenderer(QByteArray(svg_xml.encode('utf-8')))
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    renderer.render(painter)
    painter.end()
    return QIcon(pixmap)

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("EASY出图助手")
        self.resize(1100, 850)
        
        # 1. Initialize Theme Manager
        config_path = os.path.join(project_root, "config.json")
        self.theme_manager = ThemeManager(config_path)
        
        # Set Window Icon
        icon_path = resource_path("icon.ico")
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))
        
        # 2. Setup Central Widget and Layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        self.main_layout = QHBoxLayout(central_widget)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(0)
        
        self.setup_sidebar()
        self.setup_content_area()
        self.apply_theme()
    
    def setup_sidebar(self):
        c = self.theme_manager.get_colors()
        self.sidebar_container = QWidget()
        self.sidebar_container.setFixedWidth(72)
        self.sidebar_layout = QVBoxLayout(self.sidebar_container)
        self.sidebar_layout.setContentsMargins(0, 20, 0, 20)
        self.sidebar_layout.setSpacing(15)
        
        # Logo Icon
        logo_icon = create_svg_icon(ICON_LOGO, "#3b82f6", size=48) # Blue-ish logo
        logo_label = QLabel()
        logo_label.setPixmap(logo_icon.pixmap(28, 28))
        logo_label.setAlignment(Qt.AlignCenter)
        logo_label.setStyleSheet("margin-bottom: 20px;")
        self.sidebar_layout.addWidget(logo_label)
        
        self.sidebar = QListWidget()
        self.sidebar.setObjectName("Sidebar")
        self.sidebar.setIconSize(QSize(24, 24))
        
        from PySide6.QtWidgets import QListWidgetItem
        # Page 1: 批量渲染
        item1 = QListWidgetItem()
        item1.setIcon(create_svg_icon(ICON_RENDER, c['text_muted']))
        item1.setToolTip("批量渲染")
        self.sidebar.addItem(item1)
        
        # Page 2: 批量贴膜
        item2 = QListWidgetItem()
        item2.setIcon(create_svg_icon(ICON_WATERMARK, c['text_muted']))
        item2.setToolTip("批量贴膜")
        self.sidebar.addItem(item2)
        
        # Page 3: 批量重命名
        item3 = QListWidgetItem()
        item3.setIcon(create_svg_icon(ICON_RENAME, c['text_muted']))
        item3.setToolTip("批量重命名")
        self.sidebar.addItem(item3)

        # Page 4: 字体助手
        item4 = QListWidgetItem()
        item4.setIcon(create_svg_icon(ICON_FONT, c['text_muted']))
        item4.setToolTip("字体助手")
        self.sidebar.addItem(item4)

        # Page 5: 邮箱发图
        item5 = QListWidgetItem()
        item5.setIcon(create_svg_icon(ICON_MAIL, c['text_muted']))
        item5.setToolTip("邮箱发图")
        self.sidebar.addItem(item5)

        # 居中对齐
        for i in range(self.sidebar.count()):
            self.sidebar.item(i).setTextAlignment(Qt.AlignCenter)
        
        self.sidebar.currentRowChanged.connect(self.on_nav_changed)
        self.sidebar_layout.addWidget(self.sidebar)
        
        self.sidebar_layout.addStretch()
        
        # Theme Toggle
        self.btn_theme = IconButton("🌙", self.theme_manager.get_colors())
        self.btn_theme.setFixedSize(44, 44)
        self.btn_theme.clicked.connect(self.toggle_theme)
        theme_lay = QHBoxLayout()
        theme_lay.addStretch()
        theme_lay.addWidget(self.btn_theme)
        theme_lay.addStretch()
        self.sidebar_layout.addLayout(theme_lay)
        
        self.main_layout.addWidget(self.sidebar_container)

    def setup_content_area(self):
        self.stack = QStackedWidget()
        self.page_watermark = WatermarkPage(self.theme_manager)
        self.page_watermark_batch = WatermarkBatchPage(self.theme_manager)
        self.page_renamer = RenamerPage(self.theme_manager)
        self.page_font = FontPage(self.theme_manager)
        self.page_email = EmailPage(self.theme_manager)
        self.stack.addWidget(self.page_watermark)
        self.stack.addWidget(self.page_watermark_batch)
        self.stack.addWidget(self.page_renamer)
        self.stack.addWidget(self.page_font)
        self.stack.addWidget(self.page_email)
        self.main_layout.addWidget(self.stack)

    def on_nav_changed(self, index):
        self.stack.setCurrentIndex(index)
        # 切换时更新图标颜色以示选中
        c = self.theme_manager.get_colors()
        icons = [ICON_RENDER, ICON_WATERMARK, ICON_RENAME, ICON_FONT, ICON_MAIL]
        icon_colors = ["#4b5563"] * len(icons) # Default Dark Grey
        for i in range(self.sidebar.count()):
            item = self.sidebar.item(i)
            if i < len(icons):
                icon_data = icons[i]
                if i == index:
                    item.setIcon(create_svg_icon(icon_data, "#0097a7")) # Teal when selected
                else:
                    item.setIcon(create_svg_icon(icon_data, "#4b5563"))

    def toggle_theme(self):
        theme = self.theme_manager.toggle_theme()
        self.btn_theme.setText("☀️" if theme == 'dark' else "🌙")
        self.apply_theme()
        # 更新侧边栏图标颜色
        self.on_nav_changed(self.sidebar.currentRow())

    def apply_theme(self):
        c = self.theme_manager.get_colors()
        self.setStyleSheet(self.theme_manager.get_stylesheet())
        
        # Custom Sidebar Styles with Detailed Refinements
        self.sidebar_container.setStyleSheet(f"background-color: white; border-right: 1px solid #e5e7eb;")
        self.sidebar.setStyleSheet(f"""
            QListWidget#Sidebar {{
                border: none;
                background: transparent;
                outline: none;
            }}
            QListWidget#Sidebar::item {{
                height: 54px;
                margin: 6px 10px;
                border-radius: 12px;
                border: 1px solid transparent;
            }}
            QListWidget#Sidebar::item:hover {{
                background-color: {c['bg_hover']};
            }}
            QListWidget#Sidebar::item:selected {{
                background-color: transparent;
                border-left: 4px solid #0097a7;
                border-radius: 0px;
            }}
        """)
        # Specific styling for pages to inherit global scrollbars etc.
        # This will be handled by QApplication.setStyleSheet in main.py for full consistency

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())