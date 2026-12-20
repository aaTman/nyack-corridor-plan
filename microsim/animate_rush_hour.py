"""Capture live Eclipse SUMO peak-hour trajectories and render a side-by-side MP4 & GIF animation on real 6-inch NYS aerial imagery."""
import math
import pathlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import imageio.v2 as imageio
import sumolib
import traci

ROOT = pathlib.Path(__file__).parent
PLAN_DIR = ROOT.parent
SITE_DIR = PLAN_DIR / "site_imagery"
OUT_DIR = ROOT / "results"
VIZ_DIR = PLAN_DIR / "visuals"
VIZ_DIR.mkdir(parents=True, exist_ok=True)

SUMO_BIN = sumolib.checkBinary("sumo")
# Exact 16:9 ArcGIS imageSR=4326 extent of site_imagery/ny_ortho_1_roundabout_site.jpg (1600x900)
BBOX_1 = (-73.9372, 41.09255625, -73.9310, 41.09604375)

# Capture a 90-second peak rush window (t = 2340..2430s at 0.5s step = 180 frames @ 15 fps = 12s crisp loop!)
T_START = 2340.0
T_END = 2430.0
STEP_LEN = 0.5


def lonlat_to_px(lon, lat, w, h):
    x1, y1, x2, y2 = BBOX_1
    px = (lon - x1) / (x2 - x1) * w
    py = (1.0 - (lat - y1) / (y2 - y1)) * h
    return px, py


def record_window(scen_id: str, net_path: pathlib.Path, rou_path: pathlib.Path, enable_metering: bool = False) -> list[dict]:
    """Run SUMO to T_END and capture exact vehicle positions/headings/speeds from T_START to T_END."""
    net = sumolib.net.readNet(str(net_path))
    cmd = [
        SUMO_BIN,
        "-n", str(net_path),
        "-r", str(rou_path),
        "--seed", "42",
        "--step-length", str(STEP_LEN),
        "--time-to-teleport", "300",
        "--no-step-log", "true",
        "--no-warnings", "true",
    ]
    traci.start(cmd)
    frames = []

    has_wb_meter = False
    if enable_metering:
        n_sig = len(traci.trafficlight.getRedYellowGreenState("ny59_eb_merge"))
        all_g, all_y, all_r = "G" * n_sig, "y" * n_sig, "r" * n_sig
        traci.trafficlight.setRedYellowGreenState("ny59_eb_merge", all_g)
        meter_y_until = -1.0
        meter_r_until = -1.0
        meter_cd_until = 0.0
        if "7521423798" in set(traci.trafficlight.getIDList()):
            has_wb_meter = True
            clinks = traci.trafficlight.getControlledLinks("7521423798")
            wb_g = "".join("G" for _ in clinks)
            wb_y = "".join("y" if (lnk and lnk[0][0].startswith("-1369647654#5")) else "G" for lnk in clinks)
            wb_r = "".join("r" if (lnk and lnk[0][0].startswith("-1369647654#5")) else "G" for lnk in clinks)
            traci.trafficlight.setRedYellowGreenState("7521423798", wb_g)
            wb_y_until = wb_r_until = wb_cd_until = 0.0

    while traci.simulation.getTime() < T_END:
        traci.simulationStep()
        t = traci.simulation.getTime()

        meter_state = "off"
        wb_meter_state = "off"
        if enable_metering:
            wald_q = traci.edge.getLastStepHaltingNumber("wald_nb_entry") + traci.lane.getLastStepHaltingNumber("-8113984#6_1")
            if t >= meter_cd_until and t >= meter_r_until and wald_q >= 2:
                meter_y_until = t + 3.0
                meter_r_until = t + 15.0
                meter_cd_until = t + 47.0
            if t < meter_y_until:
                traci.trafficlight.setRedYellowGreenState("ny59_eb_merge", all_y)
                meter_state = "yellow"
            elif t < meter_r_until:
                traci.trafficlight.setRedYellowGreenState("ny59_eb_merge", all_r)
                meter_state = "red"
            else:
                traci.trafficlight.setRedYellowGreenState("ny59_eb_merge", all_g)
                meter_state = "green"

            if has_wb_meter:
                off_q = traci.edge.getLastStepHaltingNumber("offramp_eb_merge") + traci.lane.getLastStepHaltingNumber("162240672_1")
                if t >= wb_cd_until and t >= wb_r_until and off_q >= 2:
                    wb_y_until = t + 3.0
                    wb_r_until = t + 12.0
                    wb_cd_until = t + 36.0
                if t < wb_y_until:
                    traci.trafficlight.setRedYellowGreenState("7521423798", wb_y)
                    wb_meter_state = "yellow"
                elif t < wb_r_until:
                    traci.trafficlight.setRedYellowGreenState("7521423798", wb_r)
                    wb_meter_state = "red"
                else:
                    traci.trafficlight.setRedYellowGreenState("7521423798", wb_g)
                    wb_meter_state = "green"

        if t >= T_START - 1e-6:
            vehs = []
            halted_local = 0
            spd_sum = 0.0
            local_cnt = 0
            for vid in traci.vehicle.getIDList():
                x, y = traci.vehicle.getPosition(vid)
                lon, lat = net.convertXY2LonLat(x, y)
                if not (BBOX_1[0] <= lon <= BBOX_1[2] and BBOX_1[1] <= lat <= BBOX_1[3]):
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
                "t": round(t, 1),
                "vehs": vehs,
                "halted": halted_local,
                "avg_mph": round(spd_sum / max(local_cnt, 1), 1),
                "active": local_cnt,
                "meter": meter_state,
                "wb_meter": wb_meter_state,
            })

    traci.close()
    print(f"Recorded {len(frames)} animation frames for {scen_id}")
    return frames


def load_font(size: int, bold: bool = False):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for p in candidates:
        if pathlib.Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def draw_oriented_vehicle(draw: ImageDraw.ImageDraw, cx: float, cy: float, angle_deg: float, is_trk: bool, fill: tuple):
    """Draw a crisp oriented vehicle rectangle (SUMO angle: 0=North, 90=East clockwise)."""
    L = 11.5 if is_trk else 6.8
    W = 4.6 if is_trk else 3.8
    # Convert SUMO clockwise-from-North heading to screen coordinates (x right, y down)
    rad = math.radians(angle_deg)
    fx, fy = math.sin(rad), -math.cos(rad)  # forward unit vector
    rx, ry = math.cos(rad), math.sin(rad)   # right unit vector
    hl, hw = L / 2.0, W / 2.0
    poly = [
        (cx + fx * hl + rx * hw, cy + fy * hl + ry * hw),
        (cx + fx * hl - rx * hw, cy + fy * hl - ry * hw),
        (cx - fx * hl - rx * hw, cy - fy * hl - ry * hw),
        (cx - fx * hl + rx * hw, cy - fy * hl + ry * hw),
    ]
    draw.polygon(poly, fill=fill, outline=(18, 24, 32))


def _edge_px(net, eid: str, pw: int, ph: int) -> list[tuple[float, float]]:
    return [lonlat_to_px(*net.convertXY2LonLat(x, y), pw, ph) for x, y in net.getEdge(eid).getShape()]


def _node_px(net, nid: str, pw: int, ph: int) -> tuple[float, float]:
    return lonlat_to_px(*net.convertXY2LonLat(*net.getNode(nid).getCoord()), pw, ph)


def prepare_panel_bases(pw: int, ph: int):
    """Create slightly darkened aerial base panels — right panel overlays proposed roundabout, bypass, park & Kilby ramp directly from SUMO .net.xml."""
    raw = Image.open(SITE_DIR / "ny_ortho_1_roundabout_site.jpg").convert("RGB").resize((pw, ph), Image.Resampling.LANCZOS)
    arr = (np.array(raw).astype(np.float32) * 0.72).astype(np.uint8)
    base_left = Image.fromarray(arr)
    base_right = base_left.copy().convert("RGBA")

    overlay = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)

    def P(lo, la):
        return lonlat_to_px(lo, la, pw, ph)

    net_b = sumolib.net.readNet(str(ROOT / "data/nyack_scenario_f_waldron_fix.net.xml"))

    # Reclaimed park polygon (subtle green tint over removed Mountainview ramp loop)
    park = [P(-73.93598, 41.09462), P(-73.93595, 41.09504), P(-73.93535, 41.09515),
            P(-73.93482, 41.09498), P(-73.93518, 41.09448), P(-73.93565, 41.09442)]
    od.polygon(park, fill=(75, 125, 67, 105), outline=(145, 206, 68, 175))

    # 2x1 Hybrid Roundabout subtle asphalt & island guide directly centered on exact Exit 11 circle (1279.48, 1840.63)
    rcx, rcy = lonlat_to_px(*net_b.convertXY2LonLat(1279.48, 1840.63), pw, ph)
    m_per_px_x = (BBOX_1[2] - BBOX_1[0]) * 83750.0 / pw
    m_per_px_y = (BBOX_1[3] - BBOX_1[1]) * 111050.0 / ph
    ro_x, ro_y = 27.0 / m_per_px_x, 27.0 / m_per_px_y
    ri_x, ri_y = 12.5 / m_per_px_x, 12.5 / m_per_px_y
    od.ellipse((rcx - ro_x, rcy - ro_y, rcx + ro_x, rcy + ro_y), fill=(48, 56, 66, 200), outline=(231, 166, 50, 210), width=2)
    od.ellipse((rcx - ri_x, rcy - ri_y, rcx + ri_x, rcy + ri_y), fill=(75, 125, 67, 230), outline=(212, 199, 180, 220), width=2)

    # Subtle proposed-pavement highlights directly from actual SUMO edge geometries
    od.line(_edge_px(net_b, "kilby_onramp", pw, ph), fill=(14, 145, 201, 155), width=7)
    od.line(_edge_px(net_b, "offramp_wb_slip", pw, ph), fill=(56, 189, 248, 160), width=5)
    od.line(_edge_px(net_b, "offramp_eb_merge", pw, ph), fill=(56, 189, 248, 160), width=5)
    od.line(_edge_px(net_b, "wald_eb_slip", pw, ph), fill=(74, 222, 128, 175), width=5)

    base_right = Image.alpha_composite(base_right, overlay).convert("RGB")
    return base_left, base_right


def main():
    f_base = record_window("baseline", ROOT / "data/nyack_baseline.net.xml", OUT_DIR / "corridor_baseline_am.rou.xml", enable_metering=False)
    f_sce = record_window("scenario_f2_bypass_plus_metering", ROOT / "data/nyack_scenario_f_waldron_fix.net.xml", OUT_DIR / "corridor_option_b_am.rou.xml", enable_metering=True)

    pw, ph = 632, 356
    hdr_h = 56
    ftr_h = 34
    gap = 16
    W = pw * 2 + gap
    H = hdr_h + ph + ftr_h
    W = (W + 15) // 16 * 16
    H = (H + 15) // 16 * 16

    base_l, base_r = prepare_panel_bases(pw, ph)
    f_title = load_font(17, bold=True)
    f_sub = load_font(12, bold=True)
    f_hud = load_font(12, bold=True)
    f_sm = load_font(11, bold=False)

    n_frames = min(len(f_base), len(f_sce))
    mp4_path = VIZ_DIR / "nyack_sumo_rush_hour.mp4"
    gif_path = VIZ_DIR / "nyack_sumo_rush_hour.gif"

    writer = imageio.get_writer(str(mp4_path), fps=15, codec="libx264", quality=8, macro_block_size=16)
    gif_frames = []

    net_b = sumolib.net.readNet(str(ROOT / "data/nyack_scenario_f_waldron_fix.net.xml"))
    ms_px, ms_py = _node_px(net_b, "ny59_eb_merge", pw, ph)
    mw_px, mw_py = _node_px(net_b, "7521423798", pw, ph)

    for i in range(n_frames):
        fb = f_base[i]
        fe = f_sce[i]
        canvas = Image.new("RGB", (W, H), (14, 21, 30))
        draw = ImageDraw.Draw(canvas)

        # Header bar (Nyack Navy)
        draw.rectangle((0, 0, W, hdr_h - 3), fill=(0, 58, 112))
        draw.rectangle((0, hdr_h - 3, W, hdr_h), fill=(231, 166, 50))
        sim_sec = int(fb["t"] - 2340)
        mm, ss = divmod(39 * 60 + sim_sec, 60)
        clock_str = f"08:{mm:02d}:{ss:02d} AM"
        draw.text((16, 8), "Nyack Route 59 / I-287 Exit 11 — Live Eclipse SUMO 1.29 Peak-Hour Microsimulation", fill=(255, 255, 255), font=f_title)
        draw.text((16, 31), "Real 6\" NYS Aerial Imagery · Identical NYSDOT AADT Peak Demand (94% Cars / 6% Trucks)", fill=(208, 228, 245), font=f_sm)
        draw.text((W - 208, 16), f"PEAK  {clock_str}", fill=(233, 196, 106), font=f_title)

        x_l = 0
        x_r = pw + gap
        y0 = hdr_h
        pl = base_l.copy()
        pr = base_r.copy()
        dl = ImageDraw.Draw(pl)
        dr = ImageDraw.Draw(pr)

        for d_panel, fdata in [(dl, fb), (dr, fe)]:
            for lon, lat, spd_mph, ang, is_trk in fdata["vehs"]:
                px, py = lonlat_to_px(lon, lat, pw, ph)
                if spd_mph < 5.0:
                    col = (239, 68, 68)
                elif spd_mph < 18.0:
                    col = (245, 158, 11)
                else:
                    col = (34, 197, 94)
                draw_oriented_vehicle(d_panel, px, py, ang, is_trk, col)

        # Live part-time EB & WB metering beacon indicators on right panel
        m_col = (239, 68, 68) if fe["meter"] == "red" else ((245, 158, 11) if fe["meter"] == "yellow" else (34, 197, 94))
        dr.ellipse((ms_px - 6, ms_py - 6, ms_px + 6, ms_py + 6), fill=m_col, outline=(255, 255, 255), width=2)
        if fe.get("wb_meter", "off") != "off":
            mw_col = (239, 68, 68) if fe["wb_meter"] == "red" else ((245, 158, 11) if fe["wb_meter"] == "yellow" else (34, 197, 94))
            dr.ellipse((mw_px - 6, mw_py - 6, mw_px + 6, mw_py + 6), fill=mw_col, outline=(255, 255, 255), width=2)

        # Top panel title ribbons (properly sized so zero text touches borders)
        dl.rounded_rectangle((10, 8, 376, 32), radius=5, fill=(122, 10, 10), outline=(255, 160, 155))
        dl.text((18, 13), "BASELINE: Current Signal + Mountainview Ramp", fill=(255, 255, 255), font=f_sub)

        dr.rounded_rectangle((10, 8, 526, 32), radius=5, fill=(31, 78, 38), outline=(145, 206, 68))
        dr.text((18, 13), "PHASE 2 FINAL (FIX F2): 4-Leg 2×1 RB + Waldron Slip + Metering", fill=(255, 255, 255), font=f_sub)

        # Live rolling HUD pills at bottom of each panel
        dl.rounded_rectangle((10, ph - 32, pw - 10, ph - 6), radius=5, fill=(15, 23, 34))
        dl.text((18, ph - 26), f"LIVE QUEUED: {fb['halted']:3d} veh   |   LOCAL SPEED: {fb['avg_mph']:4.1f} mph   |   ACTIVE: {fb['active']:3d}", fill=(255, 145, 145), font=f_hud)

        meter_tag = "METER: RED" if fe["meter"] == "red" else ("METER: YEL" if fe["meter"] == "yellow" else "METER: FREE")
        dr.rounded_rectangle((10, ph - 32, pw - 10, ph - 6), radius=5, fill=(15, 23, 34))
        dr.text((18, ph - 26), f"LIVE QUEUED: {fe['halted']:3d} veh   |   SPEED: {fe['avg_mph']:4.1f} mph   |   {meter_tag}", fill=(134, 239, 172), font=f_hud)

        canvas.paste(pl, (x_l, y0))
        canvas.paste(pr, (x_r, y0))

        # Footer speed legend
        fy = hdr_h + ph + 8
        lx = 16
        for col, txt in [((239, 68, 68), "Queued (<5 mph)"), ((245, 158, 11), "Slow (5–18 mph)"), ((34, 197, 94), "Free-Flow (>18 mph)")]:
            draw.rectangle((lx, fy + 2, lx + 12, fy + 14), fill=col, outline=(255, 255, 255))
            draw.text((lx + 18, fy + 1), txt, fill=(225, 232, 240), font=f_sm)
            lx += 145
        draw.text((W - 395, fy + 1), "Playback: 7.5× real time · Eclipse SUMO 1.29 + NYS 6\" Ortho", fill=(160, 176, 195), font=f_sm)

        frame_np = np.array(canvas)
        writer.append_data(frame_np)
        # Every 2nd frame for compact looping GIF (7.5 fps)
        if i % 2 == 0:
            gif_frames.append(canvas.resize((960, int(960 * H / W)), Image.Resampling.LANCZOS).quantize(colors=128))

    writer.close()
    gif_frames[0].save(str(gif_path), save_all=True, append_images=gif_frames[1:], duration=133, loop=0, optimize=True)
    print(f"Exported MP4: {mp4_path} ({mp4_path.stat().st_size/1024:.0f} KB)")
    print(f"Exported GIF: {gif_path} ({gif_path.stat().st_size/1024:.0f} KB)")


if __name__ == "__main__":
    main()
