from PySide6.QtWidgets import (QFrame, QVBoxLayout, QLabel, QPushButton, 
                               QPlainTextEdit, QWidget, QLineEdit, QTableWidget, QAbstractItemView)
from PySide6.QtCore import Qt, QSize, QRect, Signal
from PySide6.QtGui import QColor, QPainter, QFont
import os
from typing import Dict, Optional, List


class DropLineEdit(QLineEdit):
    """支持拖拽文件或目录的输入框"""
    def __init__(self, parent=None, extensions: Optional[List[str]] = None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.extensions = [ext.lower() for ext in extensions] if extensions else []

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        if event.mimeData().hasUrls():
            for url in event.mimeData().urls():
                p = url.toLocalFile()
                # 如果是文件夹且没有指定扩展名，或者文件匹配扩展名
                is_dir = os.path.isdir(p)
                is_valid_file = os.path.isfile(p) and (not self.extensions or p.lower().endswith(tuple(self.extensions)))
                
                if (is_dir and not self.extensions) or is_valid_file:
                    self.setText(p)
                    event.acceptProposedAction()
                    return


class DropTableWidget(QTableWidget):
    """支持拖拽 PSD 文件入表格容器"""
    files_dropped = Signal(list)

    def __init__(self, r, c, parent=None):
        super().__init__(r, c, parent)
        self.setAcceptDrops(True)
        self.viewport().setAcceptDrops(True)
        self.setDragDropMode(QAbstractItemView.DropOnly)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dragMoveEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        files = []
        for url in event.mimeData().urls():
            p = url.toLocalFile()
            if os.path.isfile(p) and p.lower().endswith(('.psd', '.psb')):
                files.append(p)
            elif os.path.isdir(p):
                for root, _, fnames in os.walk(p):
                    for f in fnames:
                        if f.lower().endswith(('.psd', '.psb')):
                            files.append(os.path.join(root, f))
        if files:
            self.files_dropped.emit(files)
        event.acceptProposedAction()


class CardWidget(QFrame):
    """圆角卡片容器"""
    
    def __init__(self, theme_colors: Dict[str, str], parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.c = theme_colors
        self.setObjectName("Card")
        self.setStyleSheet(f"""
            QFrame#Card {{
                background-color: {self.c['card_bg']};
                border: 1px solid {self.c['border']};
                border-radius: 12px;
            }}
        """)
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(20, 20, 20, 20)
        self.layout.setSpacing(15)


class SectionTitle(QLabel):
    """标准化的分组标题"""
    
    def __init__(self, text: str, theme_colors: Dict[str, str], parent: Optional[QWidget] = None):
        super().__init__(text, parent)
        self.setStyleSheet(f"""
            font-size: 16px; 
            font-weight: 800; 
            color: {theme_colors['text_primary']};
            margin-bottom: 5px;
        """)


class IconButton(QPushButton):
    """带图标的透明背景按钮"""
    
    def __init__(self, text: str, theme_colors: Dict[str, str], parent: Optional[QWidget] = None):
        super().__init__(text, parent)
        self.setCursor(Qt.PointingHandCursor)
        self.setStyleSheet(f"""
            QPushButton {{
                border: none;
                background: transparent;
                padding: 5px;
                border-radius: 6px;
                font-size: 18px;
            }}
            QPushButton:hover {{
                background-color: {theme_colors['bg_hover']};
            }}
        """)


class CodeEditor(QPlainTextEdit):
    """代码编辑器（带行号）"""
    
    class LineNumberArea(QWidget):
        """行号区域"""
        
        def __init__(self, editor):
            super().__init__(editor)
            self.codeEditor = editor
        
        def sizeHint(self) -> QSize:
            return QSize(self.codeEditor.lineNumberAreaWidth(), 0)
        
        def paintEvent(self, event):
            self.codeEditor.lineNumberAreaPaintEvent(event)

    def __init__(self, theme_colors: Dict[str, str], parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.c = theme_colors
        
        # 应用等宽字体与基础样式
        font = QFont("Consolas", 11)
        font.setStyleHint(QFont.Monospace)
        self.setFont(font)
        self.setLineWrapMode(QPlainTextEdit.NoWrap)
        self.setStyleSheet(f"""
            QPlainTextEdit {{
                background-color: {self.c.get('input_bg', 'white')};
                border: 1px solid {self.c.get('border', '#D1D5DB')};
                border-radius: 5px;
                color: {self.c.get('text_primary', '#000')};
            }}
        """)

    def lineNumberAreaWidth(self) -> int:
        """行号区域宽度（当前未启用）"""
        return 0

    def updateLineNumberAreaWidth(self, _):
        """更新行号区域宽度"""
        self.setViewportMargins(0, 0, 0, 0)

    def lineNumberAreaPaintEvent(self, event):
        """绘制行号（预留接口）"""
        pass
