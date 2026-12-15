"""Drenagem urbana: SWMM (via PySWMM) comparado ao método racional.
Bacia FICTÍCIA com 3 sub-bacias e 3 trechos de galeria. Chuva de projeto retangular."""
import json, os
from pyswmm import Simulation, Nodes, Links, Subcatchments

INP = """[TITLE]
Bacia ficticia - modelo de estudo

[OPTIONS]
FLOW_UNITS CMS
INFILTRATION HORTON
FLOW_ROUTING DYNWAVE
START_DATE 01/01/2026
START_TIME 00:00:00
END_DATE 01/01/2026
END_TIME 02:00:00
REPORT_START_DATE 01/01/2026
REPORT_START_TIME 00:00:00
SWEEP_START 01/01
SWEEP_END 12/31
WET_STEP 00:01:00
DRY_STEP 00:05:00
ROUTING_STEP 00:00:05

[RAINGAGES]
RG1 INTENSITY 0:05 1.0 TIMESERIES CHUVA

[TIMESERIES]
CHUVA 0:00 80
CHUVA 0:05 80
CHUVA 0:10 80
CHUVA 0:15 80
CHUVA 0:20 80
CHUVA 0:25 80
CHUVA 0:30 0
CHUVA 2:00 0

[SUBCATCHMENTS]
;;Name Raingage Outlet Area %Imperv Width %Slope CurbLen
S1 RG1 J1 3 55 150 2 0
S2 RG1 J2 4 70 200 2 0
S3 RG1 J3 2 40 120 3 0

[SUBAREAS]
;;Subcatch N-Imperv N-Perv S-Imperv S-Perv %ZeroImperv RouteTo
S1 0.013 0.2 1.5 5 25 OUTLET
S2 0.013 0.2 1.5 5 25 OUTLET
S3 0.013 0.2 1.5 5 25 OUTLET

[INFILTRATION]
S1 50 10 4 7 0
S2 50 10 4 7 0
S3 50 10 4 7 0

[JUNCTIONS]
;;Name Elev MaxDepth InitDepth SurDepth Aponded
J1 10.0 3 0 0 0
J2 9.5 3 0 0 0
J3 9.0 3 0 0 0

[OUTFALLS]
O1 8.5 FREE NO

[CONDUITS]
;;Name From To Length N InOff OutOff InitFlow MaxFlow
C1 J1 J2 200 0.013 0 0 0 0
C2 J2 J3 200 0.013 0 0 0 0
C3 J3 O1 200 0.013 0 0 0 0

[XSECTIONS]
C1 CIRCULAR 0.8 0 0 0 1
C2 CIRCULAR 1.0 0 0 0 1
C3 CIRCULAR 1.2 0 0 0 1

[REPORT]
CONTROLS NO
"""
os.makedirs("drenagem", exist_ok=True)
open("drenagem/bacia_ficticia.inp", "w").write(INP)

t, q, rain = [], [], []
areas = {"S1": 3, "S2": 4, "S3": 2}
with Simulation("drenagem/bacia_ficticia.inp") as sim:
    out = Nodes(sim)["O1"]; links = Links(sim)
    cap = {k: 0.0 for k in ["C1", "C2", "C3"]}
    t0 = None; step = 0
    for _ in sim:
        step += 1
        if t0 is None: t0 = sim.current_time
        if step % 12 == 0:  # amostra a cada ~1 min de simulação (passo de 5 s)
            t.append(round((sim.current_time - t0).total_seconds() / 60, 1))
            q.append(round(out.total_inflow, 4))
        for k in cap: cap[k] = max(cap[k], links[k].flow)
pico = max(q)
A = sum(areas.values())
C = sum(areas[k] * c for k, c in {"S1": .55, "S2": .70, "S3": .40}.items()) / A
racional = C * 80 * A / 360   # Q = C.i.A/360 (m3/s; i mm/h; A ha)
res = {"t_min": t, "q_swmm": q, "pico_swmm": pico, "pico_racional": round(racional, 3),
       "C": round(C, 3), "i_mm_h": 80, "area_ha": A, "pico_trechos": {k: round(v, 3) for k, v in cap.items()}}
json.dump(res, open("drenagem/resultado.json", "w"))
print({k: v for k, v in res.items() if k not in ("t_min", "q_swmm")})
