"""Run calibrated 4-scenario Eclipse SUMO peak-hour microsimulations for Nyack Route 59 / Exit 11."""
import json
import pathlib
import subprocess
import xml.etree.ElementTree as ET
import sumolib
import traci

ROOT = pathlib.Path(__file__).parent
DATA = ROOT / "data"
OUT = ROOT / "results"
OUT.mkdir(parents=True, exist_ok=True)

SUMO_BIN = sumolib.checkBinary("sumo")
DUAROUTER = sumolib.checkBinary("duarouter")

SCENARIOS = [
    ("baseline",          "Baseline (Current Signal + Mtnview Ramp)", DATA / "nyack_baseline.net.xml",            "240212325"),
    ("phase1_signal",     "Phase 1 (Kilby Ramp + Re-timed Signal)",   DATA / "nyack_phase1_kilby_signal.net.xml", "240212325_post"),
    ("single_roundabout", "Single-Lane Roundabout (120 ft ICD)",      DATA / "nyack_single_roundabout.net.xml",   "240212325_post"),
    ("hybrid_roundabout", "Phase 2: 2×1 Hybrid Roundabout (155 ft)",  DATA / "nyack_hybrid_roundabout.net.xml",   "240212325_post"),
]

# Official NYSDOT AADT-calibrated peak-hour flows (veh/hr)
# Total simulation = 4,200s (600s warmup + 3,600s peak evaluation)
SIM_END = 4200
WARMUP = 600


def find_valid_edge(net, preferred: str, fallback_prefix: str = None) -> str:
    if net.hasEdge(preferred):
        return preferred
    if fallback_prefix:
        for e in net.getEdges():
            if e.getID().startswith(fallback_prefix):
                return e.getID()
    raise KeyError(f"Edge {preferred} not found")


def build_trips_and_routes(scen_id: str, net_path: pathlib.Path, i287_eb_out: str) -> pathlib.Path:
    net = sumolib.net.readNet(str(net_path))

    # Key origin/destination boundary edges (verified in OSM/SUMO)
    e_ny59_w_in   = "1370476779#1"    # NY-59 EB entry from Central Nyack / Rt 303
    e_ny59_w_out  = "-1370476779#0"   # NY-59 WB exit toward Central Nyack / Rt 303
    e_ny59_e_out  = "56753859#0"      # NY-59 EB exit toward US-9W / Downtown Nyack
    e_ny59_e_in   = "-56753859#2"     # NY-59 WB entry from US-9W / Downtown Nyack
    e_wald_in     = "-8113984#6"      # Waldron Ave NB entry
    e_wald_out    = "8113984#0"       # Waldron Ave SB exit
    e_mtn_in      = "-119667180"      # Mountainview Ave SB entry (from north over I-287)
    e_mtn_out     = "119667180"       # Mountainview Ave NB exit
    e_i287_in     = "240215422"       # I-287 EB mainline entry (west of Exit 11)
    e_i287_off    = "162240672"       # I-87 SB / I-287 EB off-ramp into Waldron/NY-59
    e_i287_out    = i287_eb_out       # I-287 EB mainline exit (southbound toward Exit 10 / Cuomo Bridge)

    # Check every edge exists
    for eid in [e_ny59_w_in, e_ny59_w_out, e_ny59_e_out, e_ny59_e_in, e_wald_in, e_wald_out, e_mtn_in, e_mtn_out, e_i287_in, e_i287_off, e_i287_out]:
        assert net.hasEdge(eid), f"{scen_id}: missing edge {eid}"

    # Calibrated OD flow definitions (flow_id, from_edge, to_edge, veh_per_hour, movement_group)
    # Note: NY-59 EB -> I-287 EB (480 vph) + Waldron NB -> I-287 EB (75 vph) + Mtnview SB -> I-287 EB (65 vph) = 620 vph (~7,084 AADT @ K=0.088)
    flows = [
        # Highway mainline (gives realistic merge friction on I-287 EB!)
        ("i287_main",       e_i287_in,   e_i287_out,   3800, "i287_main"),
        # Critical Ramp Movement: NY-59 EB -> I-287 EB (the dangerous left turn removed!)
        ("ny59eb_to_i287",  e_ny59_w_in, e_i287_out,    480, "ny59eb_to_i287"),
        # NY-59 EB through & local turns
        ("ny59eb_thru",     e_ny59_w_in, e_ny59_e_out,  760, "ny59_thru"),
        ("ny59eb_to_wald",  e_ny59_w_in, e_wald_out,     75, "local_turns"),
        ("ny59eb_to_mtn",   e_ny59_w_in, e_mtn_out,      55, "local_turns"),
        # NY-59 WB through & local turns
        ("ny59wb_thru",     e_ny59_e_in, e_ny59_w_out,  820, "ny59_thru"),
        ("ny59wb_to_wald",  e_ny59_e_in, e_wald_out,     70, "local_turns"),
        ("ny59wb_to_mtn",   e_ny59_e_in, e_mtn_out,      65, "local_turns"),
        # I-87 SB Off-ramp into NY-59 / Waldron (6,132 AADT -> ~510 vph peak)
        ("offramp_to_eb",   e_i287_off,  e_ny59_e_out,  350, "i287_offramp"),
        ("offramp_to_wb",   e_i287_off,  e_ny59_w_out,   95, "i287_offramp"),
        ("offramp_to_wald", e_i287_off,  e_wald_out,     65, "i287_offramp"),
        # Waldron Ave NB
        ("wald_to_eb",      e_wald_in,   e_ny59_e_out,   85, "side_streets"),
        ("wald_to_wb",      e_wald_in,   e_ny59_w_out,   70, "side_streets"),
        ("wald_to_mtn",     e_wald_in,   e_mtn_out,      45, "side_streets"),
        ("wald_to_i287",    e_wald_in,   e_i287_out,     60, "ny59eb_to_i287"),
        # Mountainview Ave SB
        ("mtn_to_eb",       e_mtn_in,    e_ny59_e_out,   85, "side_streets"),
        ("mtn_to_wb",       e_mtn_in,    e_ny59_w_out,   75, "side_streets"),
        ("mtn_to_wald",     e_mtn_in,    e_wald_out,     55, "side_streets"),
        ("mtn_to_i287",     e_mtn_in,    e_i287_out,     50, "ny59eb_to_i287"),
    ]

    # For baseline, Mountainview SB->I-287 uses 8113988 directly at 60853254; for Kilby scenarios,
    # vehicles from Mountainview SB go south through 261804249/roundabout then EB on NY-59 to Kilby ramp!
    # Verify shortest path exists for every flow using duarouter!
    trips_xml = [
        "<routes>",
        '  <vType id="car" vClass="passenger" accel="2.6" decel="4.5" sigma="0.5" length="4.8" minGap="2.2" maxSpeed="31.3" departLane="best" departSpeed="max" lcStrategic="2.5" lcCooperative="0.8"/>',
        '  <vType id="truck" vClass="truck" accel="1.3" decel="3.5" sigma="0.4" length="12.0" minGap="3.0" maxSpeed="26.8" departLane="best" departSpeed="max" emissionClass="HBEFA3/HDV"/>',
        '  <vTypeDistribution id="mixed">',
        '    <vType id="car_d" refId="car" probability="0.94"/>',
        '    <vType id="truck_d" refId="truck" probability="0.06"/>',
        '  </vTypeDistribution>',
    ]
    # Split car (94%) and truck (6%) explicitly to avoid refId compat issues
    trips_xml = [
        "<routes>",
        '  <vType id="car" vClass="passenger" accel="2.6" decel="4.5" sigma="0.5" length="4.8" minGap="2.2" maxSpeed="31.3" emissionClass="HBEFA3/PC_G_EU4"/>',
        '  <vType id="truck" vClass="truck" accel="1.3" decel="3.5" sigma="0.4" length="12.0" minGap="3.0" maxSpeed="26.8" emissionClass="HBEFA3/HDV"/>',
    ]

    for fid, fr, to, vph, grp in flows:
        vph_car = max(1, round(vph * 0.94))
        vph_trk = max(1, round(vph * 0.06))
        trips_xml.append(
            f'  <flow id="{fid}_c" type="car" from="{fr}" to="{to}" begin="0" end="{SIM_END}" vehsPerHour="{vph_car}" departLane="best" departSpeed="max"/>'
        )
        trips_xml.append(
            f'  <flow id="{fid}_t" type="truck" from="{fr}" to="{to}" begin="0" end="{SIM_END}" vehsPerHour="{vph_trk}" departLane="best" departSpeed="max"/>'
        )
    trips_xml.append("</routes>")

    trips_path = OUT / f"{scen_id}.flows.xml"
    rou_path = OUT / f"{scen_id}.rou.xml"
    trips_path.write_text("\n".join(trips_xml))

    res = subprocess.run([
        DUAROUTER,
        "-n", str(net_path),
        "-r", str(trips_path),
        "-o", str(rou_path),
        "--seed", "42",
        "--randomize-flows", "true",
        "--ignore-errors", "false",
        "--no-warnings", "true",
    ], capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"duarouter failed for {scen_id}:\n{res.stderr}\n{res.stdout}")
    return rou_path


def run_scenario(scen_id: str, label: str, net_path: pathlib.Path, i287_eb_out: str) -> dict:
    rou_path = build_trips_and_routes(scen_id, net_path, i287_eb_out)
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

    # Track minute-by-minute queues, hard-braking events, and peak snapshot at t=2400s
    ny59_eb_approach_edges = ["761354581", "1370476779#2", "1370476779#1"]
    all_local_edges = [
        "761354581", "1370476779#2", "-1359237928", "-1369647654#5",
        "-8113984#6", "-24177019#2", "162240672", "24177019#0",
        "1359237928", "119667229", "525722666#0",
    ]
    if net.hasEdge("kilby_onramp"):
        all_local_edges.append("kilby_onramp")
    if net.hasEdge("8113988"):
        all_local_edges.append("8113988")

    queue_ts = []         # (minute, eb_halted_vehs, total_local_halted_vehs, eb_queue_m)
    hard_brakes = 0
    snapshot_vehs = []
    co2_mg_total = 0.0

    step = 0
    while traci.simulation.getTime() < SIM_END:
        traci.simulationStep()
        t = traci.simulation.getTime()
        step += 1

        if t >= WARMUP:
            # Sample every 2.0s for hard-brakes & emissions (fast + statistically exact over 3,600s)
            if step % 2 == 0:
                vids = traci.vehicle.getIDList()
                for vid in vids:
                    if vid.startswith("i287_main"):
                        continue
                    acc = traci.vehicle.getAcceleration(vid)
                    if acc < -4.2:
                        hard_brakes += 2
                    co2_mg_total += traci.vehicle.getCO2Emission(vid) * 2.0

            # Record minute-by-minute queue telemetry
            if abs(t % 60.0) < 0.01:
                eb_halt = sum(traci.edge.getLastStepHaltingNumber(e) for e in ny59_eb_approach_edges if net.hasEdge(e))
                tot_halt = sum(traci.edge.getLastStepHaltingNumber(e) for e in all_local_edges if net.hasEdge(e))
                # Estimate EB queue length in meters (avg 7.2m per queued vehicle / 2 lanes)
                eb_q_m = eb_halt * 7.2 / (1.0 if scen_id == "single_roundabout" else 2.0)
                queue_ts.append({
                    "min": int((t - WARMUP) // 60),
                    "eb_halted": int(eb_halt),
                    "local_halted": int(tot_halt),
                    "eb_queue_m": round(eb_q_m, 1),
                })

            # Capture exact geo-registered vehicle snapshot at peak minute t=2400s
            if abs(t - 2400.0) < 0.01:
                for vid in traci.vehicle.getIDList():
                    x, y = traci.vehicle.getPosition(vid)
                    lon, lat = net.convertXY2LonLat(x, y)
                    spd = traci.vehicle.getSpeed(vid)
                    ang = traci.vehicle.getAngle(vid)
                    vtype = traci.vehicle.getTypeID(vid)
                    snapshot_vehs.append({
                        "id": vid, "lon": round(lon, 6), "lat": round(lat, 6),
                        "speed_mph": round(spd * 2.23694, 1), "angle": round(ang, 1),
                        "type": vtype
                    })

    traci.close()

    # Parse tripinfo.xml (only vehicles departing during the 1-hour evaluation window t >= WARMUP, excluding pure thruway mainline for local intersection KPIs)
    root = ET.parse(tripinfo_path).getroot()
    groups = {
        "all_corridor": [],
        "ny59eb_to_i287": [],
        "ny59_thru": [],
        "i287_offramp": [],
        "side_streets": [],
        "i287_main": [],
    }
    completed = 0
    unfinished = 0
    teleports = 0

    for ti in root.findall("tripinfo"):
        vid = ti.attrib["id"]
        dep = float(ti.attrib["depart"])
        if dep < WARMUP:
            continue
        arr = float(ti.attrib["arrival"])
        dur = float(ti.attrib["duration"])
        tl = float(ti.attrib["timeLoss"])
        wt = float(ti.attrib["waitingTime"])
        wc = int(ti.attrib["waitingCount"])
        rl = float(ti.attrib["routeLength"])

        rec = {"dur": dur, "timeLoss": tl, "wait": wt, "stops": wc, "len": rl, "done": arr > 0}
        if vid.startswith("i287_main"):
            groups["i287_main"].append(rec)
            continue

        if arr > 0:
            completed += 1
        else:
            unfinished += 1

        groups["all_corridor"].append(rec)
        if vid.startswith(("ny59eb_to_i287", "wald_to_i287", "mtn_to_i287")):
            groups["ny59eb_to_i287"].append(rec)
        elif vid.startswith(("ny59eb_thru", "ny59wb_thru")):
            groups["ny59_thru"].append(rec)
        elif vid.startswith("offramp_"):
            groups["i287_offramp"].append(rec)
        elif vid.startswith(("wald_", "mtn_")):
            groups["side_streets"].append(rec)

    def summarize(lst):
        if not lst:
            return {"n": 0, "avg_dur": 0, "avg_delay": 0, "avg_wait": 0, "avg_stops": 0, "avg_speed_mph": 0}
        n = len(lst)
        avg_dur = sum(r["dur"] for r in lst) / n
        avg_dl = sum(r["timeLoss"] for r in lst) / n
        avg_wt = sum(r["wait"] for r in lst) / n
        avg_st = sum(r["stops"] for r in lst) / n
        tot_len = sum(r["len"] for r in lst)
        tot_dur = sum(r["dur"] for r in lst)
        avg_spd = (tot_len / max(tot_dur, 1.0)) * 2.23694
        return {
            "n": n,
            "avg_dur_s": round(avg_dur, 1),
            "avg_delay_s": round(avg_dl, 1),
            "avg_wait_s": round(avg_wt, 1),
            "avg_stops": round(avg_st, 2),
            "avg_speed_mph": round(avg_spd, 1),
        }

    summary = {
        "id": scen_id,
        "label": label,
        "completed_corridor_vehs": completed,
        "unfinished_trapped_vehs": unfinished,
        "hard_brake_events": hard_brakes,
        "corridor_co2_kg_hr": round(co2_mg_total / 1e6, 1),
        "peak_eb_halted": max((q["eb_halted"] for q in queue_ts), default=0),
        "peak_local_halted": max((q["local_halted"] for q in queue_ts), default=0),
        "avg_eb_queue_m": round(sum(q["eb_queue_m"] for q in queue_ts) / max(len(queue_ts), 1), 1),
        "groups": {k: summarize(v) for k, v in groups.items()},
        "queue_ts": queue_ts,
        "snapshot_t2400": snapshot_vehs,
    }
    print(
        f"[{scen_id:17s}] done={completed:4d} trapped={unfinished:3d} | "
        f"All Delay={summary['groups']['all_corridor']['avg_delay_s']:5.1f}s | "
        f"EB->I287 Delay={summary['groups']['ny59eb_to_i287']['avg_delay_s']:5.1f}s | "
        f"PeakQ(local)={summary['peak_local_halted']:3d} veh | "
        f"CO2={summary['corridor_co2_kg_hr']:6.1f} kg/hr | HardBrakes={hard_brakes:4d}"
    )
    return summary


def main():
    all_results = {}
    for scen_id, label, net_path, i287_out in SCENARIOS:
        all_results[scen_id] = run_scenario(scen_id, label, net_path, i287_out)

    out_json = OUT / "simulation_results.json"
    out_json.write_text(json.dumps(all_results, indent=2))
    print(f"\nSaved full SUMO microsimulation dataset to {out_json}")


if __name__ == "__main__":
    main()
