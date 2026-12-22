"""Make assets/gameplay.gif from the courier session's recorded frames (no re-rendering, no edits to the images).

    python tools/make_gif.py --sample path/to/sample [--start 300 --end 540 --every 2]

Each GIF frame is one recorded RGB image with a caption strip under it, written from the same frame's inputs.jsonl and
frames.csv rows. Needs Pillow and ffmpeg.
"""
import argparse, subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from first_delivery import Session  # noqa: E402
from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument("--sample", required=True)
ap.add_argument("--start", type=int, default=300)
ap.add_argument("--end", type=int, default=540)
ap.add_argument("--every", type=int, default=3)
ap.add_argument("--width", type=int, default=520)
ap.add_argument("--out", default=str(Path(__file__).resolve().parents[1] / "assets/gameplay.gif"))
a = ap.parse_args()
try:
    font = ImageFont.truetype("Inter", 13)
except OSError:
    font = ImageFont.truetype("DejaVuSans.ttf", 12)
with Session(next(Path(a.sample, "sessions").glob("*071453*.zip"))) as s, tempfile.TemporaryDirectory() as tmp:
    f = s.frames
    crashes = {e["frame"] for e in s.events_of("crash_start")}
    in_crash = f["crash"].fillna(0)
    for i, k in enumerate(range(a.start, a.end, a.every)):
        im = s.image(k).convert("RGB")
        h = round(im.height * a.width / im.width)
        im = im.resize((a.width, h), Image.LANCZOS)
        canvas = Image.new("RGB", (a.width, h + 28), (25, 25, 25))
        canvas.paste(im, (0, 0))
        r, inp = f.iloc[k], s.inputs[k]
        state = "crash" if in_crash.iloc[k] else f"{r['speed']:4.1f} m/s"
        text = f"frame {k:4d}   t {k / 30:5.1f} s   steer {inp['stickX']:+.2f}   throttle/brake {inp['stickY']:+.2f}   {state}"
        ImageDraw.Draw(canvas).text((10, h + 7), text, font=font, fill=(235, 235, 235))
        canvas.save(f"{tmp}/{i:04d}.png")
    fps = 30 / a.every
    pal = f"{tmp}/pal.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(fps), "-i", f"{tmp}/%04d.png", "-vf", "palettegen=max_colors=96:stats_mode=diff", pal], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(fps), "-i", f"{tmp}/%04d.png", "-i", pal,
                    "-lavfi", "paletteuse=dither=bayer:bayer_scale=5:diff_mode=rectangle", "-loop", "0", a.out], check=True)
print(a.out, Path(a.out).stat().st_size // 1024, "KB")
