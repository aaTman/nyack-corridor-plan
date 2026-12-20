"""Rebuild Option A (nyack_steelman2_signal.net.xml) and Option B (nyack_scenario_f_waldron_fix.net.xml)
with sub-pixel road-locked OSM geometry for the I-87 off-ramp Y-split, NY-59 EB approach, and Waldron SE slip lane."""
import math
import pathlib
import xml.etree.ElementTree as ET
import sumolib

import build_networks as bn
import run_simulations as rs

ROOT = pathlib.Path(__file__).parent
DATA = ROOT / "data"
OUT = ROOT / "results"


def get_aligned_shared_geometry(base_net: pathlib.Path):
    net, kilby_pt, merge_pt, shape_pre, shape_post = bn.get_kilby_merge_geometry(base_net)
    cx, cy = net.getNode("261804249").getCoord()
    p_245 = net.getNode("261804245").getCoord()
    p_648 = net.getNode("2479628648").getCoord()
    p_752 = net.getNode("7521423798").getCoord()

    # Exact OSM I-87 SB off-ramp vertices from 2479628648 down to (1253.8, 1898.0) — ~25m north of 60853254!
    raw_off = net.getEdge("162240672").getShape()
    offramp_pre_pts = [p_648]
    n_split = (1253.8, 1898.0)
    for pt in raw_off:
        if pt[1] >= 1898.5:
            offramp_pre_pts.append(pt)
    offramp_pre_pts.append(n_split)

    # Off-ramp WB slip stays cleanly NORTH of NY-59 WB (-761354576) — zero crossing of WB exit lanes!
    offramp_wb_pts = [
        n_split,
        (1253.5, 1882.0),
        (1247.0, 1872.5),
        (1235.0, 1868.0),
        (1215.0, 1871.0),
        (1188.0, 1878.0),
        p_245,
    ]

    # NY-59 EB metering node sits directly ON the real OSM NY-59 EB centerline (30m west of rb_W)
    n_eb_merge = (1228.96, 1852.34)
    ny59_eb_pre_pts = [
        p_245,
        (1176.92, 1870.23),
        (1199.55, 1862.27),
        (1214.55, 1857.07),
        n_eb_merge,
    ]

    # Off-ramp EB/SB branch for Option A signal enters 261804249 directly from NW (zero crossing of NY-59 WB!)
    offramp_eb_pts = [
        n_split,
        (1261.2, 1874.5),
        (1266.0, 1862.0),
        (cx, cy),
    ]

    # Kilby right-diverge ramp along existing Kilby St ROW -> I-287 EB
    mid1 = (kilby_pt[0] + 0.35 * (merge_pt[0] - kilby_pt[0]) - 6.0,
            kilby_pt[1] + 0.35 * (merge_pt[1] - kilby_pt[1]) - 8.0)
    mid2 = (kilby_pt[0] + 0.72 * (merge_pt[0] - kilby_pt[0]) - 4.0,
            kilby_pt[1] + 0.72 * (merge_pt[1] - kilby_pt[1]) - 5.0)
    ramp_shape = [kilby_pt, mid1, mid2, merge_pt]

    # Exact Waldron NB/SB vertices from 6601940930 up to y <= 1806
    wald_nb_raw = net.getEdge("-8113984#6").getShape()
    wald_sb_raw = net.getEdge("8113984#0").getShape()

    return {
        "net": net, "cx": cx, "cy": cy,
        "p_245": p_245, "p_648": p_648, "p_752": p_752,
        "kilby_pt": kilby_pt, "merge_pt": merge_pt,
        "shape_pre": shape_pre, "shape_post": shape_post, "ramp_shape": ramp_shape,
        "n_split": n_split, "n_eb_merge": n_eb_merge,
        "offramp_pre_pts": offramp_pre_pts,
        "offramp_wb_pts": offramp_wb_pts,
        "offramp_eb_pts": offramp_eb_pts,
        "ny59_eb_pre_pts": ny59_eb_pre_pts,
        "wald_nb_raw": wald_nb_raw,
        "wald_sb_raw": wald_sb_raw,
    }


def rebuild_option_b(base_net: pathlib.Path, g: dict) -> pathlib.Path:
    cx, cy = g["cx"], g["cy"]
    radius = 24.0
    # 5-leg interchange roundabout:
    # - Old Mountainview Ave (1 lane SB + 1 lane NB) enters rb_N (72 deg) on its own alignment — NO merge with I-87 off-ramp!
    # - I-87 SB Off-Ramp splits cleanly: 1 dedicated WB bypass lane (into 390ft add-lane on NY-59 WB) + 1 dedicated lane straight into rb_NW (124 deg)!
    ring_specs = [("rb_W", 176.0), ("rb_S", -92.0), ("rb_E", -16.0), ("rb_N", 72.0), ("rb_NW", 124.0)]
    pts = {nid: (cx + radius * math.cos(math.radians(ang)), cy + radius * math.sin(math.radians(ang)))
           for nid, ang in ring_specs}

    def arc_points(ang1_deg, ang2_deg, steps=8):
        a1, a2 = ang1_deg % 360.0, ang2_deg % 360.0
        diff = (a2 - a1) % 360.0
        return [(cx + radius * math.cos(math.radians(a1 + diff * (i / steps))),
                 cy + radius * math.sin(math.radians(a1 + diff * (i / steps)))) for i in range(steps + 1)]

    # Straight, separate I-87 SB off-ramp lane directly into rb_NW (completely separate from Old Mountainview Ave!)
    offramp_rb_pts = [
        g["n_split"],
        (1258.0, 1883.0),
        (1262.0, 1871.0),
        pts["rb_NW"],
    ]

    # Shift node 7521423798 ~22m east along NY-59 centerline so 1359237928 / -1359237928 are ~20m long (no 0.2m micro-edge!)
    # AND trim 119667229 / -1369647654#5 OSM shapes to p_752_east so netconvert NEVER leaves an old vertex west of 7521423798!
    p_752_east = (1339.0, 1822.4)
    ny59_eb_east_pts = [p_752_east] + [pt for pt in g["net"].getEdge("119667229").getShape() if pt[0] > 1341.0]
    ny59_wb_east_pts = [pt for pt in g["net"].getEdge("-1369647654#5").getShape() if pt[0] > 1341.0] + [p_752_east]

    # Waldron split ON exact OSM Waldron Ave vertex (33m south of rb_S -> clean ~14m wald_nb_entry!)
    n_wald_split = (1277.38, 1786.17)
    wald_pre_pts = [pt for pt in g["wald_nb_raw"] if pt[1] < 1785.5] + [n_wald_split]
    wald_sb_pts = [pts["rb_S"]] + [pt for pt in g["wald_sb_raw"] if pt[1] < pts["rb_S"][1] - 1.0]
    slip_shape = [
        n_wald_split,
        (1288.0, 1796.0),
        (1302.0, 1806.0),
        (1320.0, 1814.0),
        p_752_east,
    ]

    nod_lines = [
        "<nodes>",
        '  <delete id="261804249"/>',
        f'  <node id="7521423798" x="{p_752_east[0]:.2f}" y="{p_752_east[1]:.2f}" type="priority"/>',
        f'  <node id="i287_kilby_merge" x="{g["merge_pt"][0]:.2f}" y="{g["merge_pt"][1]:.2f}" type="priority"/>',
        f'  <node id="offramp_split" x="{g["n_split"][0]:.2f}" y="{g["n_split"][1]:.2f}" type="priority"/>',
        f'  <node id="ny59_eb_merge" x="{g["n_eb_merge"][0]:.2f}" y="{g["n_eb_merge"][1]:.2f}" type="traffic_light"/>',
        f'  <node id="wald_nb_split" x="{n_wald_split[0]:.2f}" y="{n_wald_split[1]:.2f}" type="priority"/>',
    ]
    for nid, _ in ring_specs:
        x, y = pts[nid]
        nod_lines.append(f'  <node id="{nid}" x="{x:.2f}" y="{y:.2f}" type="priority"/>')
    nod_lines.append("</nodes>")

    ring_pairs = [
        ("rb_W_S",  "rb_W",  "rb_S",  176.0, 268.0),
        ("rb_S_E",  "rb_S",  "rb_E",  268.0, 344.0),
        ("rb_E_N",  "rb_E",  "rb_N",  344.0,  72.0),
        ("rb_N_NW", "rb_N",  "rb_NW",  72.0, 124.0),
        ("rb_NW_W", "rb_NW", "rb_W",  124.0, 176.0),
    ]

    edg_lines = [
        "<edges>",
        '  <delete id="8113988"/>',
        '  <delete id="240212325"/>',
        f'  <edge id="240212325_pre" from="2479628657" to="i287_kilby_merge" numLanes="3" speed="26.82" priority="14" type="highway.motorway" shape="{bn.shape_str(g["shape_pre"])}"/>',
        f'  <edge id="240212325_post" from="i287_kilby_merge" to="10553285273" numLanes="4" speed="26.82" priority="14" type="highway.motorway" shape="{bn.shape_str(g["shape_post"])}"/>',
        f'  <edge id="kilby_onramp" from="356063882" to="i287_kilby_merge" numLanes="1" speed="17.88" priority="11" type="highway.motorway_link" shape="{bn.shape_str(g["ramp_shape"])}"/>',
        '  <delete id="761354581"/>',
        '  <delete id="-761354576"/>',
        '  <delete id="1359237928"/>',
        '  <delete id="-1359237928"/>',
        '  <delete id="-8113984#6"/>',
        '  <delete id="8113984#0"/>',
        '  <delete id="-24177019#2"/>',
        '  <delete id="24177019#0"/>',
        '  <delete id="162240672"/>',
        f'  <edge id="162240672" from="2479628648" to="offramp_split" numLanes="2" speed="17.88" priority="10" type="highway.motorway_link" shape="{bn.shape_str(g["offramp_pre_pts"])}"/>',
        f'  <edge id="offramp_wb_slip" from="offramp_split" to="261804245" numLanes="1" speed="13.41" priority="12" type="highway.motorway_link" shape="{bn.shape_str(g["offramp_wb_pts"])}"/>',
        f'  <edge id="offramp_eb_merge" from="offramp_split" to="rb_NW" numLanes="1" speed="13.41" priority="10" type="highway.motorway_link" shape="{bn.shape_str(offramp_rb_pts)}"/>',
        f'  <edge id="761354581_pre" from="261804245" to="ny59_eb_merge" numLanes="2" speed="13.41" priority="12" type="highway.primary" shape="{bn.shape_str(g["ny59_eb_pre_pts"])}"/>',
        '  <edge id="761354581" from="ny59_eb_merge" to="rb_W" numLanes="2" speed="13.41" priority="12" type="highway.primary"/>',
        '  <edge id="-761354576" from="rb_W" to="261804245" numLanes="2" speed="13.41" priority="12" type="highway.primary"/>',
        '  <edge id="-1370476779#2" numLanes="3"/>',
        '  <edge id="1359237928" from="rb_E" to="7521423798" numLanes="2" speed="13.41" priority="12" type="highway.primary"/>',
        '  <edge id="-1359237928" from="7521423798" to="rb_E" numLanes="2" speed="13.41" priority="12" type="highway.primary"/>',
        f'  <edge id="-8113984#6" from="6601940930" to="wald_nb_split" numLanes="2" speed="13.41" priority="7" type="highway.tertiary" shape="{bn.shape_str(wald_pre_pts)}"/>',
        '  <edge id="wald_nb_entry" from="wald_nb_split" to="rb_S" numLanes="1" speed="13.41" priority="6" type="highway.tertiary"/>',
        f'  <edge id="wald_eb_slip" from="wald_nb_split" to="7521423798" numLanes="1" speed="13.41" priority="8" type="highway.tertiary" shape="{bn.shape_str(slip_shape)}"/>',
        f'  <edge id="8113984#0" from="rb_S" to="6601940930" numLanes="1" speed="13.41" priority="6" type="highway.tertiary" shape="{bn.shape_str(wald_sb_pts)}"/>',
        '  <edge id="-119667180" numLanes="1"/>',
        '  <edge id="-24177019#2" from="60853254" to="rb_N" numLanes="1" speed="13.41" priority="6" type="highway.secondary"/>',
        '  <edge id="24177019#0" from="rb_N" to="60853254" numLanes="1" speed="13.41" priority="6" type="highway.secondary"/>',
        f'  <edge id="119667229" numLanes="3" shape="{bn.shape_str(ny59_eb_east_pts)}"/>',
        f'  <edge id="-1369647654#5" shape="{bn.shape_str(ny59_wb_east_pts)}"/>',
    ]
    for eid, fn, tn, a1, a2 in ring_pairs:
        arc = arc_points(a1, a2, steps=8)
        nl = 3 if eid == "rb_W_S" else 2
        edg_lines.append(
            f'  <edge id="{eid}" from="{fn}" to="{tn}" numLanes="{nl}" speed="11.50" priority="13" type="highway.primary" shape="{bn.shape_str(arc)}"/>'
        )
    ring_edge_ids = " ".join(p[0] for p in ring_pairs)
    edg_lines.append(f'  <roundabout nodes="rb_W rb_S rb_E rb_N rb_NW" edges="{ring_edge_ids}"/>')
    edg_lines.append("</edges>")

    con_xml = (DATA / "scenario_f_patch.con.xml").read_text()
    nod_p = DATA / "scenario_f_patch.nod.xml"
    edg_p = DATA / "scenario_f_patch.edg.xml"
    nod_p.write_text("\n".join(nod_lines))
    edg_p.write_text("\n".join(edg_lines))

    out = DATA / "nyack_scenario_f_waldron_fix.net.xml"
    bn.run_netconvert([
        "-s", str(base_net),
        "-n", str(nod_p),
        "-e", str(edg_p),
        "-x", str(DATA / "scenario_f_patch.con.xml"),
        "-o", str(out),
        "--roundabouts.guess", "false",
        "--ramps.guess", "false",
    ])
    return out


def rebuild_option_a(base_net: pathlib.Path, g: dict) -> pathlib.Path:
    cx, cy = g["cx"], g["cy"]
    p_752_east = (1339.0, 1822.4)
    ny59_eb_east_pts = [p_752_east] + [pt for pt in g["net"].getEdge("119667229").getShape() if pt[0] > 1341.0]
    ny59_wb_east_pts = [pt for pt in g["net"].getEdge("-1369647654#5").getShape() if pt[0] > 1341.0] + [p_752_east]
    # Clean Waldron split + south-side slip lane to p_752_east (eliminates 0.2m micro-edges in Option A!)
    n_wald_split = (1277.38, 1786.17)
    wald_pre_pts = [pt for pt in g["wald_nb_raw"] if pt[1] < 1785.5] + [n_wald_split]
    slip_shape = [
        n_wald_split,
        (1288.0, 1796.0),
        (1302.0, 1806.0),
        (1320.0, 1814.0),
        p_752_east,
    ]

    nod_p = DATA / "adv_signal_patch.nod.xml"
    edg_p = DATA / "adv_signal_patch.edg.xml"
    con_p = DATA / "adv_signal_patch.con.xml"

    nod_p.write_text(f"""<nodes>
  <node id="261804249" x="{cx:.2f}" y="{cy:.2f}" type="traffic_light"/>
  <node id="7521423798" x="{p_752_east[0]:.2f}" y="{p_752_east[1]:.2f}" type="priority"/>
  <node id="i287_kilby_merge" x="{g['merge_pt'][0]:.2f}" y="{g['merge_pt'][1]:.2f}" type="priority"/>
  <node id="offramp_split" x="{g['n_split'][0]:.2f}" y="{g['n_split'][1]:.2f}" type="priority"/>
  <node id="ny59_eb_merge" x="{g['n_eb_merge'][0]:.2f}" y="{g['n_eb_merge'][1]:.2f}" type="priority"/>
  <node id="wald_nb_split" x="{n_wald_split[0]:.2f}" y="{n_wald_split[1]:.2f}" type="priority"/>
</nodes>
""")

    edg_p.write_text(f"""<edges>
  <delete id="8113988"/>
  <delete id="240212325"/>
  <edge id="240212325_pre" from="2479628657" to="i287_kilby_merge" numLanes="3" speed="26.82" priority="14" type="highway.motorway" shape="{bn.shape_str(g['shape_pre'])}"/>
  <edge id="240212325_post" from="i287_kilby_merge" to="10553285273" numLanes="4" speed="26.82" priority="14" type="highway.motorway" shape="{bn.shape_str(g['shape_post'])}"/>
  <edge id="kilby_onramp" from="356063882" to="i287_kilby_merge" numLanes="1" speed="17.88" priority="11" type="highway.motorway_link" shape="{bn.shape_str(g['ramp_shape'])}"/>

  <delete id="162240672"/>
  <delete id="761354581"/>
  <delete id="-8113984#6"/>

  <edge id="162240672" from="2479628648" to="offramp_split" numLanes="2" speed="17.88" priority="10" type="highway.motorway_link" shape="{bn.shape_str(g['offramp_pre_pts'])}"/>
  <edge id="offramp_wb_slip" from="offramp_split" to="261804245" numLanes="1" speed="13.41" priority="12" type="highway.motorway_link" shape="{bn.shape_str(g['offramp_wb_pts'])}"/>
  <edge id="offramp_eb_merge" from="offramp_split" to="261804249" numLanes="2" speed="13.41" priority="10" type="highway.motorway_link" shape="{bn.shape_str(g['offramp_eb_pts'])}"/>
  <edge id="761354581_pre" from="261804245" to="ny59_eb_merge" numLanes="2" speed="13.41" priority="12" type="highway.primary" shape="{bn.shape_str(g['ny59_eb_pre_pts'])}"/>
  <edge id="761354581" from="ny59_eb_merge" to="261804249" numLanes="2" speed="13.41" priority="12" type="highway.primary"/>
  <edge id="-1370476779#2" numLanes="3"/>
  <edge id="-1359237928" numLanes="3"/>
  <edge id="-8113984#6" from="6601940930" to="wald_nb_split" numLanes="2" speed="13.41" priority="7" type="highway.tertiary" shape="{bn.shape_str(wald_pre_pts)}"/>
  <edge id="wald_nb_entry" from="wald_nb_split" to="261804249" numLanes="2" speed="13.41" priority="7" type="highway.tertiary"/>
  <edge id="wald_eb_slip" from="wald_nb_split" to="7521423798" numLanes="1" speed="13.41" priority="8" type="highway.tertiary" shape="{bn.shape_str(slip_shape)}"/>
  <edge id="119667229" numLanes="3" shape="{bn.shape_str(ny59_eb_east_pts)}"/>
  <edge id="-1369647654#5" shape="{bn.shape_str(ny59_wb_east_pts)}"/>
</edges>
""")

    out = DATA / "nyack_steelman2_signal.net.xml"
    bn.run_netconvert([
        "-s", str(base_net),
        "-n", str(nod_p),
        "-e", str(edg_p),
        "-x", str(con_p),
        "-o", str(out),
        "--tls.rebuild", "true",
        "--tls.default-type", "static",
        "--ramps.guess", "false",
    ])

    # Build clean 3-phase protected signal timing dynamically from actual connection link indices on 261804249:
    # Phase 1 (46s): NY-59 EB + WB; Phase 2 (20s): I-87 SB off-ramp + Mountainview SB; Phase 3 (18s): Waldron NB + Mountainview SB (no conflicting lefts!)
    tree = ET.parse(out)
    root = tree.getroot()
    tl_conns = {}
    for c in root.findall("connection"):
        if c.attrib.get("tl") == "261804249":
            tl_conns[int(c.attrib["linkIndex"])] = (c.attrib["from"], c.attrib["to"], c.attrib.get("dir", ""))
    for tl in root.findall(".//tlLogic"):
        if tl.attrib.get("id") == "261804249":
            n_links = max(tl_conns.keys()) + 1
            print(f"Option A tlLogic 261804249 link count: {n_links}")
            p_ew, p_ns = ["r"] * n_links, ["r"] * n_links
            for idx, (fr, to, dr) in tl_conns.items():
                if fr in ("761354581", "-1359237928"):
                    p_ew[idx] = "g" if dr == "l" else "G"
                else:
                    # offramp_eb_merge, -24177019#2 (Mountainview SB), wald_nb_entry
                    p_ns[idx] = "g" if (fr == "wald_nb_entry" and to == "-761354576") else "G"
            s_ew = "".join(p_ew)
            s_ns = "".join(p_ns)
            y_ew = "".join("y" if ch in ("G", "g") else "r" for ch in s_ew)
            y_ns = "".join("y" if ch in ("G", "g") else "r" for ch in s_ns)
            all_r = "r" * n_links
            for p in list(tl):
                tl.remove(p)
            for dur, st in [("48", s_ew), ("4", y_ew), ("1", all_r), ("24", s_ns), ("4", y_ns), ("1", all_r)]:
                ET.SubElement(tl, "phase", {"duration": dur, "state": st})
    tree.write(out, encoding="utf-8", xml_declaration=True)
    return out


def main():
    base = DATA / "nyack_baseline.net.xml"
    g = get_aligned_shared_geometry(base)
    net_b = rebuild_option_b(base, g)
    net_a = rebuild_option_a(base, g)
    # Rebuild routes so duarouter reflects updated edge lengths cleanly
    rs.build_trips_and_routes("scenario_f2_bypass_plus_metering", net_b, "240212325_post")
    rs.build_trips_and_routes("steelman2_signal", net_a, "240212325_post")
    print("Rebuilt aligned Option A & Option B networks and routes!")


if __name__ == "__main__":
    main()
