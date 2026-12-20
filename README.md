# Nyack Route 59 & Exit 11 Corridor Revitalization Plan

An open-source traffic microsimulation, acoustic engineering, and land-use policy brief for the **Village of Nyack, NY** (NYS Route 59, I-87/I-287 Exit 11, Kilby Street, and US-9W).

- **Live Executive Policy Brief:** https://nyack.espr.ai/
- **Technical & Engineering Edition:** https://nyack.espr.ai/advanced.html
- **Live Interactive Traffic Simulator (AM & PM Peak):** https://nyack.espr.ai/sim.html

---

## What’s Inside

1. **Exit 11 Ramp Relocation & Gateway Redesign**
   - Removes the hazardous eastbound left-turn on-ramp onto I-87 SB / I-287 EB at Mountainview Avenue (`7,084 AADT`) and relocates it to a gentle right-diverge ramp along the existing **Kilby Street right-of-way** (`~450–500 ft` parallel acceleration lane onto I-287 EB; zero residential takes).
   - Evaluates two gateway options at NY-59 & Waldron Ave: **Option A** (Dutch-Style Protected 4-Leg Signal, `$1.8M–$3.0M`) and **Option B / Fix F2** (4-Leg 2×1 Hybrid Roundabout + Waldron right-turn slip + FHWA NCHRP 672 part-time queue-triggered metering, `$6.0M–$9.0M`), both with **dedicated far-side bus-stop setback lanes for egress**.
2. **Corridor-Wide Extension to US-9W (RT 59 & 9W + High Ave & 9W)**
   - Tests extending a signal-free roundabout corridor east along US-9W (inspired by NYSDOT’s Route 9 corridor in Westchester) across both **AM Morning Peak (8:30 AM)** and **PM Evening Peak (5:30 PM)**.
   - Preserves exact OpenStreetMap road curvature into downtown Main Street and High Avenue, enforces realistic **25–32 mph** village speed limits, and shifts each compact circle 8–13 ft into open corner aprons so zero buildings are impacted.
3. **Walkable Community Land Trust (CLT) & Cottage Courts**
   - ~22.3 gross acres bounded by Waldron Ave, I-287, NY-59, and Upper Depew Ave aligned with Nyack’s NYS Pro-Housing status and Uptown Gateway study.
4. **Upper Depew / I-287 Hillside Sound Barrier**
   - 3,591 LF (0.68 mi) absorptive barrier mounted along the north wooded ridge of **Upper Depew Avenue** (behind the Route 59 commercial buildings, zero buildings impacted) and the I-287 cut crest, shielding Upper Depew, Lawrence St, Dickinson Ave, and Nyack Middle School (`−10 to −14.5 dBA`, >50% perceived loudness reduction), unlocked for federal/state funding under FHWA 23 CFR Part 772 Type I by bundling with the Exit 11 ramp modification.

---

## Full-Corridor Eclipse SUMO 1.29 Results (AM 8:30 & PM 5:30 Peaks)

| Full-Corridor Scenario (Exit 11 + 59/9W + High/9W) | AM Peak Wait | PM Peak Wait | Peak Queued (AM / PM) | Kilby Ramp (AM / PM) | Served / Hr (AM / PM) | CO₂ kg/hr (AM / PM) |
|---|---:|---:|---:|---:|---:|---:|
| **Today (3 Signals + Mtnview Ramp)** | 827.2s | 639.6s | 230 / 222 | — | 2,187 / 2,894 | 3,154 / 3,422 |
| **Option A (Dutch Signal + 9W Signals)** | 105.0s (−87%) | 306.4s (−52%) | 102 / 280 | 621 / 417 | 3,601 / 3,811 | 2,171 / 3,239 |
| **Option B (Exit 11 RB + 9W Signals)** | 231.4s (−72%) | 337.6s (−47%) | 114 / 135 | 624 / 440 | 3,243 / 3,531 | 2,443 / 2,762 |
| **Full 3-Roundabout Corridor ★** | **148.9s (−82%)** | **122.6s (−81%)** | **202 / 40** | **673 / 425 @ 36–37 mph** | **3,817 / 4,316** | **2,208 / 2,268** |

---

## Public Data Sources

- **Traffic Counts:** Official NYSDOT Traffic Data Viewer / NYS Open Data (`6amx-2pbv`) — NY-59 W (`25,314`), NY-59 E (`20,865`), Mountainview → I-87 SB (`7,084`), I-87 SB off-ramp (`6,132`), Main St (`9,972`), US-9W N (`9,747`), US-9W S (`6,079`), I-87/I-287 mainline (`114,142–152,040`).
- **Safety / Fatalities:** Federal NHTSA FARS (2010–2024, cached in `microsim/data/rockland_fars_2010_2024.json`) & NYS DMV Open Data (`e8ky-4vqe`, 2021–2024).
- **Road Geometry & Imagery:** OpenStreetMap (`microsim/data/nyack_corridor.osm`), NYS GIS 6-inch Aerial Orthoimagery (`orthos.its.ny.gov`), Esri World Imagery, and USGS 3DEP NAVD88 Elevations.

---

## Reproducing the Simulations Locally

Requires Python 3.12+ and [`uv`](https://docs.astral.sh/uv/) (Eclipse SUMO 1.29 is installed automatically via `eclipse-sumo` in `pyproject.toml`):

```bash
cd microsim
uv sync

# Run all 8 AM & PM full-corridor simulations in parallel + export interactive JSONs
uv run python build_and_run_corridor_9w.py

# Regenerate static engineering visuals & policy brief HTML
uv run python build_kilby_9w_visual.py
cd ..
python3 build_simple_brief.py
```

Serve `web/` with any static HTTP server (e.g., `python3 -m http.server -d web 8080`) and open `http://localhost:8080/sim.html`.
