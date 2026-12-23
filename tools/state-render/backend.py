#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""实物状态仿真 · 后端工艺计算（ngspice + Python/SymPy 路线，2026-12-23）

做三件事：
1. 读 材料工艺.json，按用户选择的工艺实例化「材料槽」（外观 + 物理内禀）。
2. 用 SymPy 做线性段 s 域推导：RC 积分器 H(s)、极点、阶跃响应、逆 Laplace。
3. 读 555 v0.2 样本的原始数据（网表/ Gerber 条目 / epro2 大小），把对象计数写进 IR。

用法：python backend.py [--process FR-4,...] [--out 结果/后端工艺计算.json]
"""
import argparse
import json
import os
import re
import sys
import zipfile
from pathlib import Path

import sympy as sp

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent  # 仓库根
# 首次输入样例：555 v0.2（示例/反面案例）；本工具与具体示例解耦，可用 SR_SAMPLE 指向别的示例目录
SAMPLE_ROOT = Path(os.environ.get("SR_SAMPLE", str(ROOT / "examples" / "555-breathing-led")))
SAMPLE = SAMPLE_ROOT / "deliverables"
MATERIALS = HERE / "材料工艺.json"


def load_materials():
    return json.loads(MATERIALS.read_text(encoding="utf-8"))


def select_process(data, overrides):
    proc = dict(data["baseline_process"])
    proc.update(overrides or {})
    opts = data["process_options"]
    for k, v in proc.items():
        if k in opts and v not in opts[k]:
            raise ValueError(f"工艺选项 {k}={v!r} 不在可选值 {opts[k]} 中")
    return proc


def material_slots(data, proc):
    base = data["base_materials"][proc["base_material"]]
    cu = data["copper"]
    mask = data["solder_mask"]
    finish = data["surface_finish"][proc["surface_finish"]]
    silk = data["silkscreen"]["colors"][proc["silkscreen_color"]]
    t_cu_um = proc["copper_thickness_oz"] * cu["oz_to_um"]
    rho = cu["resistivity_ohm_m_20c"]
    sheet_r = rho / (t_cu_um * 1e-6)  # ohm/sq
    # 10 mm x 0.3 mm 走线电阻（乘方数）
    squares = 10.0 / 0.3
    return {
        "工艺": proc,
        "基材": {
            "材料": proc["base_material"],
            "名称": base["name"],
            "Dk": base["dk"],
            "Df": base["df"],
            "Tg_C": base["tg_c"],
            "导热_W_mK": base["thermal_conductivity_w_mk"],
            "CTE_ppm_K": base["cte_ppm_k"],
            "密度_kg_m3": base["density_kg_m3"],
            "外观": base["appearance"],
        },
        "铜箔": {
            "厚度_um": t_cu_um,
            "方阻_ohm_sq_20C": round(sheet_r, 6),
            "方阻_ohm_sq_50C": round(sheet_r * (1 + cu["temp_coeff_per_k"] * 30), 6),
            "10mm×0.3mm走线电阻_ohm": round(sheet_r * squares, 4),
            "导热_W_mK": cu["thermal_conductivity_w_mk"],
            "外观": cu["appearance"],
        },
        "阻焊": {
            "颜色": proc["solder_mask_color"],
            "厚度_um": mask["thickness_um_default"],
            "Dk": mask["dk"],
            "Df": mask["df"],
            "外观": {**mask["colors"][proc["solder_mask_color"]],
                     "roughness": mask["roughness"], "metallic": mask["metallic"]},
        },
        "表面处理": {
            "类型": proc["surface_finish"],
            "名称": finish["name"],
            "接触电阻_mohm": finish["contact_resistance_mohm"],
            "外观": finish["appearance"],
        },
        "丝印": {
            "颜色": proc["silkscreen_color"],
            "外观": {**silk, "roughness": data["silkscreen"]["roughness"],
                     "metallic": data["silkscreen"]["metallic"]},
        },
    }


def laplace_linear():
    s, t = sp.symbols("s t")
    R3, C2 = sp.symbols("R3 C2", positive=True)
    H = 1 / (1 + s * R3 * C2)
    tau = R3 * C2
    denom = sp.fraction(sp.together(H))[1]
    pole = sp.solve(denom, s)[0]
    step = sp.apart(1 / (s * (1 + s * tau)), s)
    step_t = sp.inverse_laplace_transform(step, s, t)
    return {
        "模型": "RC 积分器（R3=10kΩ、C2=100uF，节点 BASE）：H(s)=V_BASE(s)/V_OUT(s)",
        "H_s": str(H),
        "H_s_数值": str(sp.simplify(H.subs({R3: 10000, C2: 100e-6}))),
        "tau_s": str(tau),
        "极点": str(pole),
        "极点数值": {"R3": 10000, "C2": 100e-6, "tau_s": 1.0, "pole_rad_s": -1.0},
        "阶跃响应": str(sp.simplify(step_t)),
        "阶跃响应_数值": str(sp.simplify(step_t.subs({R3: 10000, C2: 100e-6}))),
        "阶跃响应数值": "1 - exp(-t/tau)（t 单位 s）",
    }


def raw_objects():
    net = (SAMPLE / "555呼吸灯板_net.net").read_text(encoding="utf-8", errors="replace")
    components = re.findall(r"^X(\S+)", net, flags=re.M) or re.findall(r"^U\d", net, flags=re.M)
    nets = [line.split()[1] for line in net.splitlines()
            if line.startswith(NET_LINE := "(")] if False else []
    nets = re.findall(r"\(\s*([A-Za-z0-9_]+)\s*$", net, flags=re.M)
    with zipfile.ZipFile(SAMPLE / "555呼吸灯板_Gerber.zip") as z:
        gerber = [{"name": n.filename, "bytes": n.file_size} for n in z.infolist() if not n.is_dir()]
    epro = SAMPLE / "555呼吸灯板_v0.2.epro2"
    step = SAMPLE / "555呼吸灯板_3D.step"
    return {
        "网表": "555呼吸灯板_net.net",
        "网表网络数": len(set(nets)),
        "网表网络": sorted(set(nets)),
        "Gerber条目": gerber,
        "epro2_bytes": epro.stat().st_size if epro.exists() else None,
        "STEP_bytes": step.stat().st_size if step.exists() else None,
        "仿真CSV": sorted(p.name for p in (SAMPLE_ROOT / "sim" / "ngspice").glob("*.csv")) if (SAMPLE_ROOT / "sim" / "ngspice").exists() else [],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--process", default="", help="覆盖项，形如 base_material=FR-4,copper_thickness_oz=2")
    ap.add_argument("--out", default=str(HERE / "后端工艺计算.json"))
    args = ap.parse_args()
    overrides = {}
    for kv in filter(None, args.process.split(",")):
        k, v = kv.split("=", 1)
        cur = json.loads(MATERIALS.read_text(encoding="utf-8"))["baseline_process"].get(k)
        overrides[k] = int(v) if isinstance(cur, int) else v
    data = load_materials()
    proc = select_process(data, overrides)
    result = {
        "schema": "physical-state-ir/1.0",
        "生成": "backend.py · ngspice + Python/SymPy 路线",
        "材料槽": material_slots(data, proc),
        "拉普拉斯线性段": laplace_linear(),
        "原始对象": raw_objects(),
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"written {out} ({out.stat().st_size} B)")
    print(json.dumps({
        "工艺": proc,
        "方阻_ohm_sq_20C": result["材料槽"]["铜箔"]["方阻_ohm_sq_20C"],
        "H_s": result["拉普拉斯线性段"]["H_s"],
        "极点": result["拉普拉斯线性段"]["极点"],
        "阶跃响应": result["拉普拉斯线性段"]["阶跃响应"],
        "Gerber条目数": len(result["原始对象"]["Gerber条目"]),
        "网表网络数": result["原始对象"]["网表网络数"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
