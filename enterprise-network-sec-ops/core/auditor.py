import re
import json
import os
from utils.logger import get_logger

logger = get_logger()

BASELINE_PATH = os.path.join(os.path.dirname(__file__), "..", "config", "baseline.json")


def load_baseline():
    if not os.path.exists(BASELINE_PATH):
        return {}
    with open(BASELINE_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


class SecurityAuditor:
    """安全审计模块：基于基线规则检查设备配置合规性，支持华为 VRP + 迪普 DPOS"""

    def __init__(self, connector, running_config):
        self.conn = connector
        self.host = connector.host
        self.vendor = connector.vendor
        self.config = running_config
        self.baseline = load_baseline()
        self.findings = []

    def audit_all(self):
        self.findings = []
        self._check_insecure_protocols()
        self._check_password_policy()
        self._check_acl_presence()
        self._check_vty_protection()
        self._check_ntp_logging()
        return self.findings

    def _check_insecure_protocols(self):
        insecure = self.baseline.get("insecure_protocols", [])

        # 厂商无关的协议检测规则
        patterns = {
            "telnet": {
                "huawei": [r"telnet\s+server\s+enable"],
                "dptech": [r"transport\s+input\s+telnet", r"line\s+vty.*transport\s+input\s+telnet"],
            },
            "ftp": {
                "huawei": [r"ftp\s+server\s+enable"],
                "dptech": [r"ftp\s+server\s+enable", r"ftp-server\s+enable"],
            },
        }

        for proto in insecure:
            vendor_patterns = patterns.get(proto, {}).get(self.vendor, [patterns.get(proto, {}).get("huawei", [])])
            for pattern in vendor_patterns:
                if pattern and re.search(pattern, self.config, re.IGNORECASE | re.DOTALL):
                    self.findings.append({
                        "host": self.host,
                        "category": "insecure_protocol",
                        "severity": "高危",
                        "detail": f"检测到不安全的协议/服务: {proto}",
                        "suggestion": f"禁用 {proto}，使用 SSH/HTTPS 替代",
                    })
                    logger.warning(f"[{self.host}] 发现不安全协议: {proto}")
                    break

    def _check_password_policy(self):
        if self.vendor == "huawei":
            has_local_user = re.search(r"local-user\s+\S+", self.config, re.IGNORECASE)
            has_cipher = re.search(r"password\s+cipher\s+", self.config, re.IGNORECASE)
            has_simple = re.search(r"password\s+simple\s+", self.config, re.IGNORECASE)
        elif self.vendor == "dptech":
            has_local_user = re.search(r"username\s+\S+", self.config, re.IGNORECASE)
            has_cipher = re.search(r"(secret\s+\d+|password\s+\d+\s+encrypt)", self.config, re.IGNORECASE)
            has_simple = re.search(r"password\s+\S+(?!\s+encrypt)", self.config, re.IGNORECASE)

        if not has_local_user:
            self.findings.append({
                "host": self.host,
                "category": "password_policy",
                "severity": "中危",
                "detail": "未检测到本地用户配置",
                "suggestion": "创建本地管理员账户",
            })
        elif has_simple:
            self.findings.append({
                "host": self.host,
                "category": "password_policy",
                "severity": "中危",
                "detail": "检测到明文存储的密码",
                "suggestion": "使用加密方式存储密码",
            })

    def _check_acl_presence(self):
        if self.vendor == "huawei":
            acl_exists = re.search(r"acl\s+(number|advanced)", self.config, re.IGNORECASE)
        elif self.vendor == "dptech":
            acl_exists = re.search(r"access-list\s+\d+", self.config, re.IGNORECASE)

        if not acl_exists:
            self.findings.append({
                "host": self.host,
                "category": "access_control",
                "severity": "高危",
                "detail": "未配置访问控制列表 (ACL)",
                "suggestion": "配置 ACL 限制管理访问来源 IP",
            })

    def _check_vty_protection(self):
        if self.vendor == "huawei":
            vty_lines = re.findall(r"user-interface\s+vty\s+\d+\s+\d+", self.config, re.IGNORECASE)
        elif self.vendor == "dptech":
            vty_lines = re.findall(r"line\s+vty\s+\d+\s+\d+", self.config, re.IGNORECASE)

        if vty_lines:
            if self.vendor == "huawei":
                has_acl = re.search(r"acl\s+\d+\s+inbound", self.config, re.IGNORECASE)
            elif self.vendor == "dptech":
                has_acl = re.search(r"access-class\s+\d+", self.config, re.IGNORECASE)

            if not has_acl:
                self.findings.append({
                    "host": self.host,
                    "category": "access_control",
                    "severity": "中危",
                    "detail": "远程管理线路未绑定 ACL 入站限制",
                    "suggestion": "在 VTY 线路配置 ACL 入站过滤，仅允许运维网段访问",
                })

    def _check_ntp_logging(self):
        if self.vendor == "huawei":
            ntp_pattern = r"ntp-service\s+(server|unicast-server)"
            log_pattern = r"info-center\s+(enable|loghost)"
        elif self.vendor == "dptech":
            ntp_pattern = r"ntp\s+server\s+\d+"
            log_pattern = r"logging\s+host\s+\d+"

        if self.baseline.get("ntp_required", False):
            if not re.search(ntp_pattern, self.config, re.IGNORECASE):
                self.findings.append({
                    "host": self.host,
                    "category": "audit_trail",
                    "severity": "低危",
                    "detail": "未配置 NTP 时间同步",
                    "suggestion": "配置 NTP 服务器，确保日志时间戳准确",
                })

        if self.baseline.get("logging_required", False):
            if not re.search(log_pattern, self.config, re.IGNORECASE):
                self.findings.append({
                    "host": self.host,
                    "category": "audit_trail",
                    "severity": "低危",
                    "detail": "未配置集中日志上报",
                    "suggestion": "配置日志服务器地址",
                })


class PortAuditor:
    def __init__(self, host):
        self.host = host

    def scan(self, ports):
        import socket
        results = []
        for port in ports:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(1.5)
            try:
                result = sock.connect_ex((self.host, port))
                status = "开放" if result == 0 else "关闭"
            except Exception:
                status = "错误"
            finally:
                sock.close()
            results.append({"host": self.host, "port": port, "status": status})
            if status == "开放":
                logger.warning(f"[{self.host}] 端口 {port} 开放")
        return results
