# Agent 端到端工作流（555 呼吸灯板 v0.2 的实际做法）

> 目的：把「一句需求 → 原理图/PCB/制造文件 → 仿真验证 → 返修」这条 Agent 工作流写清楚，说明每个阶段做什么、用什么工具、产出什么、在哪一步需要人。
> 赛道定位：AI Agent 赛道 · 方向 1「许愿式硬件开发」。本文记录的是**实际跑通的流程**（2026-12-22 ~ 12-23），不是预设脚本。

## 流程总览

```
提示词 → 需求拆解 → 选型/手册门禁 → 建工程 → 放器件/连线 → ERC → PCB 导入/布线/DRC → 制造导出
        → 行为级仿真 → ngspice 器件级验证 → 不通过则返修 → 交付标注与记录
```

## 0. 入口与工具

1. 安装嘉立创EDA专业版（实测 v4.1.128，国内版 `lceda-pro`）。
2. Agent 读 [`AGENTS.md`](../AGENTS.md) → [`skills/easyeda-cli/SKILL.md`](../skills/easyeda-cli/SKILL.md)，经 `bin/eda.ps1`（Windows）/`bin/eda.sh` 调用 CLI；MCP 型 Agent 见 [`mcp/README.md`](../mcp/README.md)。
3. 仿真工具：Python/numpy（行为级）、ngspice 46（器件级，可选）。

## 1. 需求拆解

- 输入：一句自然语言提示词（`examples/555-breathing-led/设计说明.md`「提示词」）。
- Agent 产出：功能指标（锂电供电、Type-C 充电、555 呼吸灯）、约束（未打板可接受、需要仿真）、电路骨架（555 无稳态 + RC 积分 + 驱动 + LED）。
- 选型：查系统库器件（`LIB_Device.getByLcscIds`）确认 LCSC 编号/封装/参数。
- **门禁（硬约束）**：选型确认后先下载数据手册并写摘要；没有手册的器件不进原理图（本示例 v0.2 冻结，此项作为后续流程要求）。

## 2. 原理图与 PCB（嘉立创EDA CLI）

实际调用（详见 `examples/555-breathing-led/设计说明.md` 的 API 记录）：

- 建工程/建板：`eda.dmt_Project.createProject(...)`、`eda.dmt_Board.createBoard()`
- 放器件：`eda.sch_SourcePrimitiveComponent.add({...})`
- 连线：`eda.sch_SourcePrimitiveWire.add({...})`（先 `sch_SourcePin.getGeometry` 取引脚坐标）
- 改值：`eda.sch_SourcePrimitiveComponent.replace({...})`
- 检查：`SCH_Netlist.getNetlist('Protel2')` 回读网络；`SCH_Drc.check(...)` 跑 ERC
- PCB：`pcb_Document.importChanges(undefined,true)` → `startAutoRouting(...)` → `pcb_Drc.check(...)`
- 导出：`pcb_ManufactureData.getGerberFile/getBomFile/getPickAndPlaceFile/get3DFile/getNetlistFile`、`sch_ManufactureData.getPngFile`、`sys_FileManager.getProjectFileByProjectUuid(..., 'epro2')`

产出：`examples/555-breathing-led/deliverables/`（Gerber.zip / BOM.xlsx / PnP.xlsx / net.net / 原理图.png / v0.2.epro2；STEP 未入库）。

## 3. 仿真闭环（本示例的关键）

- **行为级**：`python sim/sim_555.py` → `sim_555_results.json` + 两份波形 CSV（4.2 V / 5.0 V）。
- **器件级**：`cd sim/ngspice && ngspice_con.exe -b 555_v0.2_ngspice.cir` → 波形 CSV，对照结果见 `sim/ngspice/ngspice_compare.json`。
- **验证脚本**：`python examples/555-breathing-led/verify_example.py` —— 校验导出件 sha256 与行为级/ngspice 结果（LED 电流/导通 > 0）。

**闭环证据（v0.1 → v0.2）**：

| 版本 | 方案 | 结构检查 | 行为级仿真 | 动作 |
| --- | --- | --- | --- | --- |
| v0.1 | Q1 射随驱动 | 11 网络、ERC 1 warning、DRC 0 | **不通过**：RC 节点最大 1.91 V@4.2 V，射随+LED 需 ≥2.7 V，LED 电流 0 | 依据失败原因改版 |
| v0.2 | Q1 低边共射 + Re=100 Ω、R4=100 Ω、LED 阳极接 VCC | 12 网络、ERC 1 warning、DRC 0、13 器件 | **通过**；ngspice 亦通过（行为级偏保守） | 冻结 |

## 4. 交付与标注

- 标注口径：**仿真通过（行为级 + 器件级，未打板）**；不把仿真当打板验证。
- 记录：`开发记录.md`（时间线 + 功能日志）、`设计说明.md`、`仿真报告.md`。
- 已知限制（未打板、TP4056/电池路径未仿真、NE555 4.2 V 低于规格）在各文档明确写出。

## 5. 当前自动化程度（诚实标注）

| 阶段 | 自动化 |
| --- | --- |
| 行为级仿真 / ngspice 对照 / 导出件与结果校验 | **脚本可复现**（`sim_555.py`、`ngspice` 网表、`verify_example.py`） |
| 选型查库、原理图/PCB/ERC/DRC/导出 | **CLI + Agent 交互执行**，本示例已实跑；**尚未封装成一键脚本** |
| 需求拆解/改版决策 | Agent 推理 + 人确认；失败→改版的判断记录在 `开发记录.md` |

> 后续：把 EDA 步骤封装成可重复执行脚本（同一云端工程/`.epro2` 输入 → 导出件输出），并把「手册门禁 → 参数表 → 应力/降额」接入仿真闭环。
