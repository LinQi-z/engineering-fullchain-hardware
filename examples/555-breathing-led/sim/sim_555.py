"""555 astable + RC integrator + low-side common-emitter driver + LED 行为级数值仿真（v0.2）。

v0.2 电路：Q1 S8050 改低边共射，发射极串 Re=R5=100Ω 到 GND；
LED 阳极接 VCC，阴极经 R4=100Ω 到 Q1 集电极；基极接 RC 节点。
模型假设（行为级，非晶体管级 SPICE）：
- NE555 无稳态：VOH = Vcc - 1.5 V，VOL = 0.1 V；阈值 1/3 Vcc、2/3 Vcc；
  充电 R1+R2，放电 R2；R1=10k, R2=100k, C1=10uF。
- 积分器：R3=10k, C2=100uF，对 pin3 输出做一阶 RC 积分（tau=1s）。
- 驱动级：Q1 S8050，Vbe=0.7 V，beta=100；Re=100Ω；R4=100Ω；LED 绿灯 Vf=2.0 V；Vce_sat=0.2 V。
  Vc2 <= Vbe 截止；否则 Ie=(Vc2-Vbe)/Re，Ic=min(beta/(beta+1)*Ie, (Vcc-Vf-Vce_sat)/R4)，
  Ib=Ie/(beta+1)（饱和时 Ib=Ie-Ic）。基极电流对 C2 的负载一并在 Vc2 微分方程里算入。
- 供电 Vcc 取 TP4056 OUT 端电池电压 4.2 V，另对比 5.0 V 台面电源。
"""
import json, csv
import numpy as np

R1, R2, R3, R4, RE = 10e3, 100e3, 10e3, 100.0, 100.0
C1, C2 = 10e-6, 100e-6
VBE, VF, VCESAT, BETA = 0.7, 2.0, 0.2, 100.0


def run(vcc, T=12.0, dt=1e-3):
    t = np.arange(0.0, T, dt)
    vc1 = 0.0
    vc2 = 0.0
    charging = True
    voh, vol = vcc - 1.5, 0.1
    out = np.empty_like(t)
    vc1s = np.empty_like(t)
    vc2s = np.empty_like(t)
    iled = np.empty_like(t)
    for i in range(len(t)):
        outv = voh if charging else vol
        out[i] = outv
        vc1s[i] = vc1
        vc2s[i] = vc2
        if vc2 > VBE:
            ie = (vc2 - VBE) / RE
            ic_lim = max(0.0, (vcc - VF - VCESAT) / R4)
            ic_active = BETA / (BETA + 1.0) * ie
            ic = min(ic_active, ic_lim)
            ib = ie - ic if ic >= ic_lim else ie / (BETA + 1.0)
            iled[i] = ic
        else:
            ib = 0.0
            iled[i] = 0.0
        if charging:
            vc1 += dt * (vcc - vc1) / ((R1 + R2) * C1)
            if vc1 >= 2.0 / 3.0 * vcc:
                charging = False
        else:
            vc1 += dt * (-vc1) / (R2 * C1)
            if vc1 <= 1.0 / 3.0 * vcc:
                charging = True
        vc2 += dt * ((outv - vc2) / R3 - ib) / C2
    # steady-state window: last 40%
    i0 = int(len(t) * 0.6)
    mid = (voh + vol) / 2.0
    rising = [i for i in range(max(1, i0), len(t)) if out[i] > mid and out[i - 1] <= mid]
    periods = np.diff(t[rising]) if len(rising) >= 2 else np.array([])
    duty = float(np.mean(out[i0:] > mid))
    freq = float(1.0 / np.mean(periods)) if len(periods) else 0.0
    w = slice(i0, None)
    res = {
        "version": "v0.2",
        "vcc": vcc,
        "voh": voh,
        "freq_hz": round(freq, 4),
        "period_s": round(float(np.mean(periods)), 4) if len(periods) else None,
        "duty_out": round(duty, 4),
        "vc2_min": round(float(np.min(vc2s[w])), 3),
        "vc2_max": round(float(np.max(vc2s[w])), 3),
        "vc2_ripple": round(float(np.max(vc2s[w]) - np.min(vc2s[w])), 3),
        "led_i_max_mA": round(float(np.max(iled[w]) * 1000), 3),
        "led_i_avg_mA": round(float(np.mean(iled[w]) * 1000), 3),
        "led_conduct_pct": round(float(np.mean(iled[w] > 0) * 100), 1),
        "out_high_v": round(voh, 2),
        "out_low_v": round(vol, 2),
        "model": {"R4_ohm": R4, "Re_ohm": RE, "Vbe_v": VBE, "Vf_v": VF, "Vce_sat_v": VCESAT, "beta": BETA},
    }
    return res, t, out, vc1s, vc2s, iled


def main():
    results = []
    for vcc in (4.2, 5.0):
        r, t, out, vc1, vc2, iled = run(vcc)
        results.append(r)
        with open(f"sim_555_vcc{vcc:.1f}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["t_s", "out_v", "vc1_v", "vc2_v", "led_i_mA"])
            for i in range(0, len(t), 10):
                w.writerow([f"{t[i]:.4f}", f"{out[i]:.4f}", f"{vc1[i]:.4f}", f"{vc2[i]:.4f}", f"{iled[i]*1000:.4f}"])
    print(json.dumps(results, ensure_ascii=False, indent=2))
    with open("sim_555_results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
