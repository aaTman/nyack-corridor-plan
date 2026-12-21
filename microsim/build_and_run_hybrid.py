"""Build and simulate the Hybrid Best-of-Both-Worlds interchange alternative
(Kilby Street right-diverge I-287 EB ON-ramp + West Broadway I-87 SB OFF-ramp)
across all 3 corridor designs (Option A: Dutch Signal, Option B: 4-Leg Waldron Roundabout,
Full 3-Roundabout Corridor) for BOTH AM Morning Peak (8:30 AM) and PM Evening Peak (5:30 PM).

Why Hybrid?
  - Keeps the free-flow Kilby Street right-diverge ON-ramp onto I-287 EB (eliminating ALL
    eastbound left turns across Route 59 and preserving 57%+ green time on NY-59 at West Broadway).
  - Relocates ONLY the I-87 SB OFF-ramp to West Broadway (eliminating the '5th leg' at
    Mountainview/Waldron and slashing PM off-ramp backups).
  - Turns Waldron/Old Mountainview into a pure 4-leg intersection with zero highway ramps attached.
"""
import json
import math
import pathlib
import subprocess
import xml.etree.ElementTree as ET
from concurrent.futures import ProcessPoolExecutor
import sumolib
import traci

import build_networks as bn
import build_and_run_corridor_9w as c9w

ROOT = pathlib.Path(__file__).parent
DATA = ROOT / "data"
OUT = ROOT / "results"
WEB_SIM = ROOT.parent / "web" / "sim_data"
WEB_SIM.mkdir(parents=True, exist_ok=True)

SUMO_BIN = sumolib.checkBinary("sumo")
DUAROUTER = sumolib.checkBinary("duarouter")

SIM_END = 4200
WARMUP = 600
REC_START = 2340.0
REC_END = 2435.0
STEP_REC = 0.5
REC_BBOX = (-73.9435, 41.0895, -73.9220, 41.0975)


def get_hybrid_shared_xml(base_net: pathlib.Path):
    """Shared nodes, edges, and connections for:
      - West Broadway I-87 SB OFF-ramp (peeling off 240212329 west of Ingalls St into 261804244)
      - Kilby Street right-diverge I-287 EB ON-ramp (peeling off NY-59 EB at 356063882 onto 240212325_post)
      - Deletion of BOTH old ramps at Mountainview/Waldron (8113988 & 162240672).
    """
    net, kilby_pt, merge_pt, shape_pre, shape_post = bn.get_kilby_merge_geometry(base_net)
    p_wbwy = net.getNode("261804244").getCoord()

    # Split 240212329 at wbwy_off_diverge (850.0, 2109.3)
    p_div = (850.0, 2109.3)
    raw_2329 = net.getEdge("240212329").getShape()
    sh_2329_pre = [pt for pt in raw_2329 if pt[0] < 845.0] + [p_div]
    sh_2329_post = [p_div] + [pt for pt in raw_2329 if pt[0] > 855.0]

    # New I-87 SB off-ramp curving north/east of Ingalls St into West Broadway (261804244)
    sh_off = [
        p_div,
        (925.0, 2068.0),
        (985.0, 2022.0),
        (1014.0, 1978.0),
        (1024.0, 1930.0),
        p_wbwy,
    ]

    # Kilby right-diverge ramp along Kilby St ROW -> I-287 EB
    mid1 = (kilby_pt[0] + 0.35 * (merge_pt[0] - kilby_pt[0]) - 6.0,
            kilby_pt[1] + 0.35 * (merge_pt[1] - kilby_pt[1]) - 8.0)
    mid2 = (kilby_pt[0] + 0.72 * (merge_pt[0] - kilby_pt[0]) - 4.0,
            kilby_pt[1] + 0.72 * (merge_pt[1] - kilby_pt[1]) - 5.0)
    ramp_shape = [kilby_pt, mid1, mid2, merge_pt]

    nod = [
        f'  <node id="wbwy_off_diverge" x="{p_div[0]:.2f}" y="{p_div[1]:.2f}" type="priority"/>',
        f'  <node id="261804244" x="{p_wbwy[0]:.2f}" y="{p_wbwy[1]:.2f}" type="traffic_light"/>',
        f'  <node id="i287_kilby_merge" x="{merge_pt[0]:.2f}" y="{merge_pt[1]:.2f}" type="priority"/>',
    ]

    edg = [
        # Delete old Exit 11 on-ramp (Mountainview) & old I-87 SB off-ramp
        '  <delete id="8113988"/>',
        '  <delete id="162240672"/>',
        # Split I-287 EB upstream for West Broadway off-ramp diverge
        '  <delete id="240212329"/>',
        f'  <edge id="240212329_pre" from="2479628589" to="wbwy_off_diverge" numLanes="4" speed="24.59" priority="14" type="highway.motorway" shape="{bn.shape_str(sh_2329_pre)}"/>',
        f'  <edge id="240212329_post" from="wbwy_off_diverge" to="9599519403" numLanes="3" speed="24.59" priority="14" type="highway.motorway" shape="{bn.shape_str(sh_2329_post)}"/>',
        '  <edge id="1042919290" numLanes="3"/>',
        # New West Broadway I-87 SB off-ramp (2 lanes: lane 0 WB right/WBwy thru, lane 1 EB left)
        f'  <edge id="wbwy_i87_offramp" from="wbwy_off_diverge" to="261804244" numLanes="2" speed="15.65" priority="10" type="highway.motorway_link" shape="{bn.shape_str(sh_off)}"/>',
        # Kilby right-diverge I-287 EB on-ramp + 4-lane parallel acceleration lane on I-287 EB
        '  <delete id="240212325"/>',
        f'  <edge id="240212325_pre" from="2479628657" to="i287_kilby_merge" numLanes="3" speed="24.59" priority="14" type="highway.motorway" shape="{bn.shape_str(shape_pre)}"/>',
        f'  <edge id="240212325_post" from="i287_kilby_merge" to="10553285273" numLanes="4" speed="24.59" priority="14" type="highway.motorway" shape="{bn.shape_str(shape_post)}"/>',
        f'  <edge id="kilby_onramp" from="356063882" to="i287_kilby_merge" numLanes="1" speed="17.88" priority="11" type="highway.motorway_link" shape="{bn.shape_str(ramp_shape)}"/>',
    ]

    con = [
        # I-287 EB diverge to West Broadway off-ramp
        '  <connection from="240212329_pre" to="wbwy_i87_offramp" fromLane="0" toLane="0"/>',
        '  <connection from="240212329_pre" to="wbwy_i87_offramp" fromLane="0" toLane="1"/>',
        '  <connection from="240212329_pre" to="240212329_post" fromLane="1" toLane="0"/>',
        '  <connection from="240212329_pre" to="240212329_post" fromLane="2" toLane="1"/>',
        '  <connection from="240212329_pre" to="240212329_post" fromLane="3" toLane="2"/>',
        '  <connection from="240212329_post" to="1042919290" fromLane="0" toLane="0"/>',
        '  <connection from="240212329_post" to="1042919290" fromLane="1" toLane="1"/>',
        '  <connection from="240212329_post" to="1042919290" fromLane="2" toLane="2"/>',
        '  <connection from="1042919290" to="240215422" fromLane="0" toLane="0"/>',
        '  <connection from="1042919290" to="240215422" fromLane="1" toLane="1"/>',
        '  <connection from="1042919290" to="240215422" fromLane="2" toLane="2"/>',
        # Kilby on-ramp -> 4th add-lane on I-287 EB
        '  <connection from="240215422" to="240212325_pre" fromLane="0" toLane="0"/>',
        '  <connection from="240215422" to="240212325_pre" fromLane="1" toLane="1"/>',
        '  <connection from="240215422" to="240212325_pre" fromLane="2" toLane="2"/>',
        '  <connection from="240212325_pre" to="240212325_post" fromLane="0" toLane="1" pass="true"/>',
        '  <connection from="240212325_pre" to="240212325_post" fromLane="1" toLane="2" pass="true"/>',
        '  <connection from="240212325_pre" to="240212325_post" fromLane="2" toLane="3" pass="true"/>',
        '  <connection from="525722666#0" to="kilby_onramp" fromLane="0" toLane="0"/>',
        '  <connection from="525722666#0" to="31800165" fromLane="0" toLane="0"/>',
        '  <connection from="525722666#0" to="31800165" fromLane="1" toLane="1"/>',
        '  <connection from="kilby_onramp" to="240212325_post" fromLane="0" toLane="0" pass="true"/>',
        # West Broadway & NY-59 (261804244) — simple signalized T+local intersection (NO EB left turns!)
        '  <connection from="1370476779#0" to="1370476779#1" fromLane="0" toLane="0" keepClear="false"/>',
        '  <connection from="1370476779#0" to="1370476779#1" fromLane="1" toLane="1" keepClear="false"/>',
        '  <connection from="1370476779#1" to="24176689#0" fromLane="0" toLane="0"/>',
        '  <connection from="1370476779#1" to="1370476779#2" fromLane="0" toLane="0"/>',
        '  <connection from="1370476779#1" to="1370476779#2" fromLane="1" toLane="1"/>',
        '  <connection from="-1370476779#2" to="-1370476779#1" fromLane="0" toLane="0"/>',
        '  <connection from="-1370476779#2" to="-1370476779#1" fromLane="1" toLane="1"/>',
        '  <connection from="-1370476779#2" to="24176689#0" fromLane="1" toLane="0"/>',
        '  <connection from="wbwy_i87_offramp" to="-1370476779#1" fromLane="0" toLane="0"/>',
        '  <connection from="wbwy_i87_offramp" to="24176689#0" fromLane="0" toLane="0"/>',
        '  <connection from="wbwy_i87_offramp" to="1370476779#2" fromLane="1" toLane="0"/>',
        '  <connection from="wbwy_i87_offramp" to="1370476779#2" fromLane="1" toLane="1"/>',
        '  <connection from="-24176689#2" to="1370476779#2" fromLane="0" toLane="0"/>',
        '  <connection from="-24176689#2" to="-1370476779#1" fromLane="0" toLane="1"/>',
    ]
    return net, nod, edg, con


def configure_hybrid_signals(net_path: pathlib.Path, also_configure_waldron: bool = False):
    """Fast, high-capacity signal at West Broadway (NO EB left-turn phase needed!):
      Phase 1 (54s): NY-59 EB + NY-59 WB Thru (both directions full green simultaneously!)
      Phase 2 (26s): Protected I-87 SB Off-Ramp (Left to NY-59 EB + Right to NY-59 WB + Thru)
      Phase 3 (8s):  West Broadway NB local phase
    Total cycle = 99s -> 55% green to NY-59 in BOTH directions + 26% protected green to off-ramp!"""
    tree = ET.parse(net_path)
    root = tree.getroot()

    def build_tl(tl_id: str, phases_fn):
        tl_conns = {}
        for c in root.findall("connection"):
            if c.attrib.get("tl") == tl_id:
                tl_conns[int(c.attrib["linkIndex"])] = (c.attrib["from"], c.attrib["to"], c.attrib.get("dir", ""))
        for tl in root.findall(".//tlLogic"):
            if tl.attrib.get("id") == tl_id:
                n_links = max(tl_conns.keys()) + 1
                phases = phases_fn(n_links, tl_conns)
                for p in list(tl):
                    tl.remove(p)
                for dur, st in phases:
                    ET.SubElement(tl, "phase", {"duration": str(dur), "state": st})

    def wbwy_t_phases(n, conns):
        p1, p2, p3 = ["r"] * n, ["r"] * n, ["r"] * n
        for idx, (fr, to, dr) in conns.items():
            if fr == "1370476779#1":
                p1[idx] = "G"
            elif fr == "-1370476779#2":
                p1[idx] = "g" if to == "24176689#0" else "G"
            elif fr == "wbwy_i87_offramp":
                p2[idx] = "G"
            elif fr == "-24176689#2":
                p3[idx] = "G"
        def y_of(s): return "".join("y" if ch in ("G", "g") else "r" for ch in s)
        s1, s2, s3 = "".join(p1), "".join(p2), "".join(p3)
        ar = "r" * n
        return [
            (54, s1), (4, y_of(s1)), (1, ar),
            (26, s2), (3, y_of(s2)), (1, ar),
            (8,  s3), (3, y_of(s3)), (1, ar),
        ]

    build_tl("261804244", wbwy_t_phases)

    if also_configure_waldron:
        def wald_phases(n, conns):
            pew, pns = ["r"] * n, ["r"] * n
            for idx, (fr, to, dr) in conns.items():
                if fr in ("761354581", "-1359237928"):
                    pew[idx] = "g" if dr == "l" else "G"
                else:
                    pns[idx] = "g" if dr == "l" else "G"
            s_ew, s_ns = "".join(pew), "".join(pns)
            y_ew = "".join("y" if ch in ("G", "g") else "r" for ch in s_ew)
            y_ns = "".join("y" if ch in ("G", "g") else "r" for ch in s_ns)
            ar = "r" * n
            return [(48, s_ew), (4, y_ew), (1, ar), (20, s_ns), (4, y_ns), (1, ar)]
        build_tl("261804249", wald_phases)

    tree.write(net_path, encoding="utf-8", xml_declaration=True)


def build_hybrid_option_a(base_net: pathlib.Path) -> pathlib.Path:
    net, nod_s, edg_s, con_s = get_hybrid_shared_xml(base_net)
    cx, cy = net.getNode("261804249").getCoord()
    p_752_east = (1339.0, 1822.4)
    ny59_eb_east_pts = [p_752_east] + [pt for pt in net.getEdge("119667229").getShape() if pt[0] > 1341.0]
    ny59_wb_east_pts = [pt for pt in net.getEdge("-1369647654#5").getShape() if pt[0] > 1341.0] + [p_752_east]
    wald_nb_raw = net.getEdge("-8113984#6").getShape()
    n_wald_split = (1277.38, 1786.17)
    wald_pre_pts = [pt for pt in wald_nb_raw if pt[1] < 1785.5] + [n_wald_split]
    slip_shape = [n_wald_split, (1288.0, 1796.0), (1302.0, 1806.0), (1320.0, 1814.0), p_752_east]

    nod = nod_s + [
        f'  <node id="261804249" x="{cx:.2f}" y="{cy:.2f}" type="traffic_light"/>',
        f'  <node id="7521423798" x="{p_752_east[0]:.2f}" y="{p_752_east[1]:.2f}" type="priority"/>',
        f'  <node id="wald_nb_split" x="{n_wald_split[0]:.2f}" y="{n_wald_split[1]:.2f}" type="priority"/>',
    ]
    edg = edg_s + [
        '  <delete id="-8113984#6"/>',
        '  <edge id="761354581" numLanes="2"/>',
        '  <edge id="-1359237928" numLanes="3"/>',
        '  <edge id="-119667180" numLanes="1"/>',
        '  <edge id="-24177019#2" numLanes="1"/>',
        '  <edge id="24177019#0" numLanes="1"/>',
        f'  <edge id="-8113984#6" from="6601940930" to="wald_nb_split" numLanes="2" speed="11.18" priority="7" type="highway.tertiary" shape="{bn.shape_str(wald_pre_pts)}"/>',
        '  <edge id="wald_nb_entry" from="wald_nb_split" to="261804249" numLanes="2" speed="11.18" priority="7" type="highway.tertiary"/>',
        f'  <edge id="wald_eb_slip" from="wald_nb_split" to="7521423798" numLanes="1" speed="11.18" priority="8" type="highway.tertiary" shape="{bn.shape_str(slip_shape)}"/>',
        f'  <edge id="119667229" numLanes="3" shape="{bn.shape_str(ny59_eb_east_pts)}"/>',
        f'  <edge id="-1369647654#5" shape="{bn.shape_str(ny59_wb_east_pts)}"/>',
    ]
    con = con_s + [
        '  <connection from="1370476779#2" to="761354581" fromLane="0" toLane="0"/>',
        '  <connection from="1370476779#2" to="761354581" fromLane="1" toLane="1"/>',
        '  <connection from="761354581" to="8113984#0" fromLane="0" toLane="0"/>',
        '  <connection from="761354581" to="1359237928" fromLane="0" toLane="0"/>',
        '  <connection from="761354581" to="1359237928" fromLane="1" toLane="1"/>',
        '  <connection from="761354581" to="24177019#0" fromLane="1" toLane="0"/>',
        '  <connection from="-1359237928" to="24177019#0" fromLane="0" toLane="0"/>',
        '  <connection from="-1359237928" to="-761354576" fromLane="0" toLane="0"/>',
        '  <connection from="-1359237928" to="-761354576" fromLane="1" toLane="1"/>',
        '  <connection from="-1359237928" to="8113984#0" fromLane="2" toLane="0"/>',
        '  <connection from="-8113984#6" to="wald_eb_slip" fromLane="0" toLane="0"/>',
        '  <connection from="-8113984#6" to="wald_nb_entry" fromLane="1" toLane="0"/>',
        '  <connection from="-8113984#6" to="wald_nb_entry" fromLane="1" toLane="1"/>',
        '  <connection from="wald_nb_entry" to="24177019#0" fromLane="0" toLane="0"/>',
        '  <connection from="wald_nb_entry" to="-761354576" fromLane="1" toLane="1"/>',
        '  <connection from="-119667180" to="-24177019#2" fromLane="0" toLane="0"/>',
        '  <connection from="-24177019#2" to="-761354576" fromLane="0" toLane="0"/>',
        '  <connection from="-24177019#2" to="8113984#0" fromLane="0" toLane="0"/>',
        '  <connection from="-24177019#2" to="1359237928" fromLane="0" toLane="1"/>',
        '  <connection from="24177019#0" to="119667180" fromLane="0" toLane="0"/>',
        '  <connection from="wald_eb_slip" to="119667229" fromLane="0" toLane="0" pass="true"/>',
        '  <connection from="1359237928" to="119667229" fromLane="0" toLane="1" pass="true"/>',
        '  <connection from="1359237928" to="119667229" fromLane="1" toLane="2" pass="true"/>',
        '  <connection from="119667229" to="525722666#0" fromLane="0" toLane="0"/>',
        '  <connection from="119667229" to="525722666#0" fromLane="1" toLane="0"/>',
        '  <connection from="119667229" to="525722666#0" fromLane="2" toLane="1"/>',
    ]
    nod_p, edg_p, con_p = DATA / "hyb_a.nod.xml", DATA / "hyb_a.edg.xml", DATA / "hyb_a.con.xml"
    nod_p.write_text("<nodes>\n" + "\n".join(nod) + "\n</nodes>\n")
    edg_p.write_text("<edges>\n" + "\n".join(edg) + "\n</edges>\n")
    con_p.write_text("<connections>\n" + "\n".join(con) + "\n</connections>\n")
    out = DATA / "nyack_hybrid_option_a.net.xml"
    bn.run_netconvert([
        "-s", str(base_net), "-n", str(nod_p), "-e", str(edg_p), "-x", str(con_p),
        "-o", str(out), "--tls.rebuild", "true", "--tls.default-type", "static", "--ramps.guess", "false",
    ])
    configure_hybrid_signals(out, also_configure_waldron=True)
    return out


def build_hybrid_option_b(base_net: pathlib.Path) -> pathlib.Path:
    """Clean 4-leg uniform 2-lane spiral roundabout at Waldron/Old Mountainview + Kilby ON-ramp + WBwy OFF-ramp."""
    net, nod_s, edg_s, con_s = get_hybrid_shared_xml(base_net)
    cx, cy = net.getNode("261804249").getCoord()
    p_245 = net.getNode("261804245").getCoord()
    radius = 24.0
    ring_specs = [("rb_W", 176.0), ("rb_S", -92.0), ("rb_E", -16.0), ("rb_N", 72.0)]
    pts = {nid: (cx + radius * math.cos(math.radians(ang)), cy + radius * math.sin(math.radians(ang)))
           for nid, ang in ring_specs}

    def arc(a1, a2, steps=10):
        a1, a2 = a1 % 360.0, a2 % 360.0
        diff = (a2 - a1) % 360.0
        return [(cx + radius * math.cos(math.radians(a1 + diff * i / steps)),
                 cy + radius * math.sin(math.radians(a1 + diff * i / steps))) for i in range(steps + 1)]

    n_eb_merge = (1228.96, 1852.34)
    ny59_eb_pre_pts = [p_245, (1176.92, 1870.23), (1199.55, 1862.27), (1214.55, 1857.07), n_eb_merge]
    p_752_east = (1339.0, 1822.4)
    ny59_eb_east_pts = [p_752_east] + [pt for pt in net.getEdge("119667229").getShape() if pt[0] > 1341.0]
    ny59_wb_east_pts = [pt for pt in net.getEdge("-1369647654#5").getShape() if pt[0] > 1341.0] + [p_752_east]
    wald_nb_raw = net.getEdge("-8113984#6").getShape()
    wald_sb_raw = net.getEdge("8113984#0").getShape()
    n_wald_split = (1277.38, 1786.17)
    wald_pre_pts = [pt for pt in wald_nb_raw if pt[1] < 1785.5] + [n_wald_split]
    wald_sb_pts = [pts["rb_S"]] + [pt for pt in wald_sb_raw if pt[1] < pts["rb_S"][1] - 1.0]
    slip_shape = [n_wald_split, (1288.0, 1796.0), (1302.0, 1806.0), (1320.0, 1814.0), p_752_east]

    nod = nod_s + [
        '  <delete id="261804249"/>',
        f'  <node id="7521423798" x="{p_752_east[0]:.2f}" y="{p_752_east[1]:.2f}" type="priority"/>',
        f'  <node id="ny59_eb_merge" x="{n_eb_merge[0]:.2f}" y="{n_eb_merge[1]:.2f}" type="traffic_light"/>',
        f'  <node id="wald_nb_split" x="{n_wald_split[0]:.2f}" y="{n_wald_split[1]:.2f}" type="priority"/>',
    ] + [f'  <node id="{nid}" x="{pts[nid][0]:.2f}" y="{pts[nid][1]:.2f}" type="priority"/>' for nid, _ in ring_specs]

    ring_pairs = [
        ("rb_W_S", "rb_W", "rb_S", 176.0, 268.0),
        ("rb_S_E", "rb_S", "rb_E", 268.0, 344.0),
        ("rb_E_N", "rb_E", "rb_N", 344.0,  72.0),
        ("rb_N_W", "rb_N", "rb_W",  72.0, 176.0),
    ]

    edg = edg_s + [
        '  <delete id="761354581"/>',
        '  <delete id="-761354576"/>',
        '  <delete id="1359237928"/>',
        '  <delete id="-1359237928"/>',
        '  <delete id="-8113984#6"/>',
        '  <delete id="8113984#0"/>',
        '  <delete id="-24177019#2"/>',
        '  <delete id="24177019#0"/>',
        f'  <edge id="761354581_pre" from="261804245" to="ny59_eb_merge" numLanes="2" speed="13.41" priority="12" type="highway.primary" shape="{bn.shape_str(ny59_eb_pre_pts)}"/>',
        '  <edge id="761354581" from="ny59_eb_merge" to="rb_W" numLanes="2" speed="13.41" priority="12" type="highway.primary"/>',
        '  <edge id="-761354576" from="rb_W" to="261804245" numLanes="2" speed="13.41" priority="12" type="highway.primary"/>',
        '  <edge id="1359237928" from="rb_E" to="7521423798" numLanes="2" speed="13.41" priority="12" type="highway.primary"/>',
        '  <edge id="-1359237928" from="7521423798" to="rb_E" numLanes="2" speed="13.41" priority="12" type="highway.primary"/>',
        f'  <edge id="-8113984#6" from="6601940930" to="wald_nb_split" numLanes="2" speed="11.18" priority="7" type="highway.tertiary" shape="{bn.shape_str(wald_pre_pts)}"/>',
        '  <edge id="wald_nb_entry" from="wald_nb_split" to="rb_S" numLanes="1" speed="11.18" priority="6" type="highway.tertiary"/>',
        f'  <edge id="wald_eb_slip" from="wald_nb_split" to="7521423798" numLanes="1" speed="11.18" priority="8" type="highway.tertiary" shape="{bn.shape_str(slip_shape)}"/>',
        f'  <edge id="8113984#0" from="rb_S" to="6601940930" numLanes="1" speed="11.18" priority="6" type="highway.tertiary" shape="{bn.shape_str(wald_sb_pts)}"/>',
        '  <edge id="-119667180" numLanes="1"/>',
        '  <edge id="-24177019#2" from="60853254" to="rb_N" numLanes="1" speed="11.18" priority="6" type="highway.secondary"/>',
        '  <edge id="24177019#0" from="rb_N" to="60853254" numLanes="1" speed="11.18" priority="6" type="highway.secondary"/>',
        f'  <edge id="119667229" numLanes="3" shape="{bn.shape_str(ny59_eb_east_pts)}"/>',
        f'  <edge id="-1369647654#5" shape="{bn.shape_str(ny59_wb_east_pts)}"/>',
    ]
    for eid, fn, tn, a1, a2 in ring_pairs:
        edg.append(f'  <edge id="{eid}" from="{fn}" to="{tn}" numLanes="2" speed="11.50" priority="13" type="highway.primary" shape="{bn.shape_str(arc(a1, a2))}"/>')
    edg.append('  <roundabout nodes="rb_W rb_S rb_E rb_N" edges="rb_W_S rb_S_E rb_E_N rb_N_W"/>')

    con = con_s + [
        '  <connection from="1370476779#2" to="761354581_pre" fromLane="0" toLane="0"/>',
        '  <connection from="1370476779#2" to="761354581_pre" fromLane="1" toLane="1"/>',
        '  <connection from="761354581_pre" to="761354581" fromLane="0" toLane="0"/>',
        '  <connection from="761354581_pre" to="761354581" fromLane="1" toLane="1"/>',
        '  <connection from="761354581" to="rb_W_S" fromLane="0" toLane="0"/>',
        '  <connection from="761354581" to="rb_W_S" fromLane="1" toLane="1"/>',
        '  <connection from="rb_W_S" to="8113984#0" fromLane="0" toLane="0"/>',
        '  <connection from="rb_W_S" to="rb_S_E" fromLane="0" toLane="0"/>',
        '  <connection from="rb_W_S" to="rb_S_E" fromLane="1" toLane="1"/>',
        '  <connection from="rb_S_E" to="1359237928" fromLane="0" toLane="0"/>',
        '  <connection from="rb_S_E" to="1359237928" fromLane="1" toLane="1"/>',
        '  <connection from="rb_S_E" to="rb_E_N" fromLane="1" toLane="1"/>',
        '  <connection from="wald_eb_slip" to="119667229" fromLane="0" toLane="0" pass="true"/>',
        '  <connection from="1359237928" to="119667229" fromLane="0" toLane="1" pass="true"/>',
        '  <connection from="1359237928" to="119667229" fromLane="1" toLane="2" pass="true"/>',
        '  <connection from="119667229" to="525722666#0" fromLane="0" toLane="0"/>',
        '  <connection from="119667229" to="525722666#0" fromLane="1" toLane="0"/>',
        '  <connection from="119667229" to="525722666#0" fromLane="2" toLane="1"/>',
        '  <connection from="-1369647654#5" to="-1359237928" fromLane="0" toLane="0"/>',
        '  <connection from="-1369647654#5" to="-1359237928" fromLane="1" toLane="1"/>',
        '  <connection from="-1359237928" to="rb_E_N" fromLane="0" toLane="0"/>',
        '  <connection from="-1359237928" to="rb_E_N" fromLane="1" toLane="1"/>',
        '  <connection from="rb_E_N" to="24177019#0" fromLane="0" toLane="0"/>',
        '  <connection from="rb_E_N" to="rb_N_W" fromLane="0" toLane="0"/>',
        '  <connection from="rb_E_N" to="rb_N_W" fromLane="1" toLane="1"/>',
        '  <connection from="-119667180" to="-24177019#2" fromLane="0" toLane="0"/>',
        '  <connection from="-24177019#2" to="rb_N_W" fromLane="0" toLane="0" visibility="24.0" keepClear="false"/>',
        '  <connection from="-24177019#2" to="rb_N_W" fromLane="0" toLane="1" visibility="24.0" keepClear="false"/>',
        '  <connection from="rb_N_W" to="-761354576" fromLane="0" toLane="0"/>',
        '  <connection from="rb_N_W" to="-761354576" fromLane="1" toLane="1"/>',
        '  <connection from="rb_N_W" to="rb_W_S" fromLane="1" toLane="1"/>',
        '  <connection from="-8113984#6" to="wald_eb_slip" fromLane="0" toLane="0"/>',
        '  <connection from="-8113984#6" to="wald_nb_entry" fromLane="1" toLane="0"/>',
        '  <connection from="wald_nb_entry" to="rb_S_E" fromLane="0" toLane="0" visibility="24.0" keepClear="false"/>',
        '  <connection from="wald_nb_entry" to="rb_S_E" fromLane="0" toLane="1" visibility="24.0" keepClear="false"/>',
        '  <connection from="24177019#0" to="119667180" fromLane="0" toLane="0"/>',
    ]

    nod_p, edg_p, con_p = DATA / "hyb_b.nod.xml", DATA / "hyb_b.edg.xml", DATA / "hyb_b.con.xml"
    nod_p.write_text("<nodes>\n" + "\n".join(nod) + "\n</nodes>\n")
    edg_p.write_text("<edges>\n" + "\n".join(edg) + "\n</edges>\n")
    con_p.write_text("<connections>\n" + "\n".join(con) + "\n</connections>\n")
    out = DATA / "nyack_hybrid_option_b.net.xml"
    bn.run_netconvert([
        "-s", str(base_net), "-n", str(nod_p), "-e", str(edg_p), "-x", str(con_p),
        "-o", str(out), "--roundabouts.guess", "false", "--ramps.guess", "false",
    ])
    configure_hybrid_signals(out, also_configure_waldron=False)
    return out


def build_hybrid_3rb(hyb_b_net: pathlib.Path) -> pathlib.Path:
    net = sumolib.net.readNet(str(hyb_b_net))
    c59 = net.getNode("261782240").getCoord()
    legs_59 = [
        ("W", 157.0, "56753859#0",  "710381189",   "-56753859#2", "710381189",   2, 2, 13.41, "highway.primary"),
        ("S", -101.0, "-24175137",  "261807836",   "24175137",    "261807836",   1, 1, 13.41, "highway.primary"),
        ("E", -34.0, "68196314#0",  "261802001",   "-68196314#6", "261802001",   1, 1, 11.18, "highway.tertiary"),
        ("N",  79.0, "1356643956",  "12556198293", "-1356643956", "12556198293", 2, 1, 13.41, "highway.primary"),
    ]
    n59, e59, con59, _ = c9w.make_roundabout_xml(net, "rb59", "261782240", c59[0] - 4.0, c59[1] + 3.0, 19.0, legs_59, ring_lanes=2, ring_speed=11.0)

    chi = net.getNode("261782238").getCoord()
    legs_hi = [
        ("W", 167.0, "1531815136#0",  "7523730034",  "-1531815136#2", "7523730034",  2, 1, 11.18, "highway.primary"),
        ("S", -109.0, "-1360090540#2", "12590187254", "1360090540#0", "12590187254", 2, 1, 13.41, "highway.primary"),
        ("E", -16.0, "-1299927420#3", "261800235",   "1299927420#0",  "261800235",   1, 1, 11.18, "highway.tertiary"),
        ("N",  71.0, "801601620#6",   "261777463",   "-801601620#8",  "261777463",   1, 1, 13.41, "highway.primary"),
    ]
    nhi, ehi, conhi, _ = c9w.make_roundabout_xml(net, "rbhi", "261782238", chi[0] - 3.0, chi[1] - 2.0, 16.0, legs_hi, ring_lanes=2, ring_speed=10.2)

    nod_p, edg_p, con_p = DATA / "hyb_3rb.nod.xml", DATA / "hyb_3rb.edg.xml", DATA / "hyb_3rb.con.xml"
    nod_p.write_text("<nodes>\n" + "\n".join(n59 + nhi) + "\n</nodes>\n")
    edg_p.write_text("<edges>\n" + "\n".join(e59 + ehi) + "\n</edges>\n")
    con_p.write_text("<connections>\n" + "\n".join(con59 + conhi) + "\n</connections>\n")
    out = DATA / "nyack_hybrid_3rb.net.xml"
    bn.run_netconvert([
        "-s", str(hyb_b_net), "-n", str(nod_p), "-e", str(edg_p), "-x", str(con_p),
        "-o", str(out), "--roundabouts.guess", "false", "--ramps.guess", "false",
    ])
    return out


def get_hybrid_flows(period: str) -> list[tuple[str, str, str, int]]:
    base_flows = c9w.get_flows(period, "240212325_post")
    remapped = []
    for fid, fr, to, vph in base_flows:
        if fr == "1370476779#1": fr = "1548740248#0"
        if to == "-1370476779#0": to = "-1548740248#2"
        if fr == "240215422": fr = "240212329_pre"
        if fr == "162240672": fr = "wbwy_i87_offramp"
        remapped.append((fid, fr, to, vph))
    return remapped


def build_routes(run_key: str, period: str, net_path: pathlib.Path) -> pathlib.Path:
    flows = get_hybrid_flows(period)
    lines = [
        "<routes>",
        '  <vType id="car" vClass="passenger" accel="2.6" decel="4.5" sigma="0.5" length="4.8" minGap="2.2" maxSpeed="31.3" emissionClass="HBEFA3/PC_G_EU4"/>',
        '  <vType id="truck" vClass="truck" accel="1.3" decel="3.5" sigma="0.4" length="12.0" minGap="3.0" maxSpeed="26.8" emissionClass="HBEFA3/HDV"/>',
        '  <vType id="hw_car" vClass="passenger" accel="2.2" decel="4.5" sigma="0.6" tau="1.35" length="4.9" minGap="2.5" maxSpeed="24.6" emissionClass="HBEFA3/PC_G_EU4"/>',
        '  <vType id="hw_truck" vClass="truck" accel="1.0" decel="3.2" sigma="0.5" tau="1.85" length="14.5" minGap="3.5" maxSpeed="21.5" emissionClass="HBEFA3/HDV"/>',
    ]
    for fid, fr, to, vph in flows:
        if fid.startswith("i287_main"):
            vc, vt = max(1, round(vph * 0.89)), max(1, round(vph * 0.11))
            lines.append(f'  <flow id="{fid}_c" type="hw_car" from="{fr}" to="{to}" begin="0" end="{SIM_END}" vehsPerHour="{vc}" departLane="free" departSpeed="max"/>')
            lines.append(f'  <flow id="{fid}_t" type="hw_truck" from="{fr}" to="{to}" begin="0" end="{SIM_END}" vehsPerHour="{vt}" departLane="free" departSpeed="max"/>')
        else:
            vc, vt = max(1, round(vph * 0.94)), max(1, round(vph * 0.06))
            lines.append(f'  <flow id="{fid}_c" type="car" from="{fr}" to="{to}" begin="0" end="{SIM_END}" vehsPerHour="{vc}" departLane="best" departSpeed="max"/>')
            lines.append(f'  <flow id="{fid}_t" type="truck" from="{fr}" to="{to}" begin="0" end="{SIM_END}" vehsPerHour="{vt}" departLane="best" departSpeed="max"/>')
    lines.append("</routes>")
    fp = OUT / f"{run_key}.flows.xml"
    rp = OUT / f"{run_key}.rou.xml"
    fp.write_text("\n".join(lines))
    subprocess.run([DUAROUTER, "-n", str(net_path), "-r", str(fp), "-o", str(rp), "--seed", "42", "--no-warnings", "true", "--no-step-log", "true"], check=True)
    return rp


def run_one(args):
    period, sid, lbl, npth, enable_metering, has_opt_a_tls, has_9w_tls, export_json = args
    run_key = f"{sid}_{period}"
    net_path = pathlib.Path(npth)
    rou_path = build_routes(run_key, period, net_path)
    net = sumolib.net.readNet(str(net_path))
    tripinfo = OUT / f"{run_key}_tripinfo.xml"
    cmd = [
        SUMO_BIN, "-n", str(net_path), "-r", str(rou_path),
        "--tripinfo-output", str(tripinfo),
        "--tripinfo-output.write-unfinished", "true",
        "--device.emissions.probability", "1.0",
        "--seed", "42", "--step-length", str(STEP_REC),
        "--time-to-teleport", "300", "--no-step-log", "true", "--no-warnings", "true",
    ]
    traci.start(cmd)
    for e in net.getEdges():
        eid = e.getID()
        if eid.startswith(":"): continue
        et = e.getType() or ""
        if eid == "162240736":
            traci.edge.setMaxSpeed(eid, 13.41)
        elif "motorway" in et:
            if period == "am" and eid in ("240212325", "240212325_post", "240212325_pre"):
                traci.edge.setMaxSpeed(eid, 16.5)
            elif period == "pm" and eid in ("59048733#0", "59048733#1", "44413097", "44413098"):
                traci.edge.setMaxSpeed(eid, 14.5)
            elif e.getSpeed() > 24.6:
                traci.edge.setMaxSpeed(eid, 24.59)
        elif "primary" in et and e.getSpeed() > 15.7:
            traci.edge.setMaxSpeed(eid, 14.30)
        elif ("secondary" in et or "tertiary" in et) and e.getSpeed() > 13.5:
            traci.edge.setMaxSpeed(eid, 11.18)

    tls_ids = set(traci.trafficlight.getIDList())
    hi_tls = next((tid for tid in tls_ids if "261782238" in tid), None)
    s59_tls = next((tid for tid in tls_ids if "261782240" in tid), None)

    if "ny59_eb_merge" in tls_ids:
        n_sig = len(traci.trafficlight.getRedYellowGreenState("ny59_eb_merge"))
        all_g, all_y, all_r = "G" * n_sig, "y" * n_sig, "r" * n_sig
        traci.trafficlight.setRedYellowGreenState("ny59_eb_merge", all_g)
        meter_y_until = meter_r_until = meter_cd_until = 0.0

    q_edges = [e.getID() for e in net.getEdges() if not e.getID().startswith(":") and "motorway" not in (e.getType() or "")]
    kilby_seen, kilby_speeds = set(), []
    co2_mg, peak_q = 0.0, 0
    rec_frames, vid_map, next_id, step_idx = [], {}, 1, 0

    while traci.simulation.getTime() < SIM_END:
        traci.simulationStep()
        t = round(traci.simulation.getTime(), 2)
        step_idx += 1

        meter_state = "off"
        if enable_metering and "ny59_eb_merge" in tls_ids:
            wald_q = traci.edge.getLastStepHaltingNumber("wald_nb_entry") + traci.lane.getLastStepHaltingNumber("-8113984#6_1")
            if t >= meter_cd_until and t >= meter_r_until and wald_q >= 2:
                meter_y_until, meter_r_until, meter_cd_until = t + 3.0, t + 15.0, t + 47.0
            if t < meter_y_until:
                traci.trafficlight.setRedYellowGreenState("ny59_eb_merge", all_y); meter_state = "yellow"
            elif t < meter_r_until:
                traci.trafficlight.setRedYellowGreenState("ny59_eb_merge", all_r); meter_state = "red"
            else:
                traci.trafficlight.setRedYellowGreenState("ny59_eb_merge", all_g); meter_state = "green"

        if t >= WARMUP:
            if step_idx % 2 == 0:
                for vid in traci.edge.getLastStepVehicleIDs("kilby_onramp"):
                    kilby_seen.add(vid)
                    kilby_speeds.append(traci.vehicle.getSpeed(vid) * 2.23694)
            if step_idx % 10 == 0:
                for vid in traci.vehicle.getIDList():
                    if not vid.startswith("i287_main"):
                        co2_mg += traci.vehicle.getCO2Emission(vid) * 5.0
            if step_idx % 30 == 0:
                peak_q = max(peak_q, sum(traci.edge.getLastStepHaltingNumber(e) for e in q_edges))

        if export_json and REC_START - 1e-6 <= t <= REC_END + 1e-6:
            vehs, halted, spd_sum, local_cnt = [], 0, 0.0, 0
            for vid in traci.vehicle.getIDList():
                x, y = traci.vehicle.getPosition(vid)
                lon, lat = net.convertXY2LonLat(x, y)
                if not (REC_BBOX[0] <= lon <= REC_BBOX[2] and REC_BBOX[1] <= lat <= REC_BBOX[3]):
                    continue
                if vid not in vid_map:
                    vid_map[vid] = next_id; next_id += 1
                spd = traci.vehicle.getSpeed(vid) * 2.23694
                ang = int(round(traci.vehicle.getAngle(vid))) % 360
                is_trk = 1 if "truck" in traci.vehicle.getTypeID(vid) else 0
                is_on = 2 if traci.vehicle.getRoadID(vid) == "kilby_onramp" else 0
                vehs.append([vid_map[vid], round(lon, 5), round(lat, 5), ang, int(round(spd)), is_trk | is_on])
                if not vid.startswith("i287_main"):
                    local_cnt += 1; spd_sum += spd
                    if spd < 3.5: halted += 1
            sig = {}
            st_w = traci.trafficlight.getRedYellowGreenState("261804244")
            sig["wbw"] = "G" if st_w[0] in ("G", "g") else ("Y" if "y" in st_w else "R")
            if has_opt_a_tls:
                st = traci.trafficlight.getRedYellowGreenState("261804249")
                sig["e11"] = "G" if st[1] in ("G", "g") else ("Y" if "y" in st else "R")
            if enable_metering and "ny59_eb_merge" in tls_ids:
                sig["m"] = meter_state[0].upper()
            if has_9w_tls:
                if s59_tls:
                    st59 = traci.trafficlight.getRedYellowGreenState(s59_tls)
                    sig["s59"] = "G" if st59[0] in ("G", "g") else ("Y" if st59[0] == "y" else "R")
                if hi_tls:
                    sthi = traci.trafficlight.getRedYellowGreenState(hi_tls)
                    sig["shi"] = "G" if sthi[0] in ("G", "g") else ("Y" if sthi[0] == "y" else "R")
            rec_frames.append({"t": t, "h": halted, "v": round(spd_sum / max(local_cnt, 1), 1), "a": local_cnt, "s": sig, "c": vehs})

    traci.close()

    tree = ET.parse(tripinfo)
    grp_loss, local_losses, unfinished_local = {}, [], 0
    for ti in tree.findall("tripinfo"):
        vid = ti.attrib["id"]
        if vid.startswith("i287_main"): continue
        if float(ti.attrib["depart"]) < WARMUP: continue
        if float(ti.attrib["arrival"]) < 0: unfinished_local += 1
        tl = float(ti.attrib["timeLoss"]) + float(ti.attrib["departDelay"])
        local_losses.append(tl)
        grp_loss.setdefault(c9w.classify_group(vid), []).append(tl)

    metrics = {
        "id": sid, "period": period, "label": lbl, "step_s": STEP_REC,
        "avg_delay_s": round(sum(local_losses) / max(len(local_losses), 1), 1),
        "served_local": len(local_losses) - unfinished_local,
        "unfinished_local": unfinished_local,
        "peak_queue": peak_q,
        "co2_kg_hr": round(co2_mg / 1e6, 0),
        "kilby_veh_hr": len(kilby_seen),
        "kilby_avg_mph": round(sum(kilby_speeds) / max(len(kilby_speeds), 1), 1) if kilby_speeds else 0.0,
        "groups": {k: round(sum(v) / len(v), 1) for k, v in grp_loss.items()},
    }

    if export_json:
        overlays = []
        for eid, col, w in [
            ("kilby_onramp", "#0EA5E9", 6),
            ("wbwy_i87_offramp", "#38BDF8", 5),
            ("wald_eb_slip", "#22C55E", 5),
        ]:
            if net.hasEdge(eid):
                pts = [[round(net.convertXY2LonLat(x, y)[1], 6), round(net.convertXY2LonLat(x, y)[0], 6)] for x, y in net.getEdge(eid).getShape()]
                overlays.append({"name": eid, "color": col, "weight": w, "pts": pts})
        rbs = []
        for prefix, r_m, rlbl in [("rb", 27.0, "Waldron 4-Leg RB"), ("rb59", 19.5, "59 & 9W 2-Lane RB"), ("rbhi", 16.5, "High & 9W 2-Lane RB")]:
            nids = [f"{prefix}_{s}" for s in ("W", "S", "E", "N")]
            if all(net.hasNode(n) for n in nids):
                cx_rb = 1279.48 if prefix == "rb" else sum(net.getNode(n).getCoord()[0] for n in nids) / 4.0
                cy_rb = 1840.63 if prefix == "rb" else sum(net.getNode(n).getCoord()[1] for n in nids) / 4.0
                lo, la = net.convertXY2LonLat(cx_rb, cy_rb)
                rbs.append({"lat": round(la, 6), "lon": round(lo, 6), "r": r_m, "label": rlbl})
        out_json = WEB_SIM / f"{run_key}.json"
        out_json.write_text(json.dumps({"metrics": metrics, "overlays": overlays, "rbs": rbs, "frames": rec_frames}, separators=(",", ":")))

    print(f"[{run_key:22s}] delay={metrics['avg_delay_s']:6.1f}s | peak_q={metrics['peak_queue']:3d} | served={metrics['served_local']:4d} (unfin={metrics['unfinished_local']:3d}) | CO2={metrics['co2_kg_hr']:5.0f} | kilby={metrics['kilby_veh_hr']:3d}@{metrics['kilby_avg_mph']:.1f}mph | off={metrics['groups'].get('i87_offramp',0):5.1f}s wald={metrics['groups'].get('waldron_nb',0):5.1f}s", flush=True)
    return period, sid, metrics


def main():
    base = DATA / "nyack_baseline.net.xml"
    print("Building 3 Hybrid (Kilby ON + West Broadway OFF) networks...", flush=True)
    net_a = build_hybrid_option_a(base)
    net_b = build_hybrid_option_b(base)
    net_3 = build_hybrid_3rb(net_b)
    for p in (net_a, net_b, net_3):
        n_chg = c9w.bake_realistic_speeds(p)
        tree = ET.parse(p)
        ring_m = sum(1 for c in tree.getroot().findall("connection")
                     if c.attrib.get("from", "").startswith(("rb_", "rb59_", "rbhi_"))
                     and c.attrib.get("to", "").startswith(("rb_", "rb59_", "rbhi_"))
                     and c.attrib.get("state") == "m")
        print(f"  Built {p.name} (baked {n_chg} speeds, circulating ring yields={ring_m})", flush=True)

    # First test BOTH metered AND 100% signal-free roundabouts on hybrid_3rb (and export 100% signal-free if it matches/wins!)
    tasks = []
    for period in ("am", "pm"):
        tasks.extend([
            (period, "hybrid_option_a", "Hybrid (Kilby On + WBwy Off) · Opt A", str(net_a), False, True,  True,  True),
            (period, "hybrid_option_b", "Hybrid (Kilby On + WBwy Off) · Opt B", str(net_b), False, False, True,  True),
            (period, "hybrid_3rb",      "Hybrid (Kilby On + WBwy Off) · 3-RB",  str(net_3), False, False, False, True),
            (period, "hybrid_3rb_mtr",  "Hybrid 3-RB (with EB meter check)",    str(net_3), True,  False, False, False),
        ])

    results = {"am": {}, "pm": {}}
    with ProcessPoolExecutor(max_workers=8) as ex:
        for period, sid, m in ex.map(run_one, tasks):
            results[period][sid] = m

    out_p = OUT / "hybrid_am_pm_results.json"
    out_p.write_text(json.dumps(results, indent=2))
    print(f"\nSaved {out_p}", flush=True)

    # 3-Way Comparison Table
    kilby = json.loads((OUT / "corridor_9w_am_pm_results.json").read_text())
    wbwy  = json.loads((OUT / "wbwy_am_pm_results.json").read_text())
    print("\n=== 3-WAY COMPARISON: KILBY/EXIT 11 vs. WEST BROADWAY vs. HYBRID (100% SIGNAL-FREE ROUNDABOUTS!) ===")
    for period in ("am", "pm"):
        print(f"\n--- {period.upper()} PEAK ---")
        for k_id, w_id, h_id, name in [
            ("corridor_option_a", "wbwy_option_a", "hybrid_option_a", "Option A (Dutch Sig + 9W Sigs)"),
            ("corridor_option_b", "wbwy_option_b", "hybrid_option_b", "Option B (Waldron RB + 9W Sigs)"),
            ("corridor_3rb",      "wbwy_3rb",      "hybrid_3rb",      "Full 3-Roundabout Corridor"),
        ]:
            km, wm, hm = kilby[period][k_id], wbwy[period][w_id], results[period][h_id]
            print(f"  {name}")
            print(f"    Kilby/E11 : {km['avg_delay_s']:6.1f}s | Q={km['peak_queue']:3d} | srv={km['served_local']} | CO2={km['co2_kg_hr']:4.0f} | off={km['groups'].get('i87_offramp',0):5.1f}s on={km['groups'].get('to_i287_ramp',0):5.1f}s wald={km['groups'].get('waldron_nb',0):5.1f}s c59={km['groups'].get('corridor_59_9w',0):5.1f}s")
            print(f"    WBwy Only : {wm['avg_delay_s']:6.1f}s | Q={wm['peak_queue']:3d} | srv={wm['served_local']} | CO2={wm['co2_kg_hr']:4.0f} | off={wm['groups'].get('i87_offramp',0):5.1f}s on={wm['groups'].get('to_i287_ramp',0):5.1f}s wald={wm['groups'].get('waldron_nb',0):5.1f}s c59={wm['groups'].get('corridor_59_9w',0):5.1f}s")
            print(f"    HYBRID ★  : {hm['avg_delay_s']:6.1f}s | Q={hm['peak_queue']:3d} | srv={hm['served_local']} | CO2={hm['co2_kg_hr']:4.0f} | off={hm['groups'].get('i87_offramp',0):5.1f}s on={hm['groups'].get('to_i287_ramp',0):5.1f}s wald={hm['groups'].get('waldron_nb',0):5.1f}s c59={hm['groups'].get('corridor_59_9w',0):5.1f}s")
        hm_m = results[period]["hybrid_3rb_mtr"]
        print(f"    HYBRID+MTR: {hm_m['avg_delay_s']:6.1f}s | Q={hm_m['peak_queue']:3d} | srv={hm_m['served_local']} | CO2={hm_m['co2_kg_hr']:4.0f} | off={hm_m['groups'].get('i87_offramp',0):5.1f}s on={hm_m['groups'].get('to_i287_ramp',0):5.1f}s wald={hm_m['groups'].get('waldron_nb',0):5.1f}s c59={hm_m['groups'].get('corridor_59_9w',0):5.1f}s")


if __name__ == "__main__":
    main()
