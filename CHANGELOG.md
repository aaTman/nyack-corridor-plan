# Changelog

All notable changes to the **Nyack Route 59 & Exit 11 Corridor Revitalization Plan** (traffic microsimulations, engineering visuals, interactive map, and policy briefs) are documented in this file.

This project follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [1.3.1] - 2026-12-21

### Added
- **Prominent Top-Right Header Action Buttons** across `web/index.html` (`build_simple_brief.py`), `web/advanced.html`, and `web/sim.html`:
  - **`Official Uptown Gateway Plan ↗`** gold CTA button linking directly to Nyack’s official ArcGIS Hub (`https://nyackuptowngateway-pea-dpc.hub.arcgis.com/`) plus inline lead-paragraph links and a `README.md` link.
  - **`GitHub Repo & SUMO Model ↗`** high-contrast white button with GitHub Octocat icon linking directly to `https://github.com/aaTman/nyack-corridor-plan`.

### Changed
- **Incremental Smooth Scroll Zoom (`web/sim.html`)**: Tuned Leaflet map zoom to fractional `0.25` steps (`zoomSnap: 0.25`, `zoomDelta: 0.25`, `wheelPxPerZoomLevel: 260`, `wheelDebounceTime: 40`) so a single mousewheel click zooms gently instead of jumping a full 2× integer level.

---

## [1.3.0] - 2026-12-21

### Changed
- **Redesigned Interactive Simulator Control Hierarchy (`web/sim.html`)**:
  - Separated **Rush Hour (`AM Peak · 8:30` / `PM Peak · 5:30`)** into an independent time-of-day toggle in the top-right header row, visually distinct from the road design controls.
  - Added a dedicated, labeled two-group **Design Deck** below the header clearly separating **`1. Highway Ramps`** (`Kilby + Exit 11`, `West Broadway`, `Hybrid ★`) from **`2. Intersections`** (`Today (Baseline)`, `Option A: Dutch Signal`, `Option B: Exit 11 RB`, `3-Roundabout Corridor ★`).
  - Removed disabled-button friction on `Today (Baseline)` (clicking `Today` cleanly mutes the ramp group; clicking any ramp option switches immediately back to the active intersection design).
  - Upgraded the floating HUD with an independent `AM / PM PEAK` pill badge and a structured two-line active configuration readout (Ramp Plan + Intersection Design).
- **Upgraded Embedded Simulator Card (`web/index.html`, `build_simple_brief.py`, `web/advanced.html`)**:
  - Replaced the flat mixed-topic button bar with a structured 3-column **Ramp Plan Picker** (`Kilby + Exit 11`, `NYSTA West Broadway`, `Hybrid ★`) showing each option's headline AM/PM delay and loading directly into the embedded map (`target="simFrame"`) without spawning extra tabs, alongside a dedicated `Open Full-Screen Map ↗` button.

---

## [1.2.1] - 2026-12-21

### Changed
- **Restructured Technical & Engineering Edition (`web/advanced.html`)**:
  - Promoted the verified full-corridor AM & PM results (**1A: Interactive 3-Way Map & Kilby + US-9W**, **1B: NYSTA West Broadway Ramps + Metering A/B Audit**, **1C: Best-of-Both-Worlds Hybrid + `--seed 42` Parity**, and **1D: Option A vs. Option B Policy Comparison**) to the top of Section 1.
  - Moved the legacy **Stage 1 Isolated Exit 11 Screening History** (8 AM-peak configurations, isolated snapshots, and screening dashboard) into a clean collapsible engineering `<details>` appendix and removed the stale `"Section 1B below"` cross-reference.
  - Updated **Section 3 Sound Barrier** caption to match `index.html` (*north wooded ridge of Upper Depew Avenue cleanly behind the Route 59 commercial strip, zero buildings impacted*).
  - Updated **Section 4 Implementation Roadmap** (`Phase 1` & `Phase 2`) to incorporate the Hybrid option (Kilby ON-ramp + West Broadway OFF-ramp yielding a clean 4-leg Waldron roundabout, plus optional US-9W roundabout extension).

---

## [1.2.0] - 2026-12-21

### Added
- **Hybrid Best-of-Both-Worlds Alternative (`microsim/build_and_run_hybrid.py`)**: Simulated all 3 corridor designs (Option A 4-Leg Dutch Signal, Option B 4-Leg Waldron Roundabout, and Full 3-Roundabout Corridor) combining the **Kilby Street right-diverge I-287 EB ON-ramp** with the **West Broadway I-87 SB OFF-ramp** across both AM (8:30 AM) and PM (5:30 PM) peaks:
  - **100% Signal-Free Roundabouts (`hybrid_3rb`)**: **`43.3s` AM (−95%)** / **`136.2s` PM (−79%)**, cutting PM I-87 off-ramp wait by **91%** (`694.3s → 59.5s`).
  - **With Single Peak-Only EB Metering Head at Waldron (`hybrid_3rb_mtr`)**: **`33.6s` AM (−96%, lowest delay of all tested plans, peak Q = 27 cars)** / **`86.2s` PM (−87%, peak Q = 74 cars)**, serving **`3,717` AM / `4,395` PM** local vehicles/hr with **`46.8–52.3s`** I-87 off-ramp wait in both peaks.
  - **Hybrid Option A (4-Leg Dutch Signal)**: Cuts PM delay **30%** vs. Kilby Option A (`306.4s → 216.1s`, peak Q `280 → 157`).
- **3-Way Ramp Switcher (`Hybrid (Kilby On + WBwy Off) ★`)** in the live interactive simulator (`web/sim.html`, cache-busted `?v=11`) with 6 exported trajectory files (`web/sim_data/hybrid_*.json`).
- **Deterministic `--seed 42` Vehicle Parity Verification**: Audited exact `(id, depart, type)` equality across all `16,922` AM and `19,113` PM vehicles in Kilby, West Broadway, and Hybrid simulations (`True` across both peaks).
- **Updated Executive Summary (`web/index.html` / `build_simple_brief.py`), Technical Edition (`web/advanced.html`), and `README.md`** with full 3-way comparison tables, Hybrid KPI updates, and direct simulator links.

---

## [1.1.0] - 2026-12-21

### Added
- **NYSTA West Broadway Ramps Alternative (`microsim/build_and_run_wbwy.py`)**: Simulated all 3 corridor designs (Option A Dutch Signal, Option B 4-Leg Waldron Roundabout, and Full 3-Roundabout Corridor) across both AM (8:30 AM) and PM (5:30 PM) peaks with both the I-87 SB off-ramp and I-287 EB on-ramp relocated opposite West Broadway (2 EB left-turn lanes + 2 receiving lanes, clean 4-leg Waldron/Old Mountainview intersection, no Kilby ramp).
- **Ramp Plan Switcher & West Broadway Quick-Jump in Interactive Map (`web/sim.html`)**: Toggle live between `Kilby + Exit 11 Ramps` and `West Broadway Ramps`, jump directly to `West Broadway Ramps`, and inspect live West Broadway signal states (`wbw`) and on-ramp throughput (`wbwy_option_a/b/3rb` AM & PM JSONs, cache-busted `?v=10`).
- **West Broadway Comparison Tables & Takeaways** on the Executive Policy Brief (`web/index.html` / `build_simple_brief.py`), Technical Edition (`web/advanced.html`), and `README.md`.
- **Empirical Roundabout Metering A/B Audit** documented in `web/advanced.html` and `web/index.html`, confirming US-9W roundabouts (`59/9W` and `High/9W`) are 100% signal-free while peak-only Exit 11 metering prevents 3.5× PM corridor delay degradation (`78.4s → 275.5s`) and 7–8× AM minor-leg/off-ramp backups.

---

## [1.0.0] - 2026-12-20

### Added
- **`CHANGELOG.md`** and Semantic Versioning release tags (`v0.1.0`–`v1.0.0`) with GitHub Releases tracking every major simulation and policy brief milestone.
- **`Signal / Metering` legend item** and updated Exit 11 quick-jump guidance in the live interactive simulator (`web/sim.html`).

### Changed
- **Re-rendered both Exit 11 MP4 simulation videos** (`nyack_sumo_rush_hour.mp4` and `nyack_sumo_dutch_vs_roundabout.mp4`, cache-busted `?v=9`) using the final verified uniform 2-lane Exit 11 roundabout, 390-ft NY-59 WB off-ramp slip add-lane, separate 1-lane Old Mountainview Avenue leg, Kilby Street on-ramp, and live symmetric EB + WB FHWA queue-triggered metering indicators.
- **Synchronized all copy, KPIs, tables, and captions** across `web/index.html`, `web/advanced.html`, `web/sim.html`, `build_simple_brief.py`, and `README.md`:
  - Updated Executive Summary and Technical Edition headline KPIs to the verified full-corridor results (**`48s` AM / `78s` PM** delay, **−94% AM / −88% PM**, **−39–45% CO₂**, PM peak queues down **−85%** from `222` to `34` cars).
  - Reconciled the Option A vs. Option B gateway comparison table on `web/index.html` with the full-corridor AM/PM simulation outputs (`51s AM / 2.6 min PM` I-87 off-ramp wait in Option B vs. `3.7 / 9.4 min` in Option A).
  - Clarified Stage 1 (isolated Exit 11 8-configuration screening) vs. Stage 2 (full Exit 11 ↔ US-9W AM & PM corridor evaluation) in `web/advanced.html`.

### Fixed
- Fixed a reversed peak-queue range string (`175–34 cars`) on `web/index.html` and outdated Kilby on-ramp throughput/speed captions (`622` → `620–625 veh/hr` AM, `442–467` → `442–443 veh/hr` PM, `35.6–37.3` → `35.4–37.4 mph`) on `web/advanced.html`.

---

## [0.5.0] - 2026-12-20

### Added
- **Symmetric FHWA NCHRP 672 queue-triggered WB metering** at NY-59 WB (`7521423798`) to create reliable entry gaps for the I-87 SB off-ramp NW roundabout leg while keeping NY-59 EB lanes permanently green (`G`).

### Changed
- **Uniform 2-lane spiral roundabouts across the entire corridor** (`Exit 11 ~157 ft ICD`, `NY-59 & US-9W ~125 ft ICD`, `High Ave & US-9W ~105 ft ICD`) with balanced **2-lane NY-59 EB entry (`63% / 37%`)**.
- Enforced spiral outer-lane exit rules at 2-lane exits across all three roundabouts, eliminating internal lane X-crossings.

### Fixed
- Eliminated all circulating ring yields (`0` internal `state="m"` yields and `0` stopped vehicles inside any roundabout ring across peak hours).
- Resolved excessive I-87 SB off-ramp backup by pairing aggressive gap acceptance (`jmTimegapMinor`) with symmetric peak-only NY-59 WB metering, passing a full 6-point QA audit (roundabout continuity, zero wrong-way/reversing vehicles, exact lane counts, signals/stops, calibrated speeds, and NYSDOT AADT screenlines).

---

## [0.4.0] - 2026-12-20

### Changed
- **Complete Exit 11 off-ramp & Old Mountainview geometry overhaul:**
  - Kept **Old Mountainview Avenue strictly 1 lane SB / 1 lane NB** entering its own dedicated north roundabout leg (`rb_N`), with zero pre-roundabout merge with the I-87 off-ramp.
  - Split the **2-lane I-87 SB off-ramp** north of Route 59 into **1 dedicated westbound bypass slip lane** feeding a **390-ft right-hand add-lane on NY-59 WB** (3 lanes tapering to 2) plus **1 dedicated NW roundabout leg (`rb_NW`)**—eliminating any crossing of NY-59 WB traffic.

### Fixed
- Trimmed OpenStreetMap polyline vertices on NY-59 EB/WB (`119667229` and `-1369647654#5`) at moved node `7521423798`, completely eliminating reversing/boomerang vehicles west of the Exit 11 roundabout.

---

## [0.3.0] - 2026-12-20

### Added
- **`bake_realistic_speeds()` pre-routing pass** in `microsim/build_and_run_corridor_9w.py` applying calibrated Village of Nyack speed limits (`25–32 mph` local/arterial, `30 mph` loop ramps, `55 mph` Thruway) directly into `.net.xml` before `duarouter`.

### Fixed
- Eliminated unrealistic residential cut-through traffic on **Upper Depew Avenue** caused by untagged OSM defaults.
- Removed sub-meter micro-edges at Exit 11 and fixed merge priorities so all 4 scenarios run on 100% identical AM (`14,505 vph`) and PM (`16,383 vph`) corridor demand.

---

## [0.2.0] - 2026-12-19

### Changed
- **Upgraded I-87/I-287 Thruway AM & PM mainline calibration** to reflect heavy two-way Mario M. Cuomo Bridge corridor traffic (`6,200–6,800 vph` peak direction, `4,400–4,800 vph` reverse direction) using HCM 7th Ed. headways and **`11%` heavy truck mix**.
- Upgraded **High Avenue & US-9W** from a single-lane circle to a compact 2-lane roundabout (`~105 ft` ICD, shifted ~10 ft SW into open apron) to absorb heavy PM Exit 11 NB off-ramp + US-9W NB volumes without impacting historic corner homes.

---

## [0.1.0] - 2026-12-19

### Added
- **Initial public release** of the Nyack Route 59 & Exit 11 Corridor Revitalization Plan (`https://nyack.espr.ai/` and `aaTman/nyack-corridor-plan`):
  - **Executive Policy Brief** (`web/index.html`) and **Technical & Engineering Edition** (`web/advanced.html`) with public GitHub repository links.
  - **Live Interactive Eclipse SUMO 1.29 Traffic Simulator** (`web/sim.html`) with AM (8:30 AM) & PM (5:30 PM) peaks, Esri World Imagery + OpenStreetMap basemaps, and instant corridor jump presets.
  - **Real 6-inch NYS Aerial Site Visualizations** for the Exit 11 ramp relocation to Kilby Street, Dutch-style Option A protected signal vs. Option B roundabout, walkable **Community Land Trust (CLT) Cottage Courts** (~22.3 gross acres, 130–185 units), and the **3,591 LF Upper Depew / I-287 cut-crest acoustic sound barrier** (`−10 to −14.5 dBA`, unlocked via FHWA 23 CFR Part 772 Type I bundling).
  - **Verified Corridor Safety Analysis** from NHTSA FARS (2010–2024) and NYS DMV Open Data (`e8ky-4vqe`, 2021–2024), plus **dedicated far-side recessed bus-stop setback lanes for egress**.

[1.3.1]: https://github.com/aaTman/nyack-corridor-plan/compare/v1.3.0...v1.3.1
[1.3.0]: https://github.com/aaTman/nyack-corridor-plan/compare/v1.2.1...v1.3.0
[1.2.1]: https://github.com/aaTman/nyack-corridor-plan/compare/v1.2.0...v1.2.1
[1.2.0]: https://github.com/aaTman/nyack-corridor-plan/compare/v1.1.0...v1.2.0
[1.1.0]: https://github.com/aaTman/nyack-corridor-plan/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/aaTman/nyack-corridor-plan/compare/v0.5.0...v1.0.0
[0.5.0]: https://github.com/aaTman/nyack-corridor-plan/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/aaTman/nyack-corridor-plan/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/aaTman/nyack-corridor-plan/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/aaTman/nyack-corridor-plan/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/aaTman/nyack-corridor-plan/releases/tag/v0.1.0
