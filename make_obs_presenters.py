#!/usr/bin/env python3
"""One importable OBS scene collection per online presenter (Fri, December 18).

    python3 make_obs_presenters.py                    # all 16, image paths point at this folder
    python3 make_obs_presenters.py --root /other/path  # if the templates live elsewhere on the OBS machine
    python3 make_obs_presenters.py --platform windows --root "C:/WSS/templates"   # for another laptop

Window capture and audio sources match the OS this runs on (Linux Wayland or X11, Windows,
macOS); --platform picks another one. The JSON holds absolute paths, so it is not committed:
every OBS laptop generates its own.

Writes online-templates/<HHMM>-<name>/OBS-<HHMM>-<name>.json
In OBS: Scene Collection -> Import -> pick the file, then switch to that collection.

Scenes, in show order:
  1 Starting Soon · 2 WSS-11 + Sponsors · 3 Intro · 4 Host + Speaker · 5 Camera + Slides
  6 Slides Only · 7 Be Right Back · 8 Thank You, Sponsors · 9 Goodbye
Live inputs (pick the window once after import; every scene shares them):
  Slides (window) · Speaker camera (window) · Host camera (window) · Background music
English talks also get "Subtitles (browser)" (http://127.0.0.1:8765/en, 1800x150 at its native size,
at 60,797 inside the overlay's subtitle box) in scenes 4-6.
Persian talks have no subtitle box, so their camera and slide boxes are larger.

Also writes the online round table (online_roundtable.py): online-templates/2000-round-table/OBS-2000-round-table.json
  1 Starting Soon · 2 WSS-11 + Sponsors · 3 Round Table · 4 Round Table (no name tags)
  5 Panelists only · 6 Panelists only (no name tags)   (for when the host's camera is off)
  7 Be Right Back · 8 Thank You, Sponsors · 9 Goodbye
  Inputs: Host camera (window) · Panelist 1-4 (window) · Background music
"""
import argparse, json, pathlib
import make_obs as mo
import online_templates as ot

HERE = pathlib.Path(__file__).resolve().parent


def collection(s, root, platform):
    fa = ot.persian(s)
    folder = f"{ot.hhmm(s['time'])}-{ot.ws.slug(s['name'])}"
    sources, scenes = {}, []

    def add(x):
        sources.setdefault(x["name"], x)
        return x["name"]

    def img(label, rel):
        return add(mo.source(label, "image_source", {"file": f"{root}/{rel}", "unload": False}))

    SLIDES = add(mo.capture("Slides (window)", "window", platform))
    SPEAKER = add(mo.capture("Speaker camera (window)", "window", platform))
    HOST = add(mo.capture("Host camera (window)", "window", platform))
    MUSIC = add(mo.source("Background music", "ffmpeg_source",
                          {"is_local_file": True, "local_file": "", "looping": True,
                           "restart_on_activate": False, "close_when_inactive": False}, volume=0.1))

    SUBS = add(mo.source("Subtitles (browser)", "browser_source", {
        "url": "http://127.0.0.1:8765/en", "width": 1800, "height": 150, "fps": 30,
        "css": "body { background-color: rgba(0, 0, 0, 0); margin: 0px auto; overflow: hidden; }",
        "reroute_audio": False, "shutdown": False, "restart_when_active": False}))
    sub = [] if fa else [(SUBS, 60, 797)]  # Persian talks have no subtitle box

    def scene(name, layers):
        items = [mo.item(src, i + 1, *geo) for i, (src, *geo) in enumerate(layers)]
        scenes.append(mo.source(name, "scene", {"id_counter": len(items), "custom_size": False, "items": items},
                                canvas_uuid=""))

    t = f"online-templates/{folder}"
    cam_h = 910 if fa else 750
    if fa:
        SL3, CAM3, SL4 = (24, 83, 1408, 792), (1456, 83, 440, 330), (160, 28, 1600, 900)
    else:
        SL3, CAM3, SL4 = (24, 24, 1344, 756), (1392, 24, 504, 378), (288, 24, 1344, 756)

    scene("1 Starting Soon", [(img("Overlay · Starting Soon", "png/01-starting-soon.png"),), (MUSIC,)])
    scene("2 WSS-11 + Sponsors", [(img("Overlay · WSS-11 + Sponsors", "png/01b-starting-soon-still.png"),), (MUSIC,)])
    scene("3 Intro", [(img("Overlay · Intro", f"{t}/1-intro.png"),), (MUSIC,)])
    scene("4 Host + Speaker", [
        (HOST, 24, 24, 924, cam_h, "fill"), (SPEAKER, 972, 24, 924, cam_h, "fill"),
        (img("Overlay · Host + Speaker", f"{t}/2-host-speaker.png"),)] + sub)
    scene("5 Camera + Slides", [
        (SLIDES, *SL3, "fit"), (SPEAKER, *CAM3, "fill"),
        (img("Overlay · Camera + Slides", f"{t}/3-camera-slides.png"),)] + sub)
    scene("6 Slides Only", [(SLIDES, *SL4, "fit"), (img("Overlay · Slides Only", f"{t}/4-slides.png"),)] + sub)
    scene("7 Be Right Back", [(img("Overlay · Be Right Back", "png/10a-be-right-back.png"),), (MUSIC,)])
    scene("8 Thank You, Sponsors", [(img("Overlay · Thank You, Sponsors", "png/sponsor-thanks/thank-sponsors.png"),),
                                    (MUSIC,)])
    scene("9 Goodbye", [(img("Overlay · Goodbye", "png/10b-thank-you.png"),), (MUSIC,)])

    first = scenes[0]["name"]
    return folder, {
        "name": f"WSS-11 · {s['time']} · {s['name']}", **mo.global_audio(platform),
        "current_scene": first, "current_program_scene": first,
        "scene_order": [{"name": x["name"]} for x in scenes],
        "sources": list(sources.values()) + scenes,
        "groups": [], "quick_transitions": [], "transitions": [], "saved_projectors": [], "canvases": [],
        "current_transition": "Fade", "transition_duration": 300, "preview_locked": False,
        "scaling_enabled": False, "scaling_level": 0, "scaling_off_x": 0.0, "scaling_off_y": 0.0,
        "resolution": {"x": mo.W, "y": mo.H}, "modules": {}, "version": 2,
    }


def roundtable_collection(root, platform):
    """Online round table: host + 4 panelists, each a meet-video-extractor window."""
    import online_roundtable as rt
    R = rt.R
    sources, scenes = {}, []

    def add(x):
        sources.setdefault(x["name"], x)
        return x["name"]

    def img(label, rel):
        return add(mo.source(label, "image_source", {"file": f"{root}/{rel}", "unload": False}))

    def scene(name, layers):
        items = [mo.item(src, i + 1, *geo) for i, (src, *geo) in enumerate(layers)]
        scenes.append(mo.source(name, "scene", {"id_counter": len(items), "custom_size": False, "items": items},
                                canvas_uuid=""))

    HOST = add(mo.capture("Host camera (window)", "window", platform))
    PAN = [add(mo.capture(f"Panelist {i + 1} · {n} (window)", "window", platform))
           for i, n in enumerate(R["panelists"])]
    MUSIC = add(mo.source("Background music", "ffmpeg_source",
                          {"is_local_file": True, "local_file": "", "looping": True,
                           "restart_on_activate": False, "close_when_inactive": False}, volume=0.1))
    cams = [(src, *geo[:4], "fill") for src, geo in zip(PAN + [HOST], rt.PANELISTS + [rt.HOST])]
    panelists = cams[:4]  # same holes as with the host, so switching scenes moves no camera
    t = f"online-templates/{R['folder']}"

    scene("1 Starting Soon", [(img("Overlay · Starting Soon", "png/01-starting-soon.png"),), (MUSIC,)])
    scene("2 WSS-11 + Sponsors", [(img("Overlay · WSS-11 + Sponsors", "png/01b-starting-soon-still.png"),), (MUSIC,)])
    scene("3 Round Table", cams + [(img("Overlay · Round Table", f"{t}/roundtable.png"),)])
    scene("4 Round Table (no name tags)", cams + [(img("Overlay · Round Table, no names", f"{t}/roundtable-no-names.png"),)])
    scene("5 Panelists only", panelists + [(img("Overlay · Panelists only", f"{t}/roundtable-panelists.png"),)])
    scene("6 Panelists only (no name tags)", panelists + [
        (img("Overlay · Panelists only, no names", f"{t}/roundtable-panelists-no-names.png"),)])
    scene("7 Be Right Back", [(img("Overlay · Be Right Back", "png/10a-be-right-back.png"),), (MUSIC,)])
    scene("8 Thank You, Sponsors", [(img("Overlay · Thank You, Sponsors", "png/sponsor-thanks/thank-sponsors.png"),),
                                    (MUSIC,)])
    scene("9 Goodbye", [(img("Overlay · Goodbye", "png/10b-thank-you.png"),), (MUSIC,)])

    first = scenes[0]["name"]
    return R["folder"], {
        "name": f"WSS-11 · {R['time']} · Online Round Table", **mo.global_audio(platform),
        "current_scene": first, "current_program_scene": first,
        "scene_order": [{"name": x["name"]} for x in scenes],
        "sources": list(sources.values()) + scenes,
        "groups": [], "quick_transitions": [], "transitions": [], "saved_projectors": [], "canvases": [],
        "current_transition": "Fade", "transition_duration": 300, "preview_locked": False,
        "scaling_enabled": False, "scaling_level": 0, "scaling_off_x": 0.0, "scaling_off_y": 0.0,
        "resolution": {"x": mo.W, "y": mo.H}, "modules": {}, "version": 2,
    }


def main():
    ap = argparse.ArgumentParser()
    mo.add_args(ap, "folder that holds png/ and online-templates/ on the OBS laptop (default: this folder)")
    a = ap.parse_args()
    root = mo.root_path(a.root)
    talks = [lambda s=s: collection(s, root, a.platform)
             for s in sorted(ot.DATA, key=lambda s: (ot.hhmm(s["time"]), s["id"]))]
    for make in talks + [lambda: roundtable_collection(root, a.platform)]:
        folder, data = make()
        mo.check_images(data, root)
        out = HERE / "online-templates" / folder / f"OBS-{folder}.json"
        out.write_text(json.dumps(data, indent=4, ensure_ascii=False), encoding="utf-8")
        print(f"wrote {out.relative_to(HERE)} ({len(data['scene_order'])} scenes, {a.platform})")


if __name__ == "__main__":
    main()
