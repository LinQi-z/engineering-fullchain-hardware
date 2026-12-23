#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""构建统一实物状态模型 IR（原始对象 + 材料槽 + 仿真结果）。

输入：样本 Gerber.zip / .epro2(.epru) / 网表 / BOM + 材料工艺.json + 结果/*.json
输出：结果/ir.json 与 渲染/ir-data.js（给 Three.js 页面直接加载，避免 file:// fetch 被拦）
"""
import json
import os
import re
import zipfile
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent  # 仓库根
# 首次输入样例：555 v0.2；本工具与具体示例解耦，可用 SR_SAMPLE 指向别的示例目录
SAMPLE_ROOT = Path(os.environ.get("SR_SAMPLE", str(ROOT / "examples" / "555-breathing-led")))
SAMPLE = SAMPLE_ROOT / "deliverables"
RES = HERE


def gerber_parse(text):
    # aperture defs
    aps = {}
    for m in re.finditer(r"%ADD(\d+)([CRO]),([0-9.]+)(?:X([0-9.]+))?\*%", text):
        code, kind, w, h = m.groups()
        aps[int(code)] = {"shape": kind, "w": float(w), "h": float(h) if h else float(w)}
    cur = None
    x = y = 0.0
    segs, flashes = [], []
    for line in text.splitlines():
        for cmd in line.split("*"):
            cmd = cmd.strip()
            if not cmd:
                continue
            m = re.match(r"^D(\d+)$", cmd)
            if m:
                n = int(m.group(1))
                if n >= 10:
                    cur = n
                continue
            m = re.search(r"X(-?\d+)Y(-?\d+)", cmd)
            if not m:
                continue
            nx, ny = int(m.group(1)) / 1e5, int(m.group(2)) / 1e5
            if "D01" in cmd or "D1" in cmd:
                segs.append([round(x, 4), round(y, 4), round(nx, 4), round(ny, 4)])
            elif "D03" in cmd or "D3" in cmd:
                ap = aps.get(cur, {"shape": "C", "w": 0.2, "h": 0.2})
                flashes.append({"x": round(nx, 4), "y": round(ny, 4), **ap})
            x, y = nx, ny
    xs = [p for s in segs for p in (s[0], s[2])] + [f["x"] for f in flashes]
    ys = [p for s in segs for p in (s[1], s[3])] + [f["y"] for f in flashes]
    bbox = [min(xs), min(ys), max(xs), max(ys)] if xs else None
    return {"segments": segs, "flashes": flashes, "apertures": aps, "bbox": bbox,
            "segments_n": len(segs), "flashes_n": len(flashes)}


def parse_gerber_zip():
    out = {}
    with zipfile.ZipFile(SAMPLE / "555呼吸灯板_Gerber.zip") as z:
        for n in z.namelist():
            if n.upper().endswith((".GTL", ".GBL", ".GTO", ".GBO", ".GTS", ".GBS", ".GKO", ".GDD", ".GDL", ".GTP")):
                out[n] = gerber_parse(z.read(n).decode("utf-8", "replace"))
    return out


def parse_netlist():
    text = (SAMPLE / "555呼吸灯板_net.net").read_text(encoding="utf-8", errors="replace")
    lines = [l.strip() for l in text.splitlines()]
    comps = []
    for i, l in enumerate(lines):
        if l == "DESIGNATOR" and i + 1 < len(lines) and lines[i + 1]:
            comps.append(lines[i + 1])
    nets = {}
    i = 0
    while i < len(lines):
        if lines[i] == "(":
            j = i + 1
            body = []
            while j < len(lines) and lines[j] != ")":
                if lines[j]:
                    body.append(lines[j])
                j += 1
            if body:
                nets[body[0]] = body[1:]
            i = j
        i += 1
    return {"components": sorted(set(comps)), "components_n": len(set(comps)), "nets": nets, "nets_n": len(nets)}


def parse_epru():
    with zipfile.ZipFile(SAMPLE / "555呼吸灯板_v0.2.epro2") as z:
        name = next(n for n in z.namelist() if n.endswith(".epru"))
        text = z.read(name).decode("utf-8", "replace")
    cnt = Counter()
    for line in text.splitlines():
        if "||" not in line:
            continue
        try:
            o = json.loads(line.split("||")[0])
            cnt[o.get("type", "?")] += 1
        except Exception:
            pass
    keep = ["COMPONENT", "PAD", "PAD_NET", "NET", "VIA", "TRACK", "LINE", "WIRE", "FOOTPRINT", "PART", "DOCHEAD"]
    return {"epru_name": name, "record_types": {k: cnt.get(k, 0) for k in keep}, "records_total": sum(cnt.values())}


def parse_bom():
    rows = []
    try:
        import openpyxl
        wb = openpyxl.load_workbook(SAMPLE / "555呼吸灯板_BOM.xlsx", data_only=True)
        ws = wb.active
        rows = [[c for c in r] for r in ws.iter_rows(max_row=30, values_only=True)]
    except Exception as e:
        return {"error": str(e)}
    return {"rows": rows}


def wave(path, n=320):
    if path is None:
        return None
    raw = np.loadtxt(path)
    step = max(1, len(raw) // n)
    raw = raw[::step]
    return {"t": raw[:, 0].round(3).tolist(), "out_v": raw[:, 1].round(3).tolist(),
            "base_v": raw[:, 5].round(3).tolist(), "led_mA": (raw[:, 7] * 1000).round(2).tolist()}


def wave_file(name):
    """波形 CSV：优先本目录；否则从 ../555-breathing-led/sim/ngspice/ 找（需先跑 ngspice）。"""
    for p in (RES / name, SAMPLE_ROOT / "sim" / "ngspice" / name):
        if p.exists():
            return p
    return None


def main():
    material = json.loads((RES / "后端工艺计算.json").read_text(encoding="utf-8"))
    cmp_ = json.loads((RES / "对照结果.json").read_text(encoding="utf-8"))
    ir = {
        "schema": "physical-state-ir/1.0",
        "note": "唯一真相：原始对象 + 材料槽 + 工艺 + 结果。渲染层只读本文件/ir-data.js，不自行编造数据。",
        "原始对象": {
            "gerber": parse_gerber_zip(),
            "netlist": parse_netlist(),
            "epru": parse_epru(),
            "bom": parse_bom(),
        },
        "材料槽": material["材料槽"],
        "材料库": json.loads((HERE / "材料工艺.json").read_text(encoding="utf-8")),
        "工艺选项": json.loads((HERE / "材料工艺.json").read_text(encoding="utf-8"))["process_options"],
        "拉普拉斯线性段": material["拉普拉斯线性段"],
        "仿真结果": cmp_,
        "波形": {"4.2": wave(wave_file("555_v0.2_ngspice.csv")), "5.0": wave(wave_file("555_v0.2_ngspice_5V.csv"))},
    }
    (RES / "ir.json").write_text(json.dumps(ir, ensure_ascii=False, indent=2), encoding="utf-8")
    outdir = HERE / "渲染"
    outdir.mkdir(exist_ok=True)
    (outdir / "ir-data.js").write_text("window.PHYSICAL_STATE_IR = " + json.dumps(ir, ensure_ascii=False) + ";\n", encoding="utf-8")
    print("ir.json", (RES / "ir.json").stat().st_size, "B; gerber layers", len(ir["原始对象"]["gerber"]),
          "nets", ir["原始对象"]["netlist"]["nets_n"], "components", ir["原始对象"]["netlist"]["components_n"])
    print("gerber bbox:", next(iter(ir["原始对象"]["gerber"].values()))["bbox"] if ir["原始对象"]["gerber"] else None)


if __name__ == "__main__":
    main()
