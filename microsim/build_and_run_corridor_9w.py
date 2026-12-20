"""Build road-aligned 3-Roundabout Corridor network (preserving exact OSM polyline shapes on every leg!),
run full-corridor AM Morning Peak (8:30 AM) AND PM Evening Peak (5:30 PM) Eclipse SUMO 1.29 simulations
across all 4 designs (with realistic NYSDOT AADT density on NY-59, US-9W, Main St, High Ave, and BOTH I-287 EB & WB),
and export 0.5s-step JSON trajectories for the interactive browser map."""
import json
import math
import pathlib
import subprocess
import xml.etree.ElementTree as ET
from concurrent.futures import ProcessPoolExecutor
import sumolib
import traci

import build_networks as bn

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
REC_END = 2435.0   # 95s peak window @ 0.5s = 190 smooth frames (hugs every curve & roundabout arc!)
STEP_REC = 0.5

# Extended interactive map bounding box (Exit 11 west -> Kilby -> 59/9W -> High/9W -> Downtown Main/High)
REC_BBOX = (-73.9400, 41.0895, -73.9220, 41.0968)


def trim_edge_shape(orig_pts, cx, cy, min_dist, ring_pt, is_incoming: bool):
    """Preserve exact OSM polyline vertices outside the roundabout circle, smoothly joining ring_pt."""
    pts = list(orig_pts)
    if is_incoming:
        kept = []
        for p in pts[:-1]:
            if math.hypot(p[0] - cx, p[1] - cy) >= min_dist:
                kept.append(p)
        if not kept:
            kept = [pts[0]]
        kept.append(ring_pt)
        return kept
    else:
        kept = [ring_pt]
        for p in pts[1:]:
            if math.hypot(p[0] - cx, p[1] - cy) >= min_dist:
                kept.append(p)
        if len(kept) == 1:
            kept.append(pts[-1])
        return kept


def make_roundabout_xml(net, prefix, old_nid, cx, cy, radius, legs, ring_lanes=1, ring_speed=10.5):
    """Build roundabout XML preserving ALL upstream/downstream connections AND exact OSM edge shapes!"""
    pts = {}
    nod_lines = [f'  <delete id="{old_nid}"/>']
    for suf, ang, *_ in legs:
        nid = f"{prefix}_{suf}"
        x = cx + radius * math.cos(math.radians(ang))
        y = cy + radius * math.sin(math.radians(ang))
        pts[nid] = (x, y)
        nod_lines.append(f'  <node id="{nid}" x="{x:.2f}" y="{y:.2f}" type="priority"/>')

    def arc(a1, a2, steps=10):
        a1, a2 = a1 % 360.0, a2 % 360.0
        diff = (a2 - a1) % 360.0
        return [(cx + radius * math.cos(math.radians(a1 + diff * i / steps)),
                 cy + radius * math.sin(math.radians(a1 + diff * i / steps))) for i in range(steps + 1)]

    edg_lines = []
    con_lines = []
    ring_edges = []
    ring_nodes = [f"{prefix}_{l[0]}" for l in legs]

    for i, (suf, ang, in_e, fn, out_e, tn, in_l, out_l, spd, etype) in enumerate(legs):
        nid = f"{prefix}_{suf}"
        nxt_suf, nxt_ang, *_ = legs[(i + 1) % len(legs)]
        nxt_nid = f"{prefix}_{nxt_suf}"
        reid = f"{prefix}_{suf}_{nxt_suf}"
        ring_edges.append(reid)
        edg_lines.append(
            f'  <edge id="{reid}" from="{nid}" to="{nxt_nid}" numLanes="{ring_lanes}" speed="{ring_speed:.2f}" priority="13" type="highway.primary" shape="{bn.shape_str(arc(ang, nxt_ang))}"/>'
        )
        # Preserve upstream connections entering in_e and downstream connections leaving out_e!
        e_in_obj = net.getEdge(in_e)
        for up_e, conns in e_in_obj.getIncoming().items():
            if up_e.getID().startswith(":"):
                continue
            for c in conns:
                fl = c.getFromLane().getIndex()
                tl = min(c.getToLane().getIndex(), in_l - 1)
                con_lines.append(f'  <connection from="{up_e.getID()}" to="{in_e}" fromLane="{fl}" toLane="{tl}"/>')
        e_out_obj = net.getEdge(out_e)
        for dn_e, conns in e_out_obj.getOutgoing().items():
            if dn_e.getID().startswith(":"):
                continue
            for c in conns:
                fl = min(c.getFromLane().getIndex(), out_l - 1)
                tl = c.getToLane().getIndex()
                con_lines.append(f'  <connection from="{out_e}" to="{dn_e.getID()}" fromLane="{fl}" toLane="{tl}"/>')

        # Preserve EXACT original OSM polyline geometry outside the roundabout circle!
        in_shape = trim_edge_shape(e_in_obj.getShape(), cx, cy, radius + 4.0, pts[nid], is_incoming=True)
        out_shape = trim_edge_shape(e_out_obj.getShape(), cx, cy, radius + 4.0, pts[nid], is_incoming=False)

        edg_lines.append(f'  <delete id="{in_e}"/>')
        edg_lines.append(f'  <delete id="{out_e}"/>')
        edg_lines.append(f'  <edge id="{in_e}" from="{fn}" to="{nid}" numLanes="{in_l}" speed="{spd:.2f}" priority="8" type="{etype}" shape="{bn.shape_str(in_shape)}"/>')
        edg_lines.append(f'  <edge id="{out_e}" from="{nid}" to="{tn}" numLanes="{out_l}" speed="{spd:.2f}" priority="8" type="{etype}" shape="{bn.shape_str(out_shape)}"/>')

        for li in range(in_l):
            tl = min(li, ring_lanes - 1)
            con_lines.append(f'  <connection from="{in_e}" to="{reid}" fromLane="{li}" toLane="{tl}"/>')

        prev_suf = legs[(i - 1) % len(legs)][0]
        prev_reid = f"{prefix}_{prev_suf}_{suf}"
        con_lines.append(f'  <connection from="{prev_reid}" to="{out_e}" fromLane="0" toLane="0"/>')
        if out_l >= 2 and ring_lanes >= 2:
            con_lines.append(f'  <connection from="{prev_reid}" to="{out_e}" fromLane="1" toLane="1"/>')
        elif out_l >= 2:
            con_lines.append(f'  <connection from="{prev_reid}" to="{out_e}" fromLane="0" toLane="1"/>')
        for rl in range(ring_lanes):
            # Standard 2-lane roundabout spiral rule: at 2-lane exits, outer lane (0) exits only so inner lane (1) exits cleanly with ZERO X-crossing!
            if out_l >= 2 and ring_lanes >= 2 and rl == 0:
                continue
            con_lines.append(f'  <connection from="{prev_reid}" to="{reid}" fromLane="{rl}" toLane="{rl}"/>')

    edg_lines.append(f'  <roundabout nodes="{" ".join(ring_nodes)}" edges="{" ".join(ring_edges)}"/>')
    return nod_lines, edg_lines, con_lines, (cx, cy, radius)


def build_3rb_network() -> pathlib.Path:
    base_b = DATA / "nyack_scenario_f_waldron_fix.net.xml"
    net = sumolib.net.readNet(str(base_b))

    # 1. NY-59 & US-9W (261782240) — compact 2x1 hybrid (19.0m / ~125 ft ICD) shifted ~4m NW into open apron
    c59 = net.getNode("261782240").getCoord()
    legs_59 = [
        ("W", 157.0, "56753859#0",  "710381189",   "-56753859#2", "710381189",   2, 2, 13.41, "highway.primary"),
        ("S", -101.0, "-24175137",  "261807836",   "24175137",    "261807836",   1, 1, 13.41, "highway.primary"),
        ("E", -34.0, "68196314#0",  "261802001",   "-68196314#6", "261802001",   1, 1, 11.18, "highway.tertiary"),
        ("N",  79.0, "1356643956",  "12556198293", "-1356643956", "12556198293", 2, 1, 13.41, "highway.primary"),
    ]
    n59, e59, con59, _ = make_roundabout_xml(net, "rb59", "261782240", c59[0] - 4.0, c59[1] + 3.0, 19.0, legs_59, ring_lanes=2, ring_speed=11.0)

    # 2. High Ave & US-9W (261782238) — compact 2x1 hybrid (16.0m / ~105 ft ICD, 2-lane ring) shifted ~3m SW into open apron
    #    Handles the heavy 660 vph PM I-87 NB Exit 11 off-ramp alongside unclogged US-9W NB without spilling onto I-287 WB!
    chi = net.getNode("261782238").getCoord()
    legs_hi = [
        ("W", 167.0, "1531815136#0",  "7523730034",  "-1531815136#2", "7523730034",  2, 1, 11.18, "highway.primary"),
        ("S", -109.0, "-1360090540#2", "12590187254", "1360090540#0", "12590187254", 2, 1, 13.41, "highway.primary"),
        ("E", -16.0, "-1299927420#3", "261800235",   "1299927420#0",  "261800235",   1, 1, 11.18, "highway.tertiary"),
        ("N",  71.0, "801601620#6",   "261777463",   "-801601620#8",  "261777463",   1, 1, 13.41, "highway.primary"),
    ]
    nhi, ehi, conhi, _ = make_roundabout_xml(net, "rbhi", "261782238", chi[0] - 3.0, chi[1] - 2.0, 16.0, legs_hi, ring_lanes=2, ring_speed=10.2)

    nod_p = DATA / "corridor_3rb_patch.nod.xml"
    edg_p = DATA / "corridor_3rb_patch.edg.xml"
    con_p = DATA / "corridor_3rb_patch.con.xml"
    nod_p.write_text("<nodes>\n" + "\n".join(n59 + nhi) + "\n</nodes>\n")
    edg_p.write_text("<edges>\n" + "\n".join(e59 + ehi) + "\n</edges>\n")
    con_p.write_text("<connections>\n" + "\n".join(con59 + conhi) + "\n</connections>\n")

    out = DATA / "nyack_corridor_3rb.net.xml"
    bn.run_netconvert([
        "-s", str(base_b),
        "-n", str(nod_p),
        "-e", str(edg_p),
        "-x", str(con_p),
        "-o", str(out),
        "--roundabouts.guess", "false",
        "--ramps.guess", "false",
    ])
    return out


def get_flows(period: str, i287_eb_out: str) -> list[tuple[str, str, str, int]]:
    """Return official NYSDOT AADT-calibrated OD flows for AM Peak (8:30 AM) or PM Evening Peak (5:30 PM).
    Includes BOTH I-287 EB & WB mainlines, I-87 NB Exit 11 off-ramp (162240736), and High Ave -> I-87 NB ramp (9770278).
    Reference NYSDOT AADT:
      I-87/I-287: 114,142 (two-way)  | NY-59 W: 25,314 | NY-59 E: 20,865
      Exit 11 Mtnview->I-87 SB: 7,084 | I-87 SB off: 6,132
      Main St E: 9,972 | US-9W N: 9,747 | US-9W S: 6,079"""
    e_59w_in   = "1370476779#1"
    e_59w_out  = "-1370476779#0"
    e_wald_in  = "-8113984#6"
    e_wald_out = "8113984#0"
    e_mtn_in   = "-119667180"
    e_mtn_out  = "119667180"
    e_287_eb_in  = "240215422"
    e_287_eb_out = i287_eb_out
    e_287_wb_in  = "965740354"
    e_287_wb_out = "59048733#1"
    e_i87_sb_off = "162240672"
    e_i87_nb_off = "162240736"

    e_main_in  = "68196314#0"
    e_main_out = "-68196314#6"
    # Spawn US-9W NB further south (-39997441#0 -> -24175137 = 162m storage) so queues show visibly on US-9W S!
    e_9ws_in   = "-39997441#0"
    e_9ws_out  = "24175137"
    e_9wn_in   = "801601620#6"
    e_9wn_out  = "-801601620#8"
    e_he_in    = "-1299927420#3"
    e_he_out   = "1299927420#0"
    e_hw_in    = "24173489"
    e_hw_out   = "-24173489"

    if period == "am":
        # AM PEAK (8:00-9:00 AM): Heavy EB/SB Thruway commuter wave toward Mario M. Cuomo Bridge (114k-152k AADT)
        return [
            ("i287_main_eb",    e_287_eb_in,  e_287_eb_out, 6200),
            ("i287_main_wb",    e_287_wb_in,  e_287_wb_out, 4400),
            # Exit 11 -> I-287 EB on-ramp (620 vph AM commuter peak = 7,084 AADT @ K=0.088)
            ("ny59eb_to_i287",  e_59w_in,     e_287_eb_out,  500),
            ("wald_to_i287",    e_wald_in,    e_287_eb_out,   65),
            ("mtn_to_i287",     e_mtn_in,     e_287_eb_out,   55),
            # NY-59 EB through Exit 11 -> 59/9W (total NY-59 E EB ≈ 960 vph)
            ("eb_to_main",      e_59w_in,     e_main_out,    240),
            ("eb_to_9wn",       e_59w_in,     e_9wn_out,     180),
            ("eb_to_9ws",       e_59w_in,     e_9ws_out,     105),
            ("eb_to_wald",      e_59w_in,     e_wald_out,     75),
            ("eb_to_mtn",       e_59w_in,     e_mtn_out,      55),
            # I-87 SB off-ramp (520 vph)
            ("off_to_main",     e_i87_sb_off, e_main_out,    135),
            ("off_to_9wn",      e_i87_sb_off, e_9wn_out,     100),
            ("off_to_9ws",      e_i87_sb_off, e_9ws_out,      65),
            ("off_to_wb",       e_i87_sb_off, e_59w_out,     155),
            ("off_to_wald",     e_i87_sb_off, e_wald_out,     65),
            # Waldron & Mountainview local
            ("wald_to_main",    e_wald_in,    e_main_out,     40),
            ("wald_to_9wn",     e_wald_in,    e_9wn_out,      25),
            ("wald_to_wb",      e_wald_in,    e_59w_out,      70),
            ("wald_to_mtn",     e_wald_in,    e_mtn_out,      45),
            ("mtn_to_main",     e_mtn_in,     e_main_out,     40),
            ("mtn_to_9ws",      e_mtn_in,     e_9ws_out,      20),
            ("mtn_to_wb",       e_mtn_in,     e_59w_out,      75),
            ("mtn_to_wald",     e_mtn_in,     e_wald_out,     55),
            # NY-59 WB entering from 59/9W (total NY-59 E WB ≈ 790 vph)
            ("main_to_wb",      e_main_in,    e_59w_out,     260),
            ("main_to_wald",    e_main_in,    e_wald_out,     35),
            ("n9w_to_wb",       e_9wn_in,     e_59w_out,     195),
            ("n9w_to_mtn",      e_9wn_in,     e_mtn_out,      35),
            ("s9w_to_wb",       e_9ws_in,     e_59w_out,     115),
            ("s9w_to_wald",     e_9ws_in,     e_wald_out,     20),
            # I-87 NB Exit 11 loop off-ramp (162240736) arriving onto High Ave W (~310 vph AM)
            ("nboff_to_he",     e_i87_nb_off, e_he_out,       95),
            ("nboff_to_9wn",    e_i87_nb_off, e_9wn_out,      80),
            ("nboff_to_9ws",    e_i87_nb_off, e_9ws_out,      45),
            ("nboff_to_wb",     e_i87_nb_off, e_59w_out,      90),
            # US-9W N<->S & 59/9W local turns
            ("s9w_to_n9w",      e_9ws_in,     e_9wn_out,      90),
            ("n9w_to_s9w",      e_9wn_in,     e_9ws_out,     120),
            ("s9w_to_main",     e_9ws_in,     e_main_out,     40),
            ("main_to_n9w",     e_main_in,    e_9wn_out,      60),
            ("main_to_s9w",     e_main_in,    e_9ws_out,      45),
            ("n9w_to_main",     e_9wn_in,     e_main_out,     55),
            # High Ave <-> 9W & I-87 NB on-ramp (9770278)
            ("he_to_i87nb",     e_he_in,      e_287_wb_out,  110),
            ("he_to_9wn",       e_he_in,      e_9wn_out,      45),
            ("he_to_9ws",       e_he_in,      e_9ws_out,      40),
            ("s9w_to_he",       e_9ws_in,     e_he_out,       35),
            ("n9w_to_he",       e_9wn_in,     e_he_out,       50),
            ("hw_to_he",        e_hw_in,      e_he_out,       35),
        ]
    else:
        # PM EVENING PEAK (5:00-6:00 PM): Strong NW/WB return wave off Mario M. Cuomo Bridge!
        # I-287 WB (6,200 vph hitting the 4->3 lane drop at Exit 11 + Exit 11 NB on-ramp merge!)
        # NY-59 WB (~1,280 vph at 9W->Exit 11, ~1,620 vph west of Exit 11), US-9W NB (~560+ vph), Exit 11 NB off-ramp (~660 vph)
        return [
            ("i287_main_eb",    e_287_eb_in,  e_287_eb_out, 4800),
            ("i287_main_wb",    e_287_wb_in,  e_287_wb_out, 6800),
            # Exit 11 -> I-287 EB on-ramp (lighter reverse direction in PM: ~440 vph)
            ("ny59eb_to_i287",  e_59w_in,     e_287_eb_out,  345),
            ("wald_to_i287",    e_wald_in,    e_287_eb_out,   50),
            ("mtn_to_i287",     e_mtn_in,     e_287_eb_out,   45),
            # NY-59 EB into Nyack / downtown evening (~840 vph EB)
            ("eb_to_main",      e_59w_in,     e_main_out,    230),
            ("eb_to_9wn",       e_59w_in,     e_9wn_out,     175),
            ("eb_to_9ws",       e_59w_in,     e_9ws_out,      70),
            ("eb_to_wald",      e_59w_in,     e_wald_out,     85),
            ("eb_to_mtn",       e_59w_in,     e_mtn_out,      70),
            # I-87 SB off-ramp (540 vph PM retail + commuter arrivals)
            ("off_to_main",     e_i87_sb_off, e_main_out,    130),
            ("off_to_9wn",      e_i87_sb_off, e_9wn_out,      95),
            ("off_to_9ws",      e_i87_sb_off, e_9ws_out,      45),
            ("off_to_wb",       e_i87_sb_off, e_59w_out,     200),
            ("off_to_wald",     e_i87_sb_off, e_wald_out,     70),
            # Waldron & Mountainview local (strong WB/NB bias in PM)
            ("wald_to_main",    e_wald_in,    e_main_out,     40),
            ("wald_to_9wn",     e_wald_in,    e_9wn_out,      35),
            ("wald_to_wb",      e_wald_in,    e_59w_out,     105),
            ("wald_to_mtn",     e_wald_in,    e_mtn_out,      55),
            ("mtn_to_main",     e_mtn_in,     e_main_out,     40),
            ("mtn_to_9ws",      e_mtn_in,     e_9ws_out,      20),
            ("mtn_to_wb",       e_mtn_in,     e_59w_out,     105),
            ("mtn_to_wald",     e_mtn_in,     e_wald_out,     55),
            # HEAVY NY-59 WB evening return wave (~1,260 vph crossing 59/9W -> Exit 11 -> west!)
            ("main_to_wb",      e_main_in,    e_59w_out,     380),
            ("main_to_wald",    e_main_in,    e_wald_out,     50),
            ("n9w_to_wb",       e_9wn_in,     e_59w_out,     220),
            ("n9w_to_mtn",      e_9wn_in,     e_mtn_out,      40),
            ("s9w_to_wb",       e_9ws_in,     e_59w_out,     240),
            ("s9w_to_wald",     e_9ws_in,     e_wald_out,     35),
            # HEAVY I-87 NB Exit 11 loop off-ramp from Cuomo Bridge (~660 vph PM return!)
            ("nboff_to_he",     e_i87_nb_off, e_he_out,      155),
            ("nboff_to_9wn",    e_i87_nb_off, e_9wn_out,     205),
            ("nboff_to_9ws",    e_i87_nb_off, e_9ws_out,      60),
            ("nboff_to_wb",     e_i87_nb_off, e_59w_out,     240),
            # HEAVY US-9W NB evening return wave (from Exit 10 + 59/9W heading north!)
            ("s9w_to_n9w",      e_9ws_in,     e_9wn_out,     215),
            ("n9w_to_s9w",      e_9wn_in,     e_9ws_out,      90),
            ("s9w_to_main",     e_9ws_in,     e_main_out,     65),
            ("main_to_n9w",     e_main_in,    e_9wn_out,     115),
            ("main_to_s9w",     e_main_in,    e_9ws_out,      35),
            ("n9w_to_main",     e_9wn_in,     e_main_out,     45),
            # High Ave <-> 9W & I-87 NB on-ramp (adds real WB merge friction onto I-287 WB!)
            ("he_to_i87nb",     e_he_in,      e_287_wb_out,  175),
            ("s9w_to_i87nb",    e_9ws_in,     e_287_wb_out,   65),
            ("he_to_9wn",       e_he_in,      e_9wn_out,      70),
            ("he_to_9ws",       e_he_in,      e_9ws_out,      30),
            ("s9w_to_he",       e_9ws_in,     e_he_out,       55),
            ("n9w_to_he",       e_9wn_in,     e_he_out,       50),
            ("hw_to_he",        e_hw_in,      e_he_out,       45),
        ]


def bake_realistic_speeds(net_path: pathlib.Path):
    """Bake real Village of Nyack speed limits directly into .net.xml BEFORE duarouter runs!
    Prevents duarouter from treating untagged 25 mph residential streets (like Upper Depew Ave) as 50 mph shortcuts."""
    tree = ET.parse(net_path)
    root = tree.getroot()
    changed = 0
    for edge in root.findall("edge"):
        eid = edge.attrib.get("id", "")
        if eid.startswith(":"):
            continue
        et = edge.attrib.get("type", "")
        cap = None
        if eid == "162240736":
            cap = 13.41  # 30 mph tight loop off-ramp
        elif "motorway" in et:
            cap = 24.59  # 55 mph Thruway
        elif "primary" in et:
            cap = 14.30  # 32 mph NY-59 / US-9W
        elif any(k in et for k in ("secondary", "tertiary", "residential", "unclassified", "service")):
            cap = 11.18  # 25 mph village streets (Main St, High Ave E, Upper Depew, Waldron)
        if cap is None:
            continue
        for lane in edge.findall("lane"):
            try:
                cur = float(lane.attrib.get("speed", "0"))
            except ValueError:
                continue
            if cur > cap + 0.05:
                lane.attrib["speed"] = f"{cap:.2f}"
                changed += 1
    if changed:
        tree.write(net_path, encoding="utf-8", xml_declaration=True)
    return changed


def build_corridor_routes(run_key: str, period: str, net_path: pathlib.Path, i287_eb_out: str) -> pathlib.Path:
    flows = get_flows(period, i287_eb_out)
    lines = [
        "<routes>",
        '  <vType id="car" vClass="passenger" accel="2.6" decel="4.5" sigma="0.5" length="4.8" minGap="2.2" maxSpeed="31.3" emissionClass="HBEFA3/PC_G_EU4"/>',
        '  <vType id="truck" vClass="truck" accel="1.3" decel="3.5" sigma="0.4" length="12.0" minGap="3.0" maxSpeed="26.8" emissionClass="HBEFA3/HDV"/>',
        # Realistic HCM 7th Ed. Thruway mainline car-following (tau=1.35s cars, 1.85s heavy trucks, 11% trucks on I-87/I-287)
        '  <vType id="hw_car" vClass="passenger" accel="2.2" decel="4.5" sigma="0.6" tau="1.35" length="4.9" minGap="2.5" maxSpeed="24.6" emissionClass="HBEFA3/PC_G_EU4"/>',
        '  <vType id="hw_truck" vClass="truck" accel="1.0" decel="3.2" sigma="0.5" tau="1.85" length="14.5" minGap="3.5" maxSpeed="21.5" emissionClass="HBEFA3/HDV"/>',
    ]
    for fid, fr, to, vph in flows:
        if fid.startswith("i287_main"):
            vc = max(1, round(vph * 0.89))
            vt = max(1, round(vph * 0.11))
            lines.append(f'  <flow id="{fid}_c" type="hw_car" from="{fr}" to="{to}" begin="0" end="{SIM_END}" vehsPerHour="{vc}" departLane="free" departSpeed="max"/>')
            lines.append(f'  <flow id="{fid}_t" type="hw_truck" from="{fr}" to="{to}" begin="0" end="{SIM_END}" vehsPerHour="{vt}" departLane="free" departSpeed="max"/>')
        else:
            vc = max(1, round(vph * 0.94))
            vt = max(1, round(vph * 0.06))
            lines.append(f'  <flow id="{fid}_c" type="car" from="{fr}" to="{to}" begin="0" end="{SIM_END}" vehsPerHour="{vc}" departLane="best" departSpeed="max"/>')
            lines.append(f'  <flow id="{fid}_t" type="truck" from="{fr}" to="{to}" begin="0" end="{SIM_END}" vehsPerHour="{vt}" departLane="best" departSpeed="max"/>')
    lines.append("</routes>")

    fp = OUT / f"{run_key}.flows.xml"
    rp = OUT / f"{run_key}.rou.xml"
    fp.write_text("\n".join(lines))

    subprocess.run([
        DUAROUTER, "-n", str(net_path), "-r", str(fp), "-o", str(rp),
        "--seed", "42", "--no-warnings", "true", "--no-step-log", "true",
    ], check=True)
    return rp


def classify_group(vid: str) -> str:
    if vid.startswith("i287_main"): return "i287_main"
    if vid.startswith(("ny59eb_to_i287", "wald_to_i287", "mtn_to_i287")): return "to_i287_ramp"
    if vid.startswith("off_"): return "i87_offramp"
    if vid.startswith("wald_"): return "waldron_nb"
    if vid.startswith(("eb_to_main", "eb_to_9w", "main_to_wb", "n9w_to_wb", "s9w_to_wb", "nboff_to_wb")): return "corridor_59_9w"
    if vid.startswith(("s9w_to_n9w", "n9w_to_s9w")): return "us9w_thru"
    if vid.startswith(("nboff_", "hw_", "he_", "s9w_to_he", "n9w_to_he")): return "high_ave"
    return "other_local"


def run_and_export(run_key: str, scen_id: str, period: str, label: str, net_path: pathlib.Path, rou_path: pathlib.Path,
                   enable_metering: bool = False, has_opt_a_tls: bool = False, has_9w_tls: bool = True):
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
    # Enforce realistic Village of Nyack speed limits (OSM untagged highway=primary/tertiary defaulted to 50-62 mph!)
    # Realistic speeds restore true vehicle density (k = q/v) on US-9W, Main St, High Ave, and Exit 11 loop ramp.
    for e in net.getEdges():
        eid = e.getID()
        if eid.startswith(":"):
            continue
        et = e.getType() or ""
        if eid == "162240736":
            traci.edge.setMaxSpeed(eid, 13.41)  # 30 mph tight loop off-ramp
        elif "motorway" in et:
            # Peak-direction Cuomo Bridge / Exit 11 hill congestion friction (real rush-hour speeds: ~30-35 mph peak dir, 45-50 mph reverse)
            if period == "am" and eid in ("240212325", "240212325_post", "240212325_pre"):
                traci.edge.setMaxSpeed(eid, 16.5)   # ~37 mph AM EB approach to Cuomo Bridge
            elif period == "pm" and eid in ("59048733#0", "59048733#1", "44413097", "44413098"):
                traci.edge.setMaxSpeed(eid, 14.5)   # ~32 mph PM WB 4->3 lane drop climb past Exit 11
            elif e.getSpeed() > 24.6:
                traci.edge.setMaxSpeed(eid, 24.59)  # 55 mph Thruway speed limit
        elif "primary" in et:
            if e.getSpeed() > 15.7:
                traci.edge.setMaxSpeed(eid, 14.30)  # ~32 mph NY-59 / US-9W
        elif "secondary" in et or "tertiary" in et:
            if e.getSpeed() > 13.5:
                traci.edge.setMaxSpeed(eid, 11.18)  # 25 mph downtown Main St / High Ave / Waldron
    tls_ids = set(traci.trafficlight.getIDList())
    hi_tls = next((tid for tid in tls_ids if "261782238" in tid), None)
    s59_tls = next((tid for tid in tls_ids if "261782240" in tid), None)

    has_wb_meter = False
    if enable_metering:
        n_sig = len(traci.trafficlight.getRedYellowGreenState("ny59_eb_merge"))
        all_g, all_y, all_r = "G" * n_sig, "y" * n_sig, "r" * n_sig
        traci.trafficlight.setRedYellowGreenState("ny59_eb_merge", all_g)
        meter_y_until = meter_r_until = meter_cd_until = 0.0
        # Symmetric FHWA NCHRP 672 queue-triggered WB metering at 7521423798 for I-87 SB off-ramp (EB lanes stay permanent G!)
        if "7521423798" in tls_ids:
            has_wb_meter = True
            clinks = traci.trafficlight.getControlledLinks("7521423798")
            wb_g = "".join("G" for _ in clinks)
            wb_y = "".join("y" if (lnk and lnk[0][0].startswith("-1369647654#5")) else "G" for lnk in clinks)
            wb_r = "".join("r" if (lnk and lnk[0][0].startswith("-1369647654#5")) else "G" for lnk in clinks)
            traci.trafficlight.setRedYellowGreenState("7521423798", wb_g)
            wb_y_until = wb_r_until = wb_cd_until = 0.0

    q_edges = [e.getID() for e in net.getEdges() if not e.getID().startswith(":") and "motorway" not in (e.getType() or "")]
    has_kilby = net.hasEdge("kilby_onramp")
    kilby_seen = set()
    kilby_speeds = []

    co2_mg = 0.0
    peak_q = 0
    rec_frames = []
    vid_map = {}
    next_id = 1
    step_idx = 0

    while traci.simulation.getTime() < SIM_END:
        traci.simulationStep()
        t = round(traci.simulation.getTime(), 2)
        step_idx += 1

        meter_state = "off"
        wb_meter_state = "off"
        if enable_metering:
            wald_q = traci.edge.getLastStepHaltingNumber("wald_nb_entry") + traci.lane.getLastStepHaltingNumber("-8113984#6_1")
            if t >= meter_cd_until and t >= meter_r_until and wald_q >= 2:
                meter_y_until = t + 3.0
                meter_r_until = t + 15.0
                meter_cd_until = t + 47.0
            if t < meter_y_until:
                traci.trafficlight.setRedYellowGreenState("ny59_eb_merge", all_y)
                meter_state = "yellow"
            elif t < meter_r_until:
                traci.trafficlight.setRedYellowGreenState("ny59_eb_merge", all_r)
                meter_state = "red"
            else:
                traci.trafficlight.setRedYellowGreenState("ny59_eb_merge", all_g)
                meter_state = "green"

            if has_wb_meter:
                off_q = traci.edge.getLastStepHaltingNumber("offramp_eb_merge") + traci.lane.getLastStepHaltingNumber("162240672_1")
                if t >= wb_cd_until and t >= wb_r_until and off_q >= 2:
                    wb_y_until = t + 3.0
                    wb_r_until = t + 12.0
                    wb_cd_until = t + 36.0
                if t < wb_y_until:
                    traci.trafficlight.setRedYellowGreenState("7521423798", wb_y)
                    wb_meter_state = "yellow"
                elif t < wb_r_until:
                    traci.trafficlight.setRedYellowGreenState("7521423798", wb_r)
                    wb_meter_state = "red"
                else:
                    traci.trafficlight.setRedYellowGreenState("7521423798", wb_g)
                    wb_meter_state = "green"

        if t >= WARMUP:
            if has_kilby and step_idx % 2 == 0:
                for vid in traci.edge.getLastStepVehicleIDs("kilby_onramp"):
                    kilby_seen.add(vid)
                    kilby_speeds.append(traci.vehicle.getSpeed(vid) * 2.23694)
            if step_idx % 10 == 0:  # every 5.0s
                for vid in traci.vehicle.getIDList():
                    if not vid.startswith("i287_main"):
                        co2_mg += traci.vehicle.getCO2Emission(vid) * 5.0
            if step_idx % 30 == 0:  # every 15.0s
                lq = sum(traci.edge.getLastStepHaltingNumber(e) for e in q_edges)
                peak_q = max(peak_q, lq)

        if REC_START - 1e-6 <= t <= REC_END + 1e-6:
            vehs = []
            halted = 0
            spd_sum = 0.0
            local_cnt = 0
            for vid in traci.vehicle.getIDList():
                x, y = traci.vehicle.getPosition(vid)
                lon, lat = net.convertXY2LonLat(x, y)
                if not (REC_BBOX[0] <= lon <= REC_BBOX[2] and REC_BBOX[1] <= lat <= REC_BBOX[3]):
                    continue
                if vid not in vid_map:
                    vid_map[vid] = next_id
                    next_id += 1
                spd = traci.vehicle.getSpeed(vid) * 2.23694
                ang = int(round(traci.vehicle.getAngle(vid))) % 360
                is_trk = 1 if "truck" in traci.vehicle.getTypeID(vid) else 0
                is_kilby = 2 if (has_kilby and traci.vehicle.getRoadID(vid) == "kilby_onramp") else 0
                vehs.append([vid_map[vid], round(lon, 5), round(lat, 5), ang, int(round(spd)), is_trk | is_kilby])
                if not vid.startswith("i287_main"):
                    local_cnt += 1
                    spd_sum += spd
                    if spd < 3.5:
                        halted += 1

            sig = {}
            if has_opt_a_tls or scen_id == "corridor_baseline":
                st = traci.trafficlight.getRedYellowGreenState("261804249")
                sig["e11"] = "G" if st[1] in ("G", "g") else ("N" if (len(st) > 5 and st[5] in ("G", "g")) else "Y")
            if enable_metering:
                sig["m"] = meter_state[0].upper()
                if has_wb_meter:
                    sig["mw"] = wb_meter_state[0].upper()
            if has_9w_tls:
                if s59_tls:
                    st59 = traci.trafficlight.getRedYellowGreenState(s59_tls)
                    sig["s59"] = "G" if st59[0] in ("G", "g") else ("Y" if st59[0] == "y" else "R")
                if hi_tls:
                    sthi = traci.trafficlight.getRedYellowGreenState(hi_tls)
                    sig["shi"] = "G" if sthi[0] in ("G", "g") else ("Y" if sthi[0] == "y" else "R")

            rec_frames.append({
                "t": t,
                "h": halted,
                "v": round(spd_sum / max(local_cnt, 1), 1),
                "a": local_cnt,
                "s": sig,
                "c": vehs,
            })

    traci.close()

    tree = ET.parse(tripinfo)
    grp_loss = {}
    local_losses = []
    unfinished_local = 0
    for ti in tree.findall("tripinfo"):
        vid = ti.attrib["id"]
        if vid.startswith("i287_main"):
            continue
        dep = float(ti.attrib["depart"])
        if dep < WARMUP:
            continue
        arr = float(ti.attrib["arrival"])
        tl = float(ti.attrib["timeLoss"]) + float(ti.attrib["departDelay"])
        if arr < 0:
            unfinished_local += 1
        local_losses.append(tl)
        g = classify_group(vid)
        grp_loss.setdefault(g, []).append(tl)

    metrics = {
        "id": scen_id,
        "period": period,
        "label": label,
        "step_s": STEP_REC,
        "avg_delay_s": round(sum(local_losses) / max(len(local_losses), 1), 1),
        "served_local": len(local_losses) - unfinished_local,
        "unfinished_local": unfinished_local,
        "peak_queue": peak_q,
        "co2_kg_hr": round(co2_mg / 1e6, 0),
        "kilby_veh_hr": len(kilby_seen),
        "kilby_avg_mph": round(sum(kilby_speeds) / max(len(kilby_speeds), 1), 1) if kilby_speeds else 0.0,
        "groups": {k: round(sum(v) / len(v), 1) for k, v in grp_loss.items()},
    }

    overlays = []
    for eid, col, w in [
        ("kilby_onramp", "#0EA5E9", 6),
        ("offramp_wb_slip", "#38BDF8", 4),
        ("offramp_eb_merge", "#38BDF8", 4),
        ("wald_eb_slip", "#22C55E", 5),
    ]:
        if net.hasEdge(eid):
            pts = [[round(net.convertXY2LonLat(x, y)[1], 6), round(net.convertXY2LonLat(x, y)[0], 6)] for x, y in net.getEdge(eid).getShape()]
            overlays.append({"name": eid, "color": col, "weight": w, "pts": pts})

    rbs = []
    for prefix, r_m, lbl in [("rb", 27.0, "Exit 11 2×1 RB"), ("rb59", 19.5, "59 & 9W 2×1 RB"), ("rbhi", 16.5, "High & 9W 2×1 RB")]:
        nids = [f"{prefix}_{s}" for s in ("W", "S", "E", "N")]
        if all(net.hasNode(n) for n in nids):
            if prefix == "rb":
                cx_rb, cy_rb = 1279.48, 1840.63
            else:
                xs = [net.getNode(n).getCoord()[0] for n in nids]
                ys = [net.getNode(n).getCoord()[1] for n in nids]
                cx_rb, cy_rb = sum(xs) / 4.0, sum(ys) / 4.0
            lo, la = net.convertXY2LonLat(cx_rb, cy_rb)
            rbs.append({"lat": round(la, 6), "lon": round(lo, 6), "r": r_m, "label": lbl})

    out_json = WEB_SIM / f"{run_key}.json"
    out_json.write_text(json.dumps({"metrics": metrics, "overlays": overlays, "rbs": rbs, "frames": rec_frames}, separators=(",", ":")))
    print(f"[{run_key:22s}] delay={metrics['avg_delay_s']:6.1f}s | peak_q={metrics['peak_queue']:3d} | served={metrics['served_local']:4d} (unfin={metrics['unfinished_local']:3d}) | CO2={metrics['co2_kg_hr']:6.0f} | kilby={metrics['kilby_veh_hr']:3d}@{metrics['kilby_avg_mph']:.1f}mph | {out_json.stat().st_size/1024:.0f} KB", flush=True)
    return metrics


def _worker(args):
    period, sid, lbl, npth, eout, meter, opta, tls9w = args
    run_key = f"{sid}_{period}"
    rp = build_corridor_routes(run_key, period, pathlib.Path(npth), eout)
    return period, sid, run_and_export(run_key, sid, period, lbl, pathlib.Path(npth), rp, enable_metering=meter, has_opt_a_tls=opta, has_9w_tls=tls9w)


def main():
    net_3rb = build_3rb_network()
    configs = [
        ("corridor_baseline", "Today (Baseline Signals)", str(DATA / "nyack_baseline.net.xml"), "240212325", False, False, True),
        ("corridor_option_a", "Option A: Dutch Signal + Kilby", str(DATA / "nyack_steelman2_signal.net.xml"), "240212325_post", False, True, True),
        ("corridor_option_b", "Option B: Exit 11 RB + Kilby", str(DATA / "nyack_scenario_f_waldron_fix.net.xml"), "240212325_post", True, False, True),
        ("corridor_3rb",      "3-Roundabout Corridor (Exit 11 + 9W)", str(net_3rb), "240212325_post", True, False, False),
    ]
    # Bake real village speed limits into ALL 4 .net.xml files BEFORE duarouter runs!
    for _, _, npth, *_ in configs:
        n_chg = bake_realistic_speeds(pathlib.Path(npth))
        print(f"Speed-baked {pathlib.Path(npth).name}: {n_chg} lanes capped", flush=True)
    jobs = [(p, *cfg) for p in ("pm", "am") for cfg in configs]
    results = {"am": {}, "pm": {}}
    with ProcessPoolExecutor(max_workers=4) as ex:
        for period, sid, metrics in ex.map(_worker, jobs):
            results[period][sid] = metrics

    (OUT / "corridor_9w_am_pm_results.json").write_text(json.dumps(results, indent=2))
    print("\nSaved realistic-speed AM & PM full corridor results to", OUT / "corridor_9w_am_pm_results.json")


if __name__ == "__main__":
    main()
