#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""对照 ngspice 器件级瞬态与行为级模型（555 v0.2，VCC=4.2V 与 5.0V）。"""
import json
import os
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent  # 仓库根
# 首次输入样例：555 v0.2；本工具与具体示例解耦，可用 SR_SAMPLE 指向别的示例目录
SAMPLE = Path(os.environ.get("SR_SAMPLE", str(ROOT / "examples" / "555-breathing-led")))
OUT = HERE / "对照结果.json"
NG = SAMPLE / "sim" / "ngspice"
FILES = {
    4.2: NG / "555_v0.2_ngspice.csv",
    5.0: NG / "555_v0.2_ngspice_5V.csv",
}


def load_ng(path):
    raw = np.loadtxt(path)
    t = raw[:, 0]
    out = raw[:, 1]
    thresh = raw[:, 3]
    base = raw[:, 5]
    iled = raw[:, 7]  # i(Vled) 正值 = 从 VCC 流向 LED
    return t, out, thresh, base, iled


def metrics(t, out, base, iled):
    t0 = t[-1] * 0.6
    w = t >= t0
    tw, outw, basew, iw = t[w], out[w], base[w], iled[w]
    mid = (outw.max() + outw.min()) / 2
    hi = outw > mid
    rises = np.flatnonzero(hi[1:] & ~hi[:-1]) + 1
    periods = np.diff(tw[rises]) if len(rises) >= 2 else np.array([])
    return {
        "t_window_s": [round(float(t0), 2), round(float(t[-1]), 2)],
        "freq_hz": round(float(1 / np.mean(periods)), 4) if len(periods) else None,
        "period_s": round(float(np.mean(periods)), 4) if len(periods) else None,
        "duty_out": round(float(np.mean(hi)), 4),
        "out_high_v": round(float(outw.max()), 3),
        "out_low_v": round(float(outw.min()), 3),
        "base_min_v": round(float(basew.min()), 3),
        "base_max_v": round(float(basew.max()), 3),
        "led_i_max_mA": round(float(iw.max() * 1000), 3),
        "led_i_avg_mA": round(float(iw.mean() * 1000), 3),
        "led_conduct_pct": round(float(np.mean(iw > 0) * 100), 1),
    }


def main():
    beh = json.loads((SAMPLE / "sim" / "sim_555_results.json").read_text(encoding="utf-8"))
    rows = []
    for vcc, path in FILES.items():
        t, out, thresh, base, iled = load_ng(path)
        b = next(r for r in beh if abs(r["vcc"] - vcc) < 1e-9)
        rows.append({
            "vcc": vcc,
            "ngspice": metrics(t, out, base, iled),
            "行为级": {
                "freq_hz": b["freq_hz"], "period_s": b["period_s"], "duty_out": b["duty_out"],
                "out_high_v": b["out_high_v"], "out_low_v": b["out_low_v"],
                "vc2_min_v": b["vc2_min"], "vc2_max_v": b["vc2_max"],
                "led_i_max_mA": b["led_i_max_mA"], "led_i_avg_mA": b["led_i_avg_mA"],
                "led_conduct_pct": b["led_conduct_pct"],
            },
        })
    OUT.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(rows, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
