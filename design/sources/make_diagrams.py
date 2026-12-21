"""Render all diagrams.

Gantt chart and the two sequence diagrams: Mermaid (mmdc).
Use case, class and activity diagrams plus the stakeholder grid: matplotlib,
so every box and arrow is placed by hand and nothing overlaps.
"""
import math
import os
import shutil
import subprocess
import textwrap

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse, FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle

import content
import mermaid_sources as ms

OUT = "/home/claude/blood-donation-agile-project/repo"
SRC = f"{OUT}/design/sources"
WORK = "/home/claude/_work/build"
os.makedirs(WORK, exist_ok=True)
os.makedirs(SRC, exist_ok=True)

TEAL = "#0f766e"
TEAL_LIGHT = "#ccfbf1"
INK = "#0f172a"
GREY = "#475569"


def mermaid(name, text, dest_dir, width=1600, scale=2):
    mmd = f"{WORK}/{name}.mmd"
    with open(mmd, "w", encoding="utf-8") as f:
        f.write(text)
    png = f"{dest_dir}/{name}.png"
    cfg = f"{WORK}/puppeteer.json"
    with open(cfg, "w") as f:
        f.write('{"args": ["--no-sandbox"]}')
    r = subprocess.run(["mmdc", "-i", mmd, "-o", png, "-w", str(width), "-s", str(scale), "-b", "white", "-p", cfg],
                       capture_output=True, text=True)
    print(name, "->", "ok" if r.returncode == 0 else r.stderr[-400:])
    shutil.copy(mmd, f"{SRC}/{name}.mmd")


# ----------------------------------------------------------- shared helpers
def ellipse_edge(cx, cy, a, b, tx, ty):
    dx, dy = tx - cx, ty - cy
    t = 1.0 / math.sqrt((dx / a) ** 2 + (dy / b) ** 2)
    return cx + dx * t, cy + dy * t


def rect_edge(cx, cy, w, h, tx, ty):
    dx, dy = tx - cx, ty - cy
    sx = (w / 2) / abs(dx) if dx else 1e9
    sy = (h / 2) / abs(dy) if dy else 1e9
    s = min(sx, sy)
    return cx + dx * s, cy + dy * s


def arrow(ax, p1, p2, dashed=False, head="-|>", lw=1.2, color=GREY, z=2):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle=head, mutation_scale=11, lw=lw,
                                 ls=(0, (5, 3)) if dashed else "-", color=color, zorder=z,
                                 shrinkA=0, shrinkB=0))


def polyline(ax, pts, dashed=False, head="-|>", lw=1.2, color=GREY, z=2):
    """Orthogonal path: straight segments with an arrowhead on the last one."""
    for a, b in zip(pts[:-2], pts[1:-1]):
        ax.plot([a[0], b[0]], [a[1], b[1]], color=color, lw=lw, ls=(0, (5, 3)) if dashed else "-", zorder=z,
                solid_capstyle="butt")
    arrow(ax, pts[-2], pts[-1], dashed=dashed, head=head, lw=lw, color=color, z=z)


def label(ax, x, y, text, size=8, italic=False, bg=True, color=INK, ha="center", va="center", weight="normal"):
    ax.text(x, y, text, fontsize=size, ha=ha, va=va, style="italic" if italic else "normal", color=color,
            fontweight=weight, bbox=dict(fc="white", ec="none", pad=1.2) if bg else None, zorder=6)


# -------------------------------------------------------------- use case
def usecase_diagram(path):
    fig, ax = plt.subplots(figsize=(10.5, 6.5))
    ax.set_xlim(0, 18.2)
    ax.set_ylim(0, 10.4)
    ax.axis("off")
    ax.add_patch(Rectangle((3.3, 0.35), 11.6, 9.7, fill=False, ec="#334155", lw=1.6))
    ax.text(9.1, 9.65, "Blood Donation System", ha="center", va="center", fontsize=11.5, fontweight="bold", color=INK)

    A, B = 1.4, 0.5
    uc = {
        "register": (5.0, 8.4, "Register as donor"),
        "search": (5.0, 6.6, "Search donors"),
        "request": (5.0, 4.6, "Submit blood request"),
        "track": (5.0, 2.8, "Track blood requests"),
        "stock": (5.0, 1.2, "View blood stock"),
        "elig": (9.3, 7.6, "Check eligibility"),
        "compat": (9.3, 5.8, "Include compatible\ngroups"),
        "match": (9.3, 4.4, "View matching donors"),
        "login": (9.3, 1.9, "Log in as admin"),
        "manage": (13.1, 5.9, "Complete or cancel\nrequest"),
        "delete": (13.1, 3.8, "Delete donor"),
    }
    actors = {"donor": (1.5, 7.3, "Donor"), "patient": (1.5, 3.0, "Patient /\nRelative"), "admin": (17.0, 4.4, "Administrator")}

    def c(k):
        return uc[k][0], uc[k][1]

    for who, k in [("donor", "register"), ("donor", "search"), ("patient", "search"), ("patient", "request"),
                   ("patient", "track"), ("patient", "stock"), ("admin", "manage"), ("admin", "delete")]:
        x, y, _ = actors[who]
        sx = x + (0.35 if x < 8 else -0.35)
        ex, ey = ellipse_edge(*c(k), A, B, sx, y + 0.3)
        ax.plot([sx, ex], [y + 0.3, ey], color=GREY, lw=1.2, zorder=1)

    def dashed(src, dst, text, t=0.5, dy=0.17):
        p1 = ellipse_edge(*c(src), A, B, *c(dst))
        p2 = ellipse_edge(*c(dst), A, B, *c(src))
        arrow(ax, p1, p2, dashed=True)
        label(ax, p1[0] + (p2[0] - p1[0]) * t, p1[1] + (p2[1] - p1[1]) * t + dy, text, size=7.5, italic=True)

    dashed("search", "elig", "<<include>>")
    dashed("compat", "search", "<<extend>>")
    dashed("request", "match", "<<include>>")
    dashed("manage", "login", "<<include>>", t=0.72, dy=0.2)
    dashed("delete", "login", "<<include>>", t=0.5, dy=-0.22)

    for k, (x, y, text) in uc.items():
        ax.add_patch(Ellipse((x, y), 2 * A, 2 * B, fc=TEAL_LIGHT, ec=TEAL, lw=1.4, zorder=3))
        ax.text(x, y, text, ha="center", va="center", fontsize=7.8, color=INK, zorder=4, linespacing=1.15)

    for k, (x, y, text) in actors.items():
        ax.add_patch(plt.Circle((x, y + 1.0), 0.22, fc="white", ec=INK, lw=1.5, zorder=3))
        ax.plot([x, x], [y + 0.78, y + 0.1], color=INK, lw=1.5, zorder=3)
        ax.plot([x - 0.4, x + 0.4], [y + 0.58, y + 0.58], color=INK, lw=1.5, zorder=3)
        ax.plot([x, x - 0.35], [y + 0.1, y - 0.5], color=INK, lw=1.5, zorder=3)
        ax.plot([x, x + 0.35], [y + 0.1, y - 0.5], color=INK, lw=1.5, zorder=3)
        ax.text(x, y - 0.8, text, ha="center", va="top", fontsize=9, fontweight="bold", color=INK, linespacing=1.15)

    ax.text(9.1, 0.1, "Solid lines: the actor takes part in the use case.  Dashed arrows: include / extend relationships.",
            ha="center", fontsize=7.5, color=GREY)
    fig.savefig(path, dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("use case -> ok")


# ----------------------------------------------------------------- class
def class_diagram(path):
    fig, ax = plt.subplots(figsize=(11, 7.4))
    ax.set_xlim(0, 24.6)
    ax.set_ylim(0.3, 14.3)
    ax.axis("off")
    LH = 0.3

    def klass(cx, cy, name, attrs, methods, w, stereotype=None):
        h = 0.6 + len(attrs) * LH + 0.2 + max(len(methods), 0) * LH + 0.2
        if not methods:
            h = 0.6 + len(attrs) * LH + 0.2 + 0.25
        x0, y0 = cx - w / 2, cy - h / 2
        ax.add_patch(Rectangle((x0, y0), w, h, fc="#f8fafc", ec="#334155", lw=1.3, zorder=3))
        ax.add_patch(Rectangle((x0, y0 + h - 0.6), w, 0.6, fc=TEAL_LIGHT, ec="#334155", lw=1.3, zorder=3))
        ax.text(cx, y0 + h - 0.3, name, ha="center", va="center", fontsize=9.5, fontweight="bold", color=INK, zorder=4)
        y = y0 + h - 0.6
        for a in attrs:
            y -= LH
            ax.text(x0 + 0.15, y + LH / 2 - 0.02, a, ha="left", va="center", fontsize=7.4, color=INK, zorder=4)
        y -= 0.2
        ax.plot([x0, x0 + w], [y + 0.1, y + 0.1], color="#334155", lw=1.0, zorder=4)
        for m in methods:
            y -= LH
            ax.text(x0 + 0.15, y + LH / 2 - 0.02, m, ha="left", va="center", fontsize=7.4, color=INK, zorder=4)
        return dict(cx=cx, cy=cy, w=w, h=h)

    donor = klass(2.6, 6.2, "Donor", ["- donor_id : int", "- full_name : String", "- gender : String", "- age : int",
                                       "- blood_group : String", "- mobile_number : String", "- address : String",
                                       "- last_donation_date : Date", "- email : String"], [], 4.6)
    donation = klass(9.0, 6.2, "Donation", ["- donation_id : int", "- donation_date : Date", "- units_donated : int"], [], 3.6)
    bank = klass(15.5, 6.2, "BloodBank", ["- bloodbank_id : int", "- bloodbank_name : String", "- city : String",
                                           "- contact_number : String", "- manager_name : String"], [], 4.3)
    req = klass(22.2, 8.8, "BloodRequest", ["- request_id : int", "- patient_name : String", "- blood_group : String",
                                             "- units_required : int", "- request_date : Date", "- status : String"],
                ["+ markCompleted()", "+ cancel()"], 4.0)
    stock = klass(22.2, 3.3, "BloodStock", ["- stock_id : int", "- blood_group : String", "- available_units : int"],
                  ["+ status() : String"], 4.0)
    match = klass(4.6, 12.9, "MatchingService", ["+ COMPATIBLE_DONORS : Map"],
                  ["+ findDonors(group, city, options) : List"], 6.2)
    rules = klass(13.0, 12.9, "EligibilityRules", ["+ MIN_AGE = 18", "+ MAX_AGE = 60", "+ GAP_DAYS = 90"],
                  ["+ check(donor, today) : Result"], 4.4)
    admin = klass(22.2, 12.9, "Administrator", [], ["+ login(password) : bool", "+ completeRequest(id)",
                                                     "+ cancelRequest(id)", "+ deleteDonor(id)"], 4.0)

    def edge(a, b, text, ma=None, mb=None, dashed=False, dy=0.3):
        p1 = rect_edge(a["cx"], a["cy"], a["w"], a["h"], b["cx"], b["cy"])
        p2 = rect_edge(b["cx"], b["cy"], b["w"], b["h"], a["cx"], a["cy"])
        arrow(ax, p1, p2, dashed=dashed, head="->" if dashed else "-", lw=1.2)
        mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
        label(ax, mx, my + dy, text, size=8, italic=True)
        ux, uy = p2[0] - p1[0], p2[1] - p1[1]
        n = math.hypot(ux, uy)
        ux, uy = ux / n, uy / n
        nx, ny = -uy, ux
        if ma:
            ax.text(p1[0] + ux * 0.45 - nx * 0.3, p1[1] + uy * 0.45 - ny * 0.3, ma, fontsize=8, ha="center", va="center", color=INK, zorder=6)
        if mb:
            ax.text(p2[0] - ux * 0.45 - nx * 0.3, p2[1] - uy * 0.45 - ny * 0.3, mb, fontsize=8, ha="center", va="center", color=INK, zorder=6)

    edge(donor, donation, "makes", "1", "0..*")
    edge(donation, bank, "received at", "0..*", "1")
    edge(bank, stock, "holds", "1", "0..*", dy=0.0)
    edge(bank, req, "handles", "1", "0..*", dy=0.0)
    edge(match, rules, "uses", dashed=True)
    # vertical / orthogonal dependencies
    polyline(ax, [(1.9, match["cy"] - match["h"] / 2), (1.9, donor["cy"] + donor["h"] / 2)], dashed=True, head="->")
    label(ax, 1.9, 10.0, "filters", size=8, italic=True)
    arrow(ax, (admin["cx"], admin["cy"] - admin["h"] / 2), (req["cx"], req["cy"] + req["h"] / 2), dashed=True, head="->")
    label(ax, 22.2, 11.1, "manages", size=8, italic=True)
    polyline(ax, [(admin["cx"] - admin["w"] / 2, 11.5), (19.0, 11.5), (19.0, 10.5), (3.6, 10.5),
                  (3.6, donor["cy"] + donor["h"] / 2)], dashed=True, head="->")
    label(ax, 10.5, 10.5, "deletes", size=8, italic=True)

    fig.savefig(path, dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("class diagram -> ok")


# -------------------------------------------------------------- activity
def activity_diagram(path):
    fig, ax = plt.subplots(figsize=(12.6, 7.0))
    XMAX = 21.2
    ax.set_xlim(0, XMAX)
    ax.set_ylim(0.2, 11.3)
    ax.axis("off")

    lanes = [("Visitor\n(patient or relative)", 7.7, 11.0, "#f0fdfa"), ("System", 4.2, 7.7, "#f8fafc"), ("Administrator", 0.5, 4.2, "#fffbeb")]
    for name, y0, y1, color in lanes:
        ax.add_patch(Rectangle((0.0, y0), XMAX, y1 - y0, fc=color, ec="#334155", lw=1.2, zorder=0))
        ax.add_patch(Rectangle((0.0, y0), 1.1, y1 - y0, fc="#e2e8f0", ec="#334155", lw=1.2, zorder=0))
        ax.text(0.55, (y0 + y1) / 2, name, rotation=90, ha="center", va="center", fontsize=8.5, fontweight="bold", color=INK)

    def box(cx, cy, text, w=2.6, h=1.0, wrap=20):
        ax.add_patch(FancyBboxPatch((cx - w / 2, cy - h / 2), w, h, boxstyle="round,pad=0,rounding_size=0.3",
                                    fc="white", ec=TEAL, lw=1.4, zorder=3))
        ax.text(cx, cy, textwrap.fill(text, wrap), ha="center", va="center", fontsize=7.6, color=INK, zorder=4, linespacing=1.15)
        return dict(cx=cx, cy=cy, w=w, h=h)

    def diamond(cx, cy, text, hw=1.3, hh=0.85):
        ax.add_patch(Polygon([(cx, cy + hh), (cx + hw, cy), (cx, cy - hh), (cx - hw, cy)], fc="#fef3c7", ec="#b45309", lw=1.4, zorder=3))
        ax.text(cx, cy, textwrap.fill(text, 12), ha="center", va="center", fontsize=7.6, color=INK, zorder=4, linespacing=1.1)
        return dict(cx=cx, cy=cy, hw=hw, hh=hh)

    sy, ey = 9.35, 2.35
    ax.add_patch(plt.Circle((2.0, sy), 0.32, fc="#111", ec="#111", zorder=3))
    v1 = box(3.9, sy, "Open the Request Blood page", w=2.3)
    v2 = box(6.8, sy, "Enter patient name, blood group, units and blood bank", w=3.0, h=1.3, wrap=22)
    v3 = box(9.6, sy, "Press Submit", w=1.9)
    s1 = box(9.6, 5.95, "Validate the inputs", w=2.2)
    d1 = diamond(12.4, 5.95, "All inputs valid?")
    s2 = box(6.8, 4.95, "Show error messages", w=2.6)
    s3 = box(16.1, 5.95, "Save the request as Pending and find eligible donors (incl. compatible groups)", w=3.4, h=1.5, wrap=24)
    s5 = box(19.55, 5.95, "Show the list of matching donors", w=2.3, h=1.3, wrap=16)
    v4 = box(19.55, sy, "Contact a matching donor", w=2.3, h=1.1, wrap=16)
    a1 = box(19.55, ey, "Log in and review the pending request", w=2.3, h=1.3, wrap=16)
    d2 = diamond(15.4, ey, "Blood arranged?", hw=1.35)
    a2 = box(11.3, 3.2, "Mark request Completed", w=2.6, h=0.9)
    a3 = box(11.3, 1.5, "Mark request Cancelled", w=2.6, h=0.9)
    # end node
    ex = 7.2
    ax.add_patch(plt.Circle((ex, ey), 0.42, fc="white", ec="#111", lw=1.6, zorder=3))
    ax.add_patch(plt.Circle((ex, ey), 0.27, fc="#111", ec="#111", zorder=4))

    r = lambda b: b["cx"] + b["w"] / 2
    l = lambda b: b["cx"] - b["w"] / 2
    top = lambda b: b["cy"] + b["h"] / 2
    bot = lambda b: b["cy"] - b["h"] / 2

    arrow(ax, (2.32, sy), (l(v1), sy), lw=1.3, color="#111")
    arrow(ax, (r(v1), sy), (l(v2), sy), lw=1.3, color="#111")
    arrow(ax, (r(v2), sy), (l(v3), sy), lw=1.3, color="#111")
    arrow(ax, (v3["cx"], bot(v3)), (s1["cx"], top(s1)), lw=1.3, color="#111")
    arrow(ax, (r(s1), 5.95), (d1["cx"] - d1["hw"], 5.95), lw=1.3, color="#111")
    # No branch: down from the decision, left to the error box, then back up to the form
    polyline(ax, [(d1["cx"], 5.95 - d1["hh"]), (d1["cx"], s2["cy"]), (r(s2), s2["cy"])], lw=1.3, color="#111")
    label(ax, d1["cx"] + 0.45, 4.95, "No", size=8.5, weight="bold")
    arrow(ax, (s2["cx"], top(s2)), (v2["cx"], bot(v2)), lw=1.3, color="#111")
    arrow(ax, (d1["cx"] + d1["hw"], 5.95), (l(s3), 5.95), lw=1.3, color="#111")
    label(ax, 14.0, 6.3, "Yes", size=8.5, weight="bold", bg=False)
    arrow(ax, (r(s3), 5.95), (l(s5), 5.95), lw=1.3, color="#111")
    arrow(ax, (s5["cx"], top(s5)), (v4["cx"], bot(v4)), lw=1.3, color="#111")
    polyline(ax, [(r(v4), sy), (20.95, sy), (20.95, ey), (r(a1), ey)], lw=1.3, color="#111")
    arrow(ax, (l(a1), ey), (d2["cx"] + d2["hw"], ey), lw=1.3, color="#111")
    polyline(ax, [(d2["cx"] - d2["hw"], ey), (13.2, ey), (13.2, a2["cy"]), (r(a2), a2["cy"])], lw=1.3, color="#111")
    polyline(ax, [(13.2, ey), (13.2, a3["cy"]), (r(a3), a3["cy"])], lw=1.3, color="#111")
    label(ax, 13.55, 3.0, "Yes", size=8.5, weight="bold", bg=False)
    label(ax, 13.55, 1.75, "No", size=8.5, weight="bold", bg=False)
    polyline(ax, [(l(a2), a2["cy"]), (ex, a2["cy"]), (ex, ey + 0.42)], lw=1.3, color="#111")
    polyline(ax, [(l(a3), a3["cy"]), (ex, a3["cy"]), (ex, ey - 0.42)], lw=1.3, color="#111")

    fig.savefig(path, dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("activity diagram -> ok")


# ------------------------------------------------------ stakeholder grid
def stakeholder_grid(path):
    fig, ax = plt.subplots(figsize=(7.2, 5.6))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 10)
    ax.axhline(5, color="#94a3b8", lw=1.2)
    ax.axvline(5, color="#94a3b8", lw=1.2)
    for x, y, t in [(0.2, 9.6, "KEEP SATISFIED"), (5.2, 9.6, "MANAGE CLOSELY"), (0.2, 0.35, "MONITOR"), (5.2, 0.35, "KEEP INFORMED")]:
        ax.text(x, y, t, fontsize=9.5, fontweight="bold", color=TEAL, va="center")
    colors = {"Manage closely": "#dc2626", "Keep satisfied": "#d97706", "Keep informed": "#2563eb", "Monitor": "#64748b"}
    for i, s in enumerate(content.STAKEHOLDERS, start=1):
        gx, gy, strategy = s[6], s[7], s[5]
        ax.scatter(gx, gy, s=300, color=colors[strategy], zorder=3, edgecolor="white", linewidth=1.5)
        ax.text(gx, gy, str(i), ha="center", va="center", color="white", fontsize=9, fontweight="bold", zorder=4)
    ax.set_xlabel("Interest in the project (low to high)", fontsize=9.5)
    ax.set_ylabel("Influence over the project (low to high)", fontsize=9.5)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_color("#94a3b8")
    handles = [plt.Line2D([0], [0], marker="o", color="w", markerfacecolor=c, markersize=10, label=k) for k, c in colors.items()]
    ax.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.5, -0.19), ncol=4, frameon=False, fontsize=8.5)
    fig.savefig(path, dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("stakeholder grid -> ok")


if __name__ == "__main__":
    for stale in ("class_diagram.mmd", "activity_diagram.mmd"):
        try:
            os.remove(f"{SRC}/{stale}")
        except FileNotFoundError:
            pass
    mermaid("gantt_chart", ms.GANTT, f"{OUT}/planning", width=1100, scale=3)
    mermaid("sequence_request_blood", ms.SEQ_REQUEST, f"{OUT}/design", width=1200)
    mermaid("sequence_register_donor", ms.SEQ_REGISTER, f"{OUT}/design", width=1100)
    usecase_diagram(f"{OUT}/design/use_case_diagram.png")
    class_diagram(f"{OUT}/design/class_diagram.png")
    activity_diagram(f"{OUT}/design/activity_diagram.png")
    stakeholder_grid(f"{OUT}/requirements/stakeholder_grid.png")
    shutil.copy(__file__, f"{SRC}/make_diagrams.py")
    shutil.copy(f"{os.path.dirname(__file__)}/mermaid_sources.py", f"{SRC}/mermaid_sources.py")
