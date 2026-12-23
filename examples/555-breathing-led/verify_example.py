#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""校验 555 呼吸灯板示例：导出件 sha256 + 仿真结果是否满足「通过」。

用法（仓库根目录）:
    python examples/555-breathing-led/verify_example.py
只依赖标准库；不需要 EDA/ngspice（只读已提交的结果与导出件）。
"""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DELIVERABLES = HERE / "deliverables"

EXPECTED_SHA256 = {
    "555呼吸灯板_Gerber.zip": "21B14A09E16A1809481127D724627EB4FD43D6525BDABD1E3A90CF1701185C19",
    "555呼吸灯板_BOM.xlsx": "15981F4713B07333EAF7DCCABF6E709001459E3524B7EEFC8A48255D5B8E9BB4",
    "555呼吸灯板_PnP.xlsx": "010906FE810E4FF00416A600C130939DEEF931E545C0806D0B7FC549E509B4C1",
    "555呼吸灯板_net.net": "52CE2669F0B25AE4A11412BEB7FB688F272E1D0EBBFEF6BAD567EB0E87DACFBF",
    "555呼吸灯板_原理图.png": "CA6ACF837B8E6745CA117762347AA47E96F9510A5CC45905DA15A544D80929C4",
    "555呼吸灯板_v0.2.epro2": "DCDF4BB1F3FD7DE2A8ABCEA6AB34BAB0934EE69A1F09DF02C949CEE899BAF254",
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def check_deliverables():
    ok = True
    for name, want in EXPECTED_SHA256.items():
        p = DELIVERABLES / name
        if not p.exists():
            print(f"MISSING  {name}")
            ok = False
            continue
        got = sha256(p)
        if got != want:
            print(f"FAIL     {name}: sha256 {got} != {want}")
            ok = False
        else:
            print(f"OK       {name}")
    return ok


def check_sims():
    ok = True
    beh = json.loads((HERE / "sim" / "sim_555_results.json").read_text(encoding="utf-8"))
    for r in beh:
        passed = r["led_i_avg_mA"] > 0 and r["led_conduct_pct"] > 0
        print(f"{'OK  ' if passed else 'FAIL'} 行为级 {r['vcc']}V: LED avg {r['led_i_avg_mA']} mA, conduct {r['led_conduct_pct']}%")
        ok = ok and passed
    comp = json.loads((HERE / "sim" / "ngspice" / "ngspice_compare.json").read_text(encoding="utf-8"))
    for r in comp:
        n = r["ngspice"]
        passed = n["led_i_avg_mA"] > 0 and n["led_conduct_pct"] > 0
        print(f"{'OK  ' if passed else 'FAIL'} ngspice {r['vcc']}V: LED avg {n['led_i_avg_mA']} mA, conduct {n['led_conduct_pct']}%")
        ok = ok and passed
    return ok


def main():
    ok = check_deliverables()
    ok = check_sims() and ok
    print("RESULT:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
