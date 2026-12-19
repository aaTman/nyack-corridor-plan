"""Adversarial test in Eclipse SUMO 1.29: What if we give a modernized 4-Leg Compact Complete-Streets Signal
the EXACT SAME Off-Ramp Y-Split + Waldron Right-Turn Slip + Kilby Ramp as Fix F2 (apple-to-apples)?"""
import json
import pathlib
import xml.etree.ElementTree as ET
import sumolib
import traci

import build_networks as bn
import run_simulations as rs

ROOT = pathlib.Path(__file__).parent
DATA = ROOT / "data"
OUT = ROOT / "results"
SUMO_BIN = sumolib.checkBinary("sumo")


def build_compact_signal_net(base_net: pathlib.Path) -> pathlib.Path:
    """Clean 4-leg signalized intersection at 261804249 with:
      - Mountainview ramp removed -> relocated to Kilby right-diverge ramp
      - I-87 SB Off-Ramp Y-Split (free-flow WB slip + dedicated 3rd EB approach lane)
      - Waldron NB dedicated right-turn slip lane into NY-59 EB add-lane
      - Clean 4-leg geometry allowing a crisp 70-75s 2-phase (+ short left) actuated signal!"""
    net, kilby_pt, merge_pt, shape_pre, shape_post = bn.get_kilby_merge_geometry(base_net)
    cx, cy = net.getNode("261804249").getCoord()

    mid1 = (kilby_pt[0] + 0.35 * (merge_pt[0] - kilby_pt[0]) - 6.0,
            kilby_pt[1] + 0.35 * (merge_pt[1] - kilby_pt[1]) - 8.0)
    mid2 = (kilby_pt[0] + 0.72 * (merge_pt[0] - kilby_pt[0]) - 4.0,
            kilby_pt[1] + 0.72 * (merge_pt[1] - kilby_pt[1]) - 5.0)
    ramp_shape = [kilby_pt, mid1, mid2, merge_pt]

    n_split = (1205.0, 1905.0)
    n_eb_merge = (1216.0, 1861.8)
    n_wald_split = (cx - 2.0, cy - 58.0)
    p_245 = net.getNode("261804245").getCoord()
    p_648 = net.getNode("2479628648").getCoord()
    p_752 = net.getNode("7521423798").getCoord()
    slip_shape = [n_wald_split, (cx + 18.0, cy - 34.0), (cx + 34.0, cy - 18.0), p_752]

    nod_p = DATA / "adv_signal_patch.nod.xml"
    edg_p = DATA / "adv_signal_patch.edg.xml"
    con_p = DATA / "adv_signal_patch.con.xml"

    nod_p.write_text(f"""<nodes>
  <node id="261804249" x="{cx:.2f}" y="{cy:.2f}" type="traffic_light"/>
  <node id="i287_kilby_merge" x="{merge_pt[0]:.2f}" y="{merge_pt[1]:.2f}" type="priority"/>
  <node id="offramp_split" x="{n_split[0]:.2f}" y="{n_split[1]:.2f}" type="priority"/>
  <node id="ny59_eb_merge" x="{n_eb_merge[0]:.2f}" y="{n_eb_merge[1]:.2f}" type="priority"/>
  <node id="wald_nb_split" x="{n_wald_split[0]:.2f}" y="{n_wald_split[1]:.2f}" type="priority"/>
</nodes>
""")

    edg_p.write_text(f"""<edges>
  <delete id="8113988"/>
  <delete id="240212325"/>
  <edge id="240212325_pre" from="2479628657" to="i287_kilby_merge" numLanes="3" speed="26.82" priority="14" type="highway.motorway" shape="{bn.shape_str(shape_pre)}"/>
  <edge id="240212325_post" from="i287_kilby_merge" to="10553285273" numLanes="4" speed="26.82" priority="14" type="highway.motorway" shape="{bn.shape_str(shape_post)}"/>
  <edge id="kilby_onramp" from="356063882" to="i287_kilby_merge" numLanes="1" speed="17.88" priority="11" type="highway.motorway_link" shape="{bn.shape_str(ramp_shape)}"/>

  <delete id="162240672"/>
  <delete id="761354581"/>
  <delete id="-8113984#6"/>

  <edge id="162240672" from="2479628648" to="offramp_split" numLanes="2" speed="17.88" priority="10" type="highway.motorway_link" shape="{bn.shape_str([p_648, (1150.0, 1965.0), n_split])}"/>
  <edge id="offramp_wb_slip" from="offramp_split" to="261804245" numLanes="1" speed="13.41" priority="9" type="highway.motorway_link" shape="{bn.shape_str([n_split, (1182.0, 1892.0), p_245])}"/>
  <edge id="offramp_eb_merge" from="offramp_split" to="ny59_eb_merge" numLanes="1" speed="15.65" priority="10" type="highway.motorway_link" shape="{bn.shape_str([n_split, (1212.0, 1882.0), n_eb_merge])}"/>
  <edge id="761354581_pre" from="261804245" to="ny59_eb_merge" numLanes="2" speed="13.41" priority="10" type="highway.primary"/>
  <!-- 3-lane EB stop bar (Right/Thru, Thru, Short Left pocket to Mountainview) -->
  <edge id="761354581" from="ny59_eb_merge" to="261804249" numLanes="3" speed="13.41" priority="10" type="highway.primary"/>
  <!-- 3-lane WB stop bar (Right/Thru, Thru, Short Left pocket to Waldron) -->
  <edge id="-1359237928" numLanes="3"/>
  <!-- Waldron NB split into dedicated right-turn slip + 2-lane stop bar (thru + left) -->
  <edge id="-8113984#6" from="6601940930" to="wald_nb_split" numLanes="2" speed="13.41" priority="7" type="highway.tertiary"/>
  <edge id="wald_nb_entry" from="wald_nb_split" to="261804249" numLanes="2" speed="13.41" priority="7" type="highway.tertiary"/>
  <edge id="wald_eb_slip" from="wald_nb_split" to="7521423798" numLanes="1" speed="13.41" priority="8" type="highway.tertiary" shape="{bn.shape_str(slip_shape)}"/>
  <edge id="119667229" numLanes="3"/>
</edges>
""")

    con_p.write_text("<connections>\n" + bn.kilby_connections_xml() + """  <connection from="1370476779#2" to="761354581_pre" fromLane="0" toLane="0"/>
  <connection from="1370476779#2" to="761354581_pre" fromLane="1" toLane="1"/>
  <connection from="162240672" to="offramp_wb_slip" fromLane="0" toLane="0"/>
  <connection from="162240672" to="offramp_eb_merge" fromLane="1" toLane="0"/>
  <connection from="offramp_wb_slip" to="-1370476779#2" fromLane="0" toLane="0"/>
  <connection from="761354581_pre" to="761354581" fromLane="0" toLane="0"/>
  <connection from="761354581_pre" to="761354581" fromLane="1" toLane="1"/>
  <connection from="offramp_eb_merge" to="761354581" fromLane="0" toLane="2"/>

  <!-- Clean 4-leg intersection connections at 261804249 -->
  <connection from="761354581" to="8113984#0" fromLane="0" toLane="0"/>
  <connection from="761354581" to="1359237928" fromLane="0" toLane="0"/>
  <connection from="761354581" to="1359237928" fromLane="1" toLane="1"/>
  <connection from="761354581" to="24177019#0" fromLane="2" toLane="0"/>

  <connection from="-1359237928" to="24177019#0" fromLane="0" toLane="0"/>
  <connection from="-1359237928" to="-761354576" fromLane="0" toLane="0"/>
  <connection from="-1359237928" to="-761354576" fromLane="1" toLane="1"/>
  <connection from="-1359237928" to="8113984#0" fromLane="2" toLane="0"/>

  <connection from="-8113984#6" to="wald_eb_slip" fromLane="0" toLane="0"/>
  <connection from="-8113984#6" to="wald_nb_entry" fromLane="1" toLane="0"/>
  <connection from="-8113984#6" to="wald_nb_entry" fromLane="1" toLane="1"/>
  <connection from="wald_nb_entry" to="24177019#0" fromLane="0" toLane="0"/>
  <connection from="wald_nb_entry" to="-761354576" fromLane="1" toLane="1"/>

  <connection from="-24177019#2" to="-761354576" fromLane="0" toLane="0"/>
  <connection from="-24177019#2" to="8113984#0" fromLane="0" toLane="0"/>
  <connection from="-24177019#2" to="1359237928" fromLane="1" toLane="1"/>

  <!-- Dedicated add-lane merge at 7521423798 -->
  <connection from="wald_eb_slip" to="119667229" fromLane="0" toLane="0"/>
  <connection from="1359237928" to="119667229" fromLane="0" toLane="1"/>
  <connection from="1359237928" to="119667229" fromLane="1" toLane="2"/>
  <connection from="119667229" to="525722666#0" fromLane="0" toLane="0"/>
  <connection from="119667229" to="525722666#0" fromLane="1" toLane="0"/>
  <connection from="119667229" to="525722666#0" fromLane="2" toLane="1"/>
</connections>
""")

    out = DATA / "nyack_adv_compact_signal.net.xml"
    bn.run_netconvert([
        "-s", str(base_net),
        "-n", str(nod_p),
        "-e", str(edg_p),
        "-x", str(con_p),
        "-o", str(out),
        "--tls.rebuild", "true",
        "--tls.default-type", "actuated",
        "--tls.cycle.time", "72",
        "--ramps.guess", "false",
    ])
    return out


def main():
    base = DATA / "nyack_baseline.net.xml"
    sig_net = build_compact_signal_net(base)
    rou = rs.build_trips_and_routes("adv_compact_signal", sig_net, "240212325_post")
    tripinfo = OUT / "adv_compact_signal_tripinfo.xml"

    cmd = [
        SUMO_BIN,
        "-n", str(sig_net),
        "-r", str(rou),
        "--tripinfo-output", str(tripinfo),
        "--tripinfo-output.write-unfinished", "true",
        "--device.emissions.probability", "1.0",
        "--seed", "42",
        "--step-length", "1.0",
        "--time-to-teleport", "300",
        "--no-step-log", "true",
        "--no-warnings", "true",
    ]
    traci.start(cmd)

    # Optimize signal green split slightly if needed? Let SUMO actuated controller run cleanly!
    co2_mg = 0.0
    peak_local_q = 0
    local_edges = [
        "761354581", "761354581_pre", "1370476779#2", "-1359237928", "-1369647654#5",
        "-8113984#6", "wald_nb_entry", "wald_eb_slip", "-24177019#2", "162240672",
        "offramp_eb_merge", "offramp_wb_slip", "1359237928", "119667229", "kilby_onramp",
    ]
    net = sumolib.net.readNet(str(sig_net))
    step = 0
    while traci.simulation.getTime() < rs.SIM_END:
        traci.simulationStep()
        t = traci.simulation.getTime()
        step += 1
        if t >= rs.WARMUP:
            if step % 2 == 0:
                for vid in traci.vehicle.getIDList():
                    if not vid.startswith("i287_main"):
                        co2_mg += traci.vehicle.getCO2Emission(vid) * 2.0
            if step % 15 == 0:
                lq = sum(traci.edge.getLastStepHaltingNumber(e) for e in local_edges if net.hasEdge(e))
                peak_local_q = max(peak_local_q, lq)
    traci.close()

    root = ET.parse(tripinfo).getroot()
    g = {"all": [], "eb287": [], "ny59eb": [], "ny59wb": [], "offramp": [], "wald_r": [], "wald_lt": [], "mtn": []}
    done_cnt, trap_cnt = 0, 0
    for ti in root.findall("tripinfo"):
        if float(ti.attrib["depart"]) < rs.WARMUP:
            continue
        vid = ti.attrib["id"]
        if vid.startswith("i287_main"):
            continue
        tl = float(ti.attrib["timeLoss"])
        if float(ti.attrib["arrival"]) > 0: done_cnt += 1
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
        "id": "adv_compact_signal",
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
        "co2_kg_hr": round(co2_mg / 1e6, 1),
    }
    print("=== ADVERSARIAL TEST: COMPACT 4-LEG COMPLETE-STREETS SIGNAL (APPLES-TO-APPLES WITH FIX F2) ===")
    print(json.dumps(res, indent=2))
    (OUT / "adv_compact_signal_results.json").write_text(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
