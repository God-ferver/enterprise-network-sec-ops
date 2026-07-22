from utils.logger import get_logger
from utils.parser import (
    parse_version, parse_device_info, parse_interface_brief,
    parse_cpu_usage, parse_memory_usage, parse_manufacture_info,
)

logger = get_logger()

CMD_MAP = {
    "huawei": {
        "version": "display version",
        "device": "display device",
        "manufacture": "display device manufacture-info",
        "cpu": "display cpu-usage",
        "memory": "display memory-usage",
        "interface": "display interface brief",
        "config": "display current-configuration",
    },
    "dptech": {
        "version": "show version",
        "device": "show version",         # show hardware 不存在，硬件信息在 show version 中
        "manufacture": "show version",    # SN 也在 show version 中
        "cpu": "show cpu",
        "memory": "show memory",
        "interface": "show interface",
        "config": "show running-config",
    },
}


class AssetCollector:
    def __init__(self, connector):
        self.conn = connector
        self.vendor = connector.vendor

    def _cmd(self, key):
        cmds = CMD_MAP.get(self.vendor, {})
        cmd = cmds.get(key, "")
        if not cmd:
            logger.warning(f"[{self.conn.host}] 未注册的命令 key={key} vendor={self.vendor}")
            return ""
        return self.conn.send_cmd(cmd)

    def collect_all(self):
        ver_raw = self._cmd("version")
        dev_raw = self._cmd("device")
        mfr_raw = self._cmd("manufacture")
        cpu_raw = self._cmd("cpu")
        mem_raw = self._cmd("memory")
        iface_raw = self._cmd("interface")
        cfg_raw = self.conn.send_cmd_large(self._cmd("config"))  # 大输出用特殊方法

        version = parse_version(ver_raw, self.vendor)
        device = parse_device_info(dev_raw, self.vendor)
        mfr = parse_manufacture_info(mfr_raw, self.vendor)
        cpu = parse_cpu_usage(cpu_raw, self.vendor)
        mem = parse_memory_usage(mem_raw, self.vendor)
        interfaces = parse_interface_brief(iface_raw, self.vendor)

        # 迪普的型号和序列号从 show version 中提取
        model = version.get("model", "") or device.get("model", "未知")
        sn = version.get("sn", "") or mfr.get("sn", "未知")
        cpu_type = version.get("cpu", "")
        memory_desc = version.get("memory", "")

        asset = {
            "host": self.conn.host,
            "vendor": self.vendor,
            "role": self.conn.role,
            "model": model,
            "sn": sn,
            "cpu_type": cpu_type,
            "memory_desc": memory_desc,
            "manufacture_date": mfr.get("date", ""),
            "software_version": version.get("version", "未知"),
            "patch_version": version.get("patch", ""),
            "uptime": version.get("uptime", ""),
            "cpu_usage_pct": cpu.get("usage_pct", 0),
            "cpu_max_pct": cpu.get("max_pct", 0),
            "memory_usage_pct": mem.get("usage_pct", 0),
            "memory_total_mb": mem.get("total_mb", 0),
            "slots": device.get("slots", []),
            "interfaces": interfaces,
            "running_config": cfg_raw if cfg_raw else "",
        }

        logger.info(f"[{self.conn.host}] 采集完成: 型号={asset['model']}, "
                     f"CPU={asset['cpu_usage_pct']}%, MEM={asset['memory_usage_pct']}%")
        return asset
