"""More NLE handoffs for `vs export`: OpenTimelineIO, Premiere/Resolve XML (xmeml v4) and CapCut drafts.

Every format places clips on whole frames of the timeline rate, each edge rounded on its own
(round(t * fps)), so two clips back to back share their cut: no one-frame gaps or overlaps.
The CapCut draft layout follows OpenFilm's draft writer (MIT, see THIRD_PARTY_NOTICES.md).
"""
import json
import uuid
from pathlib import Path
from xml.sax.saxutils import escape

from vs_common import is_image, probe, timeline


def _clips(edl, fps):
    """[(src, in_frame, out_frame, rec_in, rec_out, speed, name, muted)] on the timeline's frame grid."""
    out = []
    for it in timeline(edl):
        r0, r1 = int(round(it["out_start"] * fps)), int(round(it["out_end"] * fps))
        if r1 <= r0:
            continue
        sp = float(it.get("speed") or 1.0)
        s0 = int(round(it["start"] * fps))
        s1 = s0 + int(round((r1 - r0) * sp))
        name = (it["seg"].get("note") or it["seg"].get("text") or Path(it["src"]).name)[:60]
        out.append((it["src"], s0, s1, r0, r1, sp, name, bool(it["seg"].get("mute"))))
    return out


def otio(edl, fps, title, probes):
    def rt(v):
        return {"OTIO_SCHEMA": "RationalTime.1", "rate": float(fps), "value": float(v)}

    def tr(start, dur):
        return {"OTIO_SCHEMA": "TimeRange.1", "start_time": rt(start), "duration": rt(dur)}

    vclips, rec = [], 0
    for src, s0, s1, r0, r1, sp, name, _m in _clips(edl, fps):
        if r0 > rec:
            vclips.append({"OTIO_SCHEMA": "Gap.1", "name": "", "source_range": tr(0, r0 - rec)})
        dur_f = int(round(probes[src]["duration"] * fps)) if not is_image(src) else r1 - r0
        clip = {"OTIO_SCHEMA": "Clip.2", "name": name, "source_range": tr(s0, r1 - r0),
                "media_references": {"DEFAULT_MEDIA": {
                    "OTIO_SCHEMA": "ExternalReference.1", "target_url": Path(src).resolve().as_uri(),
                    "available_range": tr(0, max(dur_f, s1))}},
                "active_media_reference_key": "DEFAULT_MEDIA", "effects": [], "markers": [], "metadata": {}}
        if sp != 1.0:
            clip["effects"].append({"OTIO_SCHEMA": "LinearTimeWarp.1", "name": "speed", "effect_name": "LinearTimeWarp",
                                    "time_scalar": sp, "metadata": {}})
        vclips.append(clip)
        rec = r1
    track = {"OTIO_SCHEMA": "Track.1", "name": "V1", "kind": "Video", "children": vclips, "effects": [], "markers": [],
             "metadata": {}}
    atrack = {"OTIO_SCHEMA": "Track.1", "name": "A1", "kind": "Audio",
              "children": [dict(c, name=c["name"]) for c in vclips], "effects": [], "markers": [], "metadata": {}}
    return {"OTIO_SCHEMA": "Timeline.1", "name": title, "global_start_time": rt(0), "metadata": {},
            "tracks": {"OTIO_SCHEMA": "Stack.1", "name": "tracks", "children": [track, atrack], "effects": [],
                       "markers": [], "metadata": {}}}


def xmeml(edl, fps, title, probes, W, H):
    tb = int(round(fps))
    ntsc = "TRUE" if abs(fps - round(fps)) > 0.01 else "FALSE"
    rate = f"<rate><timebase>{tb}</timebase><ntsc>{ntsc}</ntsc></rate>"
    files, vitems, aitems, total = {}, [], [], 0
    for k, (src, s0, s1, r0, r1, sp, name, muted) in enumerate(_clips(edl, fps), 1):
        fid = files.setdefault(src, f"file-{len(files) + 1}")
        first = sum(1 for x in vitems if f'<file id="{fid}">' in x) == 0
        pr = probes[src]
        fdur = int(round(pr["duration"] * fps)) if not is_image(src) else r1 - r0
        if first:
            fileel = (f'<file id="{fid}"><name>{escape(Path(src).name)}</name>'
                      f"<pathurl>{escape(Path(src).resolve().as_uri())}</pathurl>{rate}<duration>{fdur}</duration>"
                      f"<media><video><samplecharacteristics><width>{pr['width']}</width><height>{pr['height']}</height>"
                      f"</samplecharacteristics></video>{'<audio/>' if pr.get('has_audio') else ''}</media></file>")
        else:
            fileel = f'<file id="{fid}"/>'
        speed = ("" if sp == 1.0 else
                 f"<filter><effect><name>Time Remap</name><effectid>timeremap</effectid><parameter><parameterid>speed"
                 f"</parameterid><value>{sp * 100:g}</value></parameter></effect></filter>")
        common = (f"<name>{escape(name)}</name><duration>{fdur}</duration>{rate}<start>{r0}</start><end>{r1}</end>"
                  f"<in>{s0}</in><out>{s1}</out>")
        vitems.append(f'<clipitem id="v{k}">{common}{fileel}{speed}</clipitem>')
        if probes[src].get("has_audio") and not muted:
            aitems.append(f'<clipitem id="a{k}">{common}<file id="{fid}"/>{speed}</clipitem>')
        total = r1
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE xmeml>
<xmeml version="4">
  <sequence id="seq-1">
    <name>{escape(title)}</name>
    <duration>{total}</duration>
    {rate}
    <media>
      <video>
        <format><samplecharacteristics>{rate}<width>{W}</width><height>{H}</height></samplecharacteristics></format>
        <track>{''.join(vitems)}</track>
      </video>
      <audio><track>{''.join(aitems)}</track></audio>
    </media>
  </sequence>
</xmeml>
"""


MATERIAL_KINDS = ["audio_fades", "audios", "beats", "canvases", "effects", "images", "masks", "material_animations",
                  "placeholders", "sound_channel_mappings", "speeds", "stickers", "texts", "transitions", "videos",
                  "video_effects"]


def capcut(edl, fps, title, probes, W, H, folder):
    """{"draft_content.json": ..., "draft_info.json": ..., "draft_meta_info.json": ...} for a CapCut drafts folder."""
    def hexid():
        return uuid.uuid4().hex

    def us(frame):
        return int(round(frame * 1e6 / fps))

    mats = {k: [] for k in MATERIAL_KINDS}
    lib, mat_of = [], {}

    def material(src):
        if src in mat_of:
            return mat_of[src]
        mid, pr, still = hexid(), probes[src], is_image(src)
        lid = str(uuid.uuid4()).upper()
        dur = 10_800_000_000 if still else int(pr["duration"] * 1e6)
        lib.append({"create_time": -1, "duration": 5_000_000 if still else dur, "extra_info": Path(src).name,
                    "file_Path": str(Path(src).resolve()), "height": pr["height"], "id": lid, "import_time": -1,
                    "import_time_ms": -1, "item_source": 1, "md5": "", "metetype": "photo" if still else "video",
                    "roughcut_time_range": {"duration": -1, "start": -1}, "sub_time_range": {"duration": -1, "start": -1},
                    "type": 0, "width": pr["width"]})
        mats["videos"].append({"audio_fade": None, "category_name": "local", "check_flag": 63487,
                               "crop": {"upper_left_x": 0, "upper_left_y": 0, "upper_right_x": 1, "upper_right_y": 0,
                                        "lower_left_x": 0, "lower_left_y": 1, "lower_right_x": 1, "lower_right_y": 1},
                               "crop_ratio": "free", "crop_scale": 1, "duration": dur, "height": pr["height"],
                               "width": pr["width"], "id": mid, "local_material_id": lid, "material_id": mid,
                               "material_name": Path(src).name, "path": str(Path(src).resolve()),
                               "type": "photo" if still else "video"})
        mat_of[src] = mid
        return mid

    segs, total = [], 0
    for src, s0, s1, r0, r1, sp, _name, muted in _clips(edl, fps):
        spid = hexid()
        mats["speeds"].append({"curve_speed": None, "id": spid, "mode": 0, "speed": sp, "type": "speed"})
        pr = probes[src]
        fit = min(W / pr["width"], H / pr["height"])
        cover = max(W / pr["width"], H / pr["height"])
        segs.append({"id": hexid(), "material_id": material(src), "target_timerange": {"start": us(r0), "duration": us(r1) - us(r0)},
                     "source_timerange": {"start": 0 if is_image(src) else us(s0),
                                          "duration": us(r1) - us(r0) if is_image(src) else us(s1) - us(s0)},
                     "speed": sp, "volume": 0.0 if muted else 1.0, "visible": True, "reverse": False,
                     "extra_material_refs": [spid], "common_keyframes": [], "keyframe_refs": [],
                     "clip": {"alpha": 1, "flip": {"horizontal": False, "vertical": False}, "rotation": 0,
                              "scale": {"x": round(cover / fit, 6), "y": round(cover / fit, 6)},
                              "transform": {"x": 0, "y": 0}},
                     "uniform_scale": {"on": True, "value": 1}, "enable_adjust": True, "render_index": 0,
                     "track_attribute": 0, "track_render_index": 0, "last_nonzero_volume": 1})
        total = r1
    tracks = [{"attribute": 0, "flag": 0, "id": hexid(), "is_default_name": True, "name": "", "type": "video",
               "segments": segs}]
    music = edl.get("music")
    if music and Path(music["file"]).exists():
        aid = hexid()
        mdur = int(probe(music["file"])["duration"] * 1e6)
        mats["audios"].append({"category_name": "local", "check_flag": 3, "duration": mdur, "id": aid, "music_id": aid,
                               "name": Path(music["file"]).name, "path": str(Path(music["file"]).resolve()),
                               "type": "extract_music", "wave_points": []})
        spid = hexid()
        mats["speeds"].append({"curve_speed": None, "id": spid, "mode": 0, "speed": 1.0, "type": "speed"})
        length = min(us(total), max(0, mdur - int(float(music.get("start", 0)) * 1e6)))
        tracks.append({"attribute": 0, "flag": 0, "id": hexid(), "is_default_name": True, "name": "", "type": "audio",
                       "segments": [{"id": hexid(), "material_id": aid,
                                     "target_timerange": {"start": 0, "duration": length},
                                     "source_timerange": {"start": int(float(music.get("start", 0)) * 1e6), "duration": length},
                                     "speed": 1.0, "volume": round(10 ** (float(music.get("gain_db", -18)) / 20), 4),
                                     "visible": True, "extra_material_refs": [spid], "clip": None,
                                     "common_keyframes": [], "keyframe_refs": [], "render_index": 0,
                                     "track_attribute": 0, "track_render_index": 0, "last_nonzero_volume": 1}]})
    draft_id = str(uuid.uuid4()).upper()
    platform = {"app_id": 359289, "app_source": "cc", "app_version": "5.9.0", "os": "windows"}
    info = {"canvas_config": {"width": W, "height": H, "ratio": "original"}, "color_space": 0,
            "config": {"maintrack_adsorb": False, "subtitle_sync": True, "video_mute": False}, "cover": None,
            "create_time": 0, "duration": us(total), "extra_info": None, "fps": float(fps), "id": draft_id,
            "keyframes": {"adjusts": [], "audios": [], "effects": [], "filters": [], "handwrites": [], "stickers": [],
                          "texts": [], "videos": []},
            "last_modified_platform": platform, "platform": platform, "materials": mats, "name": title,
            "new_version": "110.0.0", "relationships": [], "source": "default", "tracks": tracks, "update_time": 0,
            "version": 360000}
    meta = {"draft_fold_path": str(folder), "draft_id": draft_id, "draft_name": title,
            "draft_materials": [{"type": t, "value": lib if t == 0 else []} for t in (0, 1, 2, 3, 6, 7, 8)],
            "draft_root_path": str(Path(folder).parent), "tm_duration": us(total), "draft_cover": ""}
    return {"draft_content.json": info, "draft_info.json": info, "draft_meta_info.json": meta}


def write_all(edl, out, fps, title, formats, W, H):
    srcs = list(dict.fromkeys(it["src"] for it in timeline(edl)))
    probes = {s: probe(s) for s in srcs}
    made = []
    if "otio" in formats:
        p = out.with_suffix(".otio")
        p.write_text(json.dumps(otio(edl, fps, title, probes), indent=1), encoding="utf-8")
        made.append(p)
    if "xml" in formats:
        p = out.with_suffix(".xml")
        p.write_text(xmeml(edl, fps, title, probes, W, H), encoding="utf-8")
        made.append(p)
    if "capcut" in formats:
        folder = out.parent / f"{out.name}_capcut"
        folder.mkdir(parents=True, exist_ok=True)
        for name, data in capcut(edl, fps, title, probes, W, H, folder).items():
            (folder / name).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        made.append(folder)
    return made
