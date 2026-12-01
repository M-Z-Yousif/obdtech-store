#!/usr/bin/env python3
"""Build a 1080x1920 TikTok product video for OBDTech.

usage: python3 tools/make_video.py config.json out.mp4
Run from the repo root of the tiktok-media branch (needs tools/overlays.js, tools/fonts/,
node + playwright, ffmpeg, numpy, Pillow). Product assets come from a checkout of the main
branch passed as "assets" (folder that contains images/ and videos/).

config.json:
{
 "assets": "/path/to/obdtech-store-main",
 "photo": "images/a30x.jpg",               # main product photo (square, white bg)
 "hook": ["ضوة المحرك شاعلة؟", "افحص كل أنظمة سيارتك<br>من موبايلك"],   # line 1 white, line 2 yellow
 "scenes": [                                # 2-3 middle scenes, 4-7 s each
    {"video": "videos/a30x-1.mp4", "start": 56, "dur": 6, "crop": [0,0,520,300], "caption": "..."},
    {"photo": "images/a30x-3.jpg", "dur": 5, "caption": "..."},
    {"tip": {"title": "معلومة: شنو يعني كود P0420؟", "lines": ["...", "..."]}, "dur": 7}   # optional educational card (never first)
 ],
 "model": "XTOOL A30X",
 "features": ["...", "...", "...", "..."],   # 3-4 short lines
 "price": 215                               # thousand IQD INCLUDING delivery
}
"crop" = [x, y, w, h] region of the source video to show (leave out burnt-in subtitles / logos).
"""
import json, os, subprocess, sys, tempfile, shutil, zlib
import numpy as np, wave
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
cfg = json.load(open(sys.argv[1])); OUT = sys.argv[2]; A = cfg["assets"]
W, H, FPS = 1080, 1920, 30
ENC = ["-c:v", "libx264", "-crf", "19", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-r", "30", "-an"]
tmp = tempfile.mkdtemp()
def run(cmd): subprocess.run(cmd, check=True)
def ff(args, out):
    t = out[:-4] + ".tmp.mp4"; run(["ffmpeg", "-v", "error", "-y", *args, *ENC, t]); os.replace(t, out)

# ---- overlays (HTML -> transparent PNG via playwright) ----
spec = {
 "o_hook": f"<div class=top><div class=h>{cfg['hook'][0]}</div><div class='h y'>{cfg['hook'][1]}</div></div>",
 "o_feat": "<div class=mid><div class=card><div class=t>" + cfg["model"] + "</div>" + "".join(
     f"<div class=li><b>✔</b><span>{f}</span></div>" for f in cfg["features"]) + "</div></div>",
 "o_price": f"<div class=mid style='top:61%'><div class=pill>{cfg['model']}</div><div class=s>السعر مع التوصيل</div>"
            f"<div class=price>{cfg['price']} الف</div><div class=s>توصيل لكل المحافظات<br>والدفع عند الاستلام</div>"
            "<div class=wa>واتساب 07883710918</div><div class=s style='margin-top:26px'>او راسلنا خاص</div></div>",
}
for i, s in enumerate(cfg["scenes"]):
    if "tip" in s:
        spec[f"o_s{i}"] = ("<div class=mid><div class=card><div class=t style='font-size:46px;color:#ffd400'>💡 هل تعرف؟</div>"
            f"<div class=t>{s['tip']['title']}</div>" + "".join(f"<div class=li><b>•</b><span>{l}</span></div>" for l in s['tip']['lines']) + "</div></div>")
    else:
        spec[f"o_s{i}"] = f"<div class=bot><div class=cap style='white-space:nowrap'>{s['caption']}</div></div>"
json.dump(spec, open(f"{tmp}/spec.json", "w"), ensure_ascii=False)
os.makedirs(f"{tmp}/ov")
run(["node", f"{HERE}/overlays.js", f"{tmp}/spec.json", f"{tmp}/ov"])

def card(src, size, out):
    im = Image.open(os.path.join(A, src)).convert("RGBA")
    bg = Image.new("RGBA", im.size, (255, 255, 255, 255)); bg.alpha_composite(im)
    s = min(bg.size); bg = bg.crop(((bg.width - s) // 2, (bg.height - s) // 2, (bg.width + s) // 2, (bg.height + s) // 2)).resize((size, size))
    m = Image.new("L", (size, size), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, size - 1, size - 1], radius=size // 12, fill=255)
    bg.putalpha(m); bg.save(out)

parts = []
# scene: hook
card(cfg["photo"], 920, f"{tmp}/c920.png")
ff(["-f", "lavfi", "-i", "color=c=0x14161c:s=1080x1920:d=3.5:r=30", "-loop", "1", "-framerate", "30", "-t", "3.5", "-i", f"{tmp}/c920.png",
    "-i", f"{tmp}/ov/o_hook.png", "-filter_complex",
    "[1]scale=w='920*(1+0.06*t/3.5)':h=-1:eval=frame[p];[0][p]overlay=x='(W-w)/2':y='1130-h/2':shortest=1[b];[b][2]overlay,fade=in:d=0.3,fade=out:st=3.2:d=0.3"],
   f"{tmp}/p0.mp4"); parts.append(f"{tmp}/p0.mp4")
# middle scenes
for i, s in enumerate(cfg["scenes"]):
    d = s["dur"]; out = f"{tmp}/p{i+1}.mp4"; fo = f"fade=in:d=0.25,fade=out:st={d-0.25}:d=0.25"
    if "tip" in s:
        ff(["-f", "lavfi", "-i", f"color=c=0x0f2a3d:s=1080x1920:d={d}:r=30", "-i", f"{tmp}/ov/o_s{i}.png", "-filter_complex",
            f"[0][1]overlay,{fo}"], out)
    elif "video" in s:
        x, y, w, h = s.get("crop") or [0, 0, 0, 0]
        crop = f"crop={w}:{h}:{x}:{y}" if w else "null"
        ff(["-ss", str(s["start"]), "-t", str(d), "-i", os.path.join(A, s["video"]), "-i", f"{tmp}/ov/o_s{i}.png", "-filter_complex",
            f"[0]{crop},split[a][b];[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=30:3,eq=brightness=-0.15[bg];"
            f"[b]scale=1080:1500:force_original_aspect_ratio=decrease[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2-60[v];[v][1]overlay,fps=30,{fo}"], out)
    else:
        card(s["photo"], 960, f"{tmp}/c{i}.png")
        im = Image.open(os.path.join(A, s["photo"])).convert("RGB")
        im.resize((W, int(W * im.height / im.width))).filter(ImageFilter.GaussianBlur(40)).resize((W, H)).point(lambda v: v * 0.45).save(f"{tmp}/bg{i}.png")
        ff(["-loop", "1", "-framerate", "30", "-t", str(d), "-i", f"{tmp}/bg{i}.png", "-loop", "1", "-framerate", "30", "-t", str(d), "-i", f"{tmp}/c{i}.png",
            "-i", f"{tmp}/ov/o_s{i}.png", "-filter_complex",
            f"[1]scale=w='960*(1+0.05*t/{d})':h=-1:eval=frame[p];[0][p]overlay=x='(W-w)/2':y='860-h/2'[b];[b][2]overlay,{fo}"], out)
    parts.append(out)
# features card over the first scene's background (blurred)
n = len(parts)
first = next(sc for sc in cfg["scenes"] if "tip" not in sc)
if "video" in first:
    x, y, w, h = first.get("crop") or [0, 0, 0, 0]
    crop = f"crop={w}:{h}:{x}:{y}," if w else ""
    ff(["-ss", str(first["start"]), "-t", "5.5", "-i", os.path.join(A, first["video"]), "-i", f"{tmp}/ov/o_feat.png", "-filter_complex",
        f"[0]{crop}scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=30:3,eq=brightness=-0.2[bg];[bg][1]overlay,fps=30,fade=in:d=0.25,fade=out:st=5.25:d=0.25"],
       f"{tmp}/p{n}.mp4")
else:
    ff(["-loop", "1", "-framerate", "30", "-t", "5.5", "-i", f"{tmp}/bg{cfg['scenes'].index(first)}.png", "-i", f"{tmp}/ov/o_feat.png", "-filter_complex",
        "[0][1]overlay,fade=in:d=0.25,fade=out:st=5.25:d=0.25"], f"{tmp}/p{n}.mp4")
parts.append(f"{tmp}/p{n}.mp4")
# price / call to action
card(cfg["photo"], 520, f"{tmp}/c520.png")
ff(["-f", "lavfi", "-i", "color=c=0x14161c:s=1080x1920:d=5:r=30", "-loop", "1", "-framerate", "30", "-t", "5", "-i", f"{tmp}/c520.png",
    "-i", f"{tmp}/ov/o_price.png", "-filter_complex", "[0][1]overlay=x=(W-w)/2:y=150:shortest=1[b];[b][2]overlay,fade=in:d=0.25,fade=out:st=4.6:d=0.4"],
   f"{tmp}/p{n+1}.mp4"); parts.append(f"{tmp}/p{n+1}.mp4")

open(f"{tmp}/list.txt", "w").write("".join(f"file '{p}'\n" for p in parts))
run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{tmp}/list.txt", "-c", "copy", f"{tmp}/v.mp4"])
D = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f"{tmp}/v.mp4"]))

# ---- music bed (synth, royalty-free), seed varies by product ----
rng = np.random.default_rng(zlib.crc32(cfg["model"].encode()))
sr = 44100; t = np.arange(int(sr * D)) / sr
progs = [[[220, 261.63, 329.63], [174.61, 220, 261.63], [261.63, 329.63, 392], [196, 246.94, 293.66]],
         [[196, 246.94, 293.66], [164.81, 196, 246.94], [130.81, 164.81, 196], [146.83, 185, 220]],
         [[146.83, 174.61, 220], [233.08, 293.66, 349.23], [174.61, 220, 261.63], [261.63, 329.63, 392]]]
chords = progs[rng.integers(len(progs))]; bpm = int(rng.integers(92, 112)); beat = 60 / bpm; bar = beat * 4
out = np.zeros_like(t)
for i in range(int(D / bar) + 1):
    c = chords[i % 4]; st = i * bar; seg = (t >= st) & (t < st + bar); tt = t[seg] - st
    env = np.minimum(1, tt / 0.3) * np.minimum(1, (bar - tt) / 0.3)
    for f in c: out[seg] += 0.10 * env * (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(4 * np.pi * f * tt))
    for k in range(8):
        a0 = st + k * beat / 2; s2 = (t >= a0) & (t < a0 + 0.3); ta = t[s2] - a0
        out[s2] += 0.08 * np.exp(-ta * 9) * np.sin(2 * np.pi * c[k % 3] * 2 * ta)
for k in range(int(D / beat)):
    a0 = k * beat; s2 = (t >= a0) & (t < a0 + 0.25); ta = t[s2] - a0
    out[s2] += 0.35 * np.exp(-ta * 18) * np.sin(2 * np.pi * (55 + 70 * np.exp(-ta * 30)) * ta)
    h0 = a0 + beat / 2; s3 = (t >= h0) & (t < h0 + 0.05)
    out[s3] += 0.04 * rng.standard_normal(s3.sum()) * np.exp(-(t[s3] - h0) * 80)
out *= np.minimum(1, np.minimum(t / 0.5, (D - t) / 1.5)); out = out / np.max(np.abs(out)) * 0.6
w = wave.open(f"{tmp}/m.wav", "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((out * 32767).astype(np.int16).tobytes()); w.close()
run(["ffmpeg", "-v", "error", "-y", "-i", f"{tmp}/v.mp4", "-i", f"{tmp}/m.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-shortest", OUT])
# contact sheet for checking: last frame of every part
sheet = []
for p in parts:
    f = p[:-4] + ".jpg"; run(["ffmpeg", "-v", "error", "-y", "-sseof", "-1.2", "-i", p, "-frames:v", "1", "-vf", "scale=270:480", f]); sheet.append(Image.open(f))
m = Image.new("RGB", (270 * len(sheet), 480)); [m.paste(im, (i * 270, 0)) for i, im in enumerate(sheet)]
m.save(OUT[:-4] + "_sheet.jpg")
shutil.rmtree(tmp)
print(OUT, round(D, 1), "s")
