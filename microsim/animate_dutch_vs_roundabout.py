"""Render side-by-side Eclipse SUMO 1.29 peak-hour comparison MP4 & GIF:
LEFT:  Option A — Dutch-Style Protected 4-Leg Compact Signal (78s 2-phase + Off-Ramp Y-Split + Waldron Slip + Kilby)
RIGHT: Option B — Phase 2 Final Fix F2 (4-Leg 2x1 Hybrid Roundabout + Off-Ramp Y-Split + Waldron Slip + Part-Time Metering)"""
import math
import pathlib
import numpy as np
from PIL import Image, ImageDraw
import imageio.v2 as imageio
import sumolib
import traci

import animate_rush_hour as ar

ROOT = pathlib.Path(__file__).parent
PLAN_DIR = ROOT.parent
SITE_DIR = PLAN_DIR / "site_imagery"
OUT_DIR = ROOT / "results"
VIZ_DIR = PLAN_DIR / "visuals"
VIZ_DIR.mkdir(parents=True, exist_ok=True)


def record_dutch_signal(net_path: pathlib.Path, rou_path: pathlib.Path) -> list[dict]:
    net = sumolib.net.readNet(str(net_path))
    cmd = [
        ar.SUMO_BIN, "-n", str(net_path), "-r", str(rou_path),
        "--seed", "42", "--step-length", str(ar.STEP_LEN),
        "--time-to-teleport", "300", "--no-step-log", "true", "--no-warnings", "true",
    ]
    traci.start(cmd)
    frames = []
    while traci.simulation.getTime() < ar.T_END:
        traci.simulationStep()
        t = traci.simulation.getTime()
        if t >= ar.T_START - 1e-6:
            st = traci.trafficlight.getRedYellowGreenState("261804249")
            # Link 1 is NY-59 WB straight (EW phase), Link 5 is Waldron NB straight (NS phase)
            phase_lbl = "EW GREEN" if st[1] in ("G", "g") else ("NS GREEN" if st[5] in ("G", "g") else "YELLOW/CLR")
            vehs, halted_local, spd_sum, local_cnt = [], 0, 0.0, 0
            for vid in traci.vehicle.getIDList():
                x, y = traci.vehicle.getPosition(vid)
                lon, lat = net.convertXY2LonLat(x, y)
                if not (ar.BBOX_1[0] <= lon <= ar.BBOX_1[2] and ar.BBOX_1[1] <= lat <= ar.BBOX_1[3]):
                    continue
                spd_mph = traci.vehicle.getSpeed(vid) * 2.23694
                ang = traci.vehicle.getAngle(vid)
                is_trk = "truck" in traci.vehicle.getTypeID(vid)
                vehs.append((lon, lat, spd_mph, ang, is_trk))
                if not vid.startswith("i287_main"):
                    local_cnt += 1
                    spd_sum += spd_mph
                    if spd_mph < 3.5:
                        halted_local += 1
            frames.append({
                "t": round(t, 1), "vehs": vehs, "halted": halted_local,
                "avg_mph": round(spd_sum / max(local_cnt, 1), 1), "active": local_cnt,
                "phase": phase_lbl,
            })
    traci.close()
    print(f"Recorded {len(frames)} animation frames for Option A (Dutch Protected Signal)")
    return frames


def prepare_dutch_base(pw: int, ph: int) -> Image.Image:
    raw = Image.open(SITE_DIR / "ny_ortho_1_roundabout_site.jpg").convert("RGB").resize((pw, ph), Image.Resampling.LANCZOS)
    arr = (np.array(raw).astype(np.float32) * 0.72).astype(np.uint8)
    base = Image.fromarray(arr).convert("RGBA")
    ov = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)

    def P(lo, la): return ar.lonlat_to_px(lo, la, pw, ph)

    net_a = sumolib.net.readNet(str(ROOT / "data/nyack_steelman2_signal.net.xml"))

    # Larger ~2.2-ac reclaimed park over removed Mountainview ramp loop
    park = [P(-73.93601, 41.09454), P(-73.93598, 41.09504), P(-73.93534, 41.09515),
            P(-73.93482, 41.09498), P(-73.93518, 41.09448), P(-73.93595, 41.09446)]
    od.polygon(park, fill=(75, 125, 67, 110), outline=(145, 206, 68, 175))

    # Dutch corner refuge islands around actual intersection node 261804249
    icx, icy = ar._node_px(net_a, "261804249", pw, ph)
    for dx, dy in [(-10, -10), (10, -10), (10, 10), (-10, 10)]:
        od.ellipse((icx + dx - 3, icy + dy - 3, icx + dx + 3, icy + dy + 3), fill=(34, 197, 94, 210), outline=(255, 255, 255, 200))

    # Kilby ramp, Off-ramp Y-split, Waldron slip directly from actual SUMO edge geometries
    od.line(ar._edge_px(net_a, "kilby_onramp", pw, ph), fill=(14, 145, 201, 155), width=7)
    od.line(ar._edge_px(net_a, "offramp_wb_slip", pw, ph), fill=(56, 189, 248, 160), width=5)
    od.line(ar._edge_px(net_a, "offramp_eb_merge", pw, ph), fill=(56, 189, 248, 160), width=5)
    od.line(ar._edge_px(net_a, "wald_eb_slip", pw, ph), fill=(74, 222, 128, 175), width=5)

    return Image.alpha_composite(base, ov).convert("RGB")


def main():
    f_dutch = record_dutch_signal(ROOT / "data/nyack_steelman2_signal.net.xml", OUT_DIR / "corridor_option_a_am.rou.xml")
    f_rb = ar.record_window("scenario_f2_bypass_plus_metering", ROOT / "data/nyack_scenario_f_waldron_fix.net.xml", OUT_DIR / "corridor_option_b_am.rou.xml", enable_metering=True)

    pw, ph = 632, 356
    hdr_h, ftr_h, gap = 56, 34, 16
    W = (pw * 2 + gap + 15) // 16 * 16
    H = (hdr_h + ph + ftr_h + 15) // 16 * 16

    base_l = prepare_dutch_base(pw, ph)
    _, base_r = ar.prepare_panel_bases(pw, ph)
    f_title = ar.load_font(16, bold=True)
    f_sub = ar.load_font(12, bold=True)
    f_hud = ar.load_font(12, bold=True)
    f_sm = ar.load_font(11, bold=False)

    n_frames = min(len(f_dutch), len(f_rb))
    mp4_path = VIZ_DIR / "nyack_sumo_dutch_vs_roundabout.mp4"
    gif_path = VIZ_DIR / "nyack_sumo_dutch_vs_roundabout.gif"

    writer = imageio.get_writer(str(mp4_path), fps=15, codec="libx264", quality=8, macro_block_size=16)
    gif_frames = []

    net_a = sumolib.net.readNet(str(ROOT / "data/nyack_steelman2_signal.net.xml"))
    net_b = sumolib.net.readNet(str(ROOT / "data/nyack_scenario_f_waldron_fix.net.xml"))
    icx, icy = ar._node_px(net_a, "261804249", pw, ph)
    ms_px, ms_py = ar._node_px(net_b, "ny59_eb_merge", pw, ph)
    mw_px, mw_py = ar._node_px(net_b, "7521423798", pw, ph)

    for i in range(n_frames):
        fd = f_dutch[i]
        fr = f_rb[i]
        canvas = Image.new("RGB", (W, H), (14, 21, 30))
        draw = ImageDraw.Draw(canvas)

        draw.rectangle((0, 0, W, hdr_h - 3), fill=(0, 58, 112))
        draw.rectangle((0, hdr_h - 3, W, hdr_h), fill=(231, 166, 50))
        sim_sec = int(fd["t"] - 2340)
        mm, ss = divmod(39 * 60 + sim_sec, 60)
        clock_str = f"08:{mm:02d}:{ss:02d} AM"
        draw.text((16, 8), "Nyack Exit 11 Head-to-Head — Option A (Dutch Protected Signal) vs. Option B (Fix F2 Roundabout)", fill=(255, 255, 255), font=f_title)
        draw.text((16, 31), "Both include Kilby Ramp + I-87 Off-Ramp Y-Split + Waldron Right-Turn Slip · Identical NYSDOT Peak Demand", fill=(208, 228, 245), font=f_sm)
        draw.text((W - 208, 16), f"PEAK  {clock_str}", fill=(233, 196, 106), font=f_title)

        pl, pr = base_l.copy(), base_r.copy()
        dl, dr = ImageDraw.Draw(pl), ImageDraw.Draw(pr)

        for d_panel, fdata in [(dl, fd), (dr, fr)]:
            for lon, lat, spd_mph, ang, is_trk in fdata["vehs"]:
                px, py = ar.lonlat_to_px(lon, lat, pw, ph)
                col = (239, 68, 68) if spd_mph < 5.0 else ((245, 158, 11) if spd_mph < 18.0 else (34, 197, 94))
                ar.draw_oriented_vehicle(d_panel, px, py, ang, is_trk, col)

        # Live signal phase dot on Option A (EW green = cyan-green, NS green = gold, yellow = amber)
        s_col = (34, 197, 94) if fd["phase"] == "EW GREEN" else ((56, 189, 248) if fd["phase"] == "NS GREEN" else (245, 158, 11))
        dl.ellipse((icx - 6, icy - 6, icx + 6, icy + 6), fill=s_col, outline=(255, 255, 255), width=2)

        # Live EB & WB metering dots on Option B
        m_col = (239, 68, 68) if fr["meter"] == "red" else ((245, 158, 11) if fr["meter"] == "yellow" else (34, 197, 94))
        dr.ellipse((ms_px - 6, ms_py - 6, ms_px + 6, ms_py + 6), fill=m_col, outline=(255, 255, 255), width=2)
        if fr.get("wb_meter", "off") != "off":
            mw_col = (239, 68, 68) if fr["wb_meter"] == "red" else ((245, 158, 11) if fr["wb_meter"] == "yellow" else (34, 197, 94))
            dr.ellipse((mw_px - 6, mw_py - 6, mw_px + 6, mw_py + 6), fill=mw_col, outline=(255, 255, 255), width=2)

        dl.rounded_rectangle((10, 8, 520, 32), radius=5, fill=(3, 72, 115), outline=(125, 211, 252))
        dl.text((18, 13), "OPTION A: Dutch Protected 4-Leg Signal ($1.8M–$3M · 78s Cycle)", fill=(255, 255, 255), font=f_sub)

        dr.rounded_rectangle((10, 8, 535, 32), radius=5, fill=(31, 78, 38), outline=(145, 206, 68))
        dr.text((18, 13), "OPTION B: Fix F2 2×1 Hybrid Roundabout ($6M–$9M · Part-Time Meter)", fill=(255, 255, 255), font=f_sub)

        dl.rounded_rectangle((10, ph - 32, pw - 10, ph - 6), radius=5, fill=(15, 23, 34))
        dl.text((18, ph - 26), f"LIVE QUEUED: {fd['halted']:3d} veh   |   SPEED: {fd['avg_mph']:4.1f} mph   |   SIG: {fd['phase']}", fill=(125, 211, 252), font=f_hud)

        meter_tag = "METER: RED" if fr["meter"] == "red" else ("METER: YEL" if fr["meter"] == "yellow" else "METER: FREE")
        dr.rounded_rectangle((10, ph - 32, pw - 10, ph - 6), radius=5, fill=(15, 23, 34))
        dr.text((18, ph - 26), f"LIVE QUEUED: {fr['halted']:3d} veh   |   SPEED: {fr['avg_mph']:4.1f} mph   |   {meter_tag}", fill=(134, 239, 172), font=f_hud)

        canvas.paste(pl, (0, hdr_h))
        canvas.paste(pr, (pw + gap, hdr_h))

        fy = hdr_h + ph + 8
        lx = 16
        for col, txt in [((239, 68, 68), "Queued (<5 mph)"), ((245, 158, 11), "Slow (5–18 mph)"), ((34, 197, 94), "Free-Flow (>18 mph)")]:
            draw.rectangle((lx, fy + 2, lx + 12, fy + 14), fill=col, outline=(255, 255, 255))
            draw.text((lx + 18, fy + 1), txt, fill=(225, 232, 240), font=f_sm)
            lx += 145
        draw.text((W - 395, fy + 1), "Playback: 7.5× real time · Eclipse SUMO 1.29 + NYS 6\" Ortho", fill=(160, 176, 195), font=f_sm)

        writer.append_data(np.array(canvas))
        if i % 2 == 0:
            gif_frames.append(canvas.resize((960, int(960 * H / W)), Image.Resampling.LANCZOS).quantize(colors=128))

    writer.close()
    gif_frames[0].save(str(gif_path), save_all=True, append_images=gif_frames[1:], duration=133, loop=0, optimize=True)
    print(f"Exported Head-to-Head MP4: {mp4_path} ({mp4_path.stat().st_size/1024:.0f} KB)")
    print(f"Exported Head-to-Head GIF: {gif_path} ({gif_path.stat().st_size/1024:.0f} KB)")


if __name__ == "__main__":
    main()
