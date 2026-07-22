# 企业内网安全自动化运维系统

基于 Python + Netmiko 的多厂商网络设备安全自动化运维平台，支持华为 VRP / 迪普 DPOS，将人工资产统计、安全巡检、配置备份等重复性工作自动化。

## 技术栈

- Python 3.9+
- Netmiko（多厂商 SSH 交互）
- OpenPyXL（Excel 自动化报表）
- Paramiko（底层 SSH 传输）
- 支持设备：华为路由器/交换机、迪普防火墙

## 核心功能

| 模块 | 功能 | 说明 |
|------|------|------|
| 资产采集 | 硬件信息自动提取 | 型号 / SN / CPU / 内存 / 接口 / 运行配置 |
| 配置备份 | 配置自动存档 + 差异对比 | Git-like diff，变更可追溯 |
| 安全审计 | 基线规则合规检查 | ACL策略 / 不安全协议 / 密码策略 / 日志审计 |
| 端口扫描 | 高危端口探测 | 从运维主机视角检测开放端口 |
| 报告导出 | Excel 三大表单 | 资产台账 / 安全发现 / 端口扫描结果 |
| 模拟模式 | 无设备全流程演示 | 内置完整模拟数据，一键跑通 |

## 快速开始

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 编辑设备清单
# 修改 config/devices.csv，填写你的设备信息

# 3. 运行（默认模拟模式）
python main.py

# 4. 或切换到真实设备模式
# 将 main.py 中的 USE_MOCK = False

# 5. 查看 output/ 目录下的 Excel 报告和日志
```

## 项目结构

```
enterprise-network-sec-ops/
├── config/
│   ├── devices.csv            # 设备清单
│   └── baseline.json          # 安全基线规则（可自定义）
├── core/
│   ├── connector.py           # SSH连接层（华为/迪普/模拟）
│   ├── collector.py           # 资产信息采集
│   ├── backup.py              # 配置备份+差异对比
│   ├── auditor.py             # 安全基线审计 + 端口扫描
│   └── reporter.py            # Excel报告生成
├── utils/
│   ├── parser.py              # 命令行输出结构化解析
│   └── logger.py              # 统一日志
├── tests/
│   └── test_parser.py         # 解析器单元测试
├── docs/                      # 拓扑图与截图
├── output/                    # 运行产出（自动生成）
├── main.py                    # 主入口
└── requirements.txt
```

## 安全基线规则

`config/baseline.json` 支持自定义以下检查项：

- ACL 访问控制策略存在性检查
- Telnet/FTP/HTTP/SNMPv1-v2c 等不安全协议检测
- VTY 线路入站 ACL 绑定检查
- 密码加密存储检查
- NTP 时间同步 / 集中日志配置检查
- CPU > 80% / 内存 > 80% 资源告警阈值

## 运行单元测试

```bash
python tests/test_parser.py
```

## 演示效果

模拟模式下运行 `python main.py` 后：

1. 控制台输出每台设备的连接/采集/审计/备份进度
2. `output/` 目录生成 Excel 巡检报告（资产台账 + 安全审计 + 端口扫描）
3. `output/configs/` 目录保存设备配置备份
4. `output/` 目录保存完整运行日志

## 许可证

仅供学习与项目展示使用。
