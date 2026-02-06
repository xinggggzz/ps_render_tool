"""字体管理器模块"""
import os
import shutil
import hashlib
import glob
import ctypes
import winreg
from typing import Optional, Dict, List, Tuple
from PySide6.QtCore import QObject, Signal
from core.ps_controller import PSController


class FontManager(QObject):
    """
    字体管理器
    
    功能：
    - ✅ 本地字体扫描
    - ✅ XMP 深度提取（含智能对象）
    - ✅ 本地库匹配
    - ✅ 字体打包
    - ⏳ 云端下载（待云端部署）
    """
    progress_signal = Signal(str, str)

    def __init__(self):
        super().__init__()
        self.ps = PSController()
        self.REG_PATH = r"Software\Microsoft\Windows NT\CurrentVersion\Fonts"
        
        # 模拟云端数据库（小写键以支持不区分大小写查询）
        self._cloud_db_lower = {
            "peabrain-regular": {"file": "PeaBrain.ttf", "sha256": "8eb4d550daba4fda...", "url": "..."},
            "jiangchengyuanti600w": {"file": "江城圆体600W.ttf", "sha256": "2bdda3b522364172...", "url": "..."},
        }

    def check_cloud_library(self, font_name: str) -> Optional[Dict]:
        """不区分大小写查询云端库"""
        return self._cloud_db_lower.get(font_name.lower())

    def scan_active_psd_fonts(self) -> List[str]:
        """扫描当前激活的 PSD 使用的字体名称"""
        return self.ps.get_document_fonts()

    @staticmethod
    def get_font_sha256(filepath: str) -> Optional[str]:
        """计算字体的 SHA256 用于云端精准比对"""
        try:
            sha256 = hashlib.sha256()
            with open(filepath, 'rb') as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    sha256.update(chunk)
            return sha256.hexdigest()
        except Exception:
            return None

    @staticmethod
    def find_match_in_library(font_name: str, library_dir: str) -> Optional[str]:
        """在本地库中利用名称寻找最佳匹配"""
        if not os.path.exists(library_dir):
            return None
        
        files = []
        for ext in ('*.ttf', '*.otf', '*.ttc'):
            files.extend(glob.glob(os.path.join(library_dir, "**", ext), recursive=True))
        
        # 简单逻辑：文件名包含字体名即认为匹配
        font_name_lower = font_name.lower().replace(" ", "")
        for f in files:
            fname = os.path.basename(f).lower().replace(" ", "")
            if font_name_lower in fname:
                return f
        
        return None

    def install_font_permanently(self, font_path: str) -> Tuple[bool, str]:
        """
        永久安装字体：复制文件 + 写入注册表 + 广播系统消息
        """
        try:
            if not os.path.exists(font_path):
                return False, "文件不存在"

            font_filename = os.path.basename(font_path)
            sys_font_path = os.path.join(os.environ['WINDIR'], 'Fonts', font_filename)

            # 1. 复制到系统字体文件夹
            if not os.path.exists(sys_font_path):
                try:
                    shutil.copy(font_path, sys_font_path)
                except PermissionError:
                    return False, "权限不足，请以管理员身份运行"

            # 2. 写入注册表
            font_name_pretty = os.path.splitext(font_filename)[0] + " (TrueType)"
            try:
                with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, self.REG_PATH, 0, winreg.KEY_SET_VALUE) as key:
                    winreg.SetValueEx(key, font_name_pretty, 0, winreg.REG_SZ, font_filename)
            except Exception as reg_e:
                print(f"注册表写入失败: {reg_e}")

            # 3. AddFontResource 支持免重启即时生效
            ctypes.windll.gdi32.AddFontResourceW(sys_font_path)
            
            # 4. 广播消息通知所有程序更新字体列表
            WM_FONTCHANGE = 0x001D
            HWND_BROADCAST = 0xFFFF
            ctypes.windll.user32.SendMessageW(HWND_BROADCAST, WM_FONTCHANGE, 0, 0)

            return True, "安装成功"
        except Exception as e:
            return False, str(e)

    def pack_project_assets(self, font_data_list: List[Dict], output_dir: str, include_psd: bool = False) -> List[str]:
        """打包功能：提取用到的字体和 PSD 到指定目录"""
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
        
        summary = []
        for item in font_data_list:
            if item.get('local_path') and os.path.exists(item['local_path']):
                shutil.copy(item['local_path'], output_dir)
                summary.append(f"Font: {item['name']} [OK]")
            else:
                summary.append(f"Font: {item['name']} [Missing]")
        
        if include_psd:
            try:
                psd_path = self.ps.get_active_document_path()
                if psd_path:
                    shutil.copy(psd_path, output_dir)
                    summary.append(f"PSD: {os.path.basename(psd_path)} [OK]")
            except Exception:
                summary.append("PSD: [Failed to access active doc]")
        
        return summary
