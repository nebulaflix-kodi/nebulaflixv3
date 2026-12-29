"""Paso 5: imágenes de marca NebulaFlix en lugar de las de Palantir."""
import sys
from pathlib import Path

import math
import random

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = Path(sys.argv[1])
M = ROOT / "media" / "NebulaFlix"
BLACK = ROOT / "fonts" / "RobotoNotoCondensed-Black.ttf"
RED = (229, 9, 20)


def font(size):
    return ImageFont.truetype(str(BLACK), size)


def _vgrad(S, top, bot, mask):
    g = np.linspace(0, 1, S)[:, None, None]
    rgb = np.array(top)[None, None, :] * (1 - g) + np.array(bot)[None, None, :] * g
    im = Image.fromarray(np.repeat(rgb, S, axis=1).astype(np.uint8), "RGB").convert("RGBA")
    im.putalpha(mask)
    return im


def n_badge(size):
    """Emblema de NebulaFlix: fotograma de película rojo, con sus perforaciones, y una «N» blanca."""
    S = size * 4
    m = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(m)
    d.rounded_rectangle((S * .10, S * .04, S * .90, S * .96), radius=S * .10, fill=255)
    for k in range(5):
        y = S * (.12 + k * .18)
        d.rounded_rectangle((S * .15, y, S * .21, y + S * .08), radius=S * .015, fill=0)
        d.rounded_rectangle((S * .79, y, S * .85, y + S * .08), radius=S * .015, fill=0)
    im = _vgrad(S, (245, 30, 40), (160, 0, 14), m)
    f = font(int(S * .52))
    bb = f.getbbox("N")
    ImageDraw.Draw(im).text(((S - (bb[2] - bb[0])) / 2 - bb[0], (S - (bb[3] - bb[1])) / 2 - bb[1]), "N",
                            font=f, fill=(255, 255, 255, 255))
    return im.resize((size, size), Image.LANCZOS)


def wordmark(text, height, color=None):
    f = font(int(height * 0.9))
    parts = [("Nebula", (245, 245, 245)), ("Flix", RED)] if text == "NEBULAFLIX" else [(text, color or RED)]
    full = "".join(p for p, _ in parts)
    box = f.getbbox(full)
    im = Image.new("RGBA", (box[2] - box[0] + 8, height), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x = 4 - box[0]
    y = (height - (box[3] - box[1])) // 2 - box[1]
    for p, c in parts:
        d.text((x, y), p, font=f, fill=c)
        x += f.getlength(p)
    return im


def fit(im, w, h):
    im = im.copy()
    im.thumbnail((w, h), Image.LANCZOS)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.paste(im, ((w - im.width) // 2, (h - im.height) // 2), im)
    return out


def word(text, h, top, bottom):
    f=ImageFont.truetype(str(BLACK),h); bb=f.getbbox(text)
    W,H=bb[2]-bb[0]+4,bb[3]-bb[1]+4
    m=Image.new('L',(W,H),0); ImageDraw.Draw(m).text((2-bb[0],2-bb[1]),text,font=f,fill=255)
    g=np.linspace(0,1,H)[:,None]
    rgb=np.array(top)[None,None,:]*(1-g[...,None])+np.array(bottom)[None,None,:]*g[...,None]
    im=Image.fromarray(np.repeat(rgb,W,axis=1).astype(np.uint8),'RGB').convert('RGBA'); im.putalpha(m); return im
def wordmark_grad(h, sub=True):
    a=word('Nebula',h,(255,255,255),(214,214,220)); b=word('Flix',h,(255,70,60),(190,6,20))
    gap=int(h*0.02); W=a.width+gap+b.width; H=max(a.height,b.height)
    im=Image.new('RGBA',(W,H+(int(h*0.42) if sub else 0)),(0,0,0,0))
    im.paste(a,(0,H-a.height),a); im.paste(b,(a.width+gap,H-b.height),b)
    if sub:
        f=ImageFont.truetype(str(BLACK),int(h*0.22)); t='P A R A   N E B U L A'
        bb=f.getbbox(t); d=ImageDraw.Draw(im); x=(W-(bb[2]-bb[0]))//2
        d.text((x-bb[0],H+int(h*0.12)-bb[1]),t,font=f,fill=(200,200,205,255))
    return im
def lockup(w,h,sub=True):
    c=Image.new('RGBA',(w,h),(0,0,0,0)); e=n_badge(int(h*0.86)); c.paste(e,(0,(h-e.height)//2),e)
    wm=wordmark_grad(400,sub); room=w-e.width-int(h*0.06)
    sc=min(room/wm.width,(h*(0.78 if sub else 0.5))/wm.height); wm=wm.resize((int(wm.width*sc),int(wm.height*sc)),Image.LANCZOS)
    c.paste(wm,(e.width+int(h*0.04),(h-wm.height)//2),wm); return c

# logotipo grande (700x292) y pequeño (231x96): emblema + «NebulaFlix»
for name, (w, h) in {"logo.png": (700, 292), "epicon.png": (231, 96)}.items():
    lockup(w, h, sub=False).save(M / name)

# pantalla de arranque 1920x1080
bg = Image.new("RGB", (1920, 1080), (8, 8, 10))
glow = Image.new("RGB", (1920, 1080), (0, 0, 0))
ImageDraw.Draw(glow).ellipse((560, 140, 1360, 940), fill=(90, 4, 10))
bg = Image.blend(bg, glow.filter(ImageFilter.GaussianBlur(160)), 0.9)
badge = n_badge(380)
bg.paste(badge, (770, 230), badge)
wm = fit(wordmark_grad(150, sub=False), 760, 130)
bg.paste(wm, ((1920 - wm.width) // 2, 690), wm)
bg.save(M / "startup.png")

# logotipos de sección del destacado (255x94): «N» + título + subtítulo de color
SPOT = {
    "pelicula": ("PELÍCULAS", None, None), "serie": ("SERIES", None, None), "musica": ("MÚSICA", None, None),
    "peliculaanime": ("PELÍCULAS", "Anime", (124, 92, 255)), "peliculadibujo": ("PELÍCULAS", "Dibujos", (0, 190, 255)),
    "peliculadocumental": ("PELÍCULAS", "Documental", (255, 214, 0)), "serieanime": ("SERIES", "Anime", (124, 92, 255)),
    "seriedibujo": ("SERIES", "Dibujos", (0, 190, 255)), "seriedocumental": ("SERIES", "Documental", (255, 214, 0)),
}
for name, (title, sub, col) in SPOT.items():
    c = Image.new("RGBA", (255, 94), (0, 0, 0, 0))
    b = n_badge(80)
    c.paste(b, (0, 7), b)
    t = fit(wordmark(title, 60, (245, 245, 245)), 170, 46 if sub else 60)
    c.paste(t, (78, 6 if sub else 17), t)
    if sub:
        s = fit(wordmark(sub, 40, col), 150, 34)
        c.paste(s, (255 - s.width - 6, 54), s)
    c.save(M / "widget" / "spot" / f"{name}.png")
for gone in ("serieclasica.png", "serienovela.png"):
    (M / "widget" / "spot" / gone).unlink()

# icono del widget de destacados (110x110) y del menú (house ya existe)
ic = Image.new("RGBA", (110, 110), (0, 0, 0, 0))
d = ImageDraw.Draw(ic)
d.rounded_rectangle((8, 22, 102, 88), 10, outline=(255, 255, 255, 255), width=7)
d.polygon([(45, 40), (45, 70), (72, 55)], fill=(255, 255, 255, 255))
ic.save(M / "icons" / "spotlight.png")
(M / "iconsmenu" / "icon.png").rename(M / "iconsmenu" / "home.png")
(M / "iconsmenu" / "Special2.png").unlink()
# «Especiales»: estrella blanca en lugar del logotipo de Palantir
import math
star = Image.new("RGBA", (380, 380), (0, 0, 0, 0))
pts = []
for k in range(10):
    r = 170 if k % 2 == 0 else 70
    ang = -math.pi / 2 + k * math.pi / 5
    pts.append((190 + r * math.cos(ang), 200 + r * math.sin(ang)))
ImageDraw.Draw(star).polygon(pts, fill=(255, 255, 255, 255))
star.resize((95, 95), Image.LANCZOS).save(M / "iconsmenu" / "especial.png")
(M / "p3icon.png").unlink()

# iconos de las secciones 4K y Sorpréndeme, en el mismo estilo blanco de los demás
k4 = Image.new("RGBA", (380, 380), (0, 0, 0, 0))
dk = ImageDraw.Draw(k4)
dk.rounded_rectangle((20, 70, 360, 310), radius=50, outline=(255, 255, 255, 255), width=26)
fk = font(170)
bx = fk.getbbox("4K")
dk.text(((380 - (bx[2] - bx[0])) / 2 - bx[0], (380 - (bx[3] - bx[1])) / 2 - bx[1]), "4K", font=fk, fill=(255, 255, 255, 255))
k4.resize((95, 95), Image.LANCZOS).save(M / "iconsmenu" / "4k.png")
die = Image.new("RGBA", (380, 380), (0, 0, 0, 0))
dd = ImageDraw.Draw(die)
dd.rounded_rectangle((30, 30, 350, 350), radius=60, outline=(255, 255, 255, 255), width=26)
for cx, cy in [(110, 110), (270, 110), (190, 190), (110, 270), (270, 270)]:
    dd.ellipse((cx - 32, cy - 32, cx + 32, cy + 32), fill=(255, 255, 255, 255))
die.resize((95, 95), Image.LANCZOS).save(M / "iconsmenu" / "sorprendeme.png")
# «Descubre» (carrusel): tres portadas, la del centro delante
car = Image.new("RGBA", (380, 380), (0, 0, 0, 0))
dc = ImageDraw.Draw(car)
for box in [(20, 110, 130, 290), (250, 110, 360, 290)]:
    dc.rounded_rectangle(box, radius=22, outline=(255, 255, 255, 255), width=20)
dc.rounded_rectangle((95, 55, 285, 335), radius=30, fill=(0, 0, 0, 0), outline=(255, 255, 255, 255), width=24)
dc.polygon([(165, 145), (165, 245), (240, 195)], fill=(255, 255, 255, 255))
car.resize((95, 95), Image.LANCZOS).save(M / "iconsmenu" / "descubre.png")
mas = Image.new("RGB", (400, 600), (20, 20, 23))
_g = Image.new("RGB", (400, 600), (0, 0, 0))
ImageDraw.Draw(_g).ellipse((40, 140, 360, 460), fill=(80, 4, 10))
mas = Image.blend(mas, _g.filter(ImageFilter.GaussianBlur(70)), 0.8)
_d = ImageDraw.Draw(mas)
_d.ellipse((130, 190, 270, 330), fill=RED)
_d.rectangle((192, 222, 208, 298), fill=(255, 255, 255))
_d.rectangle((162, 252, 238, 268), fill=(255, 255, 255))
_f = font(64)
_bb = _f.getbbox("Más")
_d.text(((400 - (_bb[2] - _bb[0])) / 2 - _bb[0], 370), "Más", font=_f, fill=(245, 245, 245))
_f2 = font(30)
_t = "Más títulos"
_d.text(((400 - _f2.getlength(_t)) / 2, 455), _t, font=_f2, fill=(190, 190, 195))
mas.save(M / "mas.png")
# fondos de sección que el menú pide y la skin original no traía (evita errores al cargar imágenes)
import re as _re
_ov = (ROOT / "shortcuts" / "overrides.xml").read_text(encoding="utf-8")
_hi = ROOT / "extras" / "home-images"
_fallback = Image.open(ROOT / "extras" / "home-images" / "movie.jpg").convert("RGB")
for _name in sorted(set(_re.findall(r"special://skin/extras/home-images/([A-Za-z0-9_]+\.jpg)", _ov))):
    if not (_hi / _name).exists():
        _fallback.save(_hi / _name, quality=82)
# idioma: Kodi da el código ISO 639-2 («spa»)
(M / "iconsIdioma" / "spa.png").write_bytes((M / "iconsIdioma" / "esp.png").read_bytes())

# icono y fondo del complemento
icon = Image.new("RGB", (256, 256), (12, 12, 14))
b = n_badge(186)
icon.paste(b, (35, 8), b)
w2 = fit(wordmark_grad(60, sub=False), 210, 36)
icon.paste(w2, ((256 - w2.width) // 2, 212), w2)
icon.save(ROOT / "resources" / "icon.png")
fan = bg.copy()
fan.save(ROOT / "resources" / "fanart.jpg", quality=90)
print("ok")
