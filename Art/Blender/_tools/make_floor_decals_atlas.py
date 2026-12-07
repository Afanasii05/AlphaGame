# Genereaza atlasul de decaluri pictate pentru podeaua catedralei (2048x2048, RGBA).
# Celule: [0] cerc ritual, [1] blazon, [2..5] simboluri mici, [6..9] pete.
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SIZE = 2048
random.seed(7)
np.random.seed(7)

def wear_mask(size, strength):
    noise = np.random.rand(size // 16, size // 16)
    img = Image.fromarray((noise * 255).astype("uint8")).resize((size, size), Image.BICUBIC)
    fine = Image.fromarray((np.random.rand(size // 4, size // 4) * 255).astype("uint8")).resize((size, size), Image.BICUBIC)
    a = np.asarray(img, dtype=np.float32) / 255
    b = np.asarray(fine, dtype=np.float32) / 255
    worn = a * 0.7 + b * 0.3
    return np.clip((worn - strength) * 4 + 0.5, 0, 1)

def paint(mask_img, color, strength):
    size = mask_img.size[0]
    shape = np.asarray(mask_img.filter(ImageFilter.GaussianBlur(1.2)), dtype=np.float32) / 255
    alpha = shape * wear_mask(size, strength)
    rgb = np.zeros((size, size, 3), dtype=np.float32)
    tone = 0.85 + 0.15 * wear_mask(size, 0.5)
    for i in range(3):
        rgb[:, :, i] = color[i] * tone
    out = np.dstack([rgb, alpha * 255]).astype("uint8")
    return Image.fromarray(out, "RGBA")

def ritual_circle(size):
    m = Image.new("L", (size, size), 0)
    d = ImageDraw.Draw(m)
    c = size / 2
    for r, w in [(0.47, 18), (0.42, 8), (0.30, 10), (0.12, 8)]:
        d.ellipse([c - r * size, c - r * size, c + r * size, c + r * size], outline=255, width=w)
    points = []
    for i in range(7):
        a = math.pi * 2 * i / 7 - math.pi / 2
        points.append((c + math.cos(a) * 0.30 * size, c + math.sin(a) * 0.30 * size))
    for i in range(7):
        d.line([points[i], points[(i + 3) % 7]], fill=255, width=9)
    for i in range(28):
        a = math.pi * 2 * i / 28
        x = c + math.cos(a) * 0.445 * size
        y = c + math.sin(a) * 0.445 * size
        s = size * 0.012
        if i % 2 == 0:
            d.rectangle([x - s, y - s, x + s, y + s], fill=255)
        else:
            d.line([x - s, y + s, x + s, y - s], fill=255, width=6)
    return paint(m, (110, 22, 18), 0.38)

def crest(size):
    m = Image.new("L", (size, size), 0)
    d = ImageDraw.Draw(m)
    c = size / 2
    for i in range(16):
        a = math.pi * 2 * i / 16
        r1 = 0.18 * size
        r2 = 0.46 * size if i % 2 == 0 else 0.34 * size
        d.polygon([(c + math.cos(a - 0.09) * r1, c + math.sin(a - 0.09) * r1), (c + math.cos(a) * r2, c + math.sin(a) * r2), (c + math.cos(a + 0.09) * r1, c + math.sin(a + 0.09) * r1)], fill=255)
    d.ellipse([c - 0.16 * size, c - 0.16 * size, c + 0.16 * size, c + 0.16 * size], fill=255)
    d.ellipse([c - 0.10 * size, c - 0.10 * size, c + 0.10 * size, c + 0.10 * size], fill=0)
    d.rectangle([c - 0.02 * size, c - 0.08 * size, c + 0.02 * size, c + 0.08 * size], fill=255)
    d.rectangle([c - 0.06 * size, c - 0.02 * size, c + 0.06 * size, c + 0.02 * size], fill=255)
    return paint(m, (176, 132, 58), 0.40)

def symbol(size, kind):
    m = Image.new("L", (size, size), 0)
    d = ImageDraw.Draw(m)
    c = size / 2
    w = 14
    if kind == 0:
        d.line([(c - 140, c + 60), (c, c - 90), (c + 140, c + 60)], fill=255, width=w)
        d.line([(c - 140, c + 140), (c, c - 10), (c + 140, c + 140)], fill=255, width=w)
    if kind == 1:
        d.ellipse([c - 170, c - 90, c + 170, c + 90], outline=255, width=w)
        d.ellipse([c - 50, c - 50, c + 50, c + 50], fill=255)
    if kind == 2:
        d.line([(c, c - 180), (c, c + 180)], fill=255, width=w)
        d.line([(c - 110, c - 70), (c + 110, c - 70)], fill=255, width=w)
        d.ellipse([c - 40, c + 60, c + 40, c + 140], outline=255, width=10)
    if kind == 3:
        d.polygon([(c, c - 170), (c + 160, c + 120), (c - 160, c + 120)], outline=255, width=w)
        d.line([(c, c - 170), (c, c + 120)], fill=255, width=10)
        d.ellipse([c - 30, c + 10, c + 30, c + 70], fill=255)
    return paint(m, (205, 198, 182), 0.42)

def stain(size, seed):
    rnd = random.Random(seed)
    m = Image.new("L", (size, size), 0)
    d = ImageDraw.Draw(m)
    c = size / 2
    for i in range(rnd.randint(5, 9)):
        r = rnd.uniform(0.08, 0.22) * size
        x = c + rnd.uniform(-0.2, 0.2) * size
        y = c + rnd.uniform(-0.2, 0.2) * size
        d.ellipse([x - r, y - r * rnd.uniform(0.6, 1.0), x + r, y + r * rnd.uniform(0.6, 1.0)], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(18)).point(lambda v: 255 if v > 110 else 0)
    colors = [(58, 36, 24), (40, 30, 26), (74, 20, 16), (52, 46, 34)]
    return paint(m, colors[seed % 4], 0.30)

atlas = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
atlas.paste(ritual_circle(1024), (0, 0))
atlas.paste(crest(1024), (1024, 0))
for i in range(4):
    atlas.paste(symbol(512, i), ((i % 2) * 512, 1024 + (i // 2) * 512))
for i in range(4):
    atlas.paste(stain(512, i), (1024 + (i % 2) * 512, 1024 + (i // 2) * 512))
atlas.save("T_FloorDecals_Color.png")
print("atlas ok")
