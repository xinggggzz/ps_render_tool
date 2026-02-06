"""
激活码管理系统
使用 MD5 + 硬件信息生成激活码
"""
import hashlib
import subprocess
import os
import json

# 密钥从环境变量读取，默认值仅用于开发测试
SECRET_KEY = os.environ.get("PSPRO_SECRET_KEY", "PSPRO_DEV_KEY")


class AuthManager:
    """授权管理器"""
    
    @staticmethod
    def get_hwid():
        """获取机器硬件码"""
        try:
            # 获取 CPU 序列号
            cpu = subprocess.check_output(
                "wmic cpu get processorid", 
                shell=True, 
                stderr=subprocess.DEVNULL
            ).decode().strip().split('\n')[-1].strip()
            
            # 获取主板序列号
            board = subprocess.check_output(
                "wmic baseboard get serialnumber", 
                shell=True, 
                stderr=subprocess.DEVNULL
            ).decode().strip().split('\n')[-1].strip()
            
            # 组合生成 HWID
            raw = f"{cpu}-{board}"
            hwid = hashlib.md5(raw.encode()).hexdigest().upper()[:16]
            
            # 格式化为 XXXX-XXXX-XXXX-XXXX
            return f"{hwid[:4]}-{hwid[4:8]}-{hwid[8:12]}-{hwid[12:16]}"
        except Exception:
            # 备用方案：使用计算机名
            fallback = hashlib.md5(
                os.environ.get('COMPUTERNAME', 'DEFAULT').encode()
            ).hexdigest().upper()[:16]
            return f"{fallback[:4]}-{fallback[4:8]}-{fallback[8:12]}-{fallback[12:16]}"
    
    @staticmethod
    def generate_key(hwid):
        """生成激活码（开发者专用）"""
        hwid_clean = hwid.replace('-', '')
        payload = f"{SECRET_KEY}{hwid_clean}"
        key = hashlib.md5(payload.encode()).hexdigest().upper()[:16]
        return f"{key[:4]}-{key[4:8]}-{key[8:12]}-{key[12:16]}"
    
    @classmethod
    def verify_license(cls, activation_code):
        """验证激活码"""
        if not activation_code:
            return False
        hwid = cls.get_hwid()
        expected = cls.generate_key(hwid)
        return activation_code.strip().upper() == expected.upper()
    
    @staticmethod
    def save_license(code):
        """保存激活码到用户目录"""
        try:
            config_dir = os.path.join(os.environ['APPDATA'], 'PsProRenderPro')
            os.makedirs(config_dir, exist_ok=True)
            license_file = os.path.join(config_dir, 'license.dat')
            with open(license_file, 'w') as f:
                f.write(code.strip().upper())
            return True
        except Exception:
            return False
    
    @staticmethod
    def load_license():
        """加载激活码"""
        try:
            license_file = os.path.join(
                os.environ['APPDATA'], 
                'PsProRenderPro', 
                'license.dat'
            )
            if os.path.exists(license_file):
                with open(license_file, 'r') as f:
                    return f.read().strip()
        except Exception:
            pass
        return None
    
    @classmethod
    def check_auth(cls):
        """检查授权状态"""
        code = cls.load_license()
        return cls.verify_license(code)
