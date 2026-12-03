#!/usr/bin/env python3
"""Stories de Luis de Quinta Inmobiliaria para publicacion automatica (API Instagram).
Formato 1080x1920 (9:16), JPEG. La API no permite stickers (encuestas, preguntas,
enlaces), asi que la interaccion se pide por respuesta a la historia (barra inferior).

Zonas: 0-250 libre (interfaz de Instagram); contenido 300-1500; logo y usuario ~1600;
por debajo de 1700 libre (barra de respuesta).

Uso: python3 stories_9x16.py spec.json carpeta_salida [carpeta_carrusel_del_dia]
spec.json: {"id":"AAAA-MM-DD","stories":[
  {"tipo":"post"}                                  -> anuncia el carrusel del dia con su portada
  {"kicker":"...","title":"...","body":"..."}      -> historia de texto
  {"kicker":"...","title":"...","body":"...","cta":true} -> cierre en teal
]}
Salida: story_1.jpg ... story_N.jpg y hoja.jpg (todas en fila, para revisar).
"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
M = 96
NAVY = (19, 43, 77)
TEAL = (10, 129, 159)
WHITE = (255, 255, 255)
SOFT = (214, 226, 238)
HANDLE = "@inmobiliarialuisdequinta"

FD = os.environ.get("FONTS_DIR", "fonts")
LOGO = os.environ.get("LOGO", "assets/logo_rgba.png")


def font(w, s):
    return ImageFont.truetype(os.path.join(FD, f"Poppins-{w}.ttf"), s)


def wrap(d, text, f, maxw):
    lines = []
    for para in text.split("\n"):
        cur = ""
        for w in para.split():
            t = (cur + " " + w).strip()
            if d.textlength(t, font=f) <= maxw:
                cur = t
            else:
                if cur:
                    lines.append(cur)
                cur = w
        lines.append(cur)
    return lines


def block(d, y, text, weight, size, color, lh, min_size, max_h):
    s = size
    while True:
        f = font(weight, s)
        lines = wrap(d, text, f, W - 2 * M)
        if len(lines) * int(s * lh) <= max_h or s <= min_size:
            break
        s -= 4
    for ln in lines:
        d.text((M, y), ln, font=f, fill=color)
        y += int(s * lh)
    return y


def footer(im, d, logo, light):
    lg = logo.copy()
    lg.thumbnail((96, 116))
    ly = 1600 - lg.size[1] // 2
    im.paste(lg, (M, ly), lg)
    d.text((M + lg.size[0] + 26, 1600 - 18), HANDLE, font=font("Medium", 30),
           fill=WHITE if light else SOFT)


def story_text(s, logo):
    cta = s.get("cta", False)
    im = Image.new("RGB", (W, H), TEAL if cta else NAVY)
    d = ImageDraw.Draw(im)
    accent = WHITE if cta else TEAL
    y = 360
    d.rectangle([M, y, M + 80, y + 8], fill=accent)
    y += 44
    if s.get("kicker"):
        d.text((M, y), s["kicker"].upper(), font=font("SemiBold", 36), fill=accent)
        y += 86
    y = block(d, y, s["title"], "Bold", 100, WHITE, 1.12, 68, 620)
    y += 56
    if s.get("body"):
        block(d, y, s["body"], "Regular", 46, WHITE if cta else SOFT, 1.45, 36, 1480 - y)
    footer(im, d, logo, cta)
    return im


def story_post(s, logo, carrusel_dir):
    im = Image.new("RGB", (W, H), NAVY)
    d = ImageDraw.Draw(im)
    y = 330
    d.rectangle([M, y, M + 80, y + 8], fill=TEAL)
    d.text((M, y + 44), (s.get("kicker") or "Nuevo en el perfil").upper(),
           font=font("SemiBold", 36), fill=TEAL)
    title = s.get("title") or "Acabamos de publicar esto."
    y = block(d, y + 130, title, "Bold", 84, WHITE, 1.12, 64, 300)
    cover = Image.open(os.path.join(carrusel_dir, "slide_1.jpg")).convert("RGB")
    cw = 620
    ch = int(cover.size[1] * cw / cover.size[0])
    cover = cover.resize((cw, ch), Image.LANCZOS)
    cy = max(y + 50, 760)
    if cy + ch > 1500:
        ch2 = 1500 - cy
        cw = int(cw * ch2 / ch)
        cover = cover.resize((cw, ch2), Image.LANCZOS)
        ch = ch2
    d.rectangle([M - 6, cy - 6, M + cw + 5, cy + ch + 5], fill=TEAL)
    im.paste(cover, (M, cy))
    footer(im, d, logo, False)
    return im


def main(spec_path, outdir, carrusel_dir=None):
    spec = json.load(open(spec_path, encoding="utf-8"))
    os.makedirs(outdir, exist_ok=True)
    logo = Image.open(LOGO).convert("RGBA")
    ims = []
    for i, s in enumerate(spec["stories"], 1):
        if s.get("tipo") == "post":
            if not carrusel_dir:
                raise SystemExit("story 'post' necesita la carpeta del carrusel del dia")
            im = story_post(s, logo, carrusel_dir)
        else:
            im = story_text(s, logo)
        im.save(os.path.join(outdir, f"story_{i}.jpg"), "JPEG", quality=90, optimize=True)
        ims.append(im)
    tw = 300
    th = int(H * tw / W)
    sheet = Image.new("RGB", (len(ims) * (tw + 12) + 12, th + 24), (255, 255, 255))
    for i, im in enumerate(ims):
        sheet.paste(im.resize((tw, th), Image.LANCZOS), (12 + i * (tw + 12), 12))
    sheet.save(os.path.join(outdir, "hoja.jpg"), quality=88)
    print("ok", outdir, len(ims))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
