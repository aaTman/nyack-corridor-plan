"""Archive the detailed technical brief as advanced.html and generate a crisp, plain-English policymaker edition as index.html."""
import base64
import pathlib
import shutil

PLAN_DIR = pathlib.Path(__file__).resolve().parent
WEB_DIR = PLAN_DIR / "web"
VIZ_DIR = PLAN_DIR / "visuals"


def b64_png(p: pathlib.Path) -> str:
    return "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode()


def b64_mp4(p: pathlib.Path) -> str:
    return "data:video/mp4;base64," + base64.b64encode(p.read_bytes()).decode()


def render_simple_html(asset_fn, video_fn, include_adv_link: bool = True) -> str:
    img_rb = asset_fn(VIZ_DIR / "phase2_2x1_roundabout_mockup.png")
    img_dutch = asset_fn(VIZ_DIR / "dutch_protected_signal_mockup.png")
    img_sp1 = asset_fn(VIZ_DIR / "siteplan_1_roundabout_real_aerial.png")
    img_clt = asset_fn(VIZ_DIR / "siteplan_2_clt_before_after.png")
    img_wall = asset_fn(VIZ_DIR / "siteplan_3_noise_barrier_real_aerial.png")
    img_kilby_9w = asset_fn(VIZ_DIR / "kilby_and_9w_corridor_detail.png")
    vid_base_rb = video_fn(VIZ_DIR / "nyack_sumo_rush_hour.mp4")
    vid_a_vs_b = video_fn(VIZ_DIR / "nyack_sumo_dutch_vs_roundabout.mp4")

    sim_embed = (
        """    <div class="sim-card">
      <div class="sim-card-head">
        <div>
          <h3 style="margin:0 0 4px;">Explore the Live Interactive Traffic Simulation Map</h3>
          <p style="margin:0;font-size:14px;color:var(--muted);">Click a highway ramp plan below to load it in the map, then switch <strong>AM / PM Rush Hour</strong> (top-right of the map) or <strong>Intersections</strong> independently—all running on the exact same <code>--seed 42</code> traffic stream.</p>
        </div>
        <a href="sim.html" target="_blank" rel="noopener" class="sim-full-btn">Open Full-Screen Map &nearr;</a>
      </div>
      <div class="sim-picker">
        <a href="sim.html?embed=1&amp;scen=corridor_3rb&amp;view=overview" target="simFrame" class="sim-opt opt-kilby">
          <div class="sim-opt-top"><span class="sim-opt-name">Kilby + Exit 11</span><span class="sim-opt-stat">48s AM · 78s PM</span></div>
          <div class="sim-opt-desc">Kilby right-diverge ON-ramp + 5-leg Exit 11 roundabout</div>
        </a>
        <a href="sim.html?embed=1&amp;scen=wbwy_3rb&amp;view=wbwy" target="simFrame" class="sim-opt opt-wbwy">
          <div class="sim-opt-top"><span class="sim-opt-name">NYSTA West Broadway</span><span class="sim-opt-stat">147s AM · 185s PM</span></div>
          <div class="sim-opt-desc">Both ramps moved to West Broadway (no Kilby ramp)</div>
        </a>
        <a href="sim.html?embed=1&amp;scen=hybrid_3rb&amp;view=overview" target="simFrame" class="sim-opt opt-hybrid">
          <div class="sim-opt-top"><span class="sim-opt-name">Hybrid ★</span><span class="sim-opt-stat">34–43s AM · 86s PM</span></div>
          <div class="sim-opt-desc">Kilby ON-ramp + West Broadway OFF-ramp (4-leg Waldron)</div>
        </a>
      </div>
      <div style="border:2px solid #003A70;border-radius:10px;overflow:hidden;background:#0b131e;">
        <iframe name="simFrame" src="sim.html?embed=1" title="Interactive Nyack Route 59 and US-9W SUMO Traffic Simulation" style="width:100%;height:600px;border:0;display:block;" loading="lazy"></iframe>
      </div>
    </div>"""
        if include_adv_link
        else ""
    )

    adv_banner = (
        '<div class="adv-link">Want full traffic counts, all 8 simulation runs, or the open-source Eclipse SUMO model? '
        '<a href="advanced.html">View the Technical Edition &rarr;</a> &nbsp;&middot;&nbsp; '
        '<a href="https://github.com/aaTman/nyack-corridor-plan" target="_blank" rel="noopener">Open-Source Code &amp; Data on GitHub &nearr;</a></div>'
        if include_adv_link
        else ""
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1.0"/>
<title>Reimagining Nyack’s Route 59 Gateway — Policy Brief</title>
<link rel="stylesheet" href="https://use.typekit.net/hsy6fny.css"/>
<style>
  :root {{
    --nyack-navy: #003A70;
    --nyack-deep: #033859;
    --nyack-slate: #264653;
    --nyack-blue: #0367A6;
    --nyack-green: #4B7D43;
    --nyack-gold: #E7A632;
    --nyack-cream: #f8f6f2;
    --nyack-crimson: #9E0909;
    --ink: #1a202c;
    --muted: #525d68;
    --border: #dde3e8;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    background: var(--nyack-cream);
    color: var(--ink);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    line-height: 1.65;
    font-size: 16px;
  }}
  h1, h2, h3 {{ font-family: "ivypresto-headline", Georgia, "Times New Roman", serif; }}
  header {{
    background: linear-gradient(135deg, var(--nyack-navy) 0%, var(--nyack-deep) 55%, var(--nyack-slate) 100%);
    color: #fff;
    border-bottom: 6px solid var(--nyack-gold);
    padding: 24px 24px 58px;
  }}
  .container {{ max-width: 960px; margin: 0 auto; }}
  .header-actions {{
    display: flex;
    justify-content: flex-end;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
    margin-bottom: 20px;
  }}
  .hdr-btn {{
    display: inline-flex;
    align-items: center;
    gap: 7px;
    padding: 8px 14px;
    border-radius: 8px;
    font-size: 13px;
    font-weight: 700;
    text-decoration: none;
    transition: transform 0.12s, box-shadow 0.12s, background 0.12s;
    box-shadow: 0 2px 8px rgba(0,0,0,0.22);
    white-space: nowrap;
  }}
  .hdr-btn:hover {{ transform: translateY(-1px); box-shadow: 0 4px 12px rgba(0,0,0,0.3); }}
  .hdr-btn.plan {{ background: var(--nyack-gold); color: #0a1624; }}
  .hdr-btn.plan:hover {{ background: #f2b749; }}
  .hdr-btn.gh {{ background: #fff; color: var(--nyack-navy); }}
  .hdr-btn.gh:hover {{ background: #eaf3fa; }}
  .hdr-btn svg {{ width: 16px; height: 16px; fill: currentColor; flex-shrink: 0; }}
  header p.lead a {{ color: #f6ca6b; text-decoration: underline; text-underline-offset: 3px; font-weight: 600; }}
  header p.lead a:hover {{ color: #fff; }}
  header h1 {{
    font-size: 38px;
    line-height: 1.15;
    margin: 0 0 12px;
    font-weight: 700;
  }}
  header p.lead {{
    font-size: 17px;
    color: #dcebf7;
    max-width: 760px;
    margin: 0;
  }}
  main {{ padding: 30px 24px 56px; }}
  .kpi-row {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 14px;
    margin-top: -56px;
    margin-bottom: 26px;
  }}
  .kpi {{
    background: #fff;
    border-radius: 10px;
    padding: 16px 18px;
    box-shadow: 0 6px 20px rgba(0,58,112,0.10);
    border-top: 4px solid var(--nyack-blue);
  }}
  .kpi.green {{ border-top-color: var(--nyack-green); }}
  .kpi.gold {{ border-top-color: var(--nyack-gold); }}
  .kpi.crimson {{ border-top-color: var(--nyack-crimson); }}
  .kpi .lbl {{ font-size: 11px; text-transform: uppercase; letter-spacing: 0.06em; color: var(--muted); font-weight: 700; }}
  .kpi .val {{ font-family: "ivypresto-headline", Georgia, serif; font-size: 25px; font-weight: 700; color: var(--nyack-navy); margin: 4px 0; }}
  .kpi .sub {{ font-size: 12.5px; color: var(--muted); line-height: 1.35; }}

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
    align-items: baseline;
    border-bottom: 2px solid var(--nyack-cream);
    padding-bottom: 10px;
    margin-bottom: 16px;
    gap: 12px;
    flex-wrap: wrap;
  }}
  .sec-head h2 {{ margin: 0; font-size: 26px; color: var(--nyack-navy); }}
  h3 {{ color: var(--nyack-navy); font-size: 19px; margin: 22px 0 8px; }}
  p {{ margin: 0 0 14px; }}
  ul {{ margin: 8px 0 16px; padding-left: 20px; }}
  li {{ margin-bottom: 7px; }}

  .callout {{
    background: #f4f8fb;
    border-left: 4px solid var(--nyack-blue);
    padding: 15px 18px;
    border-radius: 0 8px 8px 0;
    margin: 16px 0;
    font-size: 15px;
  }}
  .callout.green {{ background: #f2f8f3; border-left-color: var(--nyack-green); }}
  .callout.gold {{ background: #fdf8ee; border-left-color: var(--nyack-gold); }}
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
    font-size: 13.5px;
    color: var(--muted);
    line-height: 1.45;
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
    font-size: 14px;
  }}
  th, td {{
    padding: 10px 12px;
    border-bottom: 1px solid var(--border);
    text-align: left;
    vertical-align: top;
  }}
  tr:last-child td {{ border-bottom: none; }}
  th {{
    background: var(--nyack-navy);
    color: #fff;
    font-size: 12px;
    text-transform: uppercase;
    letter-spacing: 0.04em;
  }}
  tr:nth-child(even) td {{ background: #fafbfd; }}
  .badge {{
    display: inline-block;
    padding: 2px 8px;
    border-radius: 4px;
    font-size: 11.5px;
    font-weight: 700;
    color: #fff;
    white-space: nowrap;
  }}
  .bg-f {{ background: var(--nyack-crimson); }}
  .bg-b {{ background: var(--nyack-blue); }}
  .bg-a {{ background: var(--nyack-green); }}

  .grid-2 {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 20px;
    margin-top: 8px;
  }}
  .pill-box {{
    background: var(--nyack-cream);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 16px 18px;
  }}
  .pill-box h3 {{ margin-top: 0; font-size: 17px; }}

  .adv-link {{
    background: #eef4fa;
    border: 1px solid #c9dceb;
    border-radius: 10px;
    padding: 14px 18px;
    text-align: center;
    font-size: 14.5px;
    color: var(--nyack-navy);
    margin-top: 8px;
  }}
  .adv-link a {{
    color: var(--nyack-blue);
    font-weight: 700;
    text-decoration: none;
  }}
  .adv-link a:hover {{ text-decoration: underline; }}

  .sim-card {{
    background: #f4f7fb;
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 16px;
    margin: 20px 0;
  }}
  .sim-card-head {{
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 12px;
    flex-wrap: wrap;
    margin-bottom: 12px;
  }}
  .sim-full-btn {{
    background: var(--nyack-navy);
    color: #fff;
    padding: 8px 14px;
    border-radius: 7px;
    font-size: 13px;
    font-weight: 700;
    text-decoration: none;
    white-space: nowrap;
  }}
  .sim-full-btn:hover {{ background: var(--nyack-blue); }}
  .sim-picker {{
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 10px;
    margin-bottom: 12px;
  }}
  .sim-opt {{
    display: block;
    background: #fff;
    border: 1px solid var(--border);
    border-top: 3px solid var(--nyack-blue);
    border-radius: 8px;
    padding: 10px 12px;
    text-decoration: none;
    color: var(--ink);
    transition: transform 0.12s, box-shadow 0.12s;
  }}
  .sim-opt:hover {{ transform: translateY(-1px); box-shadow: 0 4px 12px rgba(0,58,112,0.12); }}
  .sim-opt.opt-wbwy {{ border-top-color: #7c3aed; }}
  .sim-opt.opt-hybrid {{ border-top-color: #15803d; }}
  .sim-opt-top {{ display: flex; justify-content: space-between; align-items: baseline; gap: 6px; margin-bottom: 3px; }}
  .sim-opt-name {{ font-weight: 700; font-size: 13.5px; color: var(--nyack-navy); }}
  .sim-opt.opt-wbwy .sim-opt-name {{ color: #6d28d9; }}
  .sim-opt.opt-hybrid .sim-opt-name {{ color: #15803d; }}
  .sim-opt-stat {{ font-size: 11px; font-weight: 700; color: var(--muted); white-space: nowrap; }}
  .sim-opt-desc {{ font-size: 12px; color: var(--muted); line-height: 1.35; }}

  footer {{
    background: var(--nyack-deep);
    color: #c8dceb;
    padding: 22px;
    font-size: 13px;
    text-align: center;
  }}
  footer a {{ color: #e9c46a; }}
  @media (max-width: 720px) {{
    .kpi-row {{ grid-template-columns: repeat(2, 1fr); margin-top: 0; }}
    .grid-2, .sim-picker {{ grid-template-columns: 1fr; }}
    header h1 {{ font-size: 28px; }}
    section.card {{ padding: 20px 18px; }}
  }}
</style>
</head>
<body>
<header>
  <div class="container">
    <div class="header-actions">
      <a class="hdr-btn plan" href="https://nyackuptowngateway-pea-dpc.hub.arcgis.com/" target="_blank" rel="noopener">Official Uptown Gateway Plan &nearr;</a>
      <a class="hdr-btn gh" href="https://github.com/aaTman/nyack-corridor-plan" target="_blank" rel="noopener"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0016 8c0-4.42-3.58-8-8-8z"/></svg>GitHub Repo &amp; SUMO Model &nearr;</a>
    </div>
    <h1>A Safer, Quieter, More Walkable Route 59 Gateway for Nyack</h1>
    <p class="lead">A practical plan to remove a dangerous highway left turn, build permanently affordable neighborhood homes, and shield hillside streets from Thruway noise—designed to fit directly into <a href="https://nyackuptowngateway-pea-dpc.hub.arcgis.com/" target="_blank" rel="noopener">Nyack’s official Uptown Gateway planning effort</a>.</p>
  </div>
</header>

<main class="container">
  <div class="kpi-row">
    <div class="kpi">
      <div class="lbl">Safer Highway Access</div>
      <div class="val">7,084 cars/day</div>
      <div class="sub">Moved off a dangerous left turn onto a simple right-hand ramp</div>
    </div>
    <div class="kpi green">
      <div class="lbl">Less Traffic &amp; Smog</div>
      <div class="val">Up to 96% less wait</div>
      <div class="sub">3-roundabout corridor cuts AM wait 94–96% &amp; PM wait 87–88%; emissions fall up to 45%</div>
    </div>
    <div class="kpi gold">
      <div class="lbl">New Village Homes</div>
      <div class="val">130–185 homes</div>
      <div class="sub">Walkable cottage courts &amp; mixed-use rentals kept affordable for good</div>
    </div>
    <div class="kpi crimson">
      <div class="lbl">Quieter Hillside</div>
      <div class="val">Half as loud</div>
      <div class="sub">A hillside sound wall protects Upper Depew, Lawrence, Dickinson &amp; the Middle School</div>
    </div>
  </div>

  <!-- BIG IDEA -->
  <section class="card">
    <div class="sec-head">
      <h2>The Big Idea: Fix Three Problems Together</h2>
    </div>
    <p>Right now, entering Nyack from the west along <strong>Route 59 near Exit 11</strong> feels like a highway strip, not a Hudson River village. Every day, more than <strong>7,000 drivers cut left across Route 59</strong> to reach the Thruway ramp at Mountainview Avenue, backing up traffic and risking serious crashes. Meanwhile, sprawling parking lots sit underused along Route 59, and <strong>115,000+ daily Thruway vehicles</strong> roar up the hillside into residential streets and Nyack Middle School.</p>
    <div class="callout crimson">
      <strong>Verified Safety Record (Federal FARS &amp; NYS DMV Data):</strong> Between 2010 and 2024, <strong>2 pedestrians were killed</strong> right at the Exit 11 / Mountainview stretch of Route 59 (Nov 2015 near McDonald’s and Feb 2018 directly under the Thruway overpass), with <strong>4 fatalities</strong> along the wider Central Nyack–downtown corridor and <strong>17 fatalities across Rockland County’s Route 59</strong>—<strong>71% of whom were people walking or biking</strong>. In the Village of Nyack alone, State crash data logged <strong>147 injury crashes</strong> in just four years (2021–2024), including <strong>35 crashes involving pedestrians or cyclists</strong>. This documented record strengthens eligibility for federal <em>Safe Streets (SS4A)</em> and <em>Highway Safety (HSIP)</em> grants.
    </div>
    <div class="callout green">
      <strong>Why bundling these three changes unlocks state &amp; federal funding:</strong> Standalone highway sound walls almost never get funded by the State. However, when a sound wall is built as part of a physical highway ramp improvement, federal rules <em>require</em> the State to study and fund noise barriers—allowing Nyack to fix traffic, quiet the hillside, and reclaim nearly 2 acres of prime gateway land in one coordinated project.
    </div>
  </section>

  <!-- 1. TRAFFIC -->
  <section class="card">
    <div class="sec-head">
      <h2>1. Fix the Ramp &amp; Reclaim the Gateway Intersection</h2>
    </div>
    <p><strong>First, move the I-287 Eastbound on-ramp:</strong> Close the curving ramp at Mountainview Avenue and open a simple, right-hand exit ramp off Route 59 East near Kilby Street that runs gently alongside the Thruway. Drivers heading to the Mario M. Cuomo Bridge no longer have to cross oncoming traffic—and the old ramp becomes a ~2-acre green gateway park next to Old World Food Market. (Downtown Nyack drivers already reach the bridge via Route 9W at Exit 10.)</p>
    <p><strong>Second, untangle the off-ramp &amp; Old Mountainview Avenue:</strong> Split the 2-lane I-87 Southbound off-ramp just north of Route 59: the right lane peels smoothly onto Route 59 Westbound via a dedicated <strong>390-foot merge lane</strong> without waiting, while the left lane enters its own dedicated northwest roundabout leg—completely separate from 1-lane Old Mountainview Avenue.</p>
    <p><strong>Third, build dedicated bus pull-out lanes with egress tapers:</strong> Every Route 59 bus stop along the corridor—including the Hudson Link, TOR, and Coach USA stops near Waldron Avenue and Old World Food Market—gets a <strong>recessed setback bay with a dedicated merge-out lane for egress</strong>. Buses pull completely out of moving traffic while riders board, then accelerate and re-enter smoothly without blocking through lanes, trapping right-turn traffic, or backing up the gateway intersection.</p>

    <figure>
      <img src="{img_sp1}" alt="Overview of the ramp relocation and gateway redesign on a real aerial photo of Nyack"/>
      <figcaption><strong>Corridor Overview:</strong> Remove the dangerous left-turn ramp at Mountainview (red), turn the reclaimed land into a green Gateway Park (green), and open a smooth right-hand highway ramp near Kilby Street (blue).</figcaption>
    </figure>

    <h3>Two Great Choices for the Route 59 &amp; Waldron Intersection</h3>
    <p>Once the highway ramps are fixed, Nyack has two proven options for the Route 59 &amp; Waldron Avenue gateway. Both were tested in our full-corridor Eclipse SUMO 1.29 rush-hour simulation (morning 8:30 AM and evening 5:30 PM peaks) using official NYSDOT traffic counts, realistic 25–32 mph village speeds, and heavy two-way Thruway traffic. Both include a dedicated right-turn slip lane for Waldron Avenue neighbors heading east toward downtown or the new Kilby highway ramp.</p>

    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>What Matters Most</th>
            <th>Today (No Change)</th>
            <th>Option A: Protected Signal<br/><em>(Lower Cost · Pedestrian First)</em></th>
            <th>Option B: Modern Roundabout<br/><em>(Fastest Flow · Scales to US-9W)</em></th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><strong>Estimated Cost</strong></td>
            <td>$0</td>
            <td><strong>$1.8M – $3.0M</strong> (~3× cheaper)</td>
            <td>$6.0M – $9.0M (target state/federal grants)</td>
          </tr>
          <tr>
            <td><strong>Full-Corridor Rush-Hour Wait<br/><em>(AM / PM)</em></strong></td>
            <td><span class="badge bg-f">13.8 min / 10.7 min</span><br/><em>(827s / 640s)</em></td>
            <td><span class="badge bg-b">1.8 min / 5.1 min</span><br/><em>(−87% AM / −52% PM w/ 9W signals)</em></td>
            <td><span class="badge bg-b">4.0 min / 5.2 min</span> w/ 9W signals<br/><span class="badge bg-a">48s AM (−94%) / 78s PM (−88%)</span> w/ 9W roundabouts</td>
          </tr>
          <tr>
            <td><strong>I-87 SB Off-Ramp Wait<br/><em>(AM / PM)</em></strong></td>
            <td>21.6 min / 10.3 min</td>
            <td>3.7 min / 9.4 min</td>
            <td><strong>51 sec AM / 2.6 min PM</strong> (390-ft WB slip + dedicated NW leg)</td>
          </tr>
          <tr>
            <td><strong>Exiting Waldron Ave<br/><em>(AM / PM)</em></strong></td>
            <td>Gridlocked (&gt;45 min)</td>
            <td><strong>44s AM / 122s PM</strong> (guaranteed green light)</td>
            <td><strong>65s AM / 44s PM</strong> (drops to <strong>50s / 22s</strong> w/ 3-roundabout corridor)</td>
          </tr>
          <tr>
            <td><strong>Peak Cars Queued<br/><em>(AM / PM)</em></strong></td>
            <td>230 / 222 cars</td>
            <td>102 / 280 cars</td>
            <td><strong>114 / 128 cars</strong> (drops to <strong>34 cars PM</strong> w/ 3-roundabout corridor)</td>
          </tr>
          <tr>
            <td><strong>Walking &amp; Biking Safety</strong></td>
            <td>Unsafe, wide crossings</td>
            <td><strong>100% red-light walk signals</strong> + protected corner islands</td>
            <td>Slows all cars to &le;25 mph + flashing crosswalk beacons</td>
          </tr>
          <tr>
            <td><strong>Extra Land &amp; Fire Trucks</strong></td>
            <td>None</td>
            <td><strong>~2.2 acres reclaimed</strong> · Fire/bus green-light override</td>
            <td>~1.7 acres reclaimed · Eliminates high-speed T-bone crashes</td>
          </tr>
        </tbody>
      </table>
    </div>

    <figure>
      <video controls autoplay loop muted playsinline preload="auto">
        <source src="{vid_base_rb}" type="video/mp4"/>
      </video>
      <figcaption><strong>Watch AM Rush Hour Transform (Today vs. Option B Roundabout):</strong> Red dots are stopped cars; green dots are moving freely. Moving the on-ramp to Kilby Street and installing a uniform 2-lane Exit 11 roundabout—with a dedicated 390-ft westbound off-ramp slip lane, separate 1-lane Old Mountainview leg, Waldron right-turn slip, and brief peak-only metering pulses on Route 59 EB &amp; WB—clears long backups across the gateway.</figcaption>
    </figure>

    <figure>
      <video controls autoplay loop muted playsinline preload="auto">
        <source src="{vid_a_vs_b}" type="video/mp4"/>
      </video>
      <figcaption><strong>Watch Option A (Protected Signal) vs. Option B (Modern Roundabout) Side-by-Side:</strong> Same morning rush-hour demand on both sides. Option A gives Waldron neighbors guaranteed green lights and red-light crosswalks at roughly one-third the cost; Option B clears the I-87 off-ramp 4× faster (51s vs. 223s) and pairs seamlessly with roundabouts along US-9W.</figcaption>
    </figure>

    <div class="grid-2">
      <figure style="margin:0;">
        <img src="{img_dutch}" alt="Plan view of Option A Dutch-style protected signal"/>
        <figcaption><strong>Option A — Protected Signal ($1.8M–$3M):</strong> Compact 4-way intersection with corner bike islands, guaranteed walk signals, and a larger 2.2-acre Gateway Park.</figcaption>
      </figure>
      <figure style="margin:0;">
        <img src="{img_rb}" alt="Plan view of Option B modern uniform 2-lane roundabout"/>
        <figcaption><strong>Option B — Modern Roundabout ($6M–$9M):</strong> Uniform 2-lane spiral roundabout (~157 ft across) with balanced 2-lane Route 59 entries, a 390-ft WB off-ramp merge lane, a separate 1-lane Old Mountainview leg, a Waldron right-turn slip, and brief peak-only EB/WB metering pauses.</figcaption>
      </figure>
    </div>

    <div class="callout gold">
      <strong>Smart Phasing Strategy:</strong> Build <strong>Option A (Protected Signal)</strong> first alongside the ramp relocation if local budgets are tight, or pursue <strong>Option B (Roundabout)</strong> if New York State and federal safety grants cover the full build. Either way, moving the ramp delivers the biggest win.
    </div>

    {sim_embed}

    <h3>Closer Look: The Kilby Street On-Ramp &amp; Extending Roundabouts to US-9W (AM &amp; PM Peaks)</h3>
    <p><strong>How the Kilby Street Thruway On-Ramp works:</strong> Just west of the Route 59 bridge over I-287, eastbound drivers peel gently right along the existing <strong>Kilby Street right-of-way</strong>—moving <strong>620–625 rush-hour vehicles/hour in the morning (442–443/hr in the evening)</strong> onto I-287 Eastbound at an average speed of <strong>35.4–37.4 mph</strong> in our simulation. Because Route 59 sits slightly above the Thruway (~210 ft vs. ~195 ft down toward US-9W), the ramp descends smoothly at a gentle downhill grade into a <strong>450–500 ft parallel acceleration lane</strong> along I-287 EB with <strong>zero residential homes acquired</strong>, tucked cleanly behind a retaining wall and the Upper Depew sound barrier.</p>
    <p><strong>Secondary Goal — A Signal-Free Roundabout Corridor to US-9W (like Route 9 in Westchester):</strong> Roundabouts perform best when traffic is not stopped again at adjacent traffic signals. We simulated both <strong>AM Morning Peak (8:30 AM)</strong> and <strong>PM Evening Peak (5:30 PM)</strong> with realistic heavy two-way I-87/I-287 Thruway traffic (11% heavy trucks, 6,200–6,800 vph peak direction) and 25–32 mph village speeds—verified for continuous 2-lane circulation (zero stops inside any roundabout ring) and zero residential cut-through traffic on Upper Depew Avenue. Converting all three intersections into a coordinated <strong>3-Roundabout Corridor</strong> slashes rush-hour wait time by <strong>94% in the morning (827s &rarr; 48s)</strong> and <strong>88% in the heavier evening rush (640s &rarr; 78s)</strong>, cuts evening peak corridor queues by <strong>85% (from 222 cars down to just 34)</strong> while lowering morning queues from <strong>230 to 175</strong>, serves up to <strong>4,340 local vehicles/hour (+50–67%)</strong>, and shifts each compact uniform 2-lane circle 10–13 ft into open corner aprons so <strong>neither the new SE mixed-use building at 59/9W nor historic corner homes at High/9W are touched</strong>.</p>

    <figure>
      <img src="{img_kilby_9w}" alt="Zoomed satellite engineering views of the Kilby Street Thruway on-ramp and compact roundabouts at Route 59 and High Avenue along US-9W"/>
      <figcaption><strong>Left:</strong> Live simulated cars (highlighted in cyan) peeling right off Route 59 EB onto the Kilby Street on-ramp and merging smoothly onto I-287 EB. <strong>Right:</strong> Compact uniform 2-lane roundabouts at Route 59 &amp; US-9W (~125 ft shifted ~13 ft NW) and High Avenue &amp; US-9W (~105 ft shifted ~10 ft SW), clearing every corner building with zero circulating ring stops.</figcaption>
    </figure>

    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Full Corridor Scenario (Exit 11 + 59/9W + High/9W)</th>
            <th>AM Peak Wait<br/><em>(8:30 AM)</em></th>
            <th>PM Peak Wait<br/><em>(5:30 PM)</em></th>
            <th>Peak Queued<br/><em>(AM / PM)</em></th>
            <th>Kilby On-Ramp<br/><em>(AM / PM)</em></th>
            <th>Served / Hr<br/><em>(AM / PM)</em></th>
            <th>Corridor CO₂<br/><em>(AM / PM)</em></th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><strong>Today (3 Traffic Signals + Mtnview Ramp)</strong></td>
            <td><span class="badge bg-f">827s</span></td>
            <td><span class="badge bg-f">640s</span></td>
            <td>230 / 222</td>
            <td>None</td>
            <td>2,187 / 2,894</td>
            <td>3,154 / 3,422 kg/hr</td>
          </tr>
          <tr>
            <td><strong>Option A (Dutch Signal + Existing 9W Signals)</strong></td>
            <td><span class="badge bg-b">105s (−87%)</span></td>
            <td><span class="badge bg-b">306s (−52%)</span></td>
            <td>102 / 280</td>
            <td>621 / 417 hr</td>
            <td>3,601 / 3,811</td>
            <td>2,171 / 3,239 kg/hr</td>
          </tr>
          <tr>
            <td><strong>Option B (Exit 11 Roundabout + 9W Signals)</strong></td>
            <td><span class="badge bg-b">239s (−71%)</span></td>
            <td><span class="badge bg-b">311s (−51%)</span></td>
            <td>114 / 128</td>
            <td>625 / 443 hr</td>
            <td>3,210 / 3,589</td>
            <td>2,435 / 2,802 kg/hr</td>
          </tr>
          <tr>
            <td><strong>Full 3-Roundabout Corridor (Exit 11 + 9W)</strong></td>
            <td><span class="badge bg-a">48s (−94%)</span></td>
            <td><span class="badge bg-a">78s (−88%)</span></td>
            <td><strong>175 / 34</strong></td>
            <td><strong>620 / 442 @ 35–37 mph</strong></td>
            <td><strong>3,654 / 4,340</strong></td>
            <td><strong>1,745 / 2,093 (−39–45%)</strong></td>
          </tr>
        </tbody>
      </table>
    </div>

    <h3>Alternative Tested: NYSTA’s West Broadway Ramps Plan (vs. Kilby Street)</h3>
    <p>We also simulated an alternative Thruway Authority concept that eliminates both ramps at Mountainview/Waldron (removing the &ldquo;5th leg&rdquo;) and places <strong>both the I-87 SB off-ramp and the I-287 EB on-ramp directly opposite West Broadway</strong>—complete with <strong>2 eastbound left-turn lanes</strong> and <strong>2 receiving lanes</strong> on the new on-ramp, and no Kilby Street ramp. Both US-9W roundabouts remain 100% signal-free; only the Exit 11 gateway roundabout retains peak-only queue metering (our A/B test confirmed removing it increases Exit 11 AM side-street/off-ramp waits 7–8× and PM corridor delay 3.5×).</p>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>West Broadway Ramps Scenario (AM / PM)</th>
            <th>AM Peak Wait</th>
            <th>PM Peak Wait</th>
            <th>Peak Queued<br/><em>(AM / PM)</em></th>
            <th>On-Ramp / Hr<br/><em>(AM / PM)</em></th>
            <th>I-87 Off-Ramp<br/><em>(AM / PM)</em></th>
            <th>Corridor CO₂<br/><em>(AM / PM)</em></th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><strong>Option A</strong> · West Broadway + 4-Leg Dutch Signal</td>
            <td><span class="badge bg-b">187s</span></td>
            <td><span class="badge bg-b">292s</span></td>
            <td>143 / 260</td>
            <td>468 / 424</td>
            <td>67s / 111s</td>
            <td>2,538 / 3,750 kg/hr</td>
          </tr>
          <tr>
            <td><strong>Option B</strong> · West Broadway + 4-Leg Waldron RB</td>
            <td><span class="badge bg-f">352s</span></td>
            <td><span class="badge bg-b">307s</span></td>
            <td>165 / 153</td>
            <td>468 / 436</td>
            <td>70s / 64s</td>
            <td>2,969 / 3,159 kg/hr</td>
          </tr>
          <tr>
            <td><strong>3-Roundabout Corridor</strong> · West Broadway Ramps</td>
            <td><span class="badge bg-b">147s</span> <em>(vs. 48s Kilby)</em></td>
            <td><span class="badge bg-b">185s</span> <em>(vs. 78s Kilby)</em></td>
            <td>201 / 158</td>
            <td>469 / 403</td>
            <td><strong>57s / 42s</strong></td>
            <td>2,378 / 3,384 kg/hr</td>
          </tr>
        </tbody>
      </table>
    </div>
    <div class="callout">
      <strong>Key Trade-Off Found by Simulation:</strong> Moving the <strong>I-87 SB off-ramp</strong> to West Broadway clears evening off-ramp traffic dramatically (<strong>42s vs. 694s</strong> in the 3-roundabout corridor) and makes Waldron/Mountainview a cleaner 4-leg circle. However, moving the <strong>on-ramp</strong> to West Broadway <em>relocates the eastbound left turn instead of eliminating it</em>—forcing a new 4-phase traffic signal on Route 59 that cuts AM on-ramp throughput (469 vs. 620/hr, <strong>654s</strong> delay vs. <strong>36s</strong> on Kilby), chokes evening westbound Route 59 traffic (<strong>305s vs. 34s</strong>), and raises corridor emissions <strong>36–62%</strong>.
    </div>

    <h3>Best-of-Both-Worlds Hybrid: Kilby Street ON-Ramp + West Broadway OFF-Ramp ★</h3>
    <p>Combining the winning half of each plan—keeping the free-flow <strong>Kilby Street right-diverge ON-ramp</strong> (so eastbound traffic never stops Route 59 for a left turn) while moving <strong>only the I-87 SB OFF-ramp</strong> to West Broadway (removing the &ldquo;5th leg&rdquo; at Waldron/Mountainview)—delivers the strongest all-around performance tested across identical <code>--seed 42</code> traffic streams (<strong>16,922 AM / 19,113 PM vehicles</strong>, 100% identical IDs and departure times across all scenarios):</p>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Hybrid Scenario (Kilby On + WBwy Off)</th>
            <th>AM Peak Wait</th>
            <th>PM Peak Wait</th>
            <th>Peak Queued<br/><em>(AM / PM)</em></th>
            <th>Kilby On-Ramp<br/><em>(AM / PM)</em></th>
            <th>I-87 Off-Ramp<br/><em>(AM / PM)</em></th>
            <th>Served / Hr<br/><em>(AM / PM)</em></th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><strong>Hybrid Option A</strong> · 4-Leg Dutch Signal + 9W Sigs</td>
            <td><span class="badge bg-b">118s</span></td>
            <td><span class="badge bg-b">216s</span> <em>(−30% vs Kilby A)</em></td>
            <td>116 / 157</td>
            <td>617 / 442</td>
            <td>96s / 125s</td>
            <td>3,560 / 4,138</td>
          </tr>
          <tr>
            <td><strong>Hybrid Option B</strong> · 4-Leg Waldron RB (Signal-Free) + 9W Sigs</td>
            <td><span class="badge bg-b">243s</span></td>
            <td><span class="badge bg-b">312s</span></td>
            <td>126 / 152</td>
            <td>617 / 439</td>
            <td>71s / 66s</td>
            <td>3,212 / 3,590</td>
          </tr>
          <tr>
            <td><strong>Hybrid 3-RB</strong> · <strong>100% Signal-Free Roundabouts</strong></td>
            <td><span class="badge bg-a">43s (−95%)</span></td>
            <td><span class="badge bg-b">136s (−79%)</span></td>
            <td>159 / 200</td>
            <td>616 / 416</td>
            <td><strong>51s / 60s</strong></td>
            <td>3,713 / 4,174</td>
          </tr>
          <tr>
            <td><strong>Hybrid 3-RB ★</strong> · + Peak-Only EB Metering at Waldron</td>
            <td><span class="badge bg-a">34s (−96%)</span></td>
            <td><span class="badge bg-a">86s (−87%)</span></td>
            <td><strong>27 / 74</strong></td>
            <td><strong>618 / 417 @ 36–37 mph</strong></td>
            <td><strong>52s / 47s</strong></td>
            <td><strong>3,717 / 4,395</strong></td>
          </tr>
        </tbody>
      </table>
    </div>
    <div class="callout green">
      <strong>Why the Hybrid Stands Out:</strong> Even with <strong>zero signals on all three roundabouts</strong>, the Hybrid 3-Roundabout corridor beats Kilby in the morning (<strong>43s vs. 48s</strong>) and slashes evening I-87 off-ramp waits by <strong>91% (694s &rarr; 60s)</strong>. Adding just a single dark-off-peak EB metering head at Waldron pushes AM delay down to <strong>33.6s (−96%) with only 27 queued cars</strong> and serves the <strong>highest rush-hour throughput of any design tested (3,717 AM / 4,395 PM local vehicles/hr)</strong> while keeping I-87 off-ramp waits under 52 seconds in both peaks. Watch all three ramp plans live in the <a href="sim.html?view=overview&amp;scen=hybrid_3rb" target="_blank" style="color:#15803d;font-weight:700;">interactive simulator &nearr;</a>.
    </div>
  </section>

  <!-- 2. HOUSING -->
  <section class="card">
    <div class="sec-head">
      <h2>2. Walkable Cottage Courts &amp; Permanently Affordable Homes</h2>
    </div>
    <p>Between Waldron Avenue, Route 59, and Upper Depew Avenue sit roughly <strong>22 acres</strong> dominated by asphalt parking lots, low-density strip commercial pads, and outdated zoning that currently bans homes. Because Nyack is already a certified <strong>New York State Pro-Housing Community</strong> with an active state-funded Uptown Gateway study, updating zoning here unlocks significant state housing grants.</p>

    <figure>
      <img src="{img_clt}" alt="Before and after aerial view showing walkable cottage courts and mixed-use buildings along Route 59"/>
      <figcaption><strong>Before &amp; After on Actual Nyack Aerial Imagery:</strong> Old World Food Market and all existing neighborhood homes stay intact, while underused parking lots south of Route 59 transform into village-scale mixed-use storefronts and quiet, car-free cottage courtyards connecting down to Upper Depew Avenue.</figcaption>
    </figure>

    <div class="grid-2">
      <div class="pill-box">
        <h3>Thoughtful, Village-Scale Design</h3>
        <ul>
          <li><strong>Along Route 59:</strong> Handsome 3-story mixed-use buildings with neighborhood shops downstairs (keeping anchors like Old World Food Market) and apartments above—naturally blocking street noise from the homes behind.</li>
          <li><strong>Tucked Behind on the Slope:</strong> Clusters of small, 1.5-to-2 story <strong>Cottage Court homes</strong> arranged around shared green courtyards, gardens, and walkways that blend gently into Upper Depew Avenue.</li>
        </ul>
      </div>
      <div class="pill-box">
        <h3>Affordable Forever (Community Land Trust)</h3>
        <ul>
          <li><strong>Community-Owned Land:</strong> Partnering with a local Community Land Trust and the Nyack Housing Authority (next door at Waldron Terrace) keeps the land permanently off the speculative market.</li>
          <li><strong>Mixed-Income Stability:</strong> A healthy mix of lower-income, workforce (teachers, nurses, local staff), and moderate-income rents lets the buildings pay for their own long-term upkeep.</li>
        </ul>
      </div>
    </div>
  </section>

  <!-- 3. SOUND BARRIERS -->
  <section class="card">
    <div class="sec-head">
      <h2>3. Quiet the Hillside with a Smart Sound Wall</h2>
    </div>
    <p>Homes along <strong>Upper Depew Avenue, Lawrence Street, Dickinson Avenue, and Nyack Middle School</strong> sit 70 to 150 feet above the Thruway. Because the highway sits in a deep cut below the neighborhood, a wall placed down on the highway shoulder misses noisy truck exhausts and barely helps the hill.</p>
    <p>Placing a stone-textured, sound-absorbing wall <strong>along the top ridge of the embankment</strong> breaks the direct line of sound to every tier of the hill—cutting perceived highway noise by <strong>more than half</strong> across roughly two-thirds of a mile. Pairing it with quieter highway resurfacing drops noise even further.</p>

    <figure>
      <img src="{img_wall}" alt="Aerial view of the proposed 3,591-foot hillside sound barrier along Upper Depew Avenue and I-287"/>
      <figcaption><strong>Ridge-Top Sound Barrier (0.68 miles):</strong> Follows the north wooded ridge of <strong>Upper Depew Avenue</strong> cleanly behind the Route 59 commercial strip (zero buildings impacted), then runs along the Thruway cut crest past South Highland Avenue and Nyack Middle School to shield hundreds of homes and outdoor school fields.</figcaption>
    </figure>
  </section>

  <!-- 4. ROADMAP -->
  <section class="card">
    <div class="sec-head">
      <h2>4. How to Make It Happen (3 Simple Steps)</h2>
    </div>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Step</th>
            <th>What Happens</th>
            <th>Who Helps Pay for It</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><strong>Step 1: Zoning &amp; Plan</strong><br/><em>Months 1–9</em></td>
            <td>Add mixed-use &amp; cottage-court zoning into Nyack’s active Uptown Gateway study; coordinate with Orangetown along the western border; collect official traffic &amp; noise measurements.</td>
            <td>Existing $200k NYS planning grant</td>
          </tr>
          <tr>
            <td><strong>Step 2: Ramp &amp; Sound Wall</strong><br/><em>Years 1–3</em></td>
            <td>Apply jointly with NYSDOT and the Thruway Authority to relocate the Mountainview ramp to Kilby Street—automatically triggering funding eligibility for the hillside sound wall.</td>
            <td>NYS Thruway Authority &amp; Federal Reconnecting Communities grants</td>
          </tr>
          <tr>
            <td><strong>Step 3: Gateway &amp; Homes</strong><br/><em>Years 2–5</em></td>
            <td>Build Option A (Protected Signal) or Option B (Modern Roundabout) with recessed bus-stop setback lanes, open the reclaimed Gateway Park, and launch Phase 1 Community Land Trust homes on catalytic parcels.</td>
            <td>NYS Pro-Housing &amp; Community Land Trust funds, NY Forward</td>
          </tr>
        </tbody>
      </table>
    </div>
    {adv_banner}
  </section>
</main>

<footer>
  Village of Nyack · Route 59 &amp; Exit 11 Gateway Revitalization Brief
  {" · <a href='advanced.html'>Technical &amp; Simulation Edition</a> · <a href='https://github.com/aaTman/nyack-corridor-plan' target='_blank' rel='noopener'>GitHub Repository &nearr;</a>" if include_adv_link else " · <a href='https://github.com/aaTman/nyack-corridor-plan' target='_blank' rel='noopener'>GitHub Repository &nearr;</a>"}
</footer>
</body>
</html>
"""


def main():
    # 1. Archive existing detailed versions as advanced editions (idempotent: never overwrite existing advanced with simplified)
    adv_web = WEB_DIR / "advanced.html"
    src_web = adv_web if adv_web.exists() else (WEB_DIR / "index.html")
    cur_web = src_web.read_text(encoding="utf-8")
    back_bar = '<div style="background:#00264a;color:#dcebf7;text-align:center;padding:8px 16px;font-size:13px;">Technical &amp; Engineering Edition · <a href="index.html" style="color:#e9c46a;font-weight:700;text-decoration:none;">&larr; Switch to Executive Summary</a></div>\n'
    bus_callout = (
        '\n    <div class="callout">\n'
        '      <strong>Transit Integration — Dedicated Bus-Stop Setback Lanes for Egress:</strong> All NY-59 transit stops along the corridor '
        '(Hudson Link, TOR, and Coach USA stops near Waldron Ave and Old World Food Market) will be constructed as <strong>far-side recessed '
        'bus pull-out bays</strong> with 10–12 ft off-line boarding pads, deceleration entry tapers, and <strong>dedicated acceleration/egress tapers</strong> '
        '(per AASHTO <em>Guide for Geometric Design of Transit Facilities</em> and NYSDOT HDM). Moving stopped buses completely out of live NY-59 travel '
        'lanes prevents downstream queue spillback into either Option A (Protected Signal) or Option B (2×1 Roundabout) while giving buses safe, '
        'unobstructed merge-out egress (paired with optional yield-to-bus / transit signal priority).\n'
        '    </div>\n'
    )
    safety_callout_adv = (
        '\n    <div class="callout" style="background:#fdf3f3;border-left-color:#9E0909;">\n'
        '      <strong>Corridor Safety Record (NHTSA FARS 2010–2024 &amp; NYS DMV 2021–2024):</strong> Federal NHTSA FARS census records document '
        '<strong>2 fatal crashes (100% pedestrians)</strong> directly at the Exit 11 / Mountainview NY-59 gateway '
        '(Nov 28, 2015 ~50 yds west of Mountainview Ave, FARS #360905; Feb 16, 2018 directly under the I-87/I-287 overpass, FARS #360210), '
        '<strong>4 fatalities (3 pedestrians, 1 motorist)</strong> along the 1.6-mile Central Nyack–Main St corridor '
        '(adding May 22, 2018 at Main St &amp; N. Broadway, FARS #360294; May 30, 2023 angle collision at NY-59 &amp; Broome Blvd, FARS #360324), '
        'and <strong>17 fatalities county-wide on NY-59 (2010–2024)</strong>—of whom <strong>12 of 17 (71%) were vulnerable road users</strong> '
        '(10 pedestrians, 1 bicyclist, 1 personal conveyance; plus an additional Oct 2026 pedestrian fatality in Nanuet). '
        'NYS DMV Open Data (<code>e8ky-4vqe</code>, 2021–2024) further logs <strong>147 injury crashes</strong> in the Village of Nyack alone, '
        'including <strong>35 pedestrian/bicyclist crashes</strong> (28 pedestrians, 7 cyclists)—directly supporting '
        '<strong>FHWA HSIP</strong> and <strong>USDOT SS4A</strong> safety grant applications.\n'
        '    </div>\n'
    )
    corridor_9w_adv = (
        '\n    <h3>Interactive Live Simulation Map &amp; Corridor-Wide US-9W Extension (Exit 11 + Kilby + 59/9W + High/9W)</h3>\n'
        '    <p>To answer stakeholder questions on the <strong>Kilby Street I-287 EB on-ramp geometry</strong> and the steering committee’s secondary goal of extending roundabouts along US-9W (modeled on NYSDOT’s NY-9 roundabout corridor in Westchester), we ran a full 8-run AM &amp; PM Eclipse SUMO 1.29 corridor simulation calibrated to official NYSDOT AADT counts (<strong>NY-59 E: 20,865</strong>; <strong>Main St: 9,972</strong>; <strong>US-9W N: 9,747</strong>; <strong>US-9W S: 6,079</strong>) and published a live interactive trajectory viewer.</p>\n'
        '    <div style="display:flex;gap:8px;flex-wrap:wrap;margin:10px 0 12px;">\n'
        '      <a href="sim.html" target="_blank" style="background:#003A70;color:#fff;padding:8px 14px;border-radius:7px;font-size:13px;font-weight:700;text-decoration:none;">Open Full-Screen Interactive Map &nearr;</a>\n'
        '      <a href="sim.html?period=pm&amp;scen=corridor_3rb" target="_blank" style="background:#d97706;color:#fff;padding:8px 12px;border-radius:7px;font-size:12.5px;font-weight:700;text-decoration:none;">PM Evening Peak (5:30 PM) &rarr;</a>\n'
        '      <a href="sim.html?view=kilby&amp;scen=corridor_3rb" target="_blank" style="background:#0367A6;color:#fff;padding:8px 12px;border-radius:7px;font-size:12.5px;font-weight:600;text-decoration:none;">Kilby On-Ramp &rarr;</a>\n'
        '      <a href="sim.html?view=rt59_9w&amp;scen=corridor_3rb" target="_blank" style="background:#4B7D43;color:#fff;padding:8px 12px;border-radius:7px;font-size:12.5px;font-weight:600;text-decoration:none;">RT 59 &amp; US-9W &rarr;</a>\n'
        '      <a href="sim.html?view=downtown&amp;scen=corridor_3rb" target="_blank" style="background:#264653;color:#fff;padding:8px 12px;border-radius:7px;font-size:12.5px;font-weight:600;text-decoration:none;">Downtown Main St &rarr;</a>\n'
        '    </div>\n'
        '    <div style="border:2px solid #003A70;border-radius:10px;overflow:hidden;background:#0b131e;margin-bottom:16px;">\n'
        '      <iframe src="sim.html?embed=1" title="Interactive Nyack Route 59 and US-9W SUMO Traffic Simulation" style="width:100%;height:560px;border:0;display:block;" loading="lazy"></iframe>\n'
        '    </div>\n'
        '    <figure>\n'
        '      <img src="assets/kilby_and_9w_corridor_detail.png" alt="Zoomed satellite views of Kilby St Thruway On-Ramp and US-9W Roundabout Corridor"/>\n'
        '      <figcaption><strong>Kilby On-Ramp &amp; US-9W Roundabout Corridor (AM &amp; PM Peaks, Heavy Thruway 11% Trucks + Calibrated Village Speeds 25–32 mph):</strong> Left: 620–625 veh/hr AM / 442–443 veh/hr PM peeling off NY-59 EB (~210 ft NAVD88) along the Kilby St ROW into a ~450–500 ft parallel I-287 EB acceleration lane (~194.5 ft toward US-9W; 35.4–37.4 mph avg merge speed; 0 residential takes). Right: Compact uniform 2-lane spiral roundabouts at NY-59 &amp; US-9W (~125 ft ICD, shifted ~13 ft NW to clear the new SE mixed-use building) and High Ave &amp; US-9W (~105 ft ICD, shifted ~10 ft SW to clear historic corner homes), verified for zero circulating ring yields, exact OSM curvature into downtown Main St &amp; High Ave, and zero Upper Depew Ave cut-throughs.</figcaption>\n'
        '    </figure>\n'
        '    <div class="table-wrap">\n'
        '    <table class="compact-table">\n'
        '      <thead><tr><th>Full-Corridor Scenario (AM 8:30 / PM 5:30)</th><th>AM Wait</th><th>PM Wait</th><th>Peak Q (AM/PM)</th><th>Kilby Ramp (AM/PM)</th><th>Served (AM/PM)</th><th>CO₂ kg/hr (AM/PM)</th></tr></thead>\n'
        '      <tbody>\n'
        '        <tr><td><strong>Baseline (3 Signals + Mtnview)</strong></td><td><span class="badge bg-f">827.2s</span></td><td><span class="badge bg-f">639.6s</span></td><td>230 / 222</td><td>—</td><td>2,187 / 2,894</td><td>3,154 / 3,422</td></tr>\n'
        '        <tr><td><strong>Option A (Dutch Sig + 9W Sigs)</strong></td><td><span class="badge bg-b">105.0s</span></td><td><span class="badge bg-b">306.4s</span></td><td>102 / 280</td><td>621 / 417</td><td>3,601 / 3,811</td><td>2,171 / 3,239</td></tr>\n'
        '        <tr><td><strong>Option B (Exit 11 RB + 9W Sigs)</strong></td><td><span class="badge bg-b">238.6s</span></td><td><span class="badge bg-b">310.8s</span></td><td>114 / 128</td><td>625 / 443</td><td>3,210 / 3,589</td><td>2,435 / 2,802</td></tr>\n'
        '        <tr><td><strong>Full 3-Roundabout Corridor ★</strong></td><td><span class="badge bg-a">48.2s (−94%)</span></td><td><span class="badge bg-a">78.4s (−88%)</span></td><td><strong>175 / 34</strong></td><td><strong>620 / 442 @ 35–37 mph</strong></td><td><strong>3,654 / 4,340</strong></td><td><strong>1,745 / 2,093 (−39–45%)</strong></td></tr>\n'
        '      </tbody>\n'
        '    </table>\n'
        '    </div>\n'
    )
    if "Switch to Executive Summary" not in cur_web:
        cur_web = cur_web.replace("<body>", "<body>\n" + back_bar, 1)
    if "Corridor Safety Record (NHTSA FARS" not in cur_web:
        cur_web = cur_web.replace("    <div class=\"callout green\">\n      <strong>The Policy Masterstroke", safety_callout_adv + "    <div class=\"callout green\">\n      <strong>The Policy Masterstroke", 1)
    if "Dedicated Bus-Stop Setback Lanes for Egress" not in cur_web:
        cur_web = cur_web.replace("  </section>\n\n  <!-- SECTION 3: HOUSING & CLT -->", bus_callout + "  </section>\n\n  <!-- SECTION 3: HOUSING & CLT -->", 1)
    if "sim.html?embed=1" not in cur_web:
        cur_web = cur_web.replace("  </section>\n\n  <!-- SECTION 3: HOUSING & CLT -->", corridor_9w_adv + "  </section>\n\n  <!-- SECTION 3: HOUSING & CLT -->", 1)
    adv_web.write_text(cur_web, encoding="utf-8")

    # Archive standalone full-embedded offline brief too
    src_offline = PLAN_DIR / "nyack_uptown_gateway_policy_brief.html"
    adv_offline = PLAN_DIR / "nyack_uptown_gateway_policy_brief_advanced.html"
    cur_offline_src = adv_offline if adv_offline.exists() else src_offline
    cur_offline = cur_offline_src.read_text(encoding="utf-8")
    if "Corridor Safety Record (NHTSA FARS" not in cur_offline:
        cur_offline = cur_offline.replace("    <div class=\"callout green\">\n      <strong>The Policy Masterstroke", safety_callout_adv + "    <div class=\"callout green\">\n      <strong>The Policy Masterstroke", 1)
    if "Dedicated Bus-Stop Setback Lanes for Egress" not in cur_offline:
        cur_offline = cur_offline.replace("  </section>\n\n  <!-- SECTION 3: HOUSING & CLT -->", bus_callout + "  </section>\n\n  <!-- SECTION 3: HOUSING & CLT -->", 1)
    adv_offline.write_text(cur_offline, encoding="utf-8")

    # 2. Write simplified web/index.html (lightweight external assets)
    simple_web = render_simple_html(lambda p: f"assets/{p.name}", lambda p: f"assets/{p.name}?v=9", include_adv_link=True)
    (WEB_DIR / "index.html").write_text(simple_web, encoding="utf-8")

    # 3. Write simplified offline self-contained brief
    simple_offline = render_simple_html(b64_png, b64_mp4, include_adv_link=False)
    src_offline.write_text(simple_offline, encoding="utf-8")

    print(f"Archived advanced web edition: {adv_web} ({adv_web.stat().st_size/1024:.1f} KB)")
    print(f"Archived advanced offline brief: {adv_offline} ({adv_offline.stat().st_size/1024:.0f} KB)")
    print(f"Built simplified web/index.html: {(WEB_DIR/'index.html').stat().st_size/1024:.1f} KB")
    print(f"Built simplified offline brief: {src_offline} ({src_offline.stat().st_size/1024:.0f} KB)")


if __name__ == "__main__":
    main()
