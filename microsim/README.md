# Nyack Route 59 / I-287 Exit 11 — Eclipse SUMO Traffic Microsimulation

A reproducible microscopic traffic simulation project built with **Eclipse SUMO 1.29**, **TraCI**, **OpenStreetMap**, and **NYSDOT official AADT counts** evaluating the proposed Exit 11 ramp relocation and Route 59 / Waldron Ave / Mountainview Ave gateway redesign.

## Structure
- `data/nyack_corridor.osm` — Real OpenStreetMap road network for Nyack Exit 11 / Route 59 / US-9W / I-87–I-287.
- `build_networks.py` — Compiles 5 SUMO networks via `netconvert`:
  1. `nyack_baseline.net.xml` — Existing actuated signal (`261804249`) with Mountainview → I-287 EB ramp (`8113988`).
  2. `nyack_phase1_kilby_signal.net.xml` — Mountainview ramp removed, new right-diverge Kilby St → I-287 EB ramp (`kilby_onramp`) added with dedicated acceleration lane, actuated signal re-timed.
  3. `nyack_single_roundabout.net.xml` — Kilby ramp + 120 ft ICD 5-leg single-lane roundabout test.
  4. `nyack_hybrid_roundabout.net.xml` — Kilby ramp + 155 ft ICD 5-leg 2×1 Hybrid ("Turbo") Roundabout.
  5. `nyack_hybrid_4leg_bypass.net.xml` — Scenario E: Clean 4-leg 2×1 Hybrid Roundabout + I-87 SB Off-Ramp Y-Split Bypass + Kilby ramp.
- `test_waldron_fixes.py` — Builds `nyack_scenario_f_waldron_fix.net.xml` and simulates **Fix F1** (Waldron NB 12 ft channelized right-turn slip lane) and **Fix F2 ★ Final Recommended** (+ FHWA NCHRP 672 queue-triggered part-time roundabout metering on NY-59 EB).
- `run_simulations.py` — Runs 70-minute calibrated peak-hour simulations (10-min warmup + 60-min peak, 94% passenger / 6% heavy truck Krauß + LC2013 dynamics) using official NYSDOT AADT counts.
- `build_phase2_mockup.py` — Renders the zoomed to-scale engineering plan mockup (`visuals/phase2_2x1_roundabout_mockup.png`) directly on 6-inch NYS GIS aerial orthoimagery (`orthos.its.ny.gov`).
- `visualize_results.py` — Generates geo-registered SUMO vehicle snapshots, 5-scenario metrics dashboards, and real-aerial site plans.
- `animate_rush_hour.py` — Records live peak-hour trajectories (Baseline vs. Phase 2 Final Fix F2 with live metering beacon) and exports `visuals/nyack_sumo_rush_hour.mp4` and `.gif`.

## Re-running
```bash
uv run python build_networks.py
uv run python run_simulations.py
uv run python test_waldron_fixes.py
uv run python build_phase2_mockup.py
uv run python visualize_results.py
uv run python animate_rush_hour.py
cd .. && python3 update_briefs.py
```
