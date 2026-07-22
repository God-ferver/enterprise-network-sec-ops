import os
import difflib
from datetime import datetime
from utils.logger import get_logger

logger = get_logger()


class ConfigBackup:
    def __init__(self, backup_dir="output/configs"):
        self.backup_dir = backup_dir
        os.makedirs(backup_dir, exist_ok=True)

    def save(self, host, config_text):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{host}_{timestamp}.cfg"
        path = os.path.join(self.backup_dir, filename)
        with open(path, "w", encoding="utf-8") as f:
            f.write(config_text)
        logger.info(f"[{host}] 配置已备份: {filename}")
        return path

    def diff(self, host, current_config):
        """与上一次备份做差异对比"""
        files = sorted([
            f for f in os.listdir(self.backup_dir)
            if f.startswith(host.replace(".", "_"))
        ])
        if len(files) < 2:
            logger.info(f"[{host}] 无历史备份，跳过差异对比")
            return ""

        prev_path = os.path.join(self.backup_dir, files[-2])
        with open(prev_path, "r", encoding="utf-8") as f:
            prev_config = f.read()

        diff = difflib.unified_diff(
            prev_config.splitlines(keepends=True),
            current_config.splitlines(keepends=True),
            fromfile=files[-2],
            tofile="current",
        )
        diff_text = "".join(diff)
        if diff_text:
            logger.warning(f"[{host}] 配置发生变更:\n{diff_text[:500]}")
        else:
            logger.info(f"[{host}] 配置无变更")
        return diff_text
