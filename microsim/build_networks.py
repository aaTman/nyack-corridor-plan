"""Build 4 real Eclipse SUMO networks for the Nyack Route 59 / Exit 11 corridor from OpenStreetMap."""
import math
import pathlib
import subprocess
import sumolib

ROOT = pathlib.Path(__file__).parent
DATA = ROOT / "data"
OSM = DATA / "nyack_corridor.osm"
NETCONVERT = sumolib.checkBinary("netconvert")


def run_netconvert(args: list[str]) -> None:
    cmd = [NETCONVERT] + args + ["--no-warnings", "true"]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"netconvert failed:\n{res.stderr}\n{res.stdout}")


def build_baseline() -> pathlib.Path:
    raw = DATA / "nyack_osm_raw.net.xml"
    run_netconvert([
        "--osm-files", str(OSM),
        "-o", str(raw),
        "--geometry.remove", "true",
        "--ramps.guess", "true",
        "--junctions.join", "true",
        "--tls.guess-signals", "true",
        "--tls.discard-simple", "true",
        "--tls.join", "true",
        "--tls.default-type", "actuated",
        "--keep-edges.by-vclass", "passenger,truck,bus",
        "--remove-edges.isolated", "true",
    ])
    # Refine baseline to match real 6-inch aerial lane geometry at NY-59 & Waldron/Mountainview:
    # 761354581 (NY-59 EB) has 3 lanes at stop bar (Right/Thru, Thru, Left to Mountainview/I-287)
    # 24177019#0 (Mountainview NB toward I-287 ramp) has 2 receiving/storage lanes before splitting to ramp 8113988
    edg_patch = DATA / "baseline_patch.edg.xml"
    edg_patch.write_text("""<edges>
  <edge id="761354581" numLanes="3"/>
  <edge id="24177019#0" numLanes="2"/>
</edges>
""")
    con_patch = DATA / "baseline_patch.con.xml"
    con_patch.write_text("""<connections>
  <connection from="761354581" to="8113984#0" fromLane="0" toLane="0"/>
  <connection from="761354581" to="1359237928" fromLane="0" toLane="0"/>
  <connection from="761354581" to="1359237928" fromLane="1" toLane="1"/>
  <connection from="761354581" to="24177019#0" fromLane="2" toLane="0"/>
  <connection from="24177019#0" to="8113988" fromLane="0" toLane="0"/>
  <connection from="24177019#0" to="119667180" fromLane="1" toLane="0"/>
</connections>
""")
    out = DATA / "nyack_baseline.net.xml"
    run_netconvert([
        "-s", str(raw),
        "-e", str(edg_patch),
        "-x", str(con_patch),
        "-o", str(out),
        "--tls.rebuild", "true",
        "--tls.default-type", "actuated",
    ])
    return out


def get_kilby_merge_geometry(base_net_path: pathlib.Path):
    net = sumolib.net.readNet(str(base_net_path))
    e_thru = net.getEdge("240212325")
    shape = e_thru.getShape()
    idx = 38  # ~163m SE of Kilby St @ NY-59 along I-287 EB
    merge_pt = shape[idx]
    shape_pre = shape[: idx + 1]
    shape_post = shape[idx:]
    kilby_pt = net.getNode("356063882").getCoord()
    return net, kilby_pt, merge_pt, shape_pre, shape_post


def shape_str(pts) -> str:
    return " ".join(f"{x:.2f},{y:.2f}" for x, y in pts)


def kilby_connections_xml() -> str:
    # Explicit lane-to-lane connections for I-287 split + dedicated merge lane for Kilby right-diverge on-ramp
    return """  <connection from="240215422" to="240212325_pre" fromLane="0" toLane="0"/>
  <connection from="240215422" to="240212325_pre" fromLane="1" toLane="1"/>
  <connection from="240215422" to="240212325_pre" fromLane="2" toLane="2"/>
  <connection from="240212325_pre" to="240212325_post" fromLane="0" toLane="1"/>
  <connection from="240212325_pre" to="240212325_post" fromLane="1" toLane="2"/>
  <connection from="240212325_pre" to="240212325_post" fromLane="2" toLane="3"/>
  <connection from="525722666#0" to="kilby_onramp" fromLane="0" toLane="0"/>
  <connection from="525722666#0" to="31800165" fromLane="0" toLane="0"/>
  <connection from="525722666#0" to="31800165" fromLane="1" toLane="1"/>
  <connection from="kilby_onramp" to="240212325_post" fromLane="0" toLane="0"/>
"""


def build_phase1_kilby_signal(base_net: pathlib.Path) -> pathlib.Path:
    net, kilby_pt, merge_pt, shape_pre, shape_post = get_kilby_merge_geometry(base_net)
    mid1 = (kilby_pt[0] + 0.35 * (merge_pt[0] - kilby_pt[0]) - 6.0,
            kilby_pt[1] + 0.35 * (merge_pt[1] - kilby_pt[1]) - 8.0)
    mid2 = (kilby_pt[0] + 0.72 * (merge_pt[0] - kilby_pt[0]) - 4.0,
            kilby_pt[1] + 0.72 * (merge_pt[1] - kilby_pt[1]) - 5.0)
    ramp_shape = [kilby_pt, mid1, mid2, merge_pt]

    nod_p = DATA / "phase1_patch.nod.xml"
    edg_p = DATA / "phase1_patch.edg.xml"
    con_p = DATA / "phase1_patch.con.xml"

    nod_p.write_text(f"""<nodes>
  <node id="i287_kilby_merge" x="{merge_pt[0]:.2f}" y="{merge_pt[1]:.2f}" type="priority"/>
</nodes>
""")
    edg_p.write_text(f"""<edges>
  <delete id="8113988"/>
  <delete id="240212325"/>
  <edge id="240212325_pre" from="2479628657" to="i287_kilby_merge" numLanes="3" speed="26.82" priority="14" type="highway.motorway" shape="{shape_str(shape_pre)}"/>
  <edge id="240212325_post" from="i287_kilby_merge" to="10553285273" numLanes="4" speed="26.82" priority="14" type="highway.motorway" shape="{shape_str(shape_post)}"/>
  <edge id="kilby_onramp" from="356063882" to="i287_kilby_merge" numLanes="1" speed="17.88" priority="11" type="highway.motorway_link" shape="{shape_str(ramp_shape)}"/>
</edges>
""")
    con_p.write_text("<connections>\n" + kilby_connections_xml() + "</connections>\n")

    out = DATA / "nyack_phase1_kilby_signal.net.xml"
    run_netconvert([
        "-s", str(base_net),
        "-n", str(nod_p),
        "-e", str(edg_p),
        "-x", str(con_p),
        "-o", str(out),
        "--tls.rebuild", "true",
        "--tls.default-type", "actuated",
        "--ramps.guess", "false",
    ])
    return out


def build_roundabout_variant(base_net: pathlib.Path, variant: str, radius: float, ring_lanes: int, ny59_lanes: int) -> pathlib.Path:
    net, kilby_pt, merge_pt, shape_pre, shape_post = get_kilby_merge_geometry(base_net)
    cx, cy = net.getNode("261804249").getCoord()

    ring_specs = [
        ("rb_W",  165.0),
        ("rb_S",  -92.0),
        ("rb_E",  -18.0),
        ("rb_N",   94.0),
        ("rb_NW", 130.0),
    ]
    pts = {nid: (cx + radius * math.cos(math.radians(ang)), cy + radius * math.sin(math.radians(ang)))
           for nid, ang in ring_specs}

    def arc_points(ang1_deg, ang2_deg, steps=6):
        a1 = ang1_deg % 360.0
        a2 = ang2_deg % 360.0
        diff = (a2 - a1) % 360.0
        return [(cx + radius * math.cos(math.radians(a1 + diff * (i / steps))),
                 cy + radius * math.sin(math.radians(a1 + diff * (i / steps)))) for i in range(steps + 1)]

    mid1 = (kilby_pt[0] + 0.35 * (merge_pt[0] - kilby_pt[0]) - 6.0,
            kilby_pt[1] + 0.35 * (merge_pt[1] - kilby_pt[1]) - 8.0)
    mid2 = (kilby_pt[0] + 0.72 * (merge_pt[0] - kilby_pt[0]) - 4.0,
            kilby_pt[1] + 0.72 * (merge_pt[1] - kilby_pt[1]) - 5.0)
    ramp_shape = [kilby_pt, mid1, mid2, merge_pt]

    nod_lines = [
        "<nodes>",
        '  <delete id="261804249"/>',
        f'  <node id="i287_kilby_merge" x="{merge_pt[0]:.2f}" y="{merge_pt[1]:.2f}" type="priority"/>',
    ]
    for nid, _ in ring_specs:
        x, y = pts[nid]
        nod_lines.append(f'  <node id="{nid}" x="{x:.2f}" y="{y:.2f}" type="priority"/>')
    nod_lines.append("</nodes>")

    ring_pairs = [
        ("rb_W_S",  "rb_W",  "rb_S",  165.0, 268.0),
        ("rb_S_E",  "rb_S",  "rb_E",  268.0, 342.0),
        ("rb_E_N",  "rb_E",  "rb_N",  342.0,  94.0),
        ("rb_N_NW", "rb_N",  "rb_NW",  94.0, 130.0),
        ("rb_NW_W", "rb_NW", "rb_W",  130.0, 165.0),
    ]
    circ_spd = 11.18 if ring_lanes >= 2 else 9.50

    edg_lines = [
        "<edges>",
        '  <delete id="8113988"/>',
        '  <delete id="240212325"/>',
        f'  <edge id="240212325_pre" from="2479628657" to="i287_kilby_merge" numLanes="3" speed="26.82" priority="14" type="highway.motorway" shape="{shape_str(shape_pre)}"/>',
        f'  <edge id="240212325_post" from="i287_kilby_merge" to="10553285273" numLanes="4" speed="26.82" priority="14" type="highway.motorway" shape="{shape_str(shape_post)}"/>',
        f'  <edge id="kilby_onramp" from="356063882" to="i287_kilby_merge" numLanes="1" speed="17.88" priority="11" type="highway.motorway_link" shape="{shape_str(ramp_shape)}"/>',
        '  <delete id="761354581"/>',
        '  <delete id="-761354576"/>',
        '  <delete id="1359237928"/>',
        '  <delete id="-1359237928"/>',
        '  <delete id="-8113984#6"/>',
        '  <delete id="8113984#0"/>',
        '  <delete id="-24177019#2"/>',
        '  <delete id="24177019#0"/>',
        '  <delete id="162240672"/>',
        f'  <edge id="761354581" from="261804245" to="rb_W" numLanes="{ny59_lanes}" speed="13.41" priority="8" type="highway.primary"/>',
        f'  <edge id="-761354576" from="rb_W" to="261804245" numLanes="{ny59_lanes}" speed="13.41" priority="8" type="highway.primary"/>',
        f'  <edge id="1359237928" from="rb_E" to="7521423798" numLanes="{ny59_lanes}" speed="13.41" priority="8" type="highway.primary"/>',
        f'  <edge id="-1359237928" from="7521423798" to="rb_E" numLanes="{ny59_lanes}" speed="13.41" priority="8" type="highway.primary"/>',
        '  <edge id="-8113984#6" from="6601940930" to="rb_S" numLanes="1" speed="13.41" priority="6" type="highway.tertiary"/>',
        '  <edge id="8113984#0" from="rb_S" to="6601940930" numLanes="1" speed="13.41" priority="6" type="highway.tertiary"/>',
        '  <edge id="-24177019#2" from="60853254" to="rb_N" numLanes="1" speed="13.41" priority="6" type="highway.secondary"/>',
        '  <edge id="24177019#0" from="rb_N" to="60853254" numLanes="1" speed="13.41" priority="6" type="highway.secondary"/>',
        '  <edge id="162240672" from="2479628648" to="rb_NW" numLanes="1" speed="15.65" priority="7" type="highway.motorway_link"/>',
    ]
    for eid, fn, tn, a1, a2 in ring_pairs:
        arc = arc_points(a1, a2, steps=6)
        edg_lines.append(
            f'  <edge id="{eid}" from="{fn}" to="{tn}" numLanes="{ring_lanes}" speed="{circ_spd:.2f}" priority="13" type="highway.primary" shape="{shape_str(arc)}"/>'
        )
    ring_edge_ids = " ".join(p[0] for p in ring_pairs)
    edg_lines.append(f'  <roundabout nodes="rb_W rb_S rb_E rb_N rb_NW" edges="{ring_edge_ids}"/>')
    edg_lines.append("</edges>")

    nod_p = DATA / f"{variant}_patch.nod.xml"
    edg_p = DATA / f"{variant}_patch.edg.xml"
    con_p = DATA / f"{variant}_patch.con.xml"
    nod_p.write_text("\n".join(nod_lines))
    edg_p.write_text("\n".join(edg_lines))
    # Also ensure ALL upstream/downstream boundaries properly connect into the modified roundabout legs
    extra_con = f"""  <connection from="1370476779#2" to="761354581" fromLane="0" toLane="0"/>
  <connection from="1370476779#2" to="761354581" fromLane="1" toLane="{ny59_lanes-1}"/>
  <connection from="-1369647654#5" to="-1359237928" fromLane="0" toLane="0"/>
  <connection from="-1369647654#5" to="-1359237928" fromLane="1" toLane="{ny59_lanes-1}"/>
  <connection from="1359237928" to="119667229" fromLane="0" toLane="0"/>
  <connection from="1359237928" to="119667229" fromLane="{ny59_lanes-1}" toLane="1"/>
  <connection from="-761354576" to="-1370476779#2" fromLane="0" toLane="0"/>
  <connection from="-761354576" to="-1370476779#2" fromLane="{ny59_lanes-1}" toLane="1"/>
  <connection from="-119667180" to="-24177019#2" fromLane="0" toLane="0"/>
  <connection from="-119667180" to="-24177019#2" fromLane="1" toLane="0"/>
  <connection from="24177019#0" to="119667180" fromLane="0" toLane="0"/>
"""
    # Explicit Turbo-Roundabout dual-lane exit & circulating connections (prevents 2-lane inner-ring locking!)
    turbo_con = ""
    if ring_lanes == 2 and ny59_lanes == 2:
        turbo_con = """  <connection from="761354581" to="rb_W_S" fromLane="0" toLane="0"/>
  <connection from="761354581" to="rb_W_S" fromLane="1" toLane="1"/>
  <connection from="rb_W_S" to="8113984#0" fromLane="0" toLane="0"/>
  <connection from="rb_W_S" to="rb_S_E" fromLane="0" toLane="0"/>
  <connection from="rb_W_S" to="rb_S_E" fromLane="1" toLane="1"/>
  <connection from="rb_S_E" to="1359237928" fromLane="0" toLane="0"/>
  <connection from="rb_S_E" to="1359237928" fromLane="1" toLane="1"/>
  <connection from="rb_S_E" to="rb_E_N" fromLane="1" toLane="1"/>
  <connection from="-1359237928" to="rb_E_N" fromLane="0" toLane="0"/>
  <connection from="-1359237928" to="rb_E_N" fromLane="1" toLane="1"/>
  <connection from="rb_E_N" to="24177019#0" fromLane="0" toLane="0"/>
  <connection from="rb_E_N" to="rb_N_NW" fromLane="0" toLane="0"/>
  <connection from="rb_E_N" to="rb_N_NW" fromLane="1" toLane="1"/>
  <connection from="rb_N_NW" to="rb_NW_W" fromLane="0" toLane="0"/>
  <connection from="rb_N_NW" to="rb_NW_W" fromLane="1" toLane="1"/>
  <connection from="rb_NW_W" to="-761354576" fromLane="0" toLane="0"/>
  <connection from="rb_NW_W" to="-761354576" fromLane="1" toLane="1"/>
  <connection from="rb_NW_W" to="rb_W_S" fromLane="0" toLane="0"/>
  <connection from="rb_NW_W" to="rb_W_S" fromLane="1" toLane="1"/>
  <connection from="162240672" to="rb_NW_W" fromLane="0" toLane="0"/>
  <connection from="-8113984#6" to="rb_S_E" fromLane="0" toLane="0"/>
  <connection from="-8113984#6" to="rb_S_E" fromLane="0" toLane="1"/>
  <connection from="-24177019#2" to="rb_N_NW" fromLane="0" toLane="0"/>
  <connection from="-24177019#2" to="rb_N_NW" fromLane="0" toLane="1"/>
"""
    con_p.write_text("<connections>\n" + kilby_connections_xml() + extra_con + turbo_con + "</connections>\n")

    out = DATA / f"nyack_{variant}.net.xml"
    run_netconvert([
        "-s", str(base_net),
        "-n", str(nod_p),
        "-e", str(edg_p),
        "-x", str(con_p),
        "-o", str(out),
        "--roundabouts.guess", "true",
        "--ramps.guess", "false",
    ])
    return out


def build_hybrid_4leg_bypass(base_net: pathlib.Path) -> pathlib.Path:
    """Scenario E: Clean 4-leg 2x1 Hybrid Roundabout + I-87 SB Off-Ramp Y-split (free-flow WB slip + dedicated EB merge lane) + Kilby right-diverge on-ramp."""
    net, kilby_pt, merge_pt, shape_pre, shape_post = get_kilby_merge_geometry(base_net)
    cx, cy = net.getNode("261804249").getCoord()
    radius = 24.0  # ~155 ft ICD

    # Clean 4-leg ring (counter-clockwise: W -> S -> E -> N -> W)
    ring_specs = [
        ("rb_W",  164.0),
        ("rb_S",  -92.0),
        ("rb_E",  -16.0),
        ("rb_N",   94.0),
    ]
    pts = {nid: (cx + radius * math.cos(math.radians(ang)), cy + radius * math.sin(math.radians(ang)))
           for nid, ang in ring_specs}

    def arc_points(ang1_deg, ang2_deg, steps=8):
        a1 = ang1_deg % 360.0
        a2 = ang2_deg % 360.0
        diff = (a2 - a1) % 360.0
        return [(cx + radius * math.cos(math.radians(a1 + diff * (i / steps))),
                 cy + radius * math.sin(math.radians(a1 + diff * (i / steps)))) for i in range(steps + 1)]

    # Kilby right-diverge on-ramp shape
    mid1 = (kilby_pt[0] + 0.35 * (merge_pt[0] - kilby_pt[0]) - 6.0,
            kilby_pt[1] + 0.35 * (merge_pt[1] - kilby_pt[1]) - 8.0)
    mid2 = (kilby_pt[0] + 0.72 * (merge_pt[0] - kilby_pt[0]) - 4.0,
            kilby_pt[1] + 0.72 * (merge_pt[1] - kilby_pt[1]) - 5.0)
    ramp_shape = [kilby_pt, mid1, mid2, merge_pt]

    # Upstream I-87 SB Off-Ramp Y-split geometry:
    #   2479628648 (1055.7, 2039.3) -> offramp_split (1205.0, 1905.0)
    #   -> Branch A (free-flow right turn to NY-59 WB): offramp_split -> 261804245 (1160.3, 1880.6)
    #   -> Branch B (dedicated EB merge lane): offramp_split -> ny59_eb_merge (1216.0, 1861.8) -> rb_W (3-lane flare!)
    #   Plus dedicated right-turn slip lane from ny59_eb_merge -> Waldron SB (6601940930) bypassing the circle!
    n_split = (1205.0, 1905.0)
    n_eb_merge = (1216.0, 1861.8)
    p_245 = net.getNode("261804245").getCoord()
    p_648 = net.getNode("2479628648").getCoord()

    nod_lines = [
        "<nodes>",
        '  <delete id="261804249"/>',
        f'  <node id="i287_kilby_merge" x="{merge_pt[0]:.2f}" y="{merge_pt[1]:.2f}" type="priority"/>',
        f'  <node id="offramp_split" x="{n_split[0]:.2f}" y="{n_split[1]:.2f}" type="priority"/>',
        f'  <node id="ny59_eb_merge" x="{n_eb_merge[0]:.2f}" y="{n_eb_merge[1]:.2f}" type="priority"/>',
    ]
    for nid, _ in ring_specs:
        x, y = pts[nid]
        nod_lines.append(f'  <node id="{nid}" x="{x:.2f}" y="{y:.2f}" type="priority"/>')
    nod_lines.append("</nodes>")

    ring_pairs = [
        ("rb_W_S", "rb_W", "rb_S", 164.0, 268.0),
        ("rb_S_E", "rb_S", "rb_E", 268.0, 344.0),
        ("rb_E_N", "rb_E", "rb_N", 344.0,  94.0),
        ("rb_N_W", "rb_N", "rb_W",  94.0, 164.0),
    ]

    edg_lines = [
        "<edges>",
        # Kilby ramp relocation
        '  <delete id="8113988"/>',
        '  <delete id="240212325"/>',
        f'  <edge id="240212325_pre" from="2479628657" to="i287_kilby_merge" numLanes="3" speed="26.82" priority="14" type="highway.motorway" shape="{shape_str(shape_pre)}"/>',
        f'  <edge id="240212325_post" from="i287_kilby_merge" to="10553285273" numLanes="4" speed="26.82" priority="14" type="highway.motorway" shape="{shape_str(shape_post)}"/>',
        f'  <edge id="kilby_onramp" from="356063882" to="i287_kilby_merge" numLanes="1" speed="17.88" priority="11" type="highway.motorway_link" shape="{shape_str(ramp_shape)}"/>',
        # Replace legs touching deleted node 261804249
        '  <delete id="761354581"/>',
        '  <delete id="-761354576"/>',
        '  <delete id="1359237928"/>',
        '  <delete id="-1359237928"/>',
        '  <delete id="-8113984#6"/>',
        '  <delete id="8113984#0"/>',
        '  <delete id="-24177019#2"/>',
        '  <delete id="24177019#0"/>',
        '  <delete id="162240672"/>',
        # Off-ramp stem (keeps ID 162240672 so OD demand matrix stays 100% identical!)
        f'  <edge id="162240672" from="2479628648" to="offramp_split" numLanes="2" speed="17.88" priority="10" type="highway.motorway_link" shape="{shape_str([p_648, (1150.0, 1965.0), n_split])}"/>',
        # Branch A: Free-flow right-turn slip to NY-59 WB (bypasses roundabout completely!)
        f'  <edge id="offramp_wb_slip" from="offramp_split" to="261804245" numLanes="1" speed="13.41" priority="9" type="highway.motorway_link" shape="{shape_str([n_split, (1182.0, 1892.0), p_245])}"/>',
        # Branch B: Dedicated merge lane onto NY-59 EB upstream of 4-leg roundabout
        f'  <edge id="offramp_eb_merge" from="offramp_split" to="ny59_eb_merge" numLanes="1" speed="15.65" priority="10" type="highway.motorway_link" shape="{shape_str([n_split, (1212.0, 1882.0), n_eb_merge])}"/>',
        # NY-59 EB split at ny59_eb_merge -> 3-lane approach into rb_W (lane 0: right to Waldron + outer ring; lanes 1,2: dual-lane EB through!)
        f'  <edge id="761354581_pre" from="261804245" to="ny59_eb_merge" numLanes="2" speed="13.41" priority="10" type="highway.primary"/>',
        f'  <edge id="761354581" from="ny59_eb_merge" to="rb_W" numLanes="3" speed="13.41" priority="9" type="highway.primary"/>',
        # Other 3 roundabout legs (clean 4-leg geometry)
        '  <edge id="-761354576" from="rb_W" to="261804245" numLanes="2" speed="13.41" priority="9" type="highway.primary"/>',
        '  <edge id="1359237928" from="rb_E" to="7521423798" numLanes="2" speed="13.41" priority="9" type="highway.primary"/>',
        '  <edge id="-1359237928" from="7521423798" to="rb_E" numLanes="2" speed="13.41" priority="9" type="highway.primary"/>',
        '  <edge id="-8113984#6" from="6601940930" to="rb_S" numLanes="1" speed="13.41" priority="6" type="highway.tertiary"/>',
        '  <edge id="8113984#0" from="rb_S" to="6601940930" numLanes="1" speed="13.41" priority="6" type="highway.tertiary"/>',
        '  <edge id="-24177019#2" from="60853254" to="rb_N" numLanes="1" speed="13.41" priority="6" type="highway.secondary"/>',
        '  <edge id="24177019#0" from="rb_N" to="60853254" numLanes="1" speed="13.41" priority="6" type="highway.secondary"/>',
    ]
    for eid, fn, tn, a1, a2 in ring_pairs:
        arc = arc_points(a1, a2, steps=8)
        # 2 circulating lanes on N->W->S->E, with 3 lanes on W->S->E? Keep 2 crisp turbo lanes (3rd lane on W->S dedicated right-bypass to Waldron!)
        nl = 3 if eid == "rb_W_S" else 2
        edg_lines.append(
            f'  <edge id="{eid}" from="{fn}" to="{tn}" numLanes="{nl}" speed="11.50" priority="13" type="highway.primary" shape="{shape_str(arc)}"/>'
        )
    ring_edge_ids = " ".join(p[0] for p in ring_pairs)
    edg_lines.append(f'  <roundabout nodes="rb_W rb_S rb_E rb_N" edges="{ring_edge_ids}"/>')
    edg_lines.append("</edges>")

    # Explicit clean connections across the 4-leg Turbo-Roundabout + Y-split off-ramp
    con_xml = """<connections>
""" + kilby_connections_xml() + """  <!-- Upstream NY-59 EB & Off-ramp Y-split -->
  <connection from="1370476779#2" to="761354581_pre" fromLane="0" toLane="0"/>
  <connection from="1370476779#2" to="761354581_pre" fromLane="1" toLane="1"/>
  <connection from="162240672" to="offramp_wb_slip" fromLane="0" toLane="0"/>
  <connection from="162240672" to="offramp_eb_merge" fromLane="1" toLane="0"/>
  <connection from="offramp_wb_slip" to="-1370476779#2" fromLane="0" toLane="0"/>
  <connection from="761354581_pre" to="761354581" fromLane="0" toLane="0"/>
  <connection from="761354581_pre" to="761354581" fromLane="1" toLane="1"/>
  <connection from="offramp_eb_merge" to="761354581" fromLane="0" toLane="2"/>
  <!-- 3-lane NY-59 EB entry into rb_W_S (lane 0: dedicated Waldron right + outer EB; lanes 1,2: dual-lane EB/N) -->
  <connection from="761354581" to="rb_W_S" fromLane="0" toLane="0"/>
  <connection from="761354581" to="rb_W_S" fromLane="1" toLane="1"/>
  <connection from="761354581" to="rb_W_S" fromLane="2" toLane="2"/>
  <!-- rb_W_S (3 lanes) -> Waldron SB (lane 0) & rb_S_E (2 lanes: lanes 1->0, 2->1) -->
  <connection from="rb_W_S" to="8113984#0" fromLane="0" toLane="0"/>
  <connection from="rb_W_S" to="rb_S_E" fromLane="0" toLane="0"/>
  <connection from="rb_W_S" to="rb_S_E" fromLane="1" toLane="0"/>
  <connection from="rb_W_S" to="rb_S_E" fromLane="2" toLane="1"/>
  <!-- rb_S_E -> dual-lane NY-59 EB exit + inner ring to rb_E_N -->
  <connection from="rb_S_E" to="1359237928" fromLane="0" toLane="0"/>
  <connection from="rb_S_E" to="1359237928" fromLane="1" toLane="1"/>
  <connection from="rb_S_E" to="rb_E_N" fromLane="1" toLane="1"/>
  <!-- NY-59 WB entry & east leg -->
  <connection from="-1369647654#5" to="-1359237928" fromLane="0" toLane="0"/>
  <connection from="-1369647654#5" to="-1359237928" fromLane="1" toLane="1"/>
  <connection from="1359237928" to="119667229" fromLane="0" toLane="0"/>
  <connection from="1359237928" to="119667229" fromLane="1" toLane="1"/>
  <connection from="-1359237928" to="rb_E_N" fromLane="0" toLane="0"/>
  <connection from="-1359237928" to="rb_E_N" fromLane="1" toLane="1"/>
  <!-- rb_E_N -> Mountainview NB & rb_N_W -->
  <connection from="rb_E_N" to="24177019#0" fromLane="0" toLane="0"/>
  <connection from="rb_E_N" to="rb_N_W" fromLane="0" toLane="0"/>
  <connection from="rb_E_N" to="rb_N_W" fromLane="1" toLane="1"/>
  <!-- rb_N_W -> dual-lane NY-59 WB exit + inner ring to rb_W_S -->
  <connection from="rb_N_W" to="-761354576" fromLane="0" toLane="0"/>
  <connection from="rb_N_W" to="-761354576" fromLane="1" toLane="1"/>
  <connection from="rb_N_W" to="rb_W_S" fromLane="1" toLane="2"/>
  <connection from="-761354576" to="-1370476779#2" fromLane="0" toLane="0"/>
  <connection from="-761354576" to="-1370476779#2" fromLane="1" toLane="1"/>
  <!-- Side street entries (Waldron NB & Mountainview SB) -->
  <connection from="-8113984#6" to="rb_S_E" fromLane="0" toLane="0"/>
  <connection from="-8113984#6" to="rb_S_E" fromLane="0" toLane="1"/>
  <connection from="-119667180" to="-24177019#2" fromLane="0" toLane="0"/>
  <connection from="-119667180" to="-24177019#2" fromLane="1" toLane="0"/>
  <connection from="-24177019#2" to="rb_N_W" fromLane="0" toLane="0"/>
  <connection from="-24177019#2" to="rb_N_W" fromLane="0" toLane="1"/>
  <connection from="24177019#0" to="119667180" fromLane="0" toLane="0"/>
</connections>
"""

    nod_p = DATA / "hybrid_4leg_bypass_patch.nod.xml"
    edg_p = DATA / "hybrid_4leg_bypass_patch.edg.xml"
    con_p = DATA / "hybrid_4leg_bypass_patch.con.xml"
    nod_p.write_text("\n".join(nod_lines))
    edg_p.write_text("\n".join(edg_lines))
    con_p.write_text(con_xml)

    out = DATA / "nyack_hybrid_4leg_bypass.net.xml"
    run_netconvert([
        "-s", str(base_net),
        "-n", str(nod_p),
        "-e", str(edg_p),
        "-x", str(con_p),
        "-o", str(out),
        "--roundabouts.guess", "true",
        "--ramps.guess", "false",
    ])
    return out


def main():
    base = build_baseline()
    p1 = build_phase1_kilby_signal(base)
    s1 = build_roundabout_variant(base, "single_roundabout", radius=18.0, ring_lanes=1, ny59_lanes=1)
    s2 = build_roundabout_variant(base, "hybrid_roundabout", radius=24.0, ring_lanes=2, ny59_lanes=2)
    s3 = build_hybrid_4leg_bypass(base)

    for label, path in [
        ("Baseline (Existing)", base),
        ("Phase 1 (Kilby Ramp + Re-timed Signal)", p1),
        ("Single-Lane Roundabout (120 ft ICD)", s1),
        ("5-Leg 2x1 Hybrid Roundabout (155 ft ICD)", s2),
        ("Scenario E: 4-Leg 2x1 Hybrid + Off-Ramp Bypass", s3),
    ]:
        net = sumolib.net.readNet(str(path))
        print(f"OK | {label:48s} | edges={len(net.getEdges()):3d} | nodes={len(net.getNodes()):3d} | tls={len(net.getTrafficLights())} | rbs={len(net.getRoundabouts())}")


if __name__ == "__main__":
    main()
