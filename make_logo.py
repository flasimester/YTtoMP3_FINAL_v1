"""Logo: indigo tile, bold "YT" and a download button.
Writes icon.ico, icon.png, logo_64.png, logo.png.  (needs Pillow and the Inter Bold font file)"""
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont

S = 2048
TOP = BOT = (91, 91, 240)          # the app's accent #5b5bf0, flat
INK = (22, 23, 28, 255)            # the app's ink #16171c
FONTS = ["/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf",
         "/usr/share/fonts/opentype/inter/Inter-Bold.otf",
         "C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"]


def gradient(size, c1, c2):
    g = Image.new("RGB", (1, size))
    for y in range(size):
        t = y / (size - 1)
        g.putpixel((0, y), tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3)))
    return g.resize((size, size))


def font(px):
    for f in FONTS:
        if os.path.exists(f):
            return ImageFont.truetype(f, px)
    return ImageFont.load_default()


def make():
    m = 70
    tile = Image.new("L", (S, S), 0)
    ImageDraw.Draw(tile).rounded_rectangle((m, m, S - m, S - m), radius=700, fill=255)
    img = gradient(S, TOP, BOT).convert("RGBA")
    img.putalpha(tile)

    art = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ad = ImageDraw.Draw(art)
    white = (255, 255, 255, 255)
    cx = S // 2
    # "YT", big and tight
    ad.text((cx, 660), "YT", font=font(800), fill=white, anchor="mm")
    # download button: white pill with an indigo arrow
    bw, bh, by = 1020, 430, 1290
    ad.rounded_rectangle((cx - bw // 2, by, cx + bw // 2, by + bh), radius=bh // 2, fill=INK)
    w = 96
    ay = by + bh // 2
    ad.rounded_rectangle((cx - w // 2, ay - 135, cx + w // 2, ay + 65), radius=w // 2, fill=white)
    pts = [(cx - 125, ay - 10), (cx, ay + 115), (cx + 125, ay - 10)]
    ad.line(pts, fill=white, width=w, joint="curve")
    for p in pts:
        ad.ellipse((p[0] - w // 2, p[1] - w // 2, p[0] + w // 2, p[1] + w // 2), fill=white)

    return Image.alpha_composite(img, art)


if __name__ == "__main__":
    big = make()
    big.resize((512, 512), Image.LANCZOS).save("logo.png")
    big.resize((256, 256), Image.LANCZOS).save("icon.png")
    big.resize((64, 64), Image.LANCZOS).save("logo_64.png")
    big.resize((256, 256), Image.LANCZOS).save(
        "icon.ico", sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])
    print("logo written")
