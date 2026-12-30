#!/usr/bin/env python3
from __future__ import annotations
import argparse, asyncio, json, math, subprocess, tempfile, wave
from pathlib import Path
from typing import Any

STORY: dict[str, Any] = {
    "project_name": "you_build_a_wireless_mouse",
    "fps": 30,
    "resolution": [1080, 1920],
    "tts_voice": "en-US-ChristopherNeural",
    "parts": [
        {"id": "part_01", "title": "Hook & Base Chassis", "narration": "If you try to build a wireless mouse from scratch, start with the lower shell—a sculpted ABS base with screw posts and PTFE glide skates so it slides without drag.", "scene_params": {"stage": "chassis", "explode_factor": 0.35, "accent_color": "#38bdf8"}},
        {"id": "part_02", "title": "Optical Sensor & Lens", "narration": "Next, drop in the prism lens and optical sensor. It fires invisible infrared light onto your desk and snaps thousands of tiny photos every second to track motion.", "scene_params": {"stage": "sensor", "explode_factor": 0.75, "accent_color": "#a78bfa"}},
        {"id": "part_03", "title": "Microswitches & Scroll Wheel", "narration": "Snap in two spring-loaded microswitches for that crisp click, then mount the rubberized scroll wheel directly into its rotary encoder.", "scene_params": {"stage": "switches_wheel", "explode_factor": 0.55, "accent_color": "#34d399"}},
        {"id": "part_04", "title": "PCB, Wireless Chip & Battery", "narration": "Slide the green PCB onto the sensor, add a 2.4 gigahertz radio chip with a copper trace antenna, and wire up the battery to power the whole brain.", "scene_params": {"stage": "pcb_battery", "explode_factor": 0.90, "accent_color": "#fbbf24"}},
        {"id": "part_05", "title": "Top Shell Lock & Payoff", "narration": "Finally, snap the contoured top shell straight down until the buttons rest flush on the switches. Flick the power toggle—and you just built a wireless mouse.", "scene_params": {"stage": "reassemble", "explode_factor": 0.0, "accent_color": "#fb7185"}},
    ],
}

BLENDER_SCRIPT = r"""
import argparse, json, math, sys
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
p = argparse.ArgumentParser()
p.add_argument("--part-json", required=True)
p.add_argument("--out-mp4", required=True)
p.add_argument("--width", type=int, default=1080)
p.add_argument("--height", type=int, default=1920)
p.add_argument("--fps", type=int, default=30)
p.add_argument("--samples", type=int, default=12)
args = p.parse_args(argv)

part = json.loads(args.part_json)
params = part.get("scene_params", {})
stage = str(params.get("stage", "chassis"))
explode_target = float(params.get("explode_factor", 0.5))
start_f = int(part["start_frame"])
end_f = int(part["end_frame"])

def look_at(loc, target):
    return (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

def make_mat(name, rgba, metallic=0.0, roughness=0.35, emission=0.0):
    m = bpy.data.materials.new(name=name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
        if emission > 0 and "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = rgba
            bsdf.inputs["Emission Strength"].default_value = emission
    return m

def add_box(name, loc, scale, mat, bevel=0.08):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(scale=True)
    mod = o.modifiers.new("Bevel", "BEVEL")
    mod.width = bevel
    mod.segments = 4
    o.data.materials.append(mat)
    return o

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
world = bpy.data.worlds.new("Studio")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
if bg:
    bg.inputs["Color"].default_value = (0.03, 0.04, 0.06, 1.0)
    bg.inputs["Strength"].default_value = 0.85

mat_shell = make_mat("ABS", (0.14, 0.16, 0.21, 1.0), 0.1, 0.28)
mat_top = make_mat("TopShell", (0.88, 0.90, 0.95, 1.0), 0.05, 0.20)
mat_pcb = make_mat("PCB", (0.05, 0.38, 0.19, 1.0), 0.15, 0.30)
mat_chip = make_mat("IC", (0.07, 0.07, 0.09, 1.0), 0.25, 0.24)
mat_gold = make_mat("Gold", (0.96, 0.72, 0.22, 1.0), 0.95, 0.20)
mat_sensor = make_mat("Sensor", (0.16, 0.56, 1.0, 1.0), 0.1, 0.12, emission=6.0)
mat_wheel = make_mat("Wheel", (0.11, 0.12, 0.15, 1.0), 0.0, 0.75)
mat_batt = make_mat("Battery", (0.94, 0.62, 0.10, 1.0), 0.8, 0.26)

bpy.ops.mesh.primitive_plane_add(size=18.0, location=(0, 0, -0.22))
bpy.context.active_object.data.materials.append(make_mat("Desk", (0.05, 0.06, 0.085, 1.0), 0.05, 0.45))

base = add_box("BaseChassis", (0, 0, 0), (1.35, 2.25, 0.24), mat_shell, 0.10)
pcb = add_box("MainPCB", (0, -0.05, 0.22), (1.05, 1.75, 0.06), mat_pcb, 0.02)
sensor = add_box("OpticalSensor", (0, -0.10, 0.28), (0.38, 0.42, 0.10), mat_sensor, 0.02)
chip = add_box("RadioChip", (0, -0.52, 0.29), (0.28, 0.28, 0.08), mat_chip, 0.01)
sw_l = add_box("SwitchL", (-0.32, 0.52, 0.34), (0.22, 0.42, 0.22), mat_chip, 0.02)
sw_r = add_box("SwitchR", (0.32, 0.52, 0.34), (0.22, 0.42, 0.22), mat_chip, 0.02)
batt = add_box("Battery", (0, -0.62, 0.48), (0.50, 0.72, 0.28), mat_batt, 0.12)
add_box("Antenna", (0.32, -0.25, 0.26), (0.08, 0.65, 0.02), mat_gold, 0.005)
bpy.ops.mesh.primitive_cylinder_add(radius=0.22, depth=0.14, location=(0, 0.56, 0.46), rotation=(0, math.pi / 2, 0))
wheel = bpy.context.active_object
wheel.data.materials.append(mat_wheel)
top = add_box("TopShell", (0, -0.02, 0.54), (1.36, 2.26, 0.48), mat_top, 0.24)

layers = [
    (base, 0.0, 0.0), (pcb, 0.22, 0.45), (sensor, 0.28, 0.58),
    (chip, 0.29, 0.72), (sw_l, 0.34, 0.90), (sw_r, 0.34, 0.90),
    (wheel, 0.46, 1.05), (batt, 0.48, 1.25), (top, 0.54, 1.85),
]
start_ex = 0.75 if stage == "reassemble" else max(0.05, explode_target * 0.4)
for obj, bz, lift in layers:
    obj.location.z = bz + lift * start_ex
    obj.keyframe_insert(data_path="location", frame=start_f)
    obj.location.z = bz + lift * explode_target
    obj.keyframe_insert(data_path="location", frame=end_f)

for loc, en, sz in [
    ((3.2, -3.5, 4.8), 280.0, 2.6),
    ((-3.4, 3.0, 3.8), 190.0, 2.0),
    ((0.0, 4.0, 2.2), 95.0, 3.5),
]:
    bpy.ops.object.light_add(type="AREA", location=loc)
    l = bpy.context.active_object
    l.data.energy, l.data.size = en, sz
    l.rotation_euler = look_at(loc, (0, 0, 0.4))

bpy.ops.object.camera_add(location=(3.2, -3.8, 2.6))
cam = bpy.context.active_object
cam.data.lens = 45
scene.camera = cam

a0 = -0.65 if stage != "reassemble" else 0.85
a1 = 0.35 if stage != "reassemble" else 2.05
rad = 4.6 if stage != "sensor" else 3.7
zc = 2.6 if stage != "sensor" else 1.65
for f, a in [(start_f, a0), (end_f, a1)]:
    loc = (math.cos(a) * rad, math.sin(a) * rad, zc)
    cam.location = loc
    cam.rotation_euler = look_at(loc, (0, 0, 0.45))
    cam.keyframe_insert(data_path="location", frame=f)
    cam.keyframe_insert(data_path="rotation_euler", frame=f)

scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.render.threads_mode = "AUTO"
scene.cycles.samples = args.samples
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = 0.05
scene.cycles.use_denoising = True
try:
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
except Exception:
    pass
scene.cycles.max_bounces = 4
scene.cycles.diffuse_bounces = 2
scene.cycles.glossy_bounces = 2
scene.render.resolution_x = args.width
scene.render.resolution_y = args.height
scene.render.resolution_percentage = 100
scene.render.fps = args.fps
scene.frame_start = start_f
scene.frame_end = end_f
scene.render.image_settings.file_format = "FFMPEG"
scene.render.ffmpeg.format = "MPEG4"
scene.render.ffmpeg.codec = "H264"
scene.render.ffmpeg.constant_rate_factor = "HIGH"
scene.render.ffmpeg.ffmpeg_preset = "GOOD"
scene.render.filepath = args.out_mp4
bpy.ops.render.render(animation=True)
"""

def cmd_plan() -> None:
    import edge_tts
    build = Path("build")
    voice_dir = build / "voice"
    voice_dir.mkdir(parents=True, exist_ok=True)
    fps = int(STORY["fps"])
    voice = STORY["tts_voice"]
    cursor, parts_out, wavs = 1, [], []
    for part in STORY["parts"]:
        pid = part["id"]
        mp3, wav = voice_dir / f"{pid}.mp3", voice_dir / f"{pid}.wav"
        async def _tts(txt: str = part["narration"], out_p: Path = mp3) -> None:
            await edge_tts.Communicate(txt, voice).save(str(out_p))
        asyncio.run(_tts())
        subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(mp3), "-af", "apad=pad_dur=0.15", "-ac", "1", "-ar", "44100", "-c:a", "pcm_s16le", str(wav)], check=True)
        mp3.unlink(missing_ok=True)
        with wave.open(str(wav), "rb") as wf:
            dur = round(wf.getnframes() / float(wf.getframerate()), 4)
        nf = max(1, int(math.ceil(dur * fps)))
        parts_out.append({**part, "duration_sec": dur, "start_frame": cursor, "end_frame": cursor + nf - 1})
        cursor += nf
        wavs.append(wav)
    w_list = build / "_w.txt"
    w_list.write_text("\n".join(f"file '{p.resolve().as_posix()}'" for p in wavs) + "\n", encoding="utf-8")
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(w_list), "-c:a", "pcm_s16le", str(build / "FULL_VOICEOVER.wav")], check=True)
    w_list.unlink(missing_ok=True)
    (build / "render_manifest.json").write_text(json.dumps({**STORY, "parts": parts_out}, indent=2), encoding="utf-8")

def cmd_render(part_id: str, samples: int, test_mode: bool) -> None:
    build = Path("build")
    (build / "parts").mkdir(parents=True, exist_ok=True)
    manifest = json.loads((build / "render_manifest.json").read_text(encoding="utf-8"))
    part = next(p for p in manifest["parts"] if p["id"] == part_id)
    w, h = manifest["resolution"]
    fps = int(manifest["fps"])
    out_mp4 = (build / "parts" / f"{part_id}.mp4").resolve()
    if test_mode:
        color = str(part.get("scene_params", {}).get("accent_color", "#38bdf8")).lstrip("#")
        vf = f"drawbox=x='mod(t*260,{w})':y={int(h*0.72)}:w=180:h=24:color=white@0.9:t=fill"
        subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c=0x{color}:s={w}x{h}:r={fps}:d={part['duration_sec']:.4f}", "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", str(out_mp4)], check=True)
        return
    with tempfile.TemporaryDirectory() as tmp:
        sp = Path(tmp) / "blender_part.py"
        sp.write_text(BLENDER_SCRIPT, encoding="utf-8")
        subprocess.run(["blender", "--background", "--python", str(sp), "--", "--part-json", json.dumps(part), "--out-mp4", str(out_mp4), "--width", str(w), "--height", str(h), "--fps", str(fps), "--samples", str(samples)], check=True)

def cmd_merge() -> None:
    build = Path("build")
    manifest = json.loads((build / "render_manifest.json").read_text(encoding="utf-8"))
    w, h = manifest["resolution"]
    fps = int(manifest["fps"])
    mp4s = [build / "parts" / f"{p['id']}.mp4" for p in manifest["parts"]]
    m_list, silent, final_mp4 = build / "_m.txt", build / "_silent.mp4", build / "FINAL_VIDEO.mp4"
    m_list.write_text("\n".join(f"file '{p.resolve().as_posix()}'" for p in mp4s) + "\n", encoding="utf-8")
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(m_list), "-vf", f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,fps={fps}", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-an", str(silent)], check=True)
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(silent), "-i", str(build / "FULL_VOICEOVER.wav"), "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(final_mp4)], check=True)
    m_list.unlink(missing_ok=True)
    silent.unlink(missing_ok=True)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("plan")
    pr = sub.add_parser("render")
    pr.add_argument("--part", required=True)
    pr.add_argument("--samples", type=int, default=12)
    pr.add_argument("--test", action="store_true")
    sub.add_parser("merge")
    a = ap.parse_args()
    if a.cmd == "plan": cmd_plan()
    elif a.cmd == "render": cmd_render(a.part, a.samples, a.test)
    elif a.cmd == "merge": cmd_merge()
