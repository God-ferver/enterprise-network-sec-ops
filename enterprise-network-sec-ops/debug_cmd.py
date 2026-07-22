"""迪普设备命令原始输出抓取 - 用于调试解析器"""
import csv
from core.connector import DeviceConnector

with open("config/devices.csv", encoding="utf-8-sig") as f:
    dev = list(csv.DictReader(f))[0]

conn = DeviceConnector(dev)
conn.connect()

for cmd in [
    "show version",
    "show hardware",
    "show cpu",
    "show memory",
    "show interface brief",
    "show running-config",
]:
    print("=" * 60)
    print(f">>> {cmd}")
    print(conn.send_cmd(cmd))

conn.close()
