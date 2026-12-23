# 实物状态仿真与动态渲染（展示原型 v0.1 · 独立工具）

> **位置**：`tools/state-render/` —— 独立的展示能力，**不隶属任何示例**；`examples/555-breathing-led/`（555 v0.2）只是首个输入样例（555 是示例，且按选型记录是反面案例，两者不捆绑）。
> **阶段：进行中（2026-12-23 起）**。这是能力展示原型，**不是仿真证据**：电气数值以输入样例的行为级 / ngspice 结果为准。
> 目的：把「原始设计数据 + 材料/工艺参数 + 仿真结果」变成一个可交互的页面——让非专业用户「看见」材料/工艺/电气状态的关系（材料选择 → 计算 → 可视化）。

## 与示例的关系（解耦）

- 本工具默认输入：`examples/555-breathing-led/`（读其 `deliverables/` 导出件与 `sim/ngspice/` 波形）。这只是**首个样例**，不是本工具的归属。
- 换输入样例：设环境变量 `SR_SAMPLE=<示例目录>`（该目录下需有 `deliverables/`，可选 `sim/ngspice/`），三个脚本均遵守。
- 渲染、材料槽与 Laplace 推导是通用逻辑；555 的数值（LED 电流/频率等）只来自该样例的仿真结果，不属于本工具本体。

## 内容

| 文件 | 说明 |
| --- | --- |
| `backend.py` | 后端工艺计算：读 `材料工艺.json` → 材料槽（FR-4、铜箔、阻焊、表面处理、丝印）；SymPy 推导 RC 积分段 H(s)/极点/阶跃响应；读 555 v0.2 原始对象计数 → `后端工艺计算.json` |
| `材料工艺.json` | 材料/工艺基线：FR-4 基材、1 oz 铜、绿油、ENIG、白丝印及可选工艺（公开典型值量级，正式引用前按供应商 datasheet 替换） |
| `compare_ngspice.py` | 从 ngspice 波形提取指标，与行为级结果对照 → `对照结果.json` |
| `build_ir.py` | 读样例导出件（Gerber/epro2/网表/BOM）、材料与结果 → `ir.json` + `渲染/ir-data.js` |
| `render/` | Three.js 页面：`index.html`（本地直接打开即可，无需服务器）、`app.js`、`lib/three.min.js`、`ir-data.js`、`preview.png`（页面加载截图） |
| `ir.json` / `对照结果.json` / `后端工艺计算.json` | 原型生成的数据（可重跑） |

页面功能：按工艺切换（基材 / 阻焊色 / 表面处理 / 丝印 / 铜厚）实时换材质与材料槽读数；LED 按 ngspice 频率/占空比脉动；侧栏含材料槽、H(s)、ngspice 指标、ngspice vs 行为级对照表、波形（4.2 V / 5.0 V）。

## 打开与复现

- **看页面**：直接打开 `渲染/index.html`（file:// 即可，数据在 `渲染/ir-data.js`）。
- **重跑后端**（需要 Python + sympy）：
  ```bash
  cd tools/state-render
  python backend.py
  ```
- **重跑 ngspice 对照**（需要 ngspice；先按 `../555-breathing-led/sim/ngspice/README.md` 跑出波形 CSV）：
  ```bash
  python compare_ngspice.py
  ```
- **重建 IR**（需要 numpy、openpyxl；若波形 CSV 不在 `../555-breathing-led/sim/ngspice/`，`波形` 字段为 null，可先跑 ngspice）：
  ```bash
  python build_ir.py
  ```

## 边界（重要）

- **仅展示层，不作为仿真证据**；数值以行为级 / ngspice 结果为准。
- 不含 PCB 场/热/机械仿真；不是打板验证。
- 尚未完成：元器件手册摘要补全（当前 3/10 类）、参数表、应力/降额/损毁判定、逐器件状态渲染。
- 材料参数为公开典型值量级，非供应商实测；渲染页截图见 `渲染/preview.png`。
