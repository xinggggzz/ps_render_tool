"""邮件发送服务模块"""
import os
import smtplib
import zipfile
from dataclasses import dataclass
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from typing import List, Dict, Optional
from PySide6.QtCore import Signal, QThread


@dataclass
class EmailAccount:
    """邮箱账号配置"""
    email: str
    password: str  # 授权码，非登录密码
    smtp_server: str
    smtp_port: int = 465
    use_ssl: bool = True


# 常用邮箱 SMTP 配置
SMTP_CONFIGS = {
    "qq.com": {"server": "smtp.qq.com", "port": 465, "ssl": True},
    "163.com": {"server": "smtp.163.com", "port": 465, "ssl": True},
    "126.com": {"server": "smtp.126.com", "port": 465, "ssl": True},
    "gmail.com": {"server": "smtp.gmail.com", "port": 587, "ssl": False},
    "outlook.com": {"server": "smtp.office365.com", "port": 587, "ssl": False},
    "hotmail.com": {"server": "smtp.office365.com", "port": 587, "ssl": False},
}


def get_smtp_config(email: str) -> Dict[str, any]:
    """根据邮箱后缀智能获取 SMTP 配置"""
    domain = email.split("@")[-1].lower()
    return SMTP_CONFIGS.get(domain, {"server": f"smtp.{domain}", "port": 465, "ssl": True})


class EmailSendWorker(QThread):
    """异步邮件发送线程"""
    progress = Signal(int, str)  # 索引, 状态
    finished = Signal(int, int)  # 成功数, 失败数
    log = Signal(str)

    def __init__(self, tasks: List[Dict], accounts: List[EmailAccount], subject: str, config: Dict):
        super().__init__()
        self.tasks = tasks
        self.accounts = accounts
        self.subject = subject
        self.config = config
        self._stop_flag = False

    def run(self):
        success_count = 0
        fail_count = 0

        for i, task in enumerate(self.tasks):
            if self._stop_flag:
                break

            # 策略：轮询或固定
            acc = self.accounts[i % len(self.accounts)] if self.config.get('strategy') == "轮询账号发送" else self.accounts[0]
            file_path = task['file']

            try:
                self.progress.emit(i, "发件中...")
                current_file = file_path
                temp_zip = None

                if os.path.exists(file_path):
                    size_mb = os.path.getsize(file_path) / (1024 * 1024)
                    if size_mb > 50:
                        if self.config.get('large_policy') == "跳过":
                            self.progress.emit(i, "过大跳过")
                            continue
                        elif self.config.get('large_policy') == "自动打包":
                            temp_zip = file_path + ".zip"
                            with zipfile.ZipFile(temp_zip, 'w', zipfile.ZIP_DEFLATED) as zf:
                                zf.write(file_path, os.path.basename(file_path))
                            current_file = temp_zip

                self._send_email(acc, task['target'], current_file, task.get('body', ''))
                self.progress.emit(i, "成功")
                success_count += 1

                if temp_zip and os.path.exists(temp_zip):
                    os.remove(temp_zip)
                if self.config.get('auto_delete'):
                    os.remove(file_path)

            except Exception as e:
                self.progress.emit(i, "失败")
                self.log.emit(f"错误: {acc.email}: {e}")
                fail_count += 1

            if i < len(self.tasks) - 1:
                self.msleep(int(self.config.get('interval', 5) * 1000))

        self.finished.emit(success_count, fail_count)

    def _send_email(self, acc: EmailAccount, to_email: str, attachment_path: Optional[str], body_content: str):
        """发送单封邮件"""
        msg = MIMEMultipart()
        msg['From'] = acc.email
        msg['To'] = to_email
        msg['Subject'] = self.subject
        msg.attach(MIMEText(body_content or "附件请查收。", 'plain', 'utf-8'))

        if attachment_path and os.path.exists(attachment_path):
            with open(attachment_path, 'rb') as f:
                part = MIMEBase('application', 'octet-stream')
                part.set_payload(f.read())
            encoders.encode_base64(part)
            part.add_header('Content-Disposition', f'attachment; filename="{os.path.basename(attachment_path)}"')
            msg.attach(part)

        # 智能协议选择
        port_type = self.config.get('port', 'SSL')
        server = None

        try:
            if port_type == "SSL":
                server = smtplib.SMTP_SSL(acc.smtp_server, acc.smtp_port)
            elif port_type == "TLS":
                server = smtplib.SMTP(acc.smtp_server, 587)
                server.ehlo()
                server.starttls()
                server.ehlo()
            else:
                server = smtplib.SMTP(acc.smtp_server, 25)

            server.login(acc.email, acc.password)
            server.sendmail(acc.email, to_email, msg.as_string())
        finally:
            if server:
                try:
                    server.quit()
                except:
                    pass


class EmailManager:
    """邮件管理器"""

    def __init__(self):
        self.accounts: List[EmailAccount] = []

    def get_active_accounts(self) -> List[EmailAccount]:
        """获取当前可用的账号列表"""
        return self.accounts

    def add_account(self, email: str, password: str) -> EmailAccount:
        """添加发件账号"""
        config = get_smtp_config(email)
        account = EmailAccount(
            email=email,
            password=password,
            smtp_server=config['server'],
            smtp_port=config['port'],
            use_ssl=config['ssl']
        )
        self.accounts.append(account)
        return account

    def remove_account(self, email: str):
        """移除账号"""
        self.accounts = [a for a in self.accounts if a.email != email]

    def scan_files(self, directory: str, extensions=('.jpg', '.jpeg', '.png', '.zip', '.pdf', '.docx', '.xlsx')) -> List[str]:
        """扫描目录中的文件"""
        files = []
        if os.path.exists(directory) and os.path.isdir(directory):
            for f in os.listdir(directory):
                if f.lower().endswith(extensions):
                    files.append(os.path.join(directory, f))
        return files
