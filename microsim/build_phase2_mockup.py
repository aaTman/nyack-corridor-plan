"""High-craft, textured architectural & civil engineering plan mockup of the Phase 2 Final Recommended Design (Fix F2):
4-Leg 2x1 Hybrid ('Turbo') Roundabout + I-87 SB Off-Ramp Y-Split Bypass + Waldron NB Right-Turn Slip Lane + FHWA Part-Time Queue-Triggered Metering,
rendered to-scale directly on actual 6-inch NYS GIS aerial orthoimagery."""
import math
import pathlib
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.path import Path
from PIL import Image, ImageFilter

PLAN_DIR = pathlib.Path(__file__).resolve().parent.parent
SITE_DIR = PLAN_DIR / "site_imagery"
VIZ_DIR = PLAN_DIR / "visuals"
VIZ_DIR.mkdir(parents=True, exist_ok=True)

BBOX_Z = (-73.9378, 41.0935, -73.9343, 41.0954)
W_Z, H_Z = 1800, 1296


def lonlat_to_px(lon, lat):
    x1, y1, x2, y2 = BBOX_Z
    return (lon - x1) / (x2 - x1) * W_Z, (1.0 - (lat - y1) / (y2 - y1)) * H_Z


def draw_curved_road(ax, pts_px, width_px, color="#3b424b", curb_color="#d8dde3", curb_w=4, alpha=0.96, z=8):
    """Draw a smooth Bezier/polyline road with realistic light concrete curbs and subtle asphalt texture."""
    xs, ys = zip(*pts_px)
    # Soft drop shadow underneath
    ax.plot([x + 2 for x in xs], [y + 3 for y in ys], color="#000000", lw=width_px + curb_w + 2,
            solid_capstyle="round", solid_joinstyle="round", alpha=0.22, zorder=z - 1)
    # Concrete curb edge
    ax.plot(xs, ys, color=curb_color, lw=width_px + curb_w,
            solid_capstyle="butt", solid_joinstyle="round", alpha=alpha, zorder=z)
    # Asphalt roadway
    ax.plot(xs, ys, color=color, lw=width_px,
            solid_capstyle="butt", solid_joinstyle="round", alpha=alpha, zorder=z + 0.2)


def draw_tree(ax, cx, cy, r_px, rng, z=15, evergreen=False):
    """Draw a realistic layered aerial tree canopy with directional sun shadow (matching NYS ortho sun from SSW)."""
    # Soft cast shadow to NNE
    ax.add_patch(patches.Circle((cx + r_px * 0.35, cy - r_px * 0.30), r_px * 1.02,
                                facecolor="#101812", edgecolor="none", alpha=0.32, zorder=z - 0.5))
    # Outer canopy
    base_col = "#244d2a" if evergreen else "#356634"
    mid_col = "#346e38" if evergreen else "#4c8544"
    hi_col = "#56964c" if evergreen else "#76ad5e"
    ax.add_patch(patches.Circle((cx, cy), r_px, facecolor=base_col, edgecolor="#1c3b20", lw=0.7, alpha=0.94, zorder=z))
    # Organic foliage clusters
    for _ in range(5):
        ang = rng.uniform(0, 2 * math.pi)
        dist = rng.uniform(0.18, 0.48) * r_px
        ax.add_patch(patches.Circle((cx + math.cos(ang)*dist, cy + math.sin(ang)*dist),
                                    r_px * rng.uniform(0.42, 0.62), facecolor=mid_col, edgecolor="none", alpha=0.78, zorder=z + 0.1))
    # Sunlit crown highlight on SSW side
    ax.add_patch(patches.Circle((cx - r_px * 0.22, cy + r_px * 0.20), r_px * 0.48,
                                facecolor=hi_col, edgecolor="none", alpha=0.68, zorder=z + 0.2))


def draw_yield_teeth(ax, cx, cy, ux, uy, px_u, py_u, span_px, count=5, z=14):
    """Draw crisp FHWA white yield shark-tooth triangles across a roundabout entry."""
    for off in np.linspace(-span_px, span_px, count):
        bx = cx + off * px_u
        by = cy + off * py_u
        tri = [
            (bx + 4.5 * ux, by + 4.5 * uy),
            (bx - 2.5 * ux + 3.0 * px_u, by - 2.5 * uy + 3.0 * py_u),
            (bx - 2.5 * ux - 3.0 * px_u, by - 2.5 * uy - 3.0 * py_u),
        ]
        ax.add_patch(patches.Polygon(tri, closed=True, facecolor="#f8fafc", edgecolor="none", alpha=0.92, zorder=z))


def build_mockup():
    img = Image.open(SITE_DIR / "ny_ortho_roundabout_closeup.jpg").convert("RGB")
    w, h = img.size
    rng = np.random.default_rng(42)

    fig, ax = plt.subplots(figsize=(15.6, 11.2), dpi=135)
    ax.imshow(img)
    ax.set_xlim(0, w)
    ax.set_ylim(h, 0)
    ax.axis("off")

    def P(lo, la):
        return lonlat_to_px(lo, la)

    m_per_px_x = (BBOX_Z[2] - BBOX_Z[0]) * 83750.0 / w
    m_per_px_y = (BBOX_Z[3] - BBOX_Z[1]) * 111050.0 / h
    def mx(m): return m / m_per_px_x
    def my(m): return m / m_per_px_y

    # Shift roundabout center ~10 ft (3m) NE into the reclaimed ramp triangle -> opens ~38 ft SE pocket for Waldron NB right-turn slip lane!
    rcx, rcy = P(-73.93605, 41.09443)

    # =========================================================================
    # 1. RECLAIMED ~1.7-ACRE NYACK GATEWAY PARK (NE QUADRANT — FORMER RAMP)
    # =========================================================================
    park_geo = [
        (-73.93598, 41.09458), (-73.93595, 41.09500), (-73.93534, 41.09512),
        (-73.93482, 41.09496), (-73.93518, 41.09446), (-73.93568, 41.09441)
    ]
    park_px = [P(lo, la) for lo, la in park_geo]
    ax.add_patch(patches.Polygon(park_px, closed=True, facecolor="#4c7a41", alpha=0.72, edgecolor="#86bd5c", lw=2.0, zorder=3))
    # Subtle rain-garden bioswale depression in center of park
    swale_geo = [(-73.93556, 41.09472), (-73.93534, 41.09478), (-73.93524, 41.09464), (-73.93548, 41.09459)]
    ax.add_patch(patches.Polygon([P(lo, la) for lo, la in swale_geo], closed=True,
                                 facecolor="#355e43", alpha=0.65, edgecolor="#73a97e", lw=1.2, zorder=4))
    # Curving bluestone pedestrian park trail linking roundabout to Old World Market frontage
    trail_geo = [(-73.93582, 41.09454), (-73.93566, 41.09480), (-73.93535, 41.09490), (-73.93506, 41.09466), (-73.93518, 41.09446)]
    tx_p, ty_p = zip(*[P(lo, la) for lo, la in trail_geo])
    ax.plot(tx_p, ty_p, color="#9e9585", lw=8.5, solid_capstyle="round", alpha=0.85, zorder=4.5)
    ax.plot(tx_p, ty_p, color="#ded8cb", lw=5.5, solid_capstyle="round", alpha=0.95, zorder=4.6)

    # Organic layered park trees with realistic shadows
    park_trees = [
        (-73.93580, 41.09491, 6.2, True),  (-73.93558, 41.09500, 6.8, False),
        (-73.93532, 41.09502, 5.8, True),  (-73.93505, 41.09493, 6.4, False),
        (-73.93572, 41.09468, 5.2, False), (-73.93518, 41.09479, 5.6, True),
        (-73.93545, 41.09452, 5.0, False), (-73.93496, 41.09484, 5.4, True),
    ]
    for tlo, tla, tr_m, evg in park_trees:
        tx, ty = P(tlo, tla)
        draw_tree(ax, tx, ty, mx(tr_m), rng, z=6, evergreen=evg)

    # Subtle red ghost trace of REMOVED Mountainview on-ramp
    old_ramp = [(-73.93612, 41.09482), (-73.93578, 41.09504), (-73.93525, 41.09508), (-73.93458, 41.09487)]
    orx, ory = zip(*[P(lo, la) for lo, la in old_ramp])
    ax.plot(orx, ory, color="#ff4d4f", lw=3.8, ls=(0, (4, 4)), alpha=0.88, zorder=7)

    # =========================================================================
    # 2. REALISTIC APPROACH ROADS + I-87 OFF-RAMP Y-SPLIT + WALDRON SLIP LANE
    # =========================================================================
    asph = "#3c434c"
    curb = "#cfd6de"

    # A. I-87 SB Off-Ramp Y-Split aligned directly onto real off-ramp pavement
    stem_px = [P(-73.93688, 41.09542), P(-73.93658, 41.09512), P(-73.93644, 41.09488)]
    wb_slip_px = [P(-73.93644, 41.09488), P(-73.93666, 41.09472), P(-73.93716, 41.09466)]
    eb_merge_px = [P(-73.93644, 41.09488), P(-73.93645, 41.09468), P(-73.93650, 41.09453)]
    draw_curved_road(ax, stem_px, 24, color=asph, curb_color=curb, z=7.5)
    draw_curved_road(ax, wb_slip_px, 16, color=asph, curb_color=curb, z=7.6)
    draw_curved_road(ax, eb_merge_px, 18, color=asph, curb_color=curb, z=7.6)

    # B. Smooth approach legs flaring seamlessly into real existing NY-59, Waldron, Mountainview
    west_59 = [P(-73.93718, 41.09468), P(-73.93660, 41.09454), (rcx, rcy)]
    east_59 = [P(-73.93505, 41.09412), P(-73.93555, 41.09427), (rcx, rcy)]
    south_w = [P(-73.93617, 41.09362), P(-73.93612, 41.09398), (rcx, rcy)]
    north_m = [P(-73.93614, 41.09500), P(-73.93610, 41.09475), (rcx, rcy)]

    draw_curved_road(ax, west_59, 54, color=asph, curb_color=curb, z=8)
    draw_curved_road(ax, east_59, 48, color=asph, curb_color=curb, z=8)
    draw_curved_road(ax, south_w, 34, color=asph, curb_color=curb, z=8)
    draw_curved_road(ax, north_m, 30, color=asph, curb_color=curb, z=8)

    # C. NEW WALDRON AVE NB CHANNELIZED RIGHT-TURN BYPASS SLIP LANE (SE QUADRANT — clears white corner building cleanly!)
    wald_slip_geo = [
        (-73.93608, 41.09376), (-73.93603, 41.09398), (-73.93595, 41.09415),
        (-73.93579, 41.09424), (-73.93554, 41.09425), (-73.93518, 41.09414)
    ]
    wald_slip_px = [P(lo, la) for lo, la in wald_slip_geo]
    draw_curved_road(ax, wald_slip_px, 18, color="#374347", curb_color="#d8dde3", z=8.6)
    ax.annotate("", xy=P(-73.93572, 41.09424), xytext=P(-73.93599, 41.09405),
                arrowprops=dict(arrowstyle="-|>", color="#86efac", lw=2.5, mutation_scale=14, connectionstyle="arc3,rad=-0.20"), zorder=16)
    ax.annotate("", xy=P(-73.93524, 41.09416), xytext=P(-73.93556, 41.09425),
                arrowprops=dict(arrowstyle="-|>", color="#86efac", lw=2.5, mutation_scale=14), zorder=16)

    # Landscaped triangular "pork-chop" pedestrian refuge island between Waldron entry and right-turn slip lane
    pork_geo = [(-73.93605, 41.09410), (-73.93597, 41.09421), (-73.93584, 41.09427), (-73.93596, 41.09414)]
    ax.add_patch(patches.Polygon([P(lo, la) for lo, la in pork_geo], closed=True,
                                 facecolor="#4B7D43", edgecolor="#ffffff", lw=1.6, zorder=15))
    # Raised zebra crosswalk across Waldron slip lane (slows right turns to <=15 mph!)
    cw_s = P(-73.93595, 41.09408)
    for k in [-4, 0, 4]:
        ax.plot([cw_s[0] - 6 + k*0.8, cw_s[0] + 6 + k*0.8], [cw_s[1] - 4 - k*1.1, cw_s[1] + 4 - k*1.1],
                color="#ffffff", lw=2.6, zorder=15.5)

    # =========================================================================
    # 3. 155 FT ICD 4-LEG 2×1 HYBRID ("TURBO") ROUNDABOUT CORE
    # =========================================================================
    r_sidewalk = 30.8
    r_bike_o = 28.0
    r_bike_i = 25.4
    r_asph = 23.6
    r_lane_div = 18.8
    r_apron = 14.0
    r_stone = 10.6
    r_green = 9.3

    # Concrete promenade sidewalk + separated green bicycle ring + curb
    ax.add_patch(patches.Ellipse((rcx + 2, rcy + 3), 2*mx(r_sidewalk), 2*my(r_sidewalk), facecolor="#000000", alpha=0.22, zorder=8.8))
    ax.add_patch(patches.Ellipse((rcx, rcy), 2*mx(r_sidewalk), 2*my(r_sidewalk), facecolor="#d9d5cc", edgecolor="#94a3b8", lw=1.2, alpha=0.95, zorder=9))
    ax.add_patch(patches.Ellipse((rcx, rcy), 2*mx(r_bike_o), 2*my(r_bike_o), facecolor="#2f7d57", edgecolor="#ffffff", lw=1.3, alpha=0.92, zorder=9.3))
    ax.add_patch(patches.Ellipse((rcx, rcy), 2*mx(r_bike_i), 2*my(r_bike_i), facecolor="#d9d5cc", edgecolor="#ffffff", lw=1.1, zorder=9.5))

    # Circulating 2-lane asphalt roadway
    ax.add_patch(patches.Ellipse((rcx, rcy), 2*mx(r_asph), 2*my(r_asph), facecolor=asph, edgecolor="#f8fafc", lw=2.4, zorder=10))
    # Concentric dashed lane divider + subtle tire-wear darkening
    ax.add_patch(patches.Ellipse((rcx, rcy), 2*mx(21.2), 2*my(21.2), facecolor="none", edgecolor="#2d333a", lw=6.0, alpha=0.35, zorder=10.3))
    ax.add_patch(patches.Ellipse((rcx, rcy), 2*mx(16.4), 2*my(16.4), facecolor="none", edgecolor="#2d333a", lw=5.5, alpha=0.35, zorder=10.3))
    ax.add_patch(patches.Ellipse((rcx, rcy), 2*mx(r_lane_div), 2*my(r_lane_div), facecolor="none", edgecolor="#f8fafc", lw=2.0, ls=(0, (7, 6)), zorder=11))

    # Textured mountable red-brick truck apron (WB-67 tractor-trailers & fire apparatus)
    ax.add_patch(patches.Ellipse((rcx, rcy), 2*mx(r_apron), 2*my(r_apron), facecolor="#9b4636", edgecolor="#ffffff", lw=2.0, zorder=12))
    ax.add_patch(patches.Ellipse((rcx, rcy), 2*mx(12.3), 2*my(12.3), facecolor="none", edgecolor="#783024", lw=1.2, ls=":", alpha=0.7, zorder=12.2))

    # Hudson Valley native bluestone monument curb ring + lush central island
    ax.add_patch(patches.Ellipse((rcx + 2, rcy + 2), 2*mx(r_stone), 2*my(r_stone), facecolor="#111", alpha=0.25, zorder=12.8))
    ax.add_patch(patches.Ellipse((rcx, rcy), 2*mx(r_stone), 2*my(r_stone), facecolor="#b4aba0", edgecolor="#595247", lw=1.6, zorder=13))
    ax.add_patch(patches.Ellipse((rcx, rcy), 2*mx(r_green), 2*my(r_green), facecolor="#4B7D43", edgecolor="#8cc55c", lw=1.1, zorder=13.5))

    # Wildflower beds + layered central shade trees inside center island
    for dx_m, dy_m, col, rad in [
        (-4.5, 2.5, "#E7A632", 1.8), (4.6, -2.2, "#E7A632", 1.7),
        (0.6, -5.2, "#e9c46a", 1.5), (-1.2, 5.0, "#f2ceae", 1.5),
    ]:
        ax.add_patch(patches.Circle((rcx + mx(dx_m), rcy + my(dy_m)), mx(rad), facecolor=col, edgecolor="none", alpha=0.88, zorder=14))
    draw_tree(ax, rcx - mx(2.2), rcy - my(1.5), mx(4.2), rng, z=14.6, evergreen=False)
    draw_tree(ax, rcx + mx(2.6), rcy + my(1.8), mx(3.6), rng, z=14.7, evergreen=True)

    # Counter-clockwise circulating arrows inside both lanes
    for ang_deg in [215, 305, 35, 125]:
        a1, a2 = math.radians(ang_deg - 9), math.radians(ang_deg + 13)
        for r_ring in [16.4, 21.2]:
            p1 = (rcx + mx(r_ring * math.cos(a1)), rcy - my(r_ring * math.sin(a1)))
            p2 = (rcx + mx(r_ring * math.cos(a2)), rcy - my(r_ring * math.sin(a2)))
            ax.annotate("", xy=p2, xytext=p1,
                        arrowprops=dict(arrowstyle="-|>", color="#f8fafc", lw=1.7, mutation_scale=10), zorder=16)

    # Splitter islands, zebra crosswalks, RRFB beacons & shark-tooth yield lines on all 4 legs
    for ang_deg, is_two_lane in [(164.0, True), (-16.0, True), (-92.0, False), (94.0, False)]:
        ang = math.radians(ang_deg)
        ux, uy = math.cos(ang), -math.sin(ang)
        px_u, py_u = -uy, ux

        # Raised landscaped splitter refuge island
        s_in = (rcx + mx(26.4 * ux), rcy + my(26.4 * uy))
        s_out = (rcx + mx(39.0 * ux), rcy + my(39.0 * uy))
        hw_in, hw_out = 2.6, 1.3
        poly = [
            (s_in[0] + mx(hw_in * px_u), s_in[1] + my(hw_in * py_u)),
            (s_out[0] + mx(hw_out * px_u), s_out[1] + my(hw_out * py_u)),
            (s_out[0] - mx(hw_out * px_u), s_out[1] - my(hw_out * py_u)),
            (s_in[0] - mx(hw_in * px_u), s_in[1] - my(hw_in * py_u)),
        ]
        ax.add_patch(patches.Polygon(poly, closed=True, facecolor="#4B7D43", edgecolor="#ffffff", lw=1.6, zorder=15))

        # Zebra crosswalk bars at radial 32.5m
        cw_r = 32.5
        span = 9.5 if is_two_lane else 5.8
        for off in np.linspace(-span, span, 7 if is_two_lane else 5):
            if abs(off) < 1.9:
                continue
            bx = rcx + mx(cw_r * ux + off * px_u)
            by = rcy + my(cw_r * uy + off * py_u)
            ax.plot([bx - mx(1.8 * ux), bx + mx(1.8 * ux)],
                    [by - my(1.8 * uy), by + my(1.8 * uy)],
                    color="#ffffff", lw=3.0, solid_capstyle="butt", zorder=14.5)

        # Yield shark-tooth triangles on the entry half of each leg (right-hand side facing inward)
        yt_c = (rcx + mx(24.6 * ux - (5.2 if is_two_lane else 3.2) * px_u),
                rcy + my(24.6 * uy - (5.2 if is_two_lane else 3.2) * py_u))
        draw_yield_teeth(ax, yt_c[0], yt_c[1], -ux, -uy, px_u, py_u,
                         mx(3.8 if is_two_lane else 2.2), count=5 if is_two_lane else 3, z=15.2)

        # RRFB amber beacons on 2-lane NY-59 crosswalks
        if is_two_lane:
            for side in (-1, 1):
                rx_b = rcx + mx(cw_r * ux + side * (span + 2.4) * px_u)
                ry_b = rcy + my(cw_r * uy + side * (span + 2.4) * py_u)
                ax.scatter([rx_b], [ry_b], s=95, color="#E7A632", edgecolor="#003A70", lw=1.8, zorder=17)

    # =========================================================================
    # 4. FHWA PART-TIME QUEUE-TRIGGERED ROUNDABOUT METERING SYSTEM (FIX F2!)
    # =========================================================================
    # Inductive queue detector loop on Waldron NB left/thru lane (~115 ft south of yield line)
    ql_x, ql_y = P(-73.93613, 41.09392)
    ax.add_patch(patches.FancyBboxPatch((ql_x - 8, ql_y - 16), 16, 32, boxstyle="round,pad=1.5",
                                        facecolor="rgba(56,189,248,0.22)" if False else "#0ea5e9", alpha=0.35,
                                        edgecolor="#38bdf8", lw=2.2, zorder=16))
    ax.add_patch(patches.Rectangle((ql_x - 7, ql_y - 14), 14, 28, facecolor="none", edgecolor="#7dd3fc", lw=2.2, zorder=16.5))
    ax.text(ql_x - 16, ql_y + 2, "Queue Loop", color="#7dd3fc", fontsize=8.0, fontweight="bold", ha="right", va="center",
            bbox=dict(boxstyle="round,pad=0.22", facecolor="#033859", edgecolor="#38bdf8", lw=0.9, alpha=0.92), zorder=18)

    # Upstream Part-Time Metering stop bar + overhead amber/red signal head on NY-59 EB (~120 ft west of circle)
    ms_x, ms_y = P(-73.93678, 41.09459)
    # White stop bar across NY-59 EB lanes
    ax.plot([ms_x - 4, ms_x + 5], [ms_y + 2, ms_y + 26], color="#ffffff", lw=4.5, zorder=15.5)
    # Overhead 2-aspect metering signal housing
    ax.add_patch(patches.FancyBboxPatch((ms_x - 16, ms_y - 18), 32, 16, boxstyle="round,pad=2",
                                        facecolor="#0f172a", edgecolor="#f59e0b", lw=1.8, zorder=18))
    ax.scatter([ms_x - 7, ms_x + 7], [ms_y - 10, ms_y - 10], s=42, c=["#ef4444", "#f59e0b"], zorder=19)

    # Subtle cyan wireless/conduit arc linking Waldron Queue Loop -> NY-59 EB Metering Signal
    conduit_x = [ql_x - 8, ql_x - 95, ms_x - 20, ms_x - 4]
    conduit_y = [ql_y, ql_y - 25, ms_y + 45, ms_y + 2]
    # Smooth quadratic curve
    t_vals = np.linspace(0, 1, 40)
    cx_q = (1-t_vals)**2 * (ql_x - 10) + 2*(1-t_vals)*t_vals * (ql_x - 165) + t_vals**2 * (ms_x - 2)
    cy_q = (1-t_vals)**2 * ql_y + 2*(1-t_vals)*t_vals * (ql_y - 45) + t_vals**2 * (ms_y + 2)
    ax.plot(cx_q, cy_q, color="#38bdf8", lw=2.2, ls=(0, (5, 4)), alpha=0.92, zorder=16)

    # Cyan flow arrows on Off-Ramp Y-Split
    ax.annotate("", xy=P(-73.93706, 41.09468), xytext=P(-73.93656, 41.09480),
                arrowprops=dict(arrowstyle="-|>", color="#38bdf8", lw=2.6, mutation_scale=15), zorder=16)
    ax.annotate("", xy=P(-73.93650, 41.09454), xytext=P(-73.93644, 41.09482),
                arrowprops=dict(arrowstyle="-|>", color="#38bdf8", lw=2.6, mutation_scale=15), zorder=16)

    # =========================================================================
    # 5. CRISP, NON-OVERLAPPING ARCHITECTURAL CALLOUTS
    # =========================================================================
    st_nvy = dict(boxstyle="round,pad=0.45", facecolor="#002b54", edgecolor="#E7A632", lw=1.6, alpha=0.95)
    st_sky = dict(boxstyle="round,pad=0.42", facecolor="#034873", edgecolor="#7dd3fc", lw=1.4, alpha=0.95)
    st_grn = dict(boxstyle="round,pad=0.42", facecolor="#1f4620", edgecolor="#91ce44", lw=1.4, alpha=0.95)
    st_amb = dict(boxstyle="round,pad=0.42", facecolor="#6b3406", edgecolor="#f59e0b", lw=1.4, alpha=0.95)

    ax.annotate("I-87 SB OFF-RAMP Y-SPLIT BYPASS\n• Free-flow WB slip bypasses circle (0s wait)\n• Dedicated 3rd EB lane feeds cleanly into ring\n• Off-ramp delay: 176s → 18.4s (517/517 served)",
                xy=P(-73.93650, 41.09490), xytext=P(-73.93774, 41.09504),
                color="white", fontsize=8.8, fontweight="bold", bbox=st_sky,
                arrowprops=dict(arrowstyle="->", color="#7dd3fc", lw=1.9), zorder=21)

    ax.annotate("FHWA PART-TIME METERING SIGNAL\n• Dark/off 90% of day (pure roundabout)\n• Peak only: 12s red pause when ≥2 cars\n  queue on Waldron NB (active 17% of peak)\n• Flushes Waldron Left/Thru: 554s → 61.5s!",
                xy=(ms_x - 14, ms_y - 6), xytext=P(-73.93774, 41.09405),
                color="white", fontsize=8.7, fontweight="bold", bbox=st_amb,
                arrowprops=dict(arrowstyle="->", color="#f59e0b", lw=1.9), zorder=21)

    ax.annotate("REMOVED MOUNTAINVIEW RAMP\n(7,084/d relocated to Kilby St)\nReclaimed as ~1.7-ac Gateway Park\nw/ trails, shade trees & bioswale",
                xy=P(-73.93550, 41.09484), xytext=P(-73.93518, 41.09515),
                color="white", fontsize=8.8, fontweight="bold", bbox=st_grn,
                arrowprops=dict(arrowstyle="->", color="#91ce44", lw=1.9), zorder=21)

    ax.annotate("WALDRON NB RIGHT-TURN SLIP + LOOP\n• 12 ft channelized bypass serves 56% of\n  Waldron traffic (→ NY-59 EB & Kilby ramp)\n• Right-turn delay: 526s → 22.1s (−96%!)\n• Raised crosswalk + pork-chop refuge island",
                xy=P(-73.93593, 41.09408), xytext=P(-73.93540, 41.09370),
                color="white", fontsize=8.8, fontweight="bold", bbox=st_grn,
                arrowprops=dict(arrowstyle="->", color="#91ce44", lw=1.9), zorder=21)

    ax.annotate("155 FT ICD 4-LEG 2×1 HYBRID ROUNDABOUT\n• 2 lanes NY-59 EB/WB · 1 lane Waldron/Mtnview\n• Shifted ~10 ft NE into ramp ROW (38 ft SE pocket)\n• Brick truck apron, RRFB crosswalks & bike ring",
                xy=(rcx + mx(12), rcy - my(4)), xytext=P(-73.93522, 41.09430),
                color="white", fontsize=8.7, fontweight="bold", bbox=st_nvy,
                arrowprops=dict(arrowstyle="->", color="#E7A632", lw=1.9), zorder=21)

    # Top title banner + bottom verified SUMO summary bar
    ax.text(24, 34, "PHASE 2 (FINAL RECOMMENDED — FIX F2): 4-LEG 2×1 HYBRID ROUNDABOUT + OFF-RAMP & WALDRON SLIP BYPASSES + PART-TIME METERING",
            color="white", fontsize=11.0, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.45", facecolor="#003A70", edgecolor="#E7A632", lw=1.6, alpha=0.95), zorder=22)

    ax.text(24, h - 22,
            "SUMO 1.29 Verified: Corridor Delay −82% (184.6s → 33.7s) · Waldron 100% Served (22s R / 61.5s L-T) · Off-Ramp 18.4s (517/517) · CO₂ −42%  |  Base: NYS 6\" Ortho",
            color="white", fontsize=8.8, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.38", facecolor="#002b54", edgecolor="#91ce44", lw=1.2, alpha=0.93), zorder=22)

    plt.subplots_adjust(left=0, right=1, top=1, bottom=0)
    out = VIZ_DIR / "phase2_2x1_roundabout_mockup.png"
    fig.savefig(out, dpi=135)
    plt.close(fig)
    print(f"Saved upgraded Phase 2 Fix F2 mockup: {out}")


if __name__ == "__main__":
    build_mockup()
