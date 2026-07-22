"""
企业内网安全自动化运维系统

功能：
1. 多厂商设备SSH自动连接（华为VRP / 迪普DPOS）
2. 硬件资产自动采集（型号/SN/CPU/内存/接口/配置）
3. 配置自动备份 + 变更差异对比
4. 安全基线审计（ACL/不安全协议/密码策略/日志审计）
5. 高危端口扫描
6. Excel巡检报告生成
7. 支持模拟模式（无真实设备可跑通全流程演示）
"""

import csv
import os
import json
from core.connector import DeviceConnector
from core.collector import AssetCollector
from core.backup import ConfigBackup
from core.auditor import SecurityAuditor, PortAuditor, load_baseline
from core.reporter import ExcelReporter
from utils.logger import get_logger

logger = get_logger()


def load_devices(path="config/devices.csv"):
    devices = []
    if not os.path.exists(path):
        logger.error(f"设备清单不存在: {path}")
        return devices
    with open(path, "r", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            if row.get("host", "").strip():
                devices.append(row)
    logger.info(f"加载设备清单: {len(devices)} 台")
    return devices


def main():
    logger.info("=" * 55)
    logger.info("  企业内网安全自动化运维系统 v2.0")
    logger.info("=" * 55)

    devices = load_devices()
    if not devices:
        logger.error("无可用设备，退出")
        return
    baseline = load_baseline()
    backup = ConfigBackup()

    all_assets = []
    all_findings = []
    all_port_results = []

    for dev in devices:
        conn = DeviceConnector(dev)
        if not conn.connect():
            continue

        # 1. 资产采集
        collector = AssetCollector(conn)
        asset = collector.collect_all()
        all_assets.append(asset)

        # 2. 配置备份
        cfg = asset.get("running_config", "")
        if cfg:
            backup.save(conn.host, cfg)
            backup.diff(conn.host, cfg)

        # 3. 安全审计（基于运行配置）
        config_text = asset.get("running_config", "")
        if not config_text:
            logger.warning(f"[{conn.host}] 运行配置为空，跳过安全审计")
        auditor = SecurityAuditor(conn, config_text)
        findings = auditor.audit_all()
        all_findings.extend(findings)

        # 4. 端口扫描
        ports = baseline.get("high_risk_ports", [22, 23, 3389])
        port_auditor = PortAuditor(conn.host)
        port_results = port_auditor.scan(ports)
        all_port_results.append(port_results)

        conn.close()

    # 5. 生成报告
    reporter = ExcelReporter()
    report_path = reporter.export(all_assets, all_findings, all_port_results)

    # 6. 汇总输出
    logger.info("=" * 55)
    logger.info("  执行完成")
    logger.info(f"  设备总数:    {len(all_assets)}")
    logger.info(f"  安全发现:    {len(all_findings)}")
    high_findings = [f for f in all_findings if f["severity"] == "高危"]
    logger.info(f"  高危发现:    {len(high_findings)}")
    logger.info(f"  Excel报告:   {report_path}")
    logger.info("=" * 55)

    # 打印高危发现摘要
    for f in high_findings:
        logger.warning(f"  !! [{f['host']}] {f['detail']}")


if __name__ == "__main__":
    main()
