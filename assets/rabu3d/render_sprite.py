"""Pack Blender RGBA renders into a single shared desktop atlas."""

import wave
from pathlib import Path

import numpy as np
from acting import pose_at
from PIL import Image

HERE = Path(__file__).resolve().parent
OUTPUT = HERE.parents[1] / "src/rabu/desktop"
STRIPS = (("face", 18), ("point", 13), ("reach", 25), ("stand", 12), ("walk", 12), ("acting", 8))
TILE = 160


def pack():
    root = HERE.parents[1] / "build/poses"
    sheet = Image.new("RGBA", (TILE * 4, TILE * ((sum(count for _, count in STRIPS) + 3) // 4)))
    y, x = np.mgrid[:256, :256]
    offset = 0
    for action, count in STRIPS:
        for n in range(count):
            with Image.open(root / f"{action}-{n:02}.png") as image:
                frame = image.convert("RGBA")
            if frame.size != (256, 256):
                raise ValueError("Expected 256 px square Blender renders")
            alpha = frame.getchannel("A")
            box = alpha.point(lambda value: 255 if value > 64 else 0).getbbox()
            if not box or min(box[:2]) < 2 or max(box[2:]) > 254:
                raise ValueError(f"Clipped pose {action} {n}")
            flight = pose_at(action, n / 24).height / 0.133 if action == "reach" else 0
            shadow = Image.new("RGBA", frame.size, (9, 29, 51, 0))
            opacity = 90 - 56 * flight
            radius = 83 - 17 * flight
            mask = opacity * np.exp(
                -(((x - 112) / radius) ** 2) - ((y - 219) / (9 + flight * 3)) ** 2
            )
            shadow.putalpha(Image.fromarray(mask.astype("uint8")))
            tile = Image.alpha_composite(shadow, frame).resize(
                (TILE, TILE), Image.Resampling.LANCZOS
            )
            # Quantize subtle path-tracing noise without dithering between frames.
            rgba = np.asarray(tile).copy()
            rgba[:, :, :3] &= 252
            rgba[rgba[:, :, 3] < 5] = 0
            sheet.paste(Image.fromarray(rgba), (TILE * (offset % 4), TILE * (offset // 4)))
            offset += 1
    # Allocate most palette entries to opaque shading. Reserve gradients
    # for contact shadows and semi-transparent silhouette edges.
    pixels = np.asarray(sheet)
    alpha = pixels[:, :, 3]
    ids = np.zeros(alpha.shape, dtype=np.uint8)
    colors = [(0, 0, 0, 0)]
    # Preserve the pointer tip even though it occupies very few pixels.
    gold = (
        (pixels[:, :, 0] > 225) & (pixels[:, :, 1] > 150) & (pixels[:, :, 2] < 130) & (alpha >= 200)
    )
    ids[gold] = 1
    colors.append((252, 203, 72, 255))
    for lo, hi, count in [
        (1, 32, 4),
        (32, 65, 5),
        (65, 100, 6),
        (100, 155, 6),
        (155, 208, 8),
        (208, 250, 10),
        (250, 256, 215),
    ]:
        mask = (alpha >= lo) & (alpha < hi) & ~gold
        samples = pixels[mask]
        quant = Image.fromarray(samples[None, :, :3]).quantize(count, dither=Image.Dither.NONE)
        indices = np.asarray(quant).ravel()
        ids[mask] = indices + len(colors)
        palette = np.array(quant.getpalette()).reshape(-1, 3)
        means = np.bincount(indices, weights=samples[:, 3]) / np.maximum(1, np.bincount(indices))
        colors.extend((*rgb, round(a)) for rgb, a in zip(palette, means))
    indexed = Image.fromarray(ids)
    indexed.putpalette(bytes(v for c in colors for v in c[:3]))
    indexed.save(OUTPUT / "companion.png", transparency=bytes(c[3] for c in colors), optimize=True)


def bake_snore(path):
    """One soft, synthetic breath with a fluttering inhale and airy release."""
    rate = 16000
    t = np.arange(int(rate * 1.65)) / rate
    rng = np.random.default_rng(42)
    noise = np.convolve(rng.normal(size=len(t)), np.hanning(14) / 14, mode="same")
    inhale = np.sin(np.pi * np.clip(t / 0.94, 0, 1)) ** 1.6
    release = np.sin(np.pi * np.clip((t - 0.97) / 0.68, 0, 1)) ** 2
    phase = np.cumsum(2 * np.pi * (91 + 33 * inhale + 3 * np.sin(2 * np.pi * 4 * t)) / rate)
    flutter = 0.68 + 0.32 * np.sin(2 * np.pi * (14 * t + 3 * t * t))
    rumble = 0.46 * np.sin(phase) + 0.29 * np.sin(2 * phase) + 0.14 * np.sin(3 * phase)
    samples = inhale * flutter * (rumble + 0.68 * noise) + release * (
        0.52 * noise + 0.09 * np.sin(phase * 2)
    )
    with wave.open(str(path), "wb") as out:
        out.setparams((1, 2, rate, 0, "NONE", ""))
        out.writeframes((samples * 6300).astype("<i2").tobytes())


if __name__ == "__main__":
    pack()
    bake_snore(OUTPUT / "snore.wav")
