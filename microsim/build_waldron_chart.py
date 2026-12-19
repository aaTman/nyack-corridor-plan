"""Generate an inline HTML visual comparing Scenario E vs. F1 (Waldron Right-Turn Bypass) vs. F2 (Bypass + FHWA Part-Time Metering)."""
import json
import pathlib

PLAN_DIR = pathlib.Path(__file__).resolve().parent.parent
RES_DIR = PLAN_DIR / "microsim/results"


def main():
    wf = json.loads((RES_DIR / "waldron_fix_results.json").read_text())
    f1 = wf["f1"]
    f2 = wf["f2"]

    # Scenario E baseline numbers from exact tripinfo breakdown
    e = {
        "all_delay_s": 38.6,
        "ny59eb_thru_s": 33.6,
        "offramp_s": 15.8,
        "wald_right_s": 525.9,
        "wald_right_n": 50,
        "wald_left_thru_s": 553.9,
        "wald_left_thru_n": 30,
        "done": 3079,
        "peak_wald_q": 22,
    }

    def bar_w(val, vmax=920.0):
        return max(3.0, min(100.0, val / vmax * 100.0))

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1.0"/>
<title>Waldron Ave NB Roundabout Fix — SUMO 1.29 Verification</title>
<style>
  * {{ box-sizing: border-box; }}
  html, body {{
    margin: 0; padding: 0;
    font-family: var(--font-sans, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif);
    color: var(--foreground);
  }}
  .wrap {{ display: flex; flex-direction: column; gap: 12px; width: 100%; }}
  .card {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: var(--radius, 10px);
    padding: 15px 16px;
  }}
  .hdr {{
    display: flex; justify-content: space-between; align-items: baseline; gap: 8px;
    border-bottom: 1px solid var(--border); padding-bottom: 7px; margin-bottom: 10px;
  }}
  .hdr h2 {{ font-family: Georgia, serif; font-size: 15px; margin: 0; }}
  .hdr span {{ font-size: 10.5px; color: var(--muted-foreground); font-weight: 600; }}
  .two {{ display: grid; grid-template-columns: 1.05fr 1fr; gap: 14px; align-items: start; }}
  .kpi3 {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin-bottom: 10px; }}
  .k {{
    background: var(--secondary); border: 1px solid var(--border);
    border-top: 3px solid #4B7D43; border-radius: 7px; padding: 8px 10px;
  }}
  .k.b {{ border-top-color: #0367A6; }}
  .k.y {{ border-top-color: #E7A632; }}
  .k .l {{ font-size: 9.8px; text-transform: uppercase; letter-spacing: 0.04em; color: var(--muted-foreground); font-weight: 700; }}
  .k .v {{ font-family: Georgia, serif; font-size: 17px; font-weight: 700; margin: 2px 0; }}
  .k .s {{ font-size: 10px; color: var(--muted-foreground); line-height: 1.25; }}
  .bar-grp {{ display: flex; flex-direction: column; gap: 9px; }}
  .brow {{ display: flex; flex-direction: column; gap: 3px; }}
  .bmeta {{ display: flex; justify-content: space-between; font-size: 11px; font-weight: 600; }}
  .btrack {{ width: 100%; height: 16px; background: var(--secondary); border-radius: 4px; overflow: hidden; }}
  .bfill {{ height: 100%; border-radius: 4px; display: flex; align-items: center; padding-left: 6px; font-size: 10px; font-weight: 700; color: #fff; white-space: nowrap; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 11px; margin-top: 10px; }}
  th, td {{ padding: 6px 7px; border-bottom: 1px solid var(--border); text-align: left; }}
  th {{ font-size: 10px; text-transform: uppercase; color: var(--muted-foreground); background: var(--secondary); }}
  .good {{ color: #5aa786; font-weight: 700; }}
  .bad {{ color: #e05a5a; font-weight: 700; }}
  @media (prefers-color-scheme: light) {{
    .good {{ color: #2f6b35; }}
    .bad {{ color: #9E0909; }}
  }}
  @media (max-width: 600px) {{
    .two {{ grid-template-columns: 1fr; }}
    .kpi3 {{ grid-template-columns: 1fr; }}
  }}
</style>
</head>
<body>
<div class="wrap">
  <div class="card">
    <div class="hdr">
      <h2>Waldron Ave NB Entry Fix — Eclipse SUMO 1.29 Live Verification</h2>
      <span>Right-Turn Bypass + FHWA Part-Time Metering</span>
    </div>
    <div class="kpi3">
      <div class="k">
        <div class="l">Waldron NB Right-Turn</div>
        <div class="v">{f2['wald_right_s']:.1f}s (from 526s)</div>
        <div class="s">{f2['wald_right_n']} veh/hr served via bypass slip lane</div>
      </div>
      <div class="k b">
        <div class="l">Waldron NB Left / Thru</div>
        <div class="v">{f2['wald_left_thru_s']:.1f}s (from 554s)</div>
        <div class="s">{f2['wald_left_thru_n']} veh/hr served via gap metering</div>
      </div>
      <div class="k y">
        <div class="l">NY-59 EB &amp; Total Corridor</div>
        <div class="v">{f2['all_delay_s']:.1f}s · {f2['done']:,}/hr</div>
        <div class="s">Meter active only {f2['meter_red_pct']:.0f}% of peak ({f2['meter_triggers_hr']} pulses/hr)</div>
      </div>
    </div>

    <div class="two">
      <!-- Bar Comparison -->
      <div>
        <div style="font-size:11px; color:var(--muted-foreground); margin-bottom:7px;">Waldron Ave NB Delay (sec/veh) — Scenario E vs. F1 vs. F2:</div>
        <div class="bar-grp">
          <div class="brow">
            <div class="bmeta"><span>Scenario E (No Waldron Fix) — Right Turns</span><span class="bad">525.9s (50 served)</span></div>
            <div class="btrack"><div class="bfill" style="width:{bar_w(525.9):.1f}%; background:#9E0909;">Starved by NY-59 EB flow</div></div>
          </div>
          <div class="brow">
            <div class="bmeta"><span>Scenario E (No Waldron Fix) — Left / Thru</span><span class="bad">553.9s (30 served)</span></div>
            <div class="btrack"><div class="bfill" style="width:{bar_w(553.9):.1f}%; background:#b91c1c;">Queue spills down Waldron</div></div>
          </div>
          <div class="brow">
            <div class="bmeta"><span>Fix F1 (Right Bypass Only) — Right Turns</span><span class="good">{f1['wald_right_s']:.1f}s ({f1['wald_right_n']} served)</span></div>
            <div class="btrack"><div class="bfill" style="width:{bar_w(f1['wald_right_s']):.1f}%; background:#0367A6;"></div></div>
          </div>
          <div class="brow">
            <div class="bmeta"><span>Fix F1 (Right Bypass Only) — Left / Thru</span><span class="bad">{f1['wald_left_thru_s']:.1f}s ({f1['wald_left_thru_n']} served)</span></div>
            <div class="btrack"><div class="bfill" style="width:{bar_w(f1['wald_left_thru_s']):.1f}%; background:#D96E11;">Still starved without gap</div></div>
          </div>
          <div class="brow">
            <div class="bmeta"><span>Fix F2 ★ (Bypass + Metering) — Right Turns</span><span class="good">{f2['wald_right_s']:.1f}s ({f2['wald_right_n']} served)</span></div>
            <div class="btrack"><div class="bfill" style="width:{bar_w(f2['wald_right_s']):.1f}%; background:#4B7D43;"></div></div>
          </div>
          <div class="brow">
            <div class="bmeta"><span>Fix F2 ★ (Bypass + Metering) — Left / Thru</span><span class="good">{f2['wald_left_thru_s']:.1f}s ({f2['wald_left_thru_n']} served)</span></div>
            <div class="btrack"><div class="bfill" style="width:{bar_w(f2['wald_left_thru_s']):.1f}%; background:#4B7D43;"></div></div>
          </div>
        </div>
      </div>

      <!-- Schematic SVG of Waldron Slip + Part-Time Metering -->
      <svg viewBox="0 0 340 218" width="100%" height="218" style="display:block; background:var(--secondary); border-radius:8px; border:1px solid var(--border);">
        <text x="10" y="16" font-size="9" font-weight="700" fill="currentColor" opacity="0.75">WALDRON NB FIX: BYPASS + PART-TIME METERING</text>
        <!-- NY-59 EB/WB -->
        <line x1="12" y1="90" x2="328" y2="90" stroke="#475569" stroke-width="24"/>
        <!-- Waldron / Mountainview -->
        <line x1="170" y1="26" x2="170" y2="206" stroke="#475569" stroke-width="18"/>
        <!-- Roundabout -->
        <circle cx="170" cy="90" r="32" fill="#334155" stroke="#E7A632" stroke-width="2"/>
        <circle cx="170" cy="90" r="14" fill="#4B7D43" stroke="#d4c7b4" stroke-width="1.5"/>
        <!-- Dedicated Waldron NB Right-Turn Bypass Slip Lane -->
        <path d="M 178 192 Q 186 124, 248 102 L 325 102" fill="none" stroke="#4B7D43" stroke-width="8" stroke-linecap="round"/>
        <polygon points="326,102 316,97 316,107" fill="#91ce44"/>
        <text x="206" y="148" font-size="8.2" font-weight="700" fill="#5aa786">1. Right-Turn Slip Lane</text>
        <text x="206" y="159" font-size="7.5" fill="currentColor" opacity="0.8">(56% of Waldron → NY-59 EB</text>
        <text x="206" y="169" font-size="7.5" fill="currentColor" opacity="0.8">&amp; Kilby ramp bypasses circle!)</text>

        <!-- Queue Detector Loop on Waldron NB Left/Thru lane -->
        <rect x="163" y="146" width="9" height="16" fill="none" stroke="#38bdf8" stroke-width="2" rx="1"/>
        <text x="154" y="176" text-anchor="end" font-size="8" font-weight="700" fill="#38bdf8">2. Queue Detector Loop</text>
        <text x="154" y="186" text-anchor="end" font-size="7.3" fill="currentColor" opacity="0.8">(Triggers @ ≥2 queued cars)</text>

        <!-- Dashed signal link from Queue Loop to Upstream Metering Signal -->
        <path d="M 163 152 Q 80 152, 74 108" fill="none" stroke="#38bdf8" stroke-width="1.4" stroke-dasharray="4,3"/>

        <!-- Part-Time Metering Signal upstream on NY-59 EB -->
        <rect x="64" y="96" width="20" height="10" rx="3" fill="#0f172a" stroke="#f59e0b" stroke-width="1.4"/>
        <circle cx="70" cy="101" r="2.8" fill="#ef4444"/>
        <circle cx="78" cy="101" r="2.8" fill="#f59e0b"/>
        <text x="12" y="54" font-size="8.2" font-weight="700" fill="#f59e0b">3. Part-Time Metering</text>
        <text x="12" y="64" font-size="7.4" fill="currentColor" opacity="0.8">12s red pause (peak only)</text>
        <text x="12" y="74" font-size="7.4" fill="currentColor" opacity="0.8">Creates clean gap in circle</text>
        <line x1="74" y1="78" x2="74" y2="95" stroke="#f59e0b" stroke-width="1.2"/>

        <!-- NY-59 labels -->
        <text x="16" y="93" font-size="7.8" font-weight="700" fill="#ffffff">NY-59 EB</text>
        <text x="275" y="87" font-size="7.8" font-weight="700" fill="#ffffff">NY-59</text>
      </svg>
    </div>

    <table>
      <thead>
        <tr>
          <th>Configuration</th>
          <th>Waldron Right</th>
          <th>Waldron Left/Thru</th>
          <th>Waldron Served</th>
          <th>NY-59 EB Thru</th>
          <th>I-87 Off-Ramp</th>
          <th>All Corridor</th>
          <th>Throughput</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td><strong>Scenario E</strong> (4-Leg + Off-Ramp Bypass only)</td>
          <td class="bad">525.9s</td>
          <td class="bad">553.9s</td>
          <td class="bad">80 veh (32%)</td>
          <td>33.6s</td>
          <td class="good">15.8s</td>
          <td>38.6s</td>
          <td>3,079 / hr</td>
        </tr>
        <tr>
          <td><strong>Fix F1</strong> (+ Waldron Right-Turn Slip Lane)</td>
          <td class="good">{f1['wald_right_s']:.1f}s</td>
          <td class="bad">{f1['wald_left_thru_s']:.1f}s</td>
          <td>{f1['wald_right_n'] + f1['wald_left_thru_n']} veh (72%)</td>
          <td>{f1['ny59eb_thru_s']:.1f}s</td>
          <td class="good">{f1['offramp_s']:.1f}s</td>
          <td>{f1['all_delay_s']:.1f}s</td>
          <td>{f1['done']:,} / hr</td>
        </tr>
        <tr>
          <td><strong>Fix F2 ★</strong> (+ Slip Lane + Part-Time Metering)</td>
          <td class="good">{f2['wald_right_s']:.1f}s</td>
          <td class="good">{f2['wald_left_thru_s']:.1f}s</td>
          <td class="good">{f2['wald_right_n'] + f2['wald_left_thru_n']} veh (100%)</td>
          <td>{f2['ny59eb_thru_s']:.1f}s</td>
          <td class="good">{f2['offramp_s']:.1f}s</td>
          <td class="good">{f2['all_delay_s']:.1f}s</td>
          <td class="good">{f2['done']:,} / hr</td>
        </tr>
      </tbody>
    </table>
  </div>
</div>
</body>
</html>
"""
    out = PLAN_DIR / "inline_waldron_fix.html"
    out.write_text(html, encoding="utf-8")
    print("Wrote:", out)


if __name__ == "__main__":
    main()
