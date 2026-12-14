from pathlib import Path
import subprocess
import tempfile
import textwrap
from PIL import Image, ImageDraw, ImageFont

W, H = 720, 1280

def get_font(size):
    candidates = [
        "/usr/share/fonts/truetype/noto/NotoSansBengali-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
    ]
    for item in candidates:
        if Path(item).exists():
            return ImageFont.truetype(item, size)
    return ImageFont.load_default()

def make_card(title, subtitle, index, total, style, path):
    img = Image.new("RGB", (W, H))
    px = img.load()
    palettes = {
        "cinematic": ((10, 14, 32), (35, 60, 100)),
        "neon": ((18, 8, 35), (75, 20, 100)),
        "minimal": ((22, 27, 35), (60, 70, 82)),
        "warm": ((55, 22, 12), (130, 68, 30)),
    }
    top, bottom = palettes.get(style.lower(), palettes["cinematic"])
    for y in range(H):
        t = y / H
        c = tuple(int(top[i] * (1-t) + bottom[i] * t) for i in range(3))
        for x in range(W):
            px[x, y] = c
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((48, 70, W-48, H-70), radius=34, outline=(220, 230, 255), width=2)
    draw.text((78, 110), "OPPSVLOG / VIDEO STORYBOARD", font=get_font(22), fill=(180, 205, 235))
    draw.rounded_rectangle((78, 210, 190, 222), radius=6, fill=(80, 210, 230))
    y = 390
    for line in textwrap.wrap(title, width=19)[:5]:
        draw.text((78, y), line, font=get_font(54), fill=(255, 255, 255), stroke_width=1)
        y += 72
    for line in textwrap.wrap(subtitle, width=35)[:4]:
        draw.text((80, y+45), line, font=get_font(28), fill=(205, 220, 240))
        y += 45
    draw.text((80, H-145), f"SCENE {index:02d} / {total:02d}", font=get_font(22), fill=(180, 205, 235))
    img.save(path, quality=92)

def render_video(idea, style, language, duration_seconds, output_path: Path):
    import shutil
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("FFmpeg is not installed. Check apt.txt and Render build logs.")
    scenes = [
        ("THE BIG IDEA", idea),
        ("WHY IT MATTERS", f"A clear story for {language} viewers. Style: {style}."),
        ("THE KEY MOMENT", "Present the most useful insight with a strong visual beat."),
        ("THE TAKEAWAY", "End with one memorable message. Created with OppsVlog."),
    ]
    with tempfile.TemporaryDirectory() as tmp:
        paths = []
        for i, (title, subtitle) in enumerate(scenes, 1):
            p = Path(tmp) / f"scene{i:02d}.png"
            make_card(title, subtitle, i, len(scenes), style, p)
            paths.append(p)
        concat = Path(tmp) / "files.txt"
        seconds = max(2, duration_seconds // len(paths))
        concat.write_text(
            "".join(f"file '{p.as_posix()}'\nduration {seconds}\n" for p in paths)
            + f"file '{paths[-1].as_posix()}'\n", encoding="utf-8"
        )
        output_path.parent.mkdir(parents=True, exist_ok=True)
        cmd = [
            ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(concat),
            "-vf", "fps=24,format=yuv420p,scale=720:1280",
            "-c:v", "libx264", "-preset", "veryfast", "-movflags", "+faststart",
            "-t", str(duration_seconds), str(output_path)
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode:
            raise RuntimeError(result.stderr[-1200:])
