# Nyack Route 59 & Exit 11 Corridor Revitalization Plan

An open-source traffic microsimulation, acoustic engineering, and land-use policy brief for the **Village of Nyack, NY** (NYS Route 59, I-87/I-287 Exit 11, Kilby Street, and US-9W).

- **Live Executive Policy Brief:** https://nyack.espr.ai/
- **Technical & Engineering Edition:** https://nyack.espr.ai/advanced.html
- **Live Interactive Traffic Simulator (AM & PM Peak):** https://nyack.espr.ai/sim.html
- **Official Village of Nyack Uptown Gateway Plan:** https://nyackuptowngateway-pea-dpc.hub.arcgis.com/
- **Release History & Changelog:** [CHANGELOG.md](CHANGELOG.md) · [GitHub Releases](https://github.com/aaTman/nyack-corridor-plan/releases)

---

## What’s Inside

1. **Exit 11 Ramp Relocation & Gateway Redesign**
   - Removes the hazardous eastbound left-turn on-ramp onto I-87 SB / I-287 EB at Mountainview Avenue (`7,084 AADT`) and relocates it to a gentle right-diverge ramp along the existing **Kilby Street right-of-way** (`~450–500 ft` parallel acceleration lane onto I-287 EB; zero residential takes).
   - Evaluates two gateway options at NY-59 & Waldron Ave: **Option A** (Dutch-Style Protected 4-Leg Signal, `$1.8M–$3.0M`) and **Option B** (5-Leg **Uniform 2-Lane Spiral Roundabout**, `~157 ft` ICD, `$6.0M–$9.0M`) featuring a **separate 1-lane Old Mountainview Ave leg** (1 SB / 1 NB, no pre-roundabout merge), a **2-lane I-87 SB off-ramp split** into a **390-ft dedicated NY-59 WB merge add-lane** plus a dedicated NW roundabout leg, balanced **2-lane NY-59 EB entry**, a **Waldron Ave NB right-turn slip**, and **symmetric EB + WB FHWA NCHRP 672 queue-triggered peak-only metering**. Both options include **dedicated far-side bus-stop setback lanes for egress**.
2. **Corridor-Wide Extension to US-9W (RT 59 & 9W + High Ave & 9W)**
   - Tests extending a signal-free **uniform 2-lane spiral roundabout** corridor east along US-9W (inspired by NYSDOT’s Route 9 corridor in Westchester) across both **AM Morning Peak (8:30 AM, 14,505 vph)** and **PM Evening Peak (5:30 PM, 16,383 vph)** with heavy two-way Thruway traffic (`11%` heavy trucks).
   - Verified for continuous 2-lane circulation (`0` circulating ring yields and `0` stopped vehicles inside all 3 roundabout rings), exact OpenStreetMap road curvature into downtown Main Street and High Avenue, calibrated **25–32 mph** village speed limits, **zero residential street cut-throughs on Upper Depew Avenue**, and 10–13 ft corner-apron offsets so zero buildings are impacted.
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
| **Option B (Exit 11 RB + 9W Signals)** | 238.6s (−71%) | 310.8s (−51%) | 114 / 128 | 625 / 443 | 3,210 / 3,589 | 2,435 / 2,802 |
| **Full 3-Roundabout Corridor ★** | **48.2s (−94%)** | **78.4s (−88%)** | **175 / 34** | **620 / 442 @ 35–37 mph** | **3,654 / 4,340** | **1,745 / 2,093** |

### Alternative Tested: NYSTA West Broadway Ramps Plan (No Kilby Ramp)

Eliminates both ramps at Mountainview/Waldron ("5th leg") and places both the I-87 SB off-ramp and I-287 EB on-ramp opposite West Broadway (2 EB left-turn lanes + 2 receiving lanes, clean 4-leg Waldron intersection; identical AM/PM demand):

| West Broadway Scenario (AM 8:30 / PM 5:30) | AM Peak Wait | PM Peak Wait | Peak Queued (AM / PM) | On-Ramp / Hr (AM / PM) | Served / Hr (AM / PM) | CO₂ kg/hr (AM / PM) |
|---|---:|---:|---:|---:|---:|---:|
| **Option A** (WBwy + 4-Leg Dutch Signal + 9W Sigs) | 186.6s | 291.8s | 143 / 260 | 468 / 424 | 3,422 / 3,957 | 2,538 / 3,750 |
| **Option B** (WBwy + 4-Leg Waldron RB + 9W Sigs) | 352.2s | 306.8s | 165 / 153 | 468 / 436 | 3,022 / 3,617 | 2,969 / 3,159 |
| **Full 3-Roundabout Corridor** (WBwy Ramps) | 146.6s | 185.4s | 201 / 158 | 469 / 403 | 3,528 / 4,002 | 2,378 / 3,384 |

*Trade-off:* West Broadway cuts PM I-87 SB off-ramp wait from `694s → 42s`, but relocating the EB left-turn on-ramp to a new 4-phase West Broadway signal cuts AM on-ramp throughput (`469` vs `620/hr`, `654s` vs `36s`), chokes PM NY-59 WB (`305s` vs `34s`), and raises corridor CO₂ by `36–62%`.

### Best-of-Both-Worlds Hybrid: Kilby Street ON-Ramp + West Broadway OFF-Ramp ★

Keeps the free-flow Kilby right-diverge I-287 EB ON-ramp (zero eastbound left turns across NY-59) while relocating only the I-87 SB OFF-ramp to West Broadway (eliminating the "5th leg" at Mountainview/Waldron). Verified on the **exact same `--seed 42` vehicle stream** (`16,922` AM / `19,113` PM identical vehicle IDs, types, and departure times across all 3 ramp plans):

| Hybrid Scenario (Kilby On + WBwy Off) | AM Peak Wait | PM Peak Wait | Peak Queued (AM / PM) | Kilby Ramp (AM / PM) | I-87 Off-Ramp (AM / PM) | Served / Hr (AM / PM) | CO₂ kg/hr (AM / PM) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Hybrid Option A** (4-Leg Dutch Sig + 9W Sigs) | 118.2s | 216.1s | 116 / 157 | 617 / 442 | 96.2s / 125.2s | 3,560 / 4,138 | 2,325 / 2,891 |
| **Hybrid Option B** (4-Leg RB Signal-Free + 9W Sigs) | 243.4s | 311.7s | 126 / 152 | 617 / 439 | 70.9s / 65.6s | 3,212 / 3,590 | 2,677 / 3,011 |
| **Hybrid 3-RB** (100% Signal-Free Roundabouts) | **43.3s (−95%)** | 136.2s (−79%) | 159 / 200 | 616 / 416 | **51.0s / 59.5s** | 3,713 / 4,174 | 2,000 / 2,512 |
| **Hybrid 3-RB ★** (+ Peak-Only EB Meter at Waldron) | **33.6s (−96%)** | **86.2s (−87%)** | **27 / 74** | **618 / 417 @ 36–37 mph** | **52.3s / 46.8s** | **3,717 / 4,395** | **1,839 / 2,317** |

All three ramp plans (`Kilby + Exit 11`, `West Broadway`, and `Hybrid`) can be compared live on https://nyack.espr.ai/sim.html.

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
