"""主题管理器模块"""
import json
import os
from typing import Dict, Optional


class ThemeManager:
    """统一的主题管理类，负责色彩变量定义、QSS 生成以及主题切换持久化"""
    
    LIGHT = {
        'bg_main': '#F7F9FB',
        'bg_secondary': '#FFFFFF',
        'bg_hover': '#E2E8F0',
        'text_primary': '#334155',
        'text_muted': '#64748B',
        'accent': '#009688',
        'accent_hover': '#00796B',
        'border': '#E2E8F0',
        'shadow': 'rgba(0,0,0,0.03)',
        'input_bg': '#FFFFFF',
        'table_header': '#F8FAFC',
        'status_ready': '#10B981',
        'card_bg': '#FFFFFF'
    }

    DARK = {
        'bg_main': '#0F172A',
        'bg_secondary': '#1E293B',
        'bg_hover': '#334155',
        'text_primary': '#F1F5F9',
        'text_muted': '#94A3B8',
        'accent': '#26A69A',
        'accent_hover': '#4DB6AC',
        'border': '#334155',
        'shadow': 'rgba(0,0,0,0.3)',
        'input_bg': '#0F172A',
        'table_header': '#334155',
        'status_ready': '#34D399',
        'card_bg': '#1E293B'
    }

    def __init__(self, config_path: Optional[str] = None):
        self.config_path = config_path
        self.current_theme = 'light'
        self.load_preference()

    def get_colors(self) -> Dict[str, str]:
        """获取当前主题的颜色配置"""
        return self.DARK if self.current_theme == 'dark' else self.LIGHT

    def toggle_theme(self) -> str:
        """切换主题"""
        self.current_theme = 'dark' if self.current_theme == 'light' else 'light'
        self.save_preference()
        return self.current_theme

    def load_preference(self):
        """加载主题偏好设置"""
        if self.config_path and os.path.exists(self.config_path):
            try:
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.current_theme = data.get('theme', 'light')
            except Exception:
                pass

    def save_preference(self):
        """保存主题偏好设置"""
        if not self.config_path:
            return
        
        try:
            # 确保配置文件目录存在
            config_dir = os.path.dirname(self.config_path)
            if config_dir and not os.path.exists(config_dir):
                os.makedirs(config_dir)
            
            # 读取现有配置或创建新配置
            data = {}
            if os.path.exists(self.config_path):
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
            
            data['theme'] = self.current_theme
            
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
        except Exception:
            pass

    def get_stylesheet(self) -> str:
        """生成全局样式表"""
        c = self.get_colors()
        return f"""
        QWidget {{
            font-family: 'Segoe UI', 'Microsoft YaHei', sans-serif;
            color: {c['text_primary']};
            background-color: transparent;
        }}
        
        QMainWindow {{
            background-color: {c['bg_main']};
        }}
        
        QPushButton {{
            background-color: {c['bg_secondary']};
            border: 1px solid {c['border']};
            border-radius: 6px;
            padding: 8px 16px;
            color: {c['text_primary']};
        }}
        
        QPushButton:hover {{
            background-color: {c['bg_hover']};
        }}
        
        QPushButton[objectName="PrimaryButton"] {{
            background-color: {c['accent']};
            color: white;
            font-weight: bold;
            border: none;
        }}
        
        QPushButton[objectName="PrimaryButton"]:hover {{
            background-color: {c['accent_hover']};
        }}
        
        QLineEdit, QTextEdit, QPlainTextEdit {{
            background-color: {c['input_bg']};
            border: 1px solid {c['border']};
            border-radius: 5px;
            padding: 6px;
            color: {c['text_primary']};
        }}
        
        QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {{
            border: 2px solid {c['accent']};
        }}
        
        QTableWidget {{
            background-color: {c['bg_secondary']};
            border: 1px solid {c['border']};
            border-radius: 8px;
            gridline-color: {c['border']};
        }}
        
        QTableWidget::item {{
            padding: 8px;
        }}
        
        QTableWidget::item:selected {{
            background-color: {c['accent']}33;
        }}
        
        QHeaderView::section {{
            background-color: {c['table_header']};
            padding: 8px;
            border: none;
            border-bottom: 1px solid {c['border']};
            font-weight: bold;
        }}
        
        QScrollBar:vertical {{
            background-color: transparent;
            width: 10px;
            margin: 0px;
        }}
        
        QScrollBar::handle:vertical {{
            background-color: {c['border']};
            border-radius: 5px;
            min-height: 30px;
        }}
        
        QScrollBar::handle:vertical:hover {{
            background-color: {c['text_muted']}66;
        }}
        
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
            height: 0px;
        }}
        
        QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
            background: none;
        }}
        
        QScrollBar:horizontal {{
            background-color: transparent;
            height: 10px;
            margin: 0px;
        }}
        
        QScrollBar::handle:horizontal {{
            background-color: {c['border']};
            border-radius: 5px;
            min-width: 30px;
        }}
        
        QScrollBar::handle:horizontal:hover {{
            background-color: {c['text_muted']}66;
        }}
        
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
            width: 0px;
        }}
        
        QComboBox {{
            background-color: {c['input_bg']};
            border: 1px solid {c['border']};
            border-radius: 6px;
            padding: 6px 10px;
            min-height: 24px;
        }}
        
        QComboBox:hover {{
            border: 1px solid {c['accent']}66;
        }}
        
        QComboBox::drop-down {{
            border: none;
            width: 20px;
        }}
        
        QComboBox::down-arrow {{
            image: none;
            border-left: 4px solid transparent;
            border-right: 4px solid transparent;
            border-top: 6px solid {c['text_muted']};
            margin-right: 6px;
        }}
        
        QComboBox QAbstractItemView {{
            background-color: {c['bg_secondary']};
            border: 1px solid {c['border']};
            border-radius: 6px;
            selection-background-color: {c['accent']}33;
            outline: none;
        }}
        
        QCheckBox {{
            spacing: 8px;
        }}
        
        QCheckBox::indicator {{
            width: 18px;
            height: 18px;
            border-radius: 4px;
            border: none;
            background-color: {c['border']};
        }}
        
        QCheckBox::indicator:hover {{
            background-color: {c['accent']}cc;
        }}
        
        QCheckBox::indicator:checked {{
            background-color: {c['accent']};
            border: none;
            image: url(ui/checkbox_check.svg);
        }}
        
        QProgressBar {{
            border: 1px solid {c['border']};
            border-radius: 5px;
            text-align: center;
            background-color: {c['bg_secondary']};
        }}
        
        QProgressBar::chunk {{
            background-color: {c['accent']};
            border-radius: 4px;
        }}
        """
