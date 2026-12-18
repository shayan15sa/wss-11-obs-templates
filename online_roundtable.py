#!/usr/bin/env python3
"""Online round table (Fri, December 18, 8:00 PM): host + 4 panelists from Google Meet.

    python3 online_roundtable.py

Everyone joins Meet; meet-video-extractor gives each person a window; OBS puts the five
windows into the holes of this overlay. Names, title and host come from
data/online_round_table.json (an empty host shows just "Host").

Output: online-templates/<folder>/
    roundtable.png                        2x2 panelist cameras + host camera + round-table panel
    roundtable-no-names.png               same, without the name tags on the cameras
    roundtable-panelists.png              the 4 panelists only (for when the host's camera is off):
                                          same panelist holes, the panel takes the whole right column
    roundtable-panelists-no-names.png     same, without the name tags
Previews with placeholder cameras go to online-templates/preview/<folder>/.
Held in Persian, so there is no subtitle box.
"""
import json
import build as b
import webinar as w
import online_templates as ot

R = json.loads((b.ROOT / "data" / "online_round_table.json").read_text(encoding="utf-8"))
G, TOP, BOTTOM = 24, 24, 934           # cameras run from y 24 to 934; sponsors below (958)
CW = (1432 - G - G) // 2               # 692: two panelist columns in x 24..1432
CH = (BOTTOM - TOP - G) // 2           # 443
PANELISTS = [(G + c * (CW + G), TOP + r * (CH + G), CW, CH, 16) for r in (0, 1) for c in (0, 1)]
HOST = (1456, TOP, 440, 330, 16)
PANEL = (1456, TOP + 330 + G, 440, BOTTOM - (TOP + 330 + G))
PANEL_FULL = (1456, TOP, 440, BOTTOM - TOP)   # panelists-only version: no host camera


def title_size(t):
    n = len(t)
    return 34 if n <= 40 else 30 if n <= 60 else 27 if n <= 80 else 24


def panel(rect=PANEL):
    px, py, pw, ph = rect
    host = R["host"]
    names = "".join(f'<div style="font-size:20px;font-weight:700;line-height:1.25;margin-top:8px">{n}</div>'
                    for n in R["panelists"])
    return f"""
<div class="abs" style="left:{px + 30}px;top:{py}px;width:{pw - 60}px;height:{ph}px;display:flex;flex-direction:column;justify-content:center">
  <div style="display:flex;align-items:center;gap:14px">
    <img src="../assets/logo-cream.svg" style="width:62px;display:block">
    <div class="eyebrow" style="font-size:14px;letter-spacing:.2em;color:var(--tan);line-height:1.4">{R['kind']}<br>
      <span style="color:var(--cream)">{b.C['title1']} {b.C['title2']}</span></div>
  </div>
  <div style="font-size:{title_size(R['title'])}px;font-weight:800;line-height:1.1;letter-spacing:-.015em;margin-top:22px;text-wrap:balance">{R['title']}</div>
  <div style="width:72px;height:4px;border-radius:2px;background:var(--copper);margin:22px 0 14px"></div>
  {f'<div class="eyebrow" style="font-size:13px;letter-spacing:.2em;color:var(--tan)">Host</div><div style="font-size:20px;font-weight:700;margin:6px 0 16px">{host}</div>' if host else ''}
  <div class="eyebrow" style="font-size:13px;letter-spacing:.2em;color:var(--tan)">Panelists</div>
  {names}
</div>"""


def body(tags=True, host=True):
    cams, rect = (PANELISTS + [HOST], PANEL) if host else (PANELISTS, PANEL_FULL)
    out = ot.base(cams, [rect]) + panel(rect)
    if tags:
        for (x, y, cw, ch, _), name in zip(PANELISTS, R["panelists"]):
            out += w.cam_tag(x + 24, y + ch - 58, name)
    if tags and host:
        hx, hy, hw, hh, _ = HOST
        out += w.cam_tag(hx + 24, hy + hh - 58, f"Host · {R['host']}" if R["host"] else "Host")
    return out


def placeholders(host=True):
    return ("".join(b.ph(*p[:4], f"Panelist {i + 1}", 16) for i, p in enumerate(PANELISTS))
            + (b.ph(*HOST[:4], "Host", 16) if host else ""))


def main():
    out, prev, sd = ot.OUT / R["folder"], ot.OUT / "preview" / R["folder"], b.ROOT / "scenes"
    out.mkdir(parents=True, exist_ok=True)
    prev.mkdir(parents=True, exist_ok=True)
    for name, tags, host in (("roundtable", True, True), ("roundtable-no-names", False, True),
                             ("roundtable-panelists", True, False), ("roundtable-panelists-no-names", False, False)):
        stem = f"online-rt-{name}"
        (sd / f"{stem}.html").write_text(b.page(body(tags, host), False), encoding="utf-8")
        (sd / f"{stem}.preview.html").write_text(b.page(placeholders(host) + body(tags, host), False),
                                                 encoding="utf-8")
        b.render(sd / f"{stem}.html", out / f"{name}.png")
        b.render(sd / f"{stem}.preview.html", prev / f"{name}.png")
        print("rendered", f"{R['folder']}/{name}.png")


if __name__ == "__main__":
    main()
