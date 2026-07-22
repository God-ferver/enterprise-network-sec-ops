import re


def parse_version_huawei(output):
    result = {"software": "", "version": "", "patch": "", "uptime": ""}
    if not output:
        return result
    ver = re.search(r"VRP\s*\(R\)\s*software,\s*Version\s*(\S+)", output)
    if ver:
        result["version"] = ver.group(1)
    sw = re.search(r"(\S+)\s+uptime is", output)
    if sw:
        result["software"] = sw.group(1)
    patch = re.search(r"Patch\s*Version:\s*(\S+)", output)
    if patch:
        result["patch"] = patch.group(1)
    up = re.search(r"uptime is\s*(.+)", output)
    if up:
        result["uptime"] = up.group(1).strip()
    return result


def parse_version_dptech(output):
    """解析迪普 DPOS 'show version' 真实输出"""
    result = {
        "software": "DPOS",
        "version": "",
        "patch": "",
        "uptime": "",
        "model": "",
        "sn": "",
        "cpu": "",
        "memory": "",
    }
    if not output:
        return result

    # Software Release S211C012D053
    sw = re.search(r"Software\s+Release\s+(\S+)", output)
    if sw:
        result["version"] = sw.group(1)

    # Conplat Version is V100R005B01D053
    cp = re.search(r"Conplat\s+Version\s+is\s+(\S+)", output)
    if cp:
        result["patch"] = cp.group(1)

    # DPX17000-A5 Uptime is 129 week(s), 5 day(s), ...
    up = re.search(r"(\S+)\s+Uptime is\s*(.+)", output)
    if up:
        result["model"] = up.group(1)
        result["uptime"] = up.group(2).strip()

    # Serial Number:          02050387N215000001
    sn = re.search(r"Serial\s+Number:\s*(\S+)", output)
    if sn:
        result["sn"] = sn.group(1)

    # CPU type:       Netlogic XLP208 Rev B1
    cpu = re.search(r"CPU\s+type:\s*(.+)", output)
    if cpu:
        result["cpu"] = cpu.group(1).strip()

    # SDRAM:          8192M bytes
    mem = re.search(r"SDRAM:\s*(\S+)", output)
    if mem:
        result["memory"] = mem.group(1)

    return result


def parse_version(output, vendor="huawei"):
    if vendor == "dptech":
        return parse_version_dptech(output)
    return parse_version_huawei(output)


def parse_device_info(output, vendor="huawei"):
    """华为用 display device，迪普硬件信息已在 show version 中提取，此处补充槽位信息"""
    result = {"model": "", "slots": []}
    if not output:
        return result

    if vendor == "dptech":
        for line in output.split("\n"):
            # [SLOT  1]  A12-MPU         (PCB)C,   (CPLD)8.00
            m = re.search(r"\[SLOT\s+(\d+)\]\s+([^(]+)\s*\(PCB\)(\S+)", line)
            if m:
                slot = {
                    "slot": m.group(1),
                    "type": m.group(2).strip(),
                    "pcb": m.group(3).rstrip(","),
                }
                # 可选字段
                cp = re.search(r"\(CPLD\)(\S+)", line)
                if cp:
                    slot["cpld"] = cp.group(1).rstrip(",")
                fp = re.search(r"\(FPGA\)(\S+)", line)
                if fp:
                    slot["fpga"] = fp.group(1).rstrip(",")
                result["slots"].append(slot)
        # model 由 parse_version_dptech 提供
    else:
        for line in output.split("\n"):
            fields = line.split()
            if len(fields) >= 4 and fields[2] not in ("Type", "----", ""):
                result["slots"].append({
                    "slot": fields[0],
                    "sub": fields[1],
                    "type": fields[2],
                    "status": fields[4] if len(fields) > 4 else "",
                })
        if result["slots"]:
            result["model"] = result["slots"][0]["type"]

    return result


def parse_interface_brief(output, vendor="huawei"):
    interfaces = []
    if not output:
        return interfaces
    for line in output.split("\n"):
        if not line.strip() or "Interface" in line or "---" in line:
            continue
        fields = line.split()
        if not fields:
            continue
        name = fields[0]
        if "/" in name or "Ethernet" in name or "Gigabit" in name or "Loop" in name or "Vlan" in name or "Port" in name or "Tunnel" in name:
            interfaces.append({
                "name": name,
                "phy": fields[1] if len(fields) > 1 else "",
                "protocol": fields[2] if len(fields) > 2 else "",
                "ip": fields[3] if len(fields) > 3 else "",
            })
    return interfaces


def parse_cpu_usage(output, vendor="huawei"):
    if not output:
        return {"usage_pct": 0, "max_pct": 0, "raw": ""}

    if vendor == "dptech":
        # Slot 1(MAIN) CPU usage:
        #              6% in last 30 seconds
        m = re.search(r"Slot\s+\d+\(MAIN\).*?\n\s+(\d+)%", output)
        if not m:
            m = re.search(r"(\d+)%\s+in\s+last\s+30\s+seconds", output)
        return {
            "usage_pct": int(m.group(1)) if m else 0,
            "max_pct": 0,
            "raw": output.strip(),
        }

    usage = re.search(r"CPU Usage\s*:\s*(\d+)%", output)
    max_usage = re.search(r"Max:\s*(\d+)%", output)
    return {
        "usage_pct": int(usage.group(1)) if usage else 0,
        "max_pct": int(max_usage.group(1)) if max_usage else 0,
        "raw": output.strip(),
    }


def parse_memory_usage(output, vendor="huawei"):
    if not output:
        return {"usage_pct": 0, "used_mb": 0, "total_mb": 0, "raw": ""}

    if vendor == "dptech":
        # Slot 1(MAIN)\nTotal Memory : 8387584 KB\n...\nUsage : 47%
        total = re.search(r"Total\s+Memory\s*:\s*(\d+)\s*KB", output)
        used = re.search(r"Total\s+Used\s+Memory\s*:\s*(\d+)\s*KB", output)
        usage = re.search(r"Usage\s*:\s*(\d+)%", output)
        total_kb = int(total.group(1)) if total else 0
        used_kb = int(used.group(1)) if used else 0
        return {
            "usage_pct": int(usage.group(1)) if usage else 0,
            "used_mb": used_kb // 1024,
            "total_mb": total_kb // 1024,
            "raw": output.strip(),
        }

    usage = re.search(r"Memory utilization:\s*(\d+)%", output)
    mem = re.search(r"\((\d+)\s*MB\s*/\s*(\d+)\s*MB\)", output)
    return {
        "usage_pct": int(usage.group(1)) if usage else 0,
        "used_mb": int(mem.group(1)) if mem else 0,
        "total_mb": int(mem.group(2)) if mem else 0,
        "raw": output.strip(),
    }


def parse_acl_summary(output, vendor="huawei"):
    rules = []
    if not output:
        return rules
    for line in output.split("\n"):
        rule = re.match(r"\s*rule\s+(\d+)\s+(.+)", line)
        if rule:
            rules.append({"id": rule.group(1), "action": rule.group(2).strip()})
    return rules


def parse_manufacture_info(output, vendor="huawei"):
    result = {"sn": "", "date": ""}
    if not output:
        return result
    sn = re.search(r"(\d{10,}[A-Za-z0-9]*)", output)
    date = re.search(r"(\d{4}-\d{2}-\d{2})", output)
    if sn:
        result["sn"] = sn.group(1)
    if date:
        result["date"] = date.group(1)
    return result
