"""Update both the standalone Nyack Policymaker Brief and the inline visual dashboard with real NYS 6-inch imagery & live SUMO results."""
import base64
import json
import pathlib

PLAN_DIR = pathlib.Path(__file__).resolve().parent
VIZ_DIR = PLAN_DIR / "visuals"
RES_JSON = PLAN_DIR / "microsim/results/simulation_results.json"


def b64_png(path: pathlib.Path) -> str:
    return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode()


def b64_mp4(path: pathlib.Path) -> str:
    return "data:video/mp4;base64," + base64.b64encode(path.read_bytes()).decode()


def main():
    sim = json.loads(RES_JSON.read_text())
    wf = json.loads((PLAN_DIR / "microsim/results/waldron_fix_results.json").read_text())
    ds = json.loads((PLAN_DIR / "microsim/results/steelman2_signal_results.json").read_text())
    b = sim["baseline"]
    p1 = sim["phase1_signal"]
    s1 = sim["single_roundabout"]
    s2 = sim["hybrid_roundabout"]
    se = sim["hybrid_4leg_bypass"]
    f1 = wf["f1"]
    f2 = wf["f2"]

    def pct(new, old):
        if old == 0:
            return "0%"
        d = (new - old) / old * 100.0
        return f"{d:+.0f}%"

    # Standalone self-contained HTML brief (no kicker, no chiclets — per user preference!)
    img_sp1 = b64_png(VIZ_DIR / "siteplan_1_roundabout_real_aerial.png")
    img_mockup = b64_png(VIZ_DIR / "phase2_2x1_roundabout_mockup.png")
    img_dutch_mockup = b64_png(VIZ_DIR / "dutch_protected_signal_mockup.png")
    img_sp2 = b64_png(VIZ_DIR / "siteplan_2_clt_before_after.png")
    img_sp3 = b64_png(VIZ_DIR / "siteplan_3_noise_barrier_real_aerial.png")
    img_sumo_map = b64_png(VIZ_DIR / "sumo_aerial_snapshots.png")
    img_sumo_dash = b64_png(VIZ_DIR / "sumo_metrics_dashboard.png")
    vid_sumo_mp4 = b64_mp4(VIZ_DIR / "nyack_sumo_rush_hour.mp4")
    vid_dutch_vs_rb_mp4 = b64_mp4(VIZ_DIR / "nyack_sumo_dutch_vs_roundabout.mp4")

    delay_drop_f2 = pct(f2["all_delay_s"], b["groups"]["all_corridor"]["avg_delay_s"])
    ramp_drop_f2 = pct(f2["eb_to_i287_s"], b["groups"]["ny59eb_to_i287"]["avg_delay_s"])
    off_drop_f2 = pct(f2["offramp_s"], b["groups"]["i287_offramp"]["avg_delay_s"])
    co2_drop_f2 = pct(f2["co2_kg_hr"], b["corridor_co2_kg_hr"])
    tput_gain_f2 = pct(f2["done"], b["completed_corridor_vehs"])
    delay_drop_ds = pct(ds["all_delay_s"], b["groups"]["all_corridor"]["avg_delay_s"])
    co2_drop_ds = pct(ds["co2_kg_hr"], b["corridor_co2_kg_hr"])
    tput_gain_ds = pct(ds["done"], b["completed_corridor_vehs"])
    delay_drop_se = pct(se["groups"]["all_corridor"]["avg_delay_s"], b["groups"]["all_corridor"]["avg_delay_s"])
    ramp_drop_se = pct(se["groups"]["ny59eb_to_i287"]["avg_delay_s"], b["groups"]["ny59eb_to_i287"]["avg_delay_s"])
    co2_drop_se = pct(se["corridor_co2_kg_hr"], b["corridor_co2_kg_hr"])
    tput_gain_se = pct(se["completed_corridor_vehs"], b["completed_corridor_vehs"])

    standalone = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1.0"/>
<title>Village of Nyack — Uptown Gateway &amp; Exit 11 Corridor Revitalization Policy Brief</title>
<link rel="stylesheet" href="https://use.typekit.net/hsy6fny.css"/>
<style>
  :root {{
    --nyack-navy: #003A70;
    --nyack-deep: #033859;
    --nyack-slate: #264653;
    --nyack-blue: #0367A6;
    --nyack-sky: #0E91C9;
    --nyack-green: #4B7D43;
    --nyack-sage: #5aa786;
    --nyack-gold: #E7A632;
    --nyack-ochre: #e9c46a;
    --nyack-sand: #BFAB93;
    --nyack-cream: #f8f6f2;
    --nyack-crimson: #9E0909;
    --nyack-amber: #D96E11;
    --ink: #121212;
    --muted: #525d68;
    --border: #dde3e8;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    background: var(--nyack-cream);
    color: var(--ink);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    line-height: 1.6;
  }}
  h1, h2, h3, .serif {{
    font-family: "ivypresto-headline", Georgia, "Times New Roman", serif;
  }}
  header {{
    background: linear-gradient(135deg, var(--nyack-navy) 0%, var(--nyack-deep) 55%, var(--nyack-slate) 100%);
    color: #fff;
    border-bottom: 6px solid var(--nyack-gold);
    padding: 40px 24px 54px;
  }}
  .container {{
    max-width: 1020px;
    margin: 0 auto;
  }}
  header h1 {{
    font-size: 36px;
    line-height: 1.15;
    margin: 0 0 12px;
    font-weight: 700;
  }}
  header p.lead {{
    font-size: 16px;
    color: #dcebf7;
    max-width: 820px;
    margin: 0;
  }}
  main {{
    padding: 32px 24px 56px;
  }}
  .kpi-row {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 16px;
    margin-top: -54px;
    margin-bottom: 28px;
  }}
  .kpi {{
    background: #fff;
    border-radius: 10px;
    padding: 18px;
    box-shadow: 0 6px 20px rgba(0,58,112,0.10);
    border-top: 4px solid var(--nyack-blue);
  }}
  .kpi.green {{ border-top-color: var(--nyack-green); }}
  .kpi.gold {{ border-top-color: var(--nyack-gold); }}
  .kpi.crimson {{ border-top-color: var(--nyack-crimson); }}
  .kpi .lbl {{ font-size: 11px; text-transform: uppercase; letter-spacing: 0.06em; color: var(--muted); font-weight: 700; }}
  .kpi .val {{ font-family: "ivypresto-headline", Georgia, serif; font-size: 25px; font-weight: 700; color: var(--nyack-navy); margin: 4px 0; }}
  .kpi .sub {{ font-size: 12px; color: var(--muted); line-height: 1.35; }}

  section.card {{
    background: #fff;
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 28px 30px;
    margin-bottom: 24px;
    box-shadow: 0 2px 10px rgba(0,0,0,0.03);
  }}
  .sec-head {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    border-bottom: 2px solid var(--nyack-cream);
    padding-bottom: 10px;
    margin-bottom: 18px;
    gap: 12px;
    flex-wrap: wrap;
  }}
  .sec-head h2 {{
    margin: 0;
    font-size: 24px;
    color: var(--nyack-navy);
  }}
  .tag {{
    background: #eaf3fa;
    color: var(--nyack-navy);
    font-size: 11px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    padding: 4px 10px;
    border-radius: 5px;
  }}
  .callout {{
    background: #f4f8fb;
    border-left: 4px solid var(--nyack-blue);
    padding: 14px 16px;
    border-radius: 0 8px 8px 0;
    margin: 16px 0;
    font-size: 14.5px;
  }}
  .callout.gold {{ background: #fdf8ee; border-left-color: var(--nyack-gold); }}
  .callout.green {{ background: #f2f8f3; border-left-color: var(--nyack-green); }}
  .callout.crimson {{ background: #fdf3f3; border-left-color: var(--nyack-crimson); }}

  figure {{
    margin: 18px 0;
    background: var(--nyack-cream);
    border: 1px solid var(--border);
    border-radius: 10px;
    overflow: hidden;
  }}
  figure img, figure video {{
    width: 100%;
    height: auto;
    display: block;
    background: #0e151e;
  }}
  figcaption {{
    padding: 12px 16px;
    font-size: 13px;
    color: var(--muted);
  }}
  figcaption strong {{ color: var(--nyack-navy); }}

  .table-wrap {{
    width: 100%;
    overflow-x: auto;
    -webkit-overflow-scrolling: touch;
    margin: 14px 0;
    border-radius: 8px;
    border: 1px solid var(--border);
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 0;
    font-size: 13px;
  }}
  th, td {{
    padding: 9px 10px;
    border-bottom: 1px solid var(--border);
    text-align: left;
    vertical-align: top;
  }}
  tr:last-child td {{ border-bottom: none; }}
  th {{
    background: var(--nyack-navy);
    color: #fff;
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    white-space: nowrap;
  }}
  table.compact-table {{
    font-size: 12.2px;
  }}
  table.compact-table th, table.compact-table td {{
    padding: 8px 8px;
  }}
  table.compact-table td:first-child {{
    min-width: 195px;
  }}
  .sub-stat {{
    display: block;
    font-size: 10.8px;
    color: var(--muted);
    margin-top: 2px;
    white-space: nowrap;
  }}
  tr:nth-child(even) td {{ background: #fafbfd; }}
  .badge {{
    display: inline-block;
    padding: 2px 7px;
    border-radius: 4px;
    font-size: 11px;
    font-weight: 700;
    color: #fff;
    white-space: nowrap;
  }}
  .bg-f {{ background: var(--nyack-crimson); }}
  .bg-b {{ background: var(--nyack-blue); }}
  .bg-a {{ background: var(--nyack-green); }}
  .bg-w {{ background: var(--nyack-amber); }}

  .grid-2 {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 20px;
  }}
  footer {{
    background: var(--nyack-deep);
    color: #c8dceb;
    padding: 24px;
    font-size: 12.5px;
    text-align: center;
  }}
  @media (max-width: 720px) {{
    .kpi-row {{ grid-template-columns: repeat(2, 1fr); margin-top: 0; }}
    .grid-2 {{ grid-template-columns: 1fr; }}
    header h1 {{ font-size: 27px; }}
  }}
  @media print {{
    body {{ background: #fff; }}
    section.card {{ box-shadow: none; break-inside: avoid; }}
    .kpi-row {{ margin-top: 12px; }}
  }}
</style>
</head>
<body>
<header>
  <div class="container">
    <h1>Reclaiming Route 59 &amp; I-287: Mobility, Permanently Affordable Housing &amp; Acoustic Relief</h1>
    <p class="lead">A policymaker briefing prepared to align with Nyack’s state-funded Uptown Gateway Plan (BFJ Planning), Pro-Housing Community certification, and NYSDOT / NYS Thruway Authority capital programs — backed by real 6-inch NYS aerial site imagery and Eclipse SUMO 1.29 microscopic traffic simulation.</p>
  </div>
</header>

<main class="container">
  <div class="kpi-row">
    <div class="kpi">
      <div class="lbl">Relocated Ramp Volume</div>
      <div class="val">7,084 / day</div>
      <div class="sub">NYSDOT stn 853009 shifted from hazardous EB left turn to Kilby right-diverge</div>
    </div>
    <div class="kpi green">
      <div class="lbl">Phase 2 Final (Fix F2) Delay</div>
      <div class="val">{f2['all_delay_s']:.1f}s ({delay_drop_f2})</div>
      <div class="sub">100% Waldron &amp; Off-Ramp served · CO₂ {co2_drop_f2} · Peak Q −87%</div>
    </div>
    <div class="kpi gold">
      <div class="lbl">CLT &amp; Social Housing</div>
      <div class="val">130–185 units</div>
      <div class="sub">22.3 gross ac (~7–9 catalytic ac) mixed-use &amp; walkable cottage courts</div>
    </div>
    <div class="kpi crimson">
      <div class="lbl">Cut-Crest Noise Relief</div>
      <div class="val">−10 to 14 dBA</div>
      <div class="sub">3,591 LF barrier cuts perceived Thruway loudness by &gt;50%</div>
    </div>
  </div>

  <!-- SECTION 1: EXECUTIVE SUMMARY -->
  <section class="card">
    <div class="sec-head">
      <h2>Executive Summary: Three Interlocking Wins</h2>
      <span class="tag">Strategic Policy Unlock</span>
    </div>
    <p>Nyack’s western gateway along <strong>NYS Route 59 between Waldron Avenue / Mountainview Avenue and I-87/I-287 Exit 11</strong> currently operates as an auto-centric bottleneck: <strong>7,084 vehicles per day</strong> make a hazardous eastbound left-turn maneuver across Route 59 onto the I-87 South / I-287 East on-ramp, surface parking lots and low-density commercial uses occupy roughly <strong>22.3 gross acres</strong> in a Corridor Commercial (CC) zone that has historically barred residential housing, and <strong>114,000–119,000 daily Thruway vehicles</strong> generate relentless highway noise onto Upper Depew Avenue, Lawrence Street, Dickinson Avenue, and Nyack Middle School.</p>
    <div class="callout green">
      <strong>The Policy Masterstroke — Bundling Trigger:</strong> Standalone retrofit highway noise walls (FHWA <em>Type II</em>) are voluntary and unfunded under NYSTA/NYSDOT policy—explaining why prior resident advocacy has stalled. By bundling the hillside sound barrier with a physical Exit 11 ramp relocation (a <strong>FHWA 23 CFR Part 772 Type I</strong> interchange modification), the Village unlocks mandatory federal/state noise-abatement evaluation and capital funding eligibility while simultaneously reclaiming ~1.7 acres of ramp right-of-way for Nyack’s Uptown Gateway.
    </div>
  </section>

  <!-- SECTION 2: TRAFFIC & SUMO MICROSIMULATION -->
  <section class="card">
    <div class="sec-head">
      <h2>1. Eclipse SUMO Microsimulation &amp; Interchange Engineering</h2>
      <span class="tag">OpenStreetMap + NYSDOT AADT · Eclipse SUMO 1.29</span>
    </div>
    <p>To move beyond spreadsheet estimates, we constructed a calibrated <strong>Eclipse SUMO 1.29 microscopic traffic simulation</strong> directly on Nyack’s real OpenStreetMap network (`nyack_corridor.osm`), simulating a full 60-minute peak hour (+ 10-min warmup, 94% passenger / 6% heavy truck Krauß + LC2013 dynamics) using official NYSDOT AADT volumes (<strong>NY-59 W: 25,314 AADT</strong>; <strong>NY-59 E: 20,865 AADT</strong>; <strong>Mountainview→I-87 SB ramp: 7,084 AADT</strong>; <strong>I-87 SB off-ramp: 6,132 AADT</strong>; <strong>I-287 EB mainline</strong>).</p>

    <figure>
      <img src="{img_mockup}" alt="Upgraded Architectural and Engineering Mockup of Phase 2 Final Recommended 4-Leg 2x1 Hybrid Roundabout with Waldron Slip Lane and Part-Time Metering"/>
      <figcaption><strong>Phase 2 Final Recommended Design (Fix F2) — Detailed Plan Mockup on Actual 6&quot; NYS Aerial Photo:</strong> To-scale 155 ft ICD 4-leg 2×1 Hybrid (&ldquo;Turbo&rdquo;) Roundabout shifted ~10 ft NE into reclaimed ramp right-of-way, showing the I-87 SB Off-Ramp Y-Split Bypass, the Waldron Ave NB channelized right-turn slip lane with pork-chop pedestrian refuge island and raised crosswalk, the Waldron inductive queue loop linked to an FHWA part-time metering head on NY-59 EB, brick truck apron, RRFB crosswalks, green bike ring, and ~1.7-acre Gateway Park.</figcaption>
    </figure>

    <div class="callout green">
      <strong>Eliminating Minor-Leg Starvation on Waldron Avenue NB (Fix F2):</strong> Because combined NY-59 EB + I-87 SB off-ramp flow (~1,650 veh/hr) crosses the south arc continuously, an unassisted roundabout starves Waldron Ave NB (only 32% served in Scenario E). Pairing a <strong>12 ft channelized right-turn slip lane</strong> (serving 56% of Waldron demand—including Waldron Terrace/Upper Depew trips to the new Kilby I-287 ramp—at <strong>22.1s</strong> delay, inside the ~38 ft SE corner pocket) with <strong>FHWA NCHRP 672 part-time queue-triggered metering</strong> (dark/off ~90% of the day; triggers a 12s red pause on NY-59 EB only when ≥2 cars queue on Waldron NB left/thru, active just 17% of peak) flushes <strong>100% of Waldron Ave NB</strong> (left/thru drops from <strong>554s → 61.5s</strong>), maintains free-flow on the I-87 SB off-ramp (<strong>18.4s</strong>, 517/517 served), and cuts corridor CO₂ by <strong>−42%</strong>.
    </div>

    <figure>
      <img src="{img_sp1}" alt="Corridor-Wide Engineering Layout on Actual 6-inch NYS Aerial Orthophoto"/>
      <figcaption><strong>Corridor-Wide Layout — Exit 11 Ramp Relocation &amp; 2×1 Gateway Roundabout (NYS 6&quot; Orthoimagery):</strong> Full corridor context showing Mountainview ramp removal (red), ~1.7-acre reclaimed gateway park west of Old World Food Market (green), 4-leg 2×1 Hybrid Roundabout + Off-Ramp Y-Split (left), and the ~1.5% grade right-diverge Kilby on-ramp peeling off NY-59 EB onto I-287 EB (bottom-right).</figcaption>
    </figure>

    <h3>Empirical SUMO 1.29 Peak-Hour Comparison (All 8 Tested Configurations)</h3>
    <div class="table-wrap">
    <table class="compact-table">
      <thead>
        <tr>
          <th>Simulated Configuration</th>
          <th>Corridor Delay</th>
          <th>EB → I-287</th>
          <th>I-87 Off-Ramp</th>
          <th>Waldron NB (R / L-T)</th>
          <th>Peak Q</th>
          <th>Thruput</th>
          <th>CO₂ (kg/hr)</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td><strong>Baseline</strong><span class="sub-stat">Actuated signal + Mtnview ramp</span></td>
          <td><strong>{b['groups']['all_corridor']['avg_delay_s']:.1f}s</strong></td>
          <td><strong>{b['groups']['ny59eb_to_i287']['avg_delay_s']:.1f}s</strong></td>
          <td>{b['groups']['i287_offramp']['avg_delay_s']:.1f}s<span class="sub-stat">{b['groups']['i287_offramp']['n']} served</span></td>
          <td>516.5s avg<span class="sub-stat">92 served</span></td>
          <td>{b['peak_local_halted']}</td>
          <td>{b['completed_corridor_vehs']:,}</td>
          <td>{b['corridor_co2_kg_hr']:.0f}</td>
        </tr>
        <tr>
          <td><strong>Single-Lane Roundabout</strong><span class="sub-stat">5-leg, 120 ft ICD</span></td>
          <td><span class="badge bg-f">{s1['groups']['all_corridor']['avg_delay_s']:.1f}s</span></td>
          <td>{s1['groups']['ny59eb_to_i287']['avg_delay_s']:.1f}s</td>
          <td><span class="badge bg-f">{s1['groups']['i287_offramp']['avg_delay_s']:.0f}s</span><span class="sub-stat">{s1['groups']['i287_offramp']['n']} served!</span></td>
          <td>337.7s avg<span class="sub-stat">142 served</span></td>
          <td>{s1['peak_local_halted']}</td>
          <td>{s1['completed_corridor_vehs']:,}</td>
          <td>{s1['corridor_co2_kg_hr']:.0f}</td>
        </tr>
        <tr>
          <td><strong>Phase 1: Kilby + Signal</strong><span class="sub-stat">Re-timed actuated signal</span></td>
          <td><span class="badge bg-b">{p1['groups']['all_corridor']['avg_delay_s']:.1f}s</span></td>
          <td>{p1['groups']['ny59eb_to_i287']['avg_delay_s']:.1f}s</td>
          <td>{p1['groups']['i287_offramp']['avg_delay_s']:.1f}s<span class="sub-stat">{p1['groups']['i287_offramp']['n']} served</span></td>
          <td>459.2s avg<span class="sub-stat">108 served</span></td>
          <td>{p1['peak_local_halted']}</td>
          <td>{p1['completed_corridor_vehs']:,}</td>
          <td>{p1['corridor_co2_kg_hr']:.0f}</td>
        </tr>
        <tr>
          <td><strong>5-Leg 2×1 Hybrid RB</strong><span class="sub-stat">Unmodified off-ramp</span></td>
          <td><span class="badge bg-w">{s2['groups']['all_corridor']['avg_delay_s']:.1f}s</span></td>
          <td>{s2['groups']['ny59eb_to_i287']['avg_delay_s']:.1f}s</td>
          <td><span class="badge bg-w">{s2['groups']['i287_offramp']['avg_delay_s']:.1f}s</span><span class="sub-stat">{s2['groups']['i287_offramp']['n']} served</span></td>
          <td>92.4s side avg</td>
          <td>{s2['peak_local_halted']}</td>
          <td>{s2['completed_corridor_vehs']:,}</td>
          <td>{s2['corridor_co2_kg_hr']:.0f}</td>
        </tr>
        <tr>
          <td><strong>Scenario E: 4-Leg + Bypass</strong><span class="sub-stat">2×1 RB + off-ramp Y-split</span></td>
          <td><span class="badge bg-b">{se['groups']['all_corridor']['avg_delay_s']:.1f}s</span><span class="sub-stat">{delay_drop_se}</span></td>
          <td>{se['groups']['ny59eb_to_i287']['avg_delay_s']:.1f}s</td>
          <td><span class="badge bg-a">{se['groups']['i287_offramp']['avg_delay_s']:.1f}s</span><span class="sub-stat">{se['groups']['i287_offramp']['n']} served</span></td>
          <td><span class="badge bg-f">526s / 554s</span><span class="sub-stat">80 served</span></td>
          <td>{se['peak_local_halted']}</td>
          <td>{se['completed_corridor_vehs']:,}</td>
          <td>{se['corridor_co2_kg_hr']:.0f}</td>
        </tr>
        <tr>
          <td><strong>Fix F1: + Waldron Slip Only</strong><span class="sub-stat">Right-turn bypass, no meter</span></td>
          <td><span class="badge bg-b">{f1['all_delay_s']:.1f}s</span></td>
          <td>{f1['eb_to_i287_s']:.1f}s</td>
          <td><span class="badge bg-a">{f1['offramp_s']:.1f}s</span><span class="sub-stat">{f1['offramp_n']} served</span></td>
          <td>22.2s / <span class="badge bg-f">915s</span><span class="sub-stat">182 served</span></td>
          <td>{f1['peak_local_q']}</td>
          <td>{f1['done']:,}</td>
          <td>{f1['co2_kg_hr']:.0f}</td>
        </tr>
        <tr>
          <td><strong>Option A: Dutch Signal</strong><span class="sub-stat">Protected 4-leg, 78s 2-phase</span></td>
          <td><span class="badge bg-b">{ds['all_delay_s']:.1f}s</span><span class="sub-stat">{delay_drop_ds}</span></td>
          <td>{ds['eb_to_i287_s']:.1f}s</td>
          <td>{ds['offramp_s']:.1f}s<span class="sub-stat">{ds['offramp_n']} served</span></td>
          <td><span class="badge bg-a">{ds['wald_right_s']:.1f}s / {ds['wald_left_thru_s']:.1f}s</span><span class="sub-stat">100% served</span></td>
          <td>{ds['peak_local_q']}</td>
          <td>{ds['done']:,}<span class="sub-stat">{tput_gain_ds}</span></td>
          <td>{ds['co2_kg_hr']:.0f}<span class="sub-stat">{co2_drop_ds}</span></td>
        </tr>
        <tr>
          <td><strong>Option B ★: Fix F2 RB</strong><span class="sub-stat">4-leg 2×1 + slip + metering</span></td>
          <td><span class="badge bg-a">{f2['all_delay_s']:.1f}s</span><span class="sub-stat">{delay_drop_f2}</span></td>
          <td><strong>{f2['eb_to_i287_s']:.1f}s</strong><span class="sub-stat">{ramp_drop_f2}</span></td>
          <td><span class="badge bg-a">{f2['offramp_s']:.1f}s</span><span class="sub-stat">{f2['offramp_n']} served</span></td>
          <td><span class="badge bg-a">{f2['wald_right_s']:.1f}s / {f2['wald_left_thru_s']:.1f}s</span><span class="sub-stat">100% served</span></td>
          <td><strong>{f2['peak_local_q']}</strong><span class="sub-stat">−87%</span></td>
          <td><strong>{f2['done']:,}</strong><span class="sub-stat">{tput_gain_f2}</span></td>
          <td><strong>{f2['co2_kg_hr']:.0f}</strong><span class="sub-stat">{co2_drop_f2}</span></td>
        </tr>
      </tbody>
    </table>
    </div>

    <h3>Adversarial Policy Evaluation: Option A (Dutch Protected Signal) vs. Option B (Fix F2 Roundabout)</h3>
    <p>Because <strong>~80% of the corridor’s transformation comes from relocating the Mountainview ramp to Kilby Street and Y-splitting the I-87 SB off-ramp</strong>, policymakers should weigh two rigorously tested intersection forms side-by-side:</p>
    <div class="table-wrap">
    <table>
      <thead>
        <tr>
          <th>Policy &amp; Engineering Dimension</th>
          <th>Option A: Dutch-Style Protected 4-Leg Signal</th>
          <th>Option B: Fix F2 4-Leg 2×1 Hybrid Roundabout</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td><strong>Capital Cost</strong></td>
          <td><strong>$1.8M – $3.0M</strong> (~3× lower capital outlay)</td>
          <td>$6.0M – $9.0M (best pursued w/ NYSTA / FHWA grants)</td>
        </tr>
        <tr>
          <td><strong>Traffic Delay &amp; Off-Ramp Flow</strong></td>
          <td>{ds['all_delay_s']:.1f}s avg delay · {ds['offramp_s']:.1f}s off-ramp · {ds['peak_local_q']} peak queued</td>
          <td><strong>{f2['all_delay_s']:.1f}s avg delay (2.7× faster)</strong> · <strong>{f2['offramp_s']:.1f}s off-ramp (9× faster)</strong> · <strong>{f2['peak_local_q']} queued</strong></td>
        </tr>
        <tr>
          <td><strong>Waldron &amp; Mountainview Equity</strong></td>
          <td><strong>13.5s R / 32.4s L-T</strong> (Waldron) · <strong>42.2s</strong> (Mountainview) — 1.6–2× faster</td>
          <td>22.1s R / 61.5s L-T (Waldron) · 68.6s (Mountainview) — 100% served</td>
        </tr>
        <tr>
          <td><strong>Pedestrian, Child &amp; ADA/PROWAG Safety</strong></td>
          <td><strong>100% red-light protected</strong> crossings + LPIs + 4 raised Dutch corner bike islands</td>
          <td>2-lane yield crossings require RRFB/HAWK beacons; lower crossing speed</td>
        </tr>
        <tr>
          <td><strong>Fatal Crash / Speed Calming</strong></td>
          <td>Red-light running / angle crashes remain possible at 35–40+ mph</td>
          <td><strong>Physically enforces ≤25 mph deflection 24/7</strong> (eliminates fatal T-bones)</td>
        </tr>
        <tr>
          <td><strong>Reclaimable NE Land &amp; Preemption</strong></td>
          <td><strong>~2.2 acres reclaimed (+0.5 ac for CLT/park)</strong> · Full Fire/TOR Opticom preemption &amp; US-9W green wave</td>
          <td>~1.7 acres reclaimed · Limited emergency preemption</td>
        </tr>
      </tbody>
    </table>
    </div>

    <figure>
      <img src="{img_dutch_mockup}" alt="Option A Dutch-Style Protected 4-Leg Compact Signal Mockup on Actual 6-inch NYS Aerial"/>
      <figcaption><strong>Option A (Low-Cost / Pedestrian-First Alternative) — Dutch-Style Protected 4-Leg Signal Mockup:</strong> Combines the exact same Kilby ramp relocation, I-87 SB off-ramp Y-split, and Waldron right-turn slip lane with 4 raised Dutch corner refuge islands, set-back green bike lanes, 100% red-light protected zebra crosswalks with Leading Pedestrian Intervals (LPIs), Opticom Fire/Bus preemption, and a larger <strong>~2.2-acre reclaimed NE Gateway Park / CLT pad</strong> at ~3× lower cost ($1.8M–$3.0M).</figcaption>
    </figure>

    <figure>
      <video controls autoplay loop muted playsinline preload="auto">
        <source src="{vid_dutch_vs_rb_mp4}" type="video/mp4"/>
        Your browser does not support embedded MP4 video.
      </video>
      <figcaption><strong>Live Head-to-Head Simulation Video — Option A (Dutch Protected Signal) vs. Option B (Fix F2 Roundabout):</strong> Side-by-side Eclipse SUMO 1.29 peak-hour simulation with identical NYSDOT demand, showing live signal phases (left) vs. continuous 4-leg roundabout + part-time metering flow (right).</figcaption>
    </figure>

    <figure>
      <video controls autoplay loop muted playsinline preload="auto">
        <source src="{vid_sumo_mp4}" type="video/mp4"/>
        Your browser does not support embedded MP4 video.
      </video>
      <figcaption><strong>Live Peak-Hour Microsimulation Video (Baseline vs. Phase 2 Final Fix F2):</strong> Real-time Eclipse SUMO 1.29 vehicle trajectories overlaid directly on actual 6&quot; NYS aerial photography at 7.5× playback speed (red = queued &lt;5 mph, amber = slow 5–18 mph, green = free-flow &gt;18 mph), showing live queue counts, the Waldron NB right-turn slip lane, the Kilby St on-ramp, and live FHWA part-time metering pulses on NY-59 EB.</figcaption>
    </figure>

    <figure>
      <img src="{img_sumo_map}" alt="Geo-Registered Eclipse SUMO Live Vehicle Snapshots on 6-inch Aerial Photo"/>
      <figcaption><strong>SUMO Peak-Hour Live Vehicle Positions (t = 40 min) on Actual 6&quot; Aerial Imagery:</strong> Every simulated car and truck plotted at its exact WGS84 coordinates and speed class (red = stopped &lt;5 mph, amber = congested 5–18 mph, green = free-flow &gt;18 mph).</figcaption>
    </figure>

    <figure>
      <img src="{img_sumo_dash}" alt="4-Panel Eclipse SUMO Quantitative Results Dashboard"/>
      <figcaption><strong>SUMO 1.29 Quantitative Performance Dashboard:</strong> Comparing control delay by movement, minute-by-minute queue growth across the 60-minute peak, total throughput &amp; trapped vehicles, and HBEFA3 CO₂ emissions + hard-braking safety events.</figcaption>
    </figure>
  </section>

  <!-- SECTION 3: HOUSING & CLT -->
  <section class="card">
    <div class="sec-head">
      <h2>2. Community Land Trust (CLT), Social Housing &amp; Cottage Courts</h2>
      <span class="tag">Real-Photo Before &amp; After · ~22.3 Gross Acres</span>
    </div>
    <p>The corridor bounded by Waldron Avenue, I-287, Route 59, and Upper Depew Avenue—currently dominated by surface parking lots, the Fairbridge Inn Express (47 Route 59), Old World Food Market (40 Route 59), and commercial strip pads—lies squarely inside Nyack’s <strong>$200,000 state-funded Uptown Gateway Plan</strong> study area. Rezoning from auto-oriented Corridor Commercial (CC) to a mixed-use <strong>Uptown Gateway / Cottage Court Overlay</strong> unlocks permanent affordability while preserving existing neighborhood anchors.</p>

    <figure>
      <img src="{img_sp2}" alt="Side-by-Side Real NYS 6-inch Aerial Before and After CLT Cottage Court Revitalization"/>
      <figcaption><strong>Real-Imagery Before &amp; After — Route 59 Mixed-Use Frontage &amp; Walkable CLT Cottage Courts:</strong> Left: Actual 6-inch NYS aerial orthophoto of today’s parking-lot-dominated corridor. Right: Pixel-aligned site visualization keeping Old World Food Market, I-287, Waldron Ave, Upper Depew Ave, and all neighboring homes intact while transforming the south frontage into 3-story Hudson Valley mixed-use buildings, two car-free Cottage Court pocket neighborhoods, and a reclaimed gateway park.</figcaption>
    </figure>

    <div class="grid-2">
      <div>
        <h3>Acoustic-Responsive Site Typology</h3>
        <ul>
          <li><strong>Route 59 Frontage (Acoustic Buffer):</strong> 3–4 story mixed-use social housing with active ground-floor retail (retaining Old World Food Market and local small businesses) shielding interior blocks from arterial traffic noise.</li>
          <li><strong>Interior Block &amp; Upper Depew Slope:</strong> <strong>Walkable Cottage Courts</strong> (24–36 detached &amp; duplex 1.5–2 story homes) clustered around car-free bluestone courtyards and community gardens matching Upper Depew’s residential scale.</li>
          <li><strong>Reclaimed Ramp Triangle (~1.7 acres):</strong> Gateway pocket park and stormwater green infrastructure.</li>
        </ul>
      </div>
      <div>
        <h3>Governance &amp; Cross-Subsidy Model</h3>
        <ul>
          <li><strong>Nyack / Rockland CLT + VONHA Partnership:</strong> Partner with the Village of Nyack Housing Authority (managing Waldron Terrace right next door) and a non-profit CLT holding perpetual land title via 99-year renewable ground leases with shared-equity resale caps.</li>
          <li><strong>Mixed-Income Social Housing Mix (~130–185 units):</strong> ~30% deeply affordable (&le;50% AMI), ~40% workforce (60–80% AMI), ~30% moderate/market (100–120% AMI) so rents cross-subsidize operations (Montgomery County / Vienna model).</li>
          <li><strong>State Funding Stack:</strong> NYS HCR Community Land Trust Support Program, 4%/9% LIHTC, Pro-Housing Community priority grants, and NY Forward ($4.5M momentum).</li>
        </ul>
      </div>
    </div>
  </section>

  <!-- SECTION 4: SOUND BARRIERS -->
  <section class="card">
    <div class="sec-head">
      <h2>3. I-87/I-287 Acoustic Sound Barrier Analysis</h2>
      <span class="tag">3,591 LF (0.68 mi) · Real Aerial &amp; USGS NAVD88 Profile</span>
    </div>
    <p>Along the <strong>3,591-foot corridor</strong> bordering Upper Depew Avenue, Lawrence Street, Dickinson Avenue, and Nyack Middle School, I-87/I-287 carries <strong>114,142–119,099 AADT</strong> (rising to 152,040 approaching the Mario M. Cuomo Bridge). USGS elevation profiling reveals that I-287 sits inside a <strong>~42-foot cut (203.1 ft)</strong> below the embankment crest (<strong>246 ft</strong>), while Upper Depew (271 ft), Lawrence St (321 ft), and Dickinson Ave / Nyack Middle School (351 ft) climb +68 to +148 ft above highway grade.</p>

    <figure>
      <img src="{img_sp3}" alt="Acoustic Barrier Alignment and Noise Reduction Shadow on Actual 6-inch NYS Aerial Photo"/>
      <figcaption><strong>Real-Imagery Site Plan 3 — 3,591 LF Cut-Crest Acoustic Barrier &amp; Noise Reduction Contours (NYS 6&quot; Orthoimagery):</strong> Continuous 18 ft absorptive barrier aligned along the real I-287 southwest embankment crest past Upper Depew Ave, the South Highland Ave bridge, and Nyack Middle School—delivering −10 to −14.5 dBA insertion loss (&gt;50% reduction in perceived loudness) across the entire residential hillside.</figcaption>
    </figure>

    <div class="callout crimson">
      <strong>Why Cut-Crest Placement + Type I Bundling Is Essential:</strong> A standard 18 ft wall placed down on the highway shoulder (203.5 ft) barely clears heavy truck exhausts (+0.2 to +1.6 ft line-of-sight), yielding only −4.8 to −5.4 dBA. Mounting an <strong>18 ft absorptive precast wall at the cut-slope crest (246 ft)</strong> clears line-of-sight by +28 to +32 ft for −10.0 to −14.5 dBA relief (est. $5.0M–$7.1M, plus ~3 dBA extra with Open-Graded Friction Course quiet resurfacing), legally unlocked via FHWA Type I by bundling with the Exit 11 ramp relocation.
    </div>
  </section>

  <!-- SECTION 5: PHASED ROADMAP -->
  <section class="card">
    <div class="sec-head">
      <h2>4. Phased Implementation Roadmap &amp; Funding Strategy</h2>
      <span class="tag">Action Plan for Village Trustees</span>
    </div>
    <div class="table-wrap">
    <table>
      <thead>
        <tr>
          <th>Phase &amp; Horizon</th>
          <th>Key Actions</th>
          <th>Lead Agencies</th>
          <th>Primary Funding Sources</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td><strong>Phase 0 (Months 0–9)</strong><br/>Zoning &amp; Validation</td>
          <td>Embed CLT + Cottage Court Overlay into BFJ Uptown Gateway zoning; refine SUMO microsim with field turning counts &amp; acoustic baseline monitoring; align Village of Nyack &amp; Town of Orangetown border standards.</td>
          <td>Village of Nyack, BFJ Planning, Orangetown</td>
          <td>Existing $200k NYS HTFC Grant, NYMTC UPWP</td>
        </tr>
        <tr>
          <td><strong>Phase 1 (Years 1–3)</strong><br/>Interchange &amp; Type I Wall</td>
          <td>Submit NYSTA/NYSDOT Interchange Modification Report (IMR) bundling Mountainview ramp removal + Kilby right-diverge ramp + <strong>Type I</strong> cut-crest sound barrier; re-time Waldron/NY-59 actuated signal.</td>
          <td>NYSTA, NYSDOT, Rockland County</td>
          <td>USDOT Reconnecting Communities Pilot, NYSTA Capital, STBG/CMAQ</td>
        </tr>
        <tr>
          <td><strong>Phase 2 (Years 2–5)</strong><br/>Gateway Roundabout &amp; CLT</td>
          <td>Construct 2×1 Hybrid Gateway Roundabout on reclaimed ramp ROW with RRFB crosswalks; launch Phase 1 CLT Cottage Courts &amp; mixed-use social housing via VONHA/CLT partnership on catalytic parcels.</td>
          <td>Village of Nyack, VONHA, Rockland/Nyack CLT, NYSDOT</td>
          <td>NYS HCR CLT Support &amp; LIHTC, Pro-Housing Capital, NY Forward</td>
        </tr>
      </tbody>
    </table>
    </div>
  </section>
</main>

<footer>
  Village of Nyack Uptown Gateway Revitalization Concept Brief · Visual system adapted from official nyack.gov branding (#003A70, #0367A6, #4B7D43, #E7A632, #BFAB93) · Imagery: NYS GIS 6-inch Orthoimagery · Simulation: Eclipse SUMO 1.29 + NYSDOT Open Data (6amx-2pbv) + USGS 3DEP/EPQS.
</footer>
</body>
</html>
"""
    brief_path = PLAN_DIR / "nyack_uptown_gateway_policy_brief.html"
    brief_path.write_text(standalone, encoding="utf-8")
    print(f"Updated standalone brief: {brief_path} ({brief_path.stat().st_size/1024:.0f} KB)")

    # Build crisp inline visual showcase for T3 chat (real-imagery site plans + live SUMO visuals, <= 1980px height)
    inline_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1.0"/>
<title>Nyack Real-Imagery Site Plans &amp; Eclipse SUMO 1.29 Microsimulation Results</title>
<style>
  * {{ box-sizing: border-box; }}
  html, body {{
    margin: 0;
    padding: 0;
    font-family: var(--font-sans, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif);
    color: var(--foreground);
  }}
  .stack {{
    display: flex;
    flex-direction: column;
    gap: 12px;
    width: 100%;
  }}
  .box {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: var(--radius, 10px);
    padding: 14px 16px;
  }}
  .hdr {{
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    gap: 8px;
    margin-bottom: 10px;
    border-bottom: 1px solid var(--border);
    padding-bottom: 7px;
  }}
  .hdr h2 {{
    font-family: Georgia, "Times New Roman", serif;
    font-size: 15px;
    margin: 0;
    color: var(--foreground);
  }}
  .hdr span {{
    font-size: 10.5px;
    color: var(--muted-foreground);
    font-weight: 600;
  }}
  .kpi-4 {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 8px;
    margin-bottom: 10px;
  }}
  .k {{
    background: var(--secondary);
    border: 1px solid var(--border);
    border-top: 3px solid #0367A6;
    border-radius: 7px;
    padding: 8px 10px;
  }}
  .k.g {{ border-top-color: #4B7D43; }}
  .k.y {{ border-top-color: #E7A632; }}
  .k.r {{ border-top-color: #9E0909; }}
  .k .l {{ font-size: 9.8px; text-transform: uppercase; letter-spacing: 0.04em; color: var(--muted-foreground); font-weight: 700; }}
  .k .v {{ font-family: Georgia, serif; font-size: 17px; font-weight: 700; margin: 2px 0; }}
  .k .s {{ font-size: 10px; color: var(--muted-foreground); line-height: 1.25; }}
  .img-full {{
    width: 100%;
    height: auto;
    border-radius: 7px;
    border: 1px solid var(--border);
    display: block;
  }}
  .grid-2 {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 10px;
  }}
  .cap {{
    font-size: 11px;
    color: var(--muted-foreground);
    margin-top: 6px;
    line-height: 1.35;
  }}
  .cap strong {{ color: var(--foreground); }}
  @media (max-width: 600px) {{
    .kpi-4 {{ grid-template-columns: repeat(2, 1fr); }}
    .grid-2 {{ grid-template-columns: 1fr; }}
  }}
</style>
</head>
<body>
<div class="stack">
  <!-- 1. UPGRADED PHASE 2 FINAL (FIX F2) MOCKUP -->
  <div class="box">
    <div class="hdr">
      <h2>Phase 2 Final Recommended (Fix F2): 4-Leg 2×1 Roundabout + Off-Ramp &amp; Waldron Slip Bypasses + Metering</h2>
      <span>155 ft ICD · Zoomed NYS 6&quot; Aerial Ortho</span>
    </div>
    <div class="kpi-4">
      <div class="k g">
        <div class="l">Corridor Delay</div>
        <div class="v">{f2['all_delay_s']:.1f}s ({delay_drop_f2})</div>
        <div class="s">Down from {b['groups']['all_corridor']['avg_delay_s']:.1f}s baseline</div>
      </div>
      <div class="k g">
        <div class="l">Waldron NB (100%)</div>
        <div class="v">{f2['wald_right_s']:.1f}s / {f2['wald_left_thru_s']:.1f}s</div>
        <div class="s">Right slip &amp; metered L/T (from 554s)</div>
      </div>
      <div class="k">
        <div class="l">I-87 SB Off-Ramp</div>
        <div class="v">{f2['offramp_s']:.1f}s ({off_drop_f2})</div>
        <div class="s">All {f2['offramp_n']}/517 served (zero spillback)</div>
      </div>
      <div class="k y">
        <div class="l">Throughput &amp; CO₂</div>
        <div class="v">{f2['done']:,}/hr ({tput_gain_f2})</div>
        <div class="s">Peak queue {f2['peak_local_q']} veh · CO₂ {co2_drop_f2}</div>
      </div>
    </div>
    <img class="img-full" src="{VIZ_DIR / 'phase2_2x1_roundabout_mockup.png'}" alt="Phase 2 Final Fix F2 Roundabout Aerial Engineering Mockup"/>
    <div class="cap"><strong>Upgraded To-Scale Mockup on Real Nyack Intersection:</strong> Shifted ~10 ft NE into reclaimed ramp ROW to open a ~38 ft SE pocket for the Waldron NB channelized right-turn slip lane (with pork-chop refuge island &amp; raised crosswalk), paired with a Waldron inductive queue loop linked to an FHWA part-time metering signal on NY-59 EB, the I-87 SB off-ramp Y-split bypass, brick truck apron, RRFB crosswalks, green bike ring, and ~1.7-ac Gateway Park.</div>
  </div>
</div>
</body>
</html>
"""
    inline_path = PLAN_DIR / "inline_phase2_f2_mockup.html"
    inline_path.write_text(inline_html, encoding="utf-8")
    print(f"Updated inline showcase: {inline_path}")


if __name__ == "__main__":
    main()
