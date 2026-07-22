import re
from utils.logger import get_logger

logger = get_logger()

try:
    from netmiko import ConnectHandler
    try:
        from netmiko.exceptions import NetmikoAuthenticationException, NetmikoTimeoutException
    except ImportError:
        from netmiko.ssh_exception import NetmikoAuthenticationException, NetmikoTimeoutException
    NETMIKO_AVAILABLE = True
except ImportError:
    ConnectHandler = None
    NetmikoAuthenticationException = Exception
    NetmikoTimeoutException = Exception
    NETMIKO_AVAILABLE = False


class DeviceConnector:
    """统一设备连接器：华为 VRP + 迪普 DPOS"""

    def __init__(self, device_info):
        self.host = device_info["host"]
        self.vendor = device_info.get("vendor", "huawei")
        self.username = device_info["username"]
        self.password = device_info["password"]
        self.port = int(device_info.get("port", 22))
        self.role = device_info.get("role", "router")
        self.conn = None
        self._expect = None
        self.session_log = []

    def _build_params(self):
        if self.vendor == "huawei":
            return {
                "device_type": "huawei",
                "host": self.host,
                "username": self.username,
                "password": self.password,
                "port": self.port,
            }
        elif self.vendor == "dptech":
            # 迪普 DPOS: 类华为提示符 <hostname> / [hostname]，类Cisco命令
            return {
                "device_type": "huawei",
                "host": self.host,
                "username": self.username,
                "password": self.password,
                "port": self.port,
                "global_delay_factor": 3,
            }
        else:
            logger.error(f"不支持的厂商: {self.vendor}")
            return None

    def connect(self):
        if not NETMIKO_AVAILABLE:
            logger.error("netmiko 未安装。执行: pip install netmiko")
            return False

        params = self._build_params()
        if params is None:
            return False

        try:
            self.conn = ConnectHandler(**params)

            # 关闭分页
            if self.vendor == "huawei":
                self.conn.send_command_timing("screen-length 0 temporary", delay_factor=2)
            elif self.vendor == "dptech":
                self.conn.send_command_timing("terminal length 0", delay_factor=2)

            # 获取真实提示符，生成安全的 expect 模式
            prompt = self.conn.find_prompt()
            self._expect = re.escape(prompt)
            logger.info(f"[{self.host}] 连接成功 ({self.vendor}), prompt={prompt}")
            return True

        except NetmikoAuthenticationException:
            logger.error(f"[{self.host}] 认证失败: 用户名或密码错误")
            return False
        except NetmikoTimeoutException:
            logger.error(f"[{self.host}] 连接超时: 设备不可达或 SSH 未启用")
            return False
        except Exception as e:
            logger.error(f"[{self.host}] 连接失败: {e}")
            return False

    def send_cmd(self, command):
        if not self.conn:
            return ""
        try:
            output = self.conn.send_command(
                command,
                expect_string=self._expect,
                read_timeout=30,
            )
            self.session_log.append((command, output))
            return output
        except Exception as e:
            logger.error(f"[{self.host}] 命令 '{command[:50]}' 执行失败: {e}")
            return ""

    def send_cmd_large(self, command):
        """发送可能产生大量输出的命令（如 show running-config），用 timing 模式规避提示符匹配超时"""
        if not self.conn or not command:
            return ""
        try:
            output = self.conn.send_command_timing(
                command,
                delay_factor=4,
                read_timeout=60,
            )
            self.session_log.append((command, output))
            return output
        except Exception as e:
            logger.error(f"[{self.host}] 大输出命令 '{command[:50]}' 执行失败: {e}")
            return ""

    def send_config_set(self, commands):
        if not self.conn:
            return ""
        try:
            output = self.conn.send_config_set(commands)
            self.session_log.extend(commands)
            return output
        except Exception as e:
            logger.error(f"[{self.host}] 配置下发失败: {e}")
            return ""

    def close(self):
        if self.conn:
            self.conn.disconnect()
            logger.info(f"[{self.host}] 已断开")
