"""
PsPro Core Module
核心功能模块：Photoshop 控制、配置管理、授权系统
"""

from .ps_controller import PSController
from .config import BatchConfig
from .auth_manager import AuthManager

__all__ = ['PSController', 'BatchConfig', 'AuthManager']
