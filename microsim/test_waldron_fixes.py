"""Build and simulate Scenario F1 (Waldron Right-Turn Bypass) and Scenario F2 (Bypass + FHWA Part-Time Queue-Triggered Metering) in Eclipse SUMO 1.29."""
import json
import math
import pathlib
import subprocess
import xml.etree.ElementTree as ET
import sumolib
import traci

import build_networks as bn
import run_simulations as rs

ROOT = pathlib.Path(__file__).parent
DATA = ROOT / "data"
OUT = ROOT / "results"
SUMO_BIN = sumolib.checkBinary("sumo")


def build_scenario_f_net(base_net: pathlib.Path) -> pathlib.Path:
    """Extend Scenario E (4-leg 2x1 Hybrid + Off-Ramp Bypass) with:
      1. Flared Waldron NB approach + Dedicated Channelized Right-Turn Bypass Slip Lane into NY-59 EB (outside the circle!)
      2. Upstream NY-59 EB metering node (ny59_eb_merge) ready for FHWA Part-Time Queue-Triggered Metering (TraCI-controlled)."""
    net, kilby_pt, merge_pt, shape_pre, shape_post = bn.get_kilby_merge_geometry(base_net)
    cx, cy = net.getNode("261804249").getCoord()
    radius = 24.0

    ring_specs = [("rb_W", 164.0), ("rb_S", -92.0), ("rb_E", -16.0), ("rb_N", 94.0)]
    pts = {nid: (cx + radius * math.cos(math.radians(ang)), cy + radius * math.sin(math.radians(ang)))
           for nid, ang in ring_specs}

    def arc_points(ang1_deg, ang2_deg, steps=8):
        a1, a2 = ang1_deg % 360.0, ang2_deg % 360.0
        diff = (a2 - a1) % 360.0
        return [(cx + radius * math.cos(math.radians(a1 + diff * (i / steps))),
                 cy + radius * math.sin(math.radians(a1 + diff * (i / steps)))) for i in range(steps + 1)]

    mid1 = (kilby_pt[0] + 0.35 * (merge_pt[0] - kilby_pt[0]) - 6.0,
            kilby_pt[1] + 0.35 * (merge_pt[1] - kilby_pt[1]) - 8.0)
    mid2 = (kilby_pt[0] + 0.72 * (merge_pt[0] - kilby_pt[0]) - 4.0,
            kilby_pt[1] + 0.72 * (merge_pt[1] - kilby_pt[1]) - 5.0)
    ramp_shape = [kilby_pt, mid1, mid2, merge_pt]

    n_split = (1205.0, 1905.0)
    n_eb_merge = (1216.0, 1861.8)
    p_245 = net.getNode("261804245").getCoord()
    p_648 = net.getNode("2479628648").getCoord()

    # Waldron NB right-turn slip node ~45m south of circle center & receiving merge on NY-59 EB at 7521423798
    p_wald_s = net.getNode("6601940930").getCoord()
    n_wald_split = (cx - 2.0, cy - 58.0)
    p_752 = net.getNode("7521423798").getCoord()

    nod_lines = [
        "<nodes>",
        '  <delete id="261804249"/>',
        f'  <node id="i287_kilby_merge" x="{merge_pt[0]:.2f}" y="{merge_pt[1]:.2f}" type="priority"/>',
        f'  <node id="offramp_split" x="{n_split[0]:.2f}" y="{n_split[1]:.2f}" type="priority"/>',
        f'  <node id="ny59_eb_merge" x="{n_eb_merge[0]:.2f}" y="{n_eb_merge[1]:.2f}" type="traffic_light"/>',
        f'  <node id="wald_nb_split" x="{n_wald_split[0]:.2f}" y="{n_wald_split[1]:.2f}" type="priority"/>',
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

    # Smooth right-turn bypass curve from Waldron NB straight into NY-59 EB (7521423798)
    slip_shape = [n_wald_split, (cx + 18.0, cy - 34.0), (cx + 34.0, cy - 18.0), p_752]

    edg_lines = [
        "<edges>",
        '  <delete id="8113988"/>',
        '  <delete id="240212325"/>',
        f'  <edge id="240212325_pre" from="2479628657" to="i287_kilby_merge" numLanes="3" speed="26.82" priority="14" type="highway.motorway" shape="{bn.shape_str(shape_pre)}"/>',
        f'  <edge id="240212325_post" from="i287_kilby_merge" to="10553285273" numLanes="4" speed="26.82" priority="14" type="highway.motorway" shape="{bn.shape_str(shape_post)}"/>',
        f'  <edge id="kilby_onramp" from="356063882" to="i287_kilby_merge" numLanes="1" speed="17.88" priority="11" type="highway.motorway_link" shape="{bn.shape_str(ramp_shape)}"/>',
        '  <delete id="761354581"/>',
        '  <delete id="-761354576"/>',
        '  <delete id="1359237928"/>',
        '  <delete id="-1359237928"/>',
        '  <delete id="-8113984#6"/>',
        '  <delete id="8113984#0"/>',
        '  <delete id="-24177019#2"/>',
        '  <delete id="24177019#0"/>',
        '  <delete id="162240672"/>',
        f'  <edge id="162240672" from="2479628648" to="offramp_split" numLanes="2" speed="17.88" priority="10" type="highway.motorway_link" shape="{bn.shape_str([p_648, (1150.0, 1965.0), n_split])}"/>',
        f'  <edge id="offramp_wb_slip" from="offramp_split" to="261804245" numLanes="1" speed="13.41" priority="9" type="highway.motorway_link" shape="{bn.shape_str([n_split, (1182.0, 1892.0), p_245])}"/>',
        f'  <edge id="offramp_eb_merge" from="offramp_split" to="ny59_eb_merge" numLanes="1" speed="15.65" priority="10" type="highway.motorway_link" shape="{bn.shape_str([n_split, (1212.0, 1882.0), n_eb_merge])}"/>',
        '  <edge id="761354581_pre" from="261804245" to="ny59_eb_merge" numLanes="2" speed="13.41" priority="10" type="highway.primary"/>',
        '  <edge id="761354581" from="ny59_eb_merge" to="rb_W" numLanes="3" speed="13.41" priority="9" type="highway.primary"/>',
        '  <edge id="-761354576" from="rb_W" to="261804245" numLanes="2" speed="13.41" priority="9" type="highway.primary"/>',
        '  <edge id="1359237928" from="rb_E" to="7521423798" numLanes="2" speed="13.41" priority="9" type="highway.primary"/>',
        '  <edge id="-1359237928" from="7521423798" to="rb_E" numLanes="2" speed="13.41" priority="9" type="highway.primary"/>',
        # Waldron NB: keeps ID -8113984#6 (2 lanes approaching split: lane 0 = Right Bypass Slip to NY-59 EB; lane 1 = Thru/Left to roundabout!)
        '  <edge id="-8113984#6" from="6601940930" to="wald_nb_split" numLanes="2" speed="13.41" priority="7" type="highway.tertiary"/>',
        '  <edge id="wald_nb_entry" from="wald_nb_split" to="rb_S" numLanes="1" speed="13.41" priority="6" type="highway.tertiary"/>',
        f'  <edge id="wald_eb_slip" from="wald_nb_split" to="7521423798" numLanes="1" speed="13.41" priority="8" type="highway.tertiary" shape="{bn.shape_str(slip_shape)}"/>',
        '  <edge id="8113984#0" from="rb_S" to="6601940930" numLanes="1" speed="13.41" priority="6" type="highway.tertiary"/>',
        '  <edge id="-24177019#2" from="60853254" to="rb_N" numLanes="1" speed="13.41" priority="6" type="highway.secondary"/>',
        '  <edge id="24177019#0" from="rb_N" to="60853254" numLanes="1" speed="13.41" priority="6" type="highway.secondary"/>',
        # Widen 119667229 immediately east of 7521423798 to 3 lanes for 240m merge taper (receiving 2 lanes NY-59 EB + 1 add-lane from Waldron slip!)
        '  <edge id="119667229" numLanes="3"/>',
    ]
    for eid, fn, tn, a1, a2 in ring_pairs:
        arc = arc_points(a1, a2, steps=8)
        nl = 3 if eid == "rb_W_S" else 2
        edg_lines.append(
            f'  <edge id="{eid}" from="{fn}" to="{tn}" numLanes="{nl}" speed="11.50" priority="13" type="highway.primary" shape="{bn.shape_str(arc)}"/>'
        )
    ring_edge_ids = " ".join(p[0] for p in ring_pairs)
    edg_lines.append(f'  <roundabout nodes="rb_W rb_S rb_E rb_N" edges="{ring_edge_ids}"/>')
    edg_lines.append("</edges>")

    con_xml = "<connections>\n" + bn.kilby_connections_xml() + """  <!-- Off-ramp Y-split & NY-59 EB -->
  <connection from="1370476779#2" to="761354581_pre" fromLane="0" toLane="0"/>
  <connection from="1370476779#2" to="761354581_pre" fromLane="1" toLane="1"/>
  <connection from="162240672" to="offramp_wb_slip" fromLane="0" toLane="0"/>
  <connection from="162240672" to="offramp_eb_merge" fromLane="1" toLane="0"/>
  <connection from="offramp_wb_slip" to="-1370476779#2" fromLane="0" toLane="0"/>
  <connection from="761354581_pre" to="761354581" fromLane="0" toLane="0"/>
  <connection from="761354581_pre" to="761354581" fromLane="1" toLane="1"/>
  <connection from="offramp_eb_merge" to="761354581" fromLane="0" toLane="2"/>
  <connection from="761354581" to="rb_W_S" fromLane="0" toLane="0"/>
  <connection from="761354581" to="rb_W_S" fromLane="1" toLane="1"/>
  <connection from="761354581" to="rb_W_S" fromLane="2" toLane="2"/>
  <connection from="rb_W_S" to="8113984#0" fromLane="0" toLane="0"/>
  <connection from="rb_W_S" to="rb_S_E" fromLane="0" toLane="0"/>
  <connection from="rb_W_S" to="rb_S_E" fromLane="1" toLane="0"/>
  <connection from="rb_W_S" to="rb_S_E" fromLane="2" toLane="1"/>
  <connection from="rb_S_E" to="1359237928" fromLane="0" toLane="0"/>
  <connection from="rb_S_E" to="1359237928" fromLane="1" toLane="1"/>
  <connection from="rb_S_E" to="rb_E_N" fromLane="1" toLane="1"/>
  <!-- Dedicated add-lane merge at 7521423798: Waldron right slip -> lane 0, NY-59 EB -> lanes 1 & 2! -->
  <connection from="wald_eb_slip" to="119667229" fromLane="0" toLane="0"/>
  <connection from="1359237928" to="119667229" fromLane="0" toLane="1"/>
  <connection from="1359237928" to="119667229" fromLane="1" toLane="2"/>
  <connection from="119667229" to="525722666#0" fromLane="0" toLane="0"/>
  <connection from="119667229" to="525722666#0" fromLane="1" toLane="0"/>
  <connection from="119667229" to="525722666#0" fromLane="2" toLane="1"/>
  <!-- NY-59 WB -->
  <connection from="-1369647654#5" to="-1359237928" fromLane="0" toLane="0"/>
  <connection from="-1369647654#5" to="-1359237928" fromLane="1" toLane="1"/>
  <connection from="-1359237928" to="rb_E_N" fromLane="0" toLane="0"/>
  <connection from="-1359237928" to="rb_E_N" fromLane="1" toLane="1"/>
  <connection from="rb_E_N" to="24177019#0" fromLane="0" toLane="0"/>
  <connection from="rb_E_N" to="rb_N_W" fromLane="0" toLane="0"/>
  <connection from="rb_E_N" to="rb_N_W" fromLane="1" toLane="1"/>
  <connection from="rb_N_W" to="-761354576" fromLane="0" toLane="0"/>
  <connection from="rb_N_W" to="-761354576" fromLane="1" toLane="1"/>
  <connection from="rb_N_W" to="rb_W_S" fromLane="1" toLane="2"/>
  <connection from="-761354576" to="-1370476779#2" fromLane="0" toLane="0"/>
  <connection from="-761354576" to="-1370476779#2" fromLane="1" toLane="1"/>
  <!-- Waldron NB split & entry -->
  <connection from="-8113984#6" to="wald_eb_slip" fromLane="0" toLane="0"/>
  <connection from="-8113984#6" to="wald_nb_entry" fromLane="1" toLane="0"/>
  <connection from="wald_nb_entry" to="rb_S_E" fromLane="0" toLane="0"/>
  <connection from="wald_nb_entry" to="rb_S_E" fromLane="0" toLane="1"/>
  <!-- Mountainview SB -->
  <connection from="-119667180" to="-24177019#2" fromLane="0" toLane="0"/>
  <connection from="-119667180" to="-24177019#2" fromLane="1" toLane="0"/>
  <connection from="-24177019#2" to="rb_N_W" fromLane="0" toLane="0"/>
  <connection from="-24177019#2" to="rb_N_W" fromLane="0" toLane="1"/>
  <connection from="24177019#0" to="119667180" fromLane="0" toLane="0"/>
</connections>
"""

    nod_p = DATA / "scenario_f_patch.nod.xml"
    edg_p = DATA / "scenario_f_patch.edg.xml"
    con_p = DATA / "scenario_f_patch.con.xml"
    nod_p.write_text("\n".join(nod_lines))
    edg_p.write_text("\n".join(edg_lines))
    con_p.write_text(con_xml)

    out = DATA / "nyack_scenario_f_waldron_fix.net.xml"
    bn.run_netconvert([
        "-s", str(base_net),
        "-n", str(nod_p),
        "-e", str(edg_p),
        "-x", str(con_p),
        "-o", str(out),
        "--roundabouts.guess", "true",
        "--ramps.guess", "false",
    ])
    return out


def run_with_metering(scen_id: str, net_path: pathlib.Path, enable_metering: bool) -> dict:
    """Run SUMO with optional FHWA queue-triggered part-time metering on NY-59 EB when Waldron NB queues."""
    rou_path = rs.build_trips_and_routes(scen_id, net_path, "240212325_post")
    tripinfo_path = OUT / f"{scen_id}_tripinfo.xml"
    net = sumolib.net.readNet(str(net_path))

    cmd = [
        SUMO_BIN,
        "-n", str(net_path),
        "-r", str(rou_path),
        "--tripinfo-output", str(tripinfo_path),
        "--tripinfo-output.write-unfinished", "true",
        "--device.emissions.probability", "1.0",
        "--seed", "42",
        "--step-length", "1.0",
        "--time-to-teleport", "300",
        "--no-step-log", "true",
        "--no-warnings", "true",
    ]
    traci.start(cmd)

    # Real SUMO Traffic Light metering on ny59_eb_merge (leaves lane maxSpeed untouched so timeLoss is 100% exact!)
    n_sig = len(traci.trafficlight.getRedYellowGreenState("ny59_eb_merge"))
    all_green = "G" * n_sig
    all_yellow = "y" * n_sig
    all_red = "r" * n_sig
    traci.trafficlight.setRedYellowGreenState("ny59_eb_merge", all_green)

    meter_yellow_until = -1.0
    meter_red_until = -1.0
    meter_cooldown_until = 0.0
    meter_triggers = 0
    meter_active_secs = 0
    co2_mg = 0.0
    peak_local_q = 0
    peak_wald_q = 0
    local_edges = [
        "761354581", "761354581_pre", "1370476779#2", "-1359237928", "-1369647654#5",
        "-8113984#6", "wald_nb_entry", "wald_eb_slip", "-24177019#2", "162240672",
        "offramp_eb_merge", "offramp_wb_slip", "1359237928", "119667229", "kilby_onramp",
    ]

    step = 0
    while traci.simulation.getTime() < rs.SIM_END:
        traci.simulationStep()
        t = traci.simulation.getTime()
        step += 1

        if enable_metering:
            wald_q = traci.edge.getLastStepHaltingNumber("wald_nb_entry") + traci.lane.getLastStepHaltingNumber("-8113984#6_1")
            if t >= meter_cooldown_until and t >= meter_red_until and wald_q >= 2:
                # 3s amber + 12s red metering pulse, minimum 32s free-flow green cooldown
                meter_yellow_until = t + 3.0
                meter_red_until = t + 15.0
                meter_cooldown_until = t + 47.0
                if t >= rs.WARMUP:
                    meter_triggers += 1

            if t < meter_yellow_until:
                traci.trafficlight.setRedYellowGreenState("ny59_eb_merge", all_yellow)
            elif t < meter_red_until:
                traci.trafficlight.setRedYellowGreenState("ny59_eb_merge", all_red)
                if t >= rs.WARMUP:
                    meter_active_secs += 1
            else:
                traci.trafficlight.setRedYellowGreenState("ny59_eb_merge", all_green)
        else:
            traci.trafficlight.setRedYellowGreenState("ny59_eb_merge", all_green)

        if t >= rs.WARMUP:
            if step % 2 == 0:
                for vid in traci.vehicle.getIDList():
                    if not vid.startswith("i287_main"):
                        co2_mg += traci.vehicle.getCO2Emission(vid) * 2.0
            if step % 15 == 0:
                lq = sum(traci.edge.getLastStepHaltingNumber(e) for e in local_edges if net.hasEdge(e))
                wq = traci.edge.getLastStepHaltingNumber("wald_nb_entry") + traci.edge.getLastStepHaltingNumber("-8113984#6")
                peak_local_q = max(peak_local_q, lq)
                peak_wald_q = max(peak_wald_q, wq)

    traci.close()

    # Parse movement-level tripinfo
    root = ET.parse(tripinfo_path).getroot()
    g = {"all": [], "eb287": [], "ny59eb": [], "ny59wb": [], "offramp": [], "wald_r": [], "wald_lt": [], "mtn": []}
    done_cnt, trap_cnt = 0, 0
    for ti in root.findall("tripinfo"):
        if float(ti.attrib["depart"]) < rs.WARMUP:
            continue
        vid = ti.attrib["id"]
        if vid.startswith("i287_main"):
            continue
        tl = float(ti.attrib["timeLoss"])
        arr = float(ti.attrib["arrival"]) > 0
        if arr: done_cnt += 1
        else: trap_cnt += 1
        g["all"].append(tl)
        if vid.startswith(("ny59eb_to_i287", "wald_to_i287", "mtn_to_i287")): g["eb287"].append(tl)
        if vid.startswith("ny59eb_thru"): g["ny59eb"].append(tl)
        if vid.startswith("ny59wb_thru"): g["ny59wb"].append(tl)
        if vid.startswith("offramp_"): g["offramp"].append(tl)
        if vid.startswith(("wald_to_eb", "wald_to_i287")): g["wald_r"].append(tl)
        if vid.startswith(("wald_to_wb", "wald_to_mtn")): g["wald_lt"].append(tl)
        if vid.startswith("mtn_"): g["mtn"].append(tl)

    avg = lambda a: round(sum(a) / max(len(a), 1), 1)
    res = {
        "id": scen_id,
        "done": done_cnt,
        "trapped": trap_cnt,
        "all_delay_s": avg(g["all"]),
        "ny59eb_thru_s": avg(g["ny59eb"]),
        "eb_to_i287_s": avg(g["eb287"]),
        "ny59wb_thru_s": avg(g["ny59wb"]),
        "offramp_s": avg(g["offramp"]),
        "offramp_n": len(g["offramp"]),
        "wald_right_s": avg(g["wald_r"]),
        "wald_right_n": len(g["wald_r"]),
        "wald_left_thru_s": avg(g["wald_lt"]),
        "wald_left_thru_n": len(g["wald_lt"]),
        "mtn_s": avg(g["mtn"]),
        "peak_local_q": peak_local_q,
        "peak_wald_q": peak_wald_q,
        "co2_kg_hr": round(co2_mg / 1e6, 1),
        "meter_triggers_hr": meter_triggers,
        "meter_red_pct": round(meter_active_secs / 3600.0 * 100.0, 1),
    }
    print(json.dumps(res, indent=2))
    return res


def main():
    base = DATA / "nyack_baseline.net.xml"
    f_net = build_scenario_f_net(base)
    print("Built Scenario F network:", f_net)
    f1 = run_with_metering("scenario_f1_bypass_only", f_net, enable_metering=False)
    f2 = run_with_metering("scenario_f2_bypass_plus_metering", f_net, enable_metering=True)
    (OUT / "waldron_fix_results.json").write_text(json.dumps({"f1": f1, "f2": f2}, indent=2))


if __name__ == "__main__":
    main()
