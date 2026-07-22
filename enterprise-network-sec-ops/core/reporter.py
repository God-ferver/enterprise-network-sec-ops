import os
import csv
import json
from datetime import datetime
from utils.logger import get_logger

logger = get_logger()

try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
    OPENPYXL_AVAILABLE = True
except ImportError:
    OPENPYXL_AVAILABLE = False


class ExcelReporter:
    def __init__(self, output_dir="output"):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)

    def export(self, assets, audit_findings, port_results):
        if OPENPYXL_AVAILABLE:
            return self._export_xlsx(assets, audit_findings, port_results)
        else:
            return self._export_csv_fallback(assets, audit_findings, port_results)

    def _export_csv_fallback(self, assets, audit_findings, port_results):
        """openpyxl不可用时的CSV降级方案"""
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        paths = []

        # 资产台账
        path = os.path.join(self.output_dir, f"资产台账_{ts}.csv")
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["IP", "厂商", "角色", "型号", "序列号", "软件版本",
                        "CPU使用率", "内存使用率", "接口数", "设备运行时长"])
            for a in assets:
                w.writerow([
                    a["host"], a["vendor"], a["role"], a["model"], a["sn"],
                    a["software_version"],
                    f"{a['cpu_usage_pct']}%", f"{a['memory_usage_pct']}%",
                    len(a.get("interfaces", [])), a.get("uptime", ""),
                ])
        paths.append(path)

        # 安全审计
        path2 = os.path.join(self.output_dir, f"安全审计_{ts}.csv")
        with open(path2, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["设备IP", "类别", "严重度", "详情", "修复建议"])
            for fi in audit_findings:
                w.writerow([fi["host"], fi["category"], fi["severity"],
                           fi["detail"], fi["suggestion"]])
        paths.append(path2)

        # 端口扫描
        path3 = os.path.join(self.output_dir, f"端口扫描_{ts}.csv")
        with open(path3, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["IP", "端口", "状态"])
            for pr in port_results:
                for r in pr:
                    w.writerow([r["host"], r["port"], r["status"]])
        paths.append(path3)

        logger.info(f"CSV报告已导出: {', '.join(paths)}")
        return paths

    def _export_xlsx(self, assets, audit_findings, port_results):
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = os.path.join(self.output_dir, f"安全运维巡检报告_{ts}.xlsx")
        wb = Workbook()

        # ---- Sheet 1: 资产台账 ----
        ws1 = wb.active
        ws1.title = "资产台账"
        headers = ["IP", "厂商", "角色", "型号", "序列号", "软件版本",
                    "CPU使用率", "内存使用率", "接口数", "设备运行时长"]
        self._write_xl_header(ws1, headers)
        rows = []
        for a in assets:
            rows.append([
                a["host"], a["vendor"], a["role"], a["model"], a["sn"],
                a["software_version"],
                f"{a['cpu_usage_pct']}%", f"{a['memory_usage_pct']}%",
                len(a.get("interfaces", [])),
                a.get("uptime", ""),
            ])
        self._write_xl_rows(ws1, rows)
        self._auto_width(ws1)

        # ---- Sheet 2: 安全审计发现 ----
        ws2 = wb.create_sheet("安全审计")
        headers2 = ["设备IP", "类别", "严重度", "详情", "修复建议"]
        self._write_xl_header(ws2, headers2, "C00000")
        rows2 = []
        for f in audit_findings:
            rows2.append([
                f["host"], f["category"], f["severity"],
                f["detail"], f["suggestion"],
            ])
        self._write_xl_rows(ws2, rows2)
        self._auto_width(ws2)

        # ---- Sheet 3: 端口扫描 ----
        ws3 = wb.create_sheet("端口扫描")
        headers3 = ["IP", "端口", "状态"]
        self._write_xl_header(ws3, headers3, "548235")
        rows3 = []
        for pr in port_results:
            for r in pr:
                rows3.append([r["host"], r["port"], r["status"]])
        self._write_xl_rows(ws3, rows3)
        self._auto_width(ws3)

        wb.save(path)
        logger.info(f"Excel巡检报告已导出: {path}")
        return path

    @staticmethod
    def _xl_border():
        return Border(
            left=Side(style="thin"), right=Side(style="thin"),
            top=Side(style="thin"), bottom=Side(style="thin"),
        )

    @staticmethod
    def _write_xl_header(ws, headers, fill_color="4472C4"):
        hf = Font(bold=True, color="FFFFFF", size=10)
        hfill = PatternFill(start_color=fill_color, end_color=fill_color, fill_type="solid")
        for col, h in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=h)
            cell.font = hf
            cell.fill = hfill
            cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.border = ExcelReporter._xl_border()

    @staticmethod
    def _write_xl_rows(ws, data, start_row=2):
        border = ExcelReporter._xl_border()
        for r, row_data in enumerate(data, start_row):
            for c, value in enumerate(row_data, 1):
                cell = ws.cell(row=r, column=c, value=value)
                cell.alignment = Alignment(vertical="center")
                cell.border = border

    @staticmethod
    def _auto_width(ws):
        for col_cells in ws.columns:
            max_len = 0
            for cell in col_cells:
                if cell.value:
                    max_len = max(max_len, len(str(cell.value)))
            if max_len > 0:
                ws.column_dimensions[col_cells[0].column_letter].width = min(max_len + 3, 40)
