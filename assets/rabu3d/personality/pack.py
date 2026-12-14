import json
from pathlib import Path
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageFont

d = Path(".tmp/acting")
out = Path("docs/fird-soft/Personality")
names = {
    1: "Idle",
    2: "Hello",
    6: "Thinking",
    7: "Excited",
    8: "Confused",
    9: "Sleep",
    10: "Curious",
    11: "Stretch",
    12: "Yawn",
    13: "Sad",
    14: "Walk",
    15: "Run",
    16: "Jump",
    17: "UpLeft",
    18: "UpRight",
    19: "DownLeft",
    20: "DownRight",
}
counts = [48, 24, 36, 30, 24, 24, 24, 30, 30, 24, 12, 8, 21, 6, 6, 6, 6]
data = {}
clips = {}
for (i, name), count in zip(names.items(), counts):
    files = sorted(d.glob(f"a{i:02}_*.png"))
    assert len(files) == count, (i, len(files))
    frames = [Image.open(p).convert("RGBA") for p in files]
    margin = min(min(x, y, 176 - r, 176 - b) for x, y, r, b in [im.getbbox() for im in frames])
    print(name, margin)
    assert margin > 0
    clips[name] = frames
    fps = 6 if i in [9, 17, 18, 19, 20] else 12
    data[name] = {"n": count, "fps": fps}
    for size in (88, 176):
        sheet = Image.new("RGBA", (size * 6, size * ((count + 5) // 6)))
        for j, im in enumerate(frames):
            sheet.paste(
                im.resize((size, size), Image.Resampling.LANCZOS),
                (j % 6 * size, j // 6 * size + size // 88),
            )
        path = out / f"{name}-{size}.webp"
        sheet.save(path, quality=90, method=4)
        check = Image.open(path).convert("RGBA")
        assert check.getchannel("A").tobytes() == sheet.getchannel("A").tobytes()
(out / "sprites.json").write_text(json.dumps(data, indent=2))
html = Path("assets/rabu3d/personality/preview.html").read_text(encoding="utf8")
(out / "Preview.html").write_text(html.replace("/*clips*/{}", json.dumps(data)), encoding="utf8")
font = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 14)


def board(t):
    b = Image.new("RGB", (672, 402), "#132c37")
    draw = ImageDraw.Draw(b)
    for j, n in enumerate(
        ["Curious", "Confused", "Sad", "Excited", "Walk", "Run", "Jump", "UpRight"]
    ):
        x = j % 4 * 168
        y = j // 4 * 201
        draw.rounded_rectangle(
            (x + 4, y + 4, x + 164, y + 197), 16, fill="#e4f5ee" if j < 4 else "#214656"
        )
        seq = clips[n]
        im = seq[t % len(seq)].resize((158, 158), Image.Resampling.LANCZOS)
        b.paste(im, (x + 5, y + 5), im)
        draw.text(
            (x + 84, y + 174), n, font=font, anchor="mm", fill="#12303b" if j < 4 else "#ffffff"
        )
    return b


board(9).save(out / "Poses.png")
seq = [board(t) for t in range(60)]
seq[0].save(
    out / "Motion.webp",
    save_all=True,
    append_images=seq[1:],
    duration=[83, 83, 84] * 20,
    loop=0,
    quality=88,
)

with ZipFile(out / "Sprites.zip", "w") as z:
    for file in [*sorted(out.glob("*-*.webp")), out / "sprites.json"]:
        z.write(file, file.name)
for name, info in data.items():
    for size in (88, 176):
        im = Image.open(out / f"{name}-{size}.webp").convert("RGBA")
        for j in range(info["n"]):
            x, y = j % 6 * size, j // 6 * size
            box = im.crop((x, y, x + size, y + size)).getbbox()
            assert box and min(box[0], box[1], size - box[2], size - box[3]) > 0, (name, j, size)
print(sum(v["n"] for v in data.values()), "frames")
