import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from utils.parser import (
    parse_version, parse_device_info, parse_interface_brief,
    parse_cpu_usage, parse_memory_usage, parse_acl_summary,
)


def test_huawei_version():
    output = (
        "Huawei Versatile Routing Platform Software\n"
        "VRP (R) software, Version 8.180 (AR6300 V300R022C00SPC200)\n"
        "HUAWEI AR6300 uptime is 12 weeks, 3 days, 5 hours, 22 minutes\n"
        "Patch Version: V300R022SPH013\n"
    )
    r = parse_version(output, "huawei")
    assert r["version"] == "8.180", f"version: {r['version']}"
    assert r["patch"] == "V300R022SPH013", f"patch: {r['patch']}"
    assert "12 weeks" in r["uptime"], f"uptime: {r['uptime']}"
    print("PASS: test_huawei_version")


def test_dptech_version():
    output = (
        " Software Release S211C012D053\n"
        " Conplat Version is V100R005B01D053\n"
        " DPX17000-A5 Uptime is 129 week(s), 5 day(s), 16 hour(s), 35 minute(s)\n"
        " CPU type:       Netlogic XLP208 Rev B1\n"
        " SDRAM:          8192M bytes\n"
        " Serial Number:          02050387N215000001\n"
    )
    r = parse_version(output, "dptech")
    assert r["version"] == "S211C012D053", f"version: {r['version']}"
    assert r["patch"] == "V100R005B01D053", f"patch: {r['patch']}"
    assert r["model"] == "DPX17000-A5", f"model: {r['model']}"
    assert r["sn"] == "02050387N215000001", f"sn: {r['sn']}"
    assert r["cpu"] == "Netlogic XLP208 Rev B1", f"cpu: {r['cpu']}"
    assert r["memory"] == "8192M", f"memory: {r['memory']}"
    assert "129 week" in r["uptime"], f"uptime: {r['uptime']}"
    print("PASS: test_dptech_version")


def test_huawei_cpu():
    r = parse_cpu_usage("CPU Usage         : 24% Max: 68%", "huawei")
    assert r["usage_pct"] == 24
    assert r["max_pct"] == 68
    print("PASS: test_huawei_cpu")


def test_dptech_cpu():
    output = (
        "Slot 1(MAIN) CPU usage:\n"
        "             6% in last 30 seconds\n"
        "             6% in last 1  minute\n"
        "             6% in last 5  minute\n"
    )
    r = parse_cpu_usage(output, "dptech")
    assert r["usage_pct"] == 6
    print("PASS: test_dptech_cpu")


def test_huawei_memory():
    r = parse_memory_usage("Memory utilization: 42% (1920 MB / 4096 MB)", "huawei")
    assert r["usage_pct"] == 42
    assert r["used_mb"] == 1920
    assert r["total_mb"] == 4096
    print("PASS: test_huawei_memory")


def test_dptech_memory():
    output = (
        "Slot 1(MAIN)\n"
        "Total        Memory : 8387584 KB\n"
        "Reserved     Memory : 574192 KB\n"
        "Available    Memory : 7813392 KB\n"
        "Total  Used  Memory : 3734288 KB\n"
        "Usage : 47%\n"
    )
    r = parse_memory_usage(output, "dptech")
    assert r["total_mb"] == 8191       # 8387584 KB // 1024
    assert r["usage_pct"] == 47
    print("PASS: test_dptech_memory")


def test_huawei_interface():
    r = parse_interface_brief(
        "GigabitEthernet0/0/0      up    up        192.168.56.10/24\n"
        "GigabitEthernet0/0/1      up    down      unassigned\n",
        "huawei"
    )
    assert len(r) == 2
    assert r[0]["name"] == "GigabitEthernet0/0/0"
    assert r[0]["ip"] == "192.168.56.10/24"
    print("PASS: test_huawei_interface")


def test_dptech_device():
    output = (
        " [SLOT  1]  A12-MPU         (PCB)C,   (CPLD)8.00,   (FPGA)NONE\n"
        " [SLOT  2]  Guard3000-Blade-17EI(PCB)B,   (CPLD)1.00,   (FPGA)1\n"
    )
    r = parse_device_info(output, "dptech")
    assert len(r["slots"]) == 2
    assert r["slots"][0]["type"] == "A12-MPU"
    assert r["slots"][0]["pcb"] == "C"
    assert r["slots"][1]["slot"] == "2"
    print("PASS: test_dptech_device")


def test_acl():
    r = parse_acl_summary("ACL 3000:\n rule 5 permit ospf\n rule 10 deny tcp")
    assert len(r) == 2
    assert r[0]["id"] == "5"
    print("PASS: test_acl")


def test_empty():
    assert parse_version("", "huawei")["version"] == ""
    assert parse_version("", "dptech")["version"] == ""
    assert parse_cpu_usage("")["usage_pct"] == 0
    assert parse_memory_usage("")["usage_pct"] == 0
    assert parse_interface_brief("") == []
    print("PASS: test_empty")


if __name__ == "__main__":
    test_huawei_version()
    test_dptech_version()
    test_huawei_cpu()
    test_dptech_cpu()
    test_huawei_memory()
    test_dptech_memory()
    test_huawei_interface()
    test_dptech_device()
    test_acl()
    test_empty()
    print("\n全部 10 项测试通过!")
