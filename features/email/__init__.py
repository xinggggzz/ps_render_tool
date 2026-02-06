"""
PsPro Email Module
邮件发送功能模块
"""

from .email_sender import EmailManager, EmailSendWorker, EmailAccount

__all__ = ['EmailManager', 'EmailSendWorker', 'EmailAccount']
