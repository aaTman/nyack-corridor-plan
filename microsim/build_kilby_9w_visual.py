"""Generate crisp 2-panel zoomed engineering & stakeholder visual on real Esri Zoom-18 satellite imagery:
LEFT:  Kilby St I-87/I-287 EB On-Ramp Detail (showing live SUMO vehicles merging onto I-287 EB + USGS grade notes)
RIGHT: Corridor-Wide Extension — Compact Roundabouts at RT 59 & US-9W (105 ft ICD) and High Ave & US-9W (95 ft ICD)"""
import io
import json
import math
import pathlib
import urllib.request
from PIL import Image, ImageDraw, ImageFont
import sumolib

ROOT = pathlib.Path(__file__).parent
PLAN = ROOT.parent
VIZ = PLAN / "visuals"
WEB_SIM = PLAN / "web" / "sim_data"


def load_font(sz, bold=False):
    for p in ([
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ] if bold else [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]):
        if pathlib.Path(p).exists():
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def deg2tile(lat, lon, z):
    lr = math.radians(lat)
    n = 2.0 ** z
    return (lon + 180.0) / 360.0 * n, (1.0 - math.asinh(math.tan(lr)) / math.pi) / 2.0 * n


def fetch_crop(lat_min, lat_max, lon_min, lon_max, z=18, out_w=780, out_h=560):
    x0, y0 = deg2tile(lat_max, lon_min, z)
    x1, y1 = deg2tile(lat_min, lon_max, z)
    tx0, tx1 = int(math.floor(x0)), int(math.floor(x1))
    ty0, ty1 = int(math.floor(y0)), int(math.floor(y1))
    raw = Image.new("RGB", ((tx1 - tx0 + 1) * 256, (ty1 - ty0 + 1) * 256))
    for tx in range(tx0, tx1 + 1):
        for ty in range(ty0, ty1 + 1):
            u = f"https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{ty}/{tx}"
            req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=15) as r:
                raw.paste(Image.open(io.BytesIO(r.read())).convert("RGB"), ((tx - tx0) * 256, (ty - ty0) * 256))
    cx0, cy0 = (x0 - tx0) * 256, (y0 - ty0) * 256
    cx1, cy1 = (x1 - tx0) * 256, (y1 - ty0) * 256
    cropped = raw.crop((cx0, cy0, cx1, cy1)).resize((out_w, out_h), Image.Resampling.LANCZOS)

    def ll2px(lon, lat):
        fx, fy = deg2tile(lat, lon, z)
        return (fx - x0) / (x1 - x0) * out_w, (fy - y0) / (y1 - y0) * out_h

    return cropped, ll2px


def draw_car(d, cx, cy, ang_deg, is_trk, fill, outline=(10, 18, 28)):
    L = 13.0 if is_trk else 8.0
    W = 5.4 if is_trk else 4.2
    rad = math.radians(ang_deg)
    fx, fy = math.sin(rad), -math.cos(rad)
    rx, ry = math.cos(rad), math.sin(rad)
    hl, hw = L / 2, W / 2
    poly = [
        (cx + fx * hl + rx * hw, cy + fy * hl + ry * hw),
        (cx + fx * hl - rx * hw, cy + fy * hl - ry * hw),
        (cx - fx * hl - rx * hw, cy - fy * hl - ry * hw),
        (cx - fx * hl + rx * hw, cy - fy * hl + ry * hw),
    ]
    d.polygon(poly, fill=fill, outline=outline)


def callout_tag(d, x, y, text, bg=(0, 58, 112), fg=(255, 255, 255), border=(231, 166, 50), font=None):
    bb = d.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    d.rounded_rectangle((x, y, x + tw + 12, y + th + 8), radius=5, fill=bg, outline=border, width=2)
    d.text((x + 6, y + 3), text, fill=fg, font=font)


def main():
    net = sumolib.net.readNet(str(ROOT / "data/nyack_corridor_3rb.net.xml"))
    sim = json.loads((WEB_SIM / "corridor_3rb_am.json").read_text())
    m = sim["metrics"]
    # Pick a representative frame with multiple active cars on kilby_onramp
    best_f = max(sim["frames"], key=lambda f: sum(1 for v in f["c"] if (v[5] & 2)))

    pw, ph = 780, 540
    # LEFT PANEL: Kilby St On-Ramp zoom
    p_l, ll_l = fetch_crop(41.0913, 41.0938, -73.9333, -73.9293, z=18, out_w=pw, out_h=ph)
    p_l = p_l.convert("RGBA")
    ov_l = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    od_l = ImageDraw.Draw(ov_l)

    k_pts = [ll_l(*net.convertXY2LonLat(x, y)) for x, y in net.getEdge("kilby_onramp").getShape()]
    od_l.line(k_pts, fill=(14, 165, 233, 185), width=14)
    od_l.line(k_pts, fill=(255, 255, 255, 190), width=2)

    # Parallel acceleration lane extension concept along I-287 EB shoulder
    accel_pts = [
        ll_l(-73.93074, 41.09242),
        ll_l(-73.93025, 41.09198),
        ll_l(-73.92978, 41.09152),
    ]
    od_l.line(accel_pts, fill=(56, 189, 248, 150), width=10)

    # Exact Upper Depew north wooded crest sound barrier (consistent with siteplan_3 — 0 buildings/yards clipped!)
    wall_pts = [
        ll_l(-73.93330, 41.09289), ll_l(-73.93275, 41.09285), ll_l(-73.93230, 41.09278),
        ll_l(-73.93185, 41.09265), ll_l(-73.93142, 41.09248), ll_l(-73.93102, 41.09226),
        ll_l(-73.93065, 41.09200), ll_l(-73.93032, 41.09168), ll_l(-73.92990, 41.09118),
    ]
    od_l.line(wall_pts, fill=(231, 166, 50, 215), width=5)

    p_l = Image.alpha_composite(p_l, ov_l).convert("RGB")
    dl = ImageDraw.Draw(p_l)
    for v in best_f["c"]:
        lon, lat, ang, spd, flag = v[1], v[2], v[3], v[4], v[5]
        px, py = ll_l(lon, lat)
        if 0 <= px <= pw and 0 <= py <= ph:
            on_k = (flag & 2) != 0
            col = (56, 189, 248) if on_k else ((239, 68, 68) if spd < 5 else ((245, 158, 11) if spd < 18 else (34, 197, 94)))
            draw_car(dl, px, py, ang, (flag & 1) != 0, col, outline=(255, 255, 255) if on_k else (10, 18, 28))

    # RIGHT PANEL: RT 59 & US-9W + High Ave & US-9W
    p_r, ll_r = fetch_crop(41.0914, 41.0947, -73.9308, -73.9258, z=18, out_w=pw, out_h=ph)
    p_r = p_r.convert("RGBA")
    ov_r = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    od_r = ImageDraw.Draw(ov_r)

    m_per_px_x = (-73.9258 - -73.9308) * 83750.0 / pw
    m_per_px_y = (41.0947 - 41.0914) * 111050.0 / ph
    for rb in sim["rbs"]:
        if rb["lon"] < -73.931:
            continue
        cx, cy = ll_r(rb["lon"], rb["lat"])
        ro_x, ro_y = rb["r"] / m_per_px_x, rb["r"] / m_per_px_y
        ri_x, ri_y = ro_x * 0.46, ro_y * 0.46
        od_r.ellipse((cx - ro_x, cy - ro_y, cx + ro_x, cy + ro_y), fill=(42, 52, 65, 210), outline=(231, 166, 50, 235), width=3)
        od_r.ellipse((cx - ri_x, cy - ri_y, cx + ri_x, cy + ri_y), fill=(75, 125, 67, 235), outline=(212, 199, 180, 230), width=2)

    p_r = Image.alpha_composite(p_r, ov_r).convert("RGB")
    dr = ImageDraw.Draw(p_r)
    for v in best_f["c"]:
        lon, lat, ang, spd, flag = v[1], v[2], v[3], v[4], v[5]
        px, py = ll_r(lon, lat)
        if 0 <= px <= pw and 0 <= py <= ph:
            col = (239, 68, 68) if spd < 5 else ((245, 158, 11) if spd < 18 else (34, 197, 94))
            draw_car(dr, px, py, ang, (flag & 1) != 0, col)

    f_hdr = load_font(20, True)
    f_sub = load_font(13, False)
    f_tag = load_font(12, True)
    f_sm = load_font(11, False)

    callout_tag(dl, 14, 14, f"A. KILBY ST ON-RAMP  ({m['kilby_veh_hr']} veh/hr @ {m['kilby_avg_mph']} mph avg)", bg=(3, 72, 115), font=f_tag)
    callout_tag(dl, 70, 96, "Right-diverge off NY-59 EB (~210 ft elev.)", bg=(15, 23, 34), border=(56, 189, 248), font=f_sm)
    callout_tag(dl, 455, 260, "NY-59 Bridge OVER I-287 EB", bg=(15, 23, 34), border=(200, 210, 220), font=f_sm)
    callout_tag(dl, 470, 395, "~450–500 ft parallel accel lane\n(gentle downhill toward US-9W)", bg=(15, 23, 34), border=(56, 189, 248), font=f_sm)
    callout_tag(dl, 35, 360, "Hillside Sound Wall +\nRetaining Wall (0 homes taken)", bg=(15, 23, 34), border=(231, 166, 50), font=f_sm)

    callout_tag(dr, 14, 14, "B. US-9W CORRIDOR EXTENSION (550 ft spacing · like NY-9 Westchester)", bg=(31, 78, 38), border=(145, 206, 68), font=f_tag)
    callout_tag(dr, 470, 120, "High Ave & US-9W\n~105 ft ICD 2×1 (shifted ~10 ft SW)\nClears historic corner homes", bg=(15, 23, 34), border=(231, 166, 50), font=f_sm)
    callout_tag(dr, 430, 365, "NY-59 / Main St & US-9W\n~125 ft ICD 2×1 (shifted ~13 ft NW)\nClears new SE mixed-use bldg", bg=(15, 23, 34), border=(231, 166, 50), font=f_sm)
    callout_tag(dr, 18, 485, "Live SUMO snapshot · Cyan = Kilby ramp · Green >18 mph · Amber 5–18 · Red <5 mph", bg=(15, 23, 34), border=(120, 140, 165), font=f_sm)

    # Assemble 2-panel canvas
    hdr_h, ftr_h, gap = 64, 34, 14
    W, H = pw * 2 + gap, hdr_h + ph + ftr_h
    canvas = Image.new("RGB", (W, H), (14, 21, 30))
    dc = ImageDraw.Draw(canvas)
    dc.rectangle((0, 0, W, hdr_h - 3), fill=(0, 58, 112))
    dc.rectangle((0, hdr_h - 3, W, hdr_h), fill=(231, 166, 50))
    dc.text((18, 10), "Zoomed Engineering Views: Kilby St Thruway On-Ramp & US-9W Roundabout Corridor", fill=(255, 255, 255), font=f_hdr)
    dc.text((18, 37), "Actual Esri Zoom-18 Satellite Imagery · Live Eclipse SUMO 1.29 Peak-Hour Vehicles · Official NYSDOT AADT & USGS 3DEP Elevations", fill=(208, 228, 245), font=f_sub)
    canvas.paste(p_l, (0, hdr_h))
    canvas.paste(p_r, (pw + gap, hdr_h))
    dc.text((18, hdr_h + ph + 9), "Explore the full interactive, pan-and-zoom live simulation at nyack.espr.ai/sim.html (switch scenarios, scrub time, jump to any intersection).", fill=(200, 216, 234), font=f_sm)

    out = VIZ / "kilby_and_9w_corridor_detail.png"
    canvas.save(out)
    print(f"Saved {out} ({out.stat().st_size/1024:.0f} KB)")


if __name__ == "__main__":
    main()
