# -*- coding: utf-8 -*-
"""Dibuja las imágenes del diseño nuevo (v5). Uso: python dibujos.py <carpeta media/NebulaFlix/v5>   (pip install pillow)"""
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
AQUI = Path(__file__).resolve().parent
K = 4


def fuente(peso, t):
    return ImageFont.truetype(str(AQUI / "fuentes" / f"Figtree-{peso}.ttf"), t)


def curva(t):  # caída suave: sin el corte que deja un degradado lineal
    return t * t * (3 - 2 * t)


def velo(nombre, w, h, f):
    im = Image.new("L", (w, h))
    im.putdata([int(255 * max(0, min(1, f(x / (w - 1), y / (h - 1))))) for y in range(h) for x in range(w)])
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.putalpha(im)
    out.save(OUT / nombre)


# (a tamaño razonable en las dos direcciones: con 4 píxeles de ancho, Kodi deja el borde derecho a medio pintar)
# velos: la imagen se funde con el negro por la izquierda y por abajo
velo("velo_izq.png", 480, 270, lambda x, y: .96 * (1 - curva(min(1, x / .78))))
velo("velo_abajo.png", 480, 270, lambda x, y: curva(max(0, (y - .28) / .72)))
velo("velo_arriba.png", 480, 135, lambda x, y: .75 * (1 - curva(min(1, y))))
# bordes de la sinopsis al desplazarse: negro que se va, y a la derecha se pierde para no manchar la imagen
velo("borde_arriba.png", 480, 34, lambda x, y: (1 - curva(max(0, (y - .15) / .85))) * (1 - curva(min(1, max(0, (x - .45) / .4)))))
velo("borde_abajo.png", 480, 34, lambda x, y: curva(min(1, y / .85)) * (1 - curva(min(1, max(0, (x - .45) / .4)))))
velo("velo_menu.png", 240, 432, lambda x, y: .95 * (1 - curva(max(0, (x - .38) / .62))))
velo("velo_tarjeta.png", 320, 90, lambda x, y: .92 * curva(max(0, (y - .35) / .65)))


def caja(nombre, w, h, r, borde=0, color=(255, 255, 255, 255), dentro=None):
    im = Image.new("L", (w * K, h * K), 0)
    ImageDraw.Draw(im).rounded_rectangle((0, 0, w * K - 1, h * K - 1), r * K, fill=255)
    if borde:
        b = Image.new("L", im.size, 0)
        ImageDraw.Draw(b).rounded_rectangle((borde * K, borde * K, (w - borde) * K - 1, (h - borde) * K - 1), max(1, r - borde) * K, fill=255)
        im = ImageChops.subtract(im, b)
    out = Image.new("RGBA", (w, h), color[:3] + (0,))
    out.putalpha(im.resize((w, h), Image.LANCZOS).point(lambda v: v * color[3] // 255))
    out.save(OUT / nombre)


caja("boton.png", 48, 48, 8)              # se estira con border="12"
caja("pastilla.png", 32, 32, 6, 2)        # contorno de 4K, HDR…
caja("mascara_16x9.png", 640, 360, 14)
caja("mascara_cap.png", 352, 198, 10)
caja("mascara_poster.png", 240, 360, 12)
caja("foco_16x9.png", 652, 372, 19, 5)
caja("foco_cap.png", 362, 208, 14, 4)
caja("foco_poster.png", 252, 372, 17, 5)
caja("barra.png", 24, 6, 3)
caja("fila.png", 64, 64, 14)
caja("tecla.png", 48, 48, 8)
caja("blanco.png", 480, 270, 0)
caja("nota.png", 40, 30, 7)
fl = Image.new("RGBA", (40 * K, 68 * K), (0, 0, 0, 0))
ImageDraw.Draw(fl).line([(28 * K, 14 * K), (10 * K, 34 * K), (28 * K, 54 * K)], fill=(255, 255, 255, 235), width=6 * K, joint="curve")
fl.resize((40, 68), Image.LANCZOS).save(OUT / "flecha.png")


def icono(nombre, dibuja, t=64):
    im = Image.new("L", (t * K, t * K), 0)
    dibuja(ImageDraw.Draw(im), t * K / 24)
    out = Image.new("RGBA", (t, t), (255, 255, 255, 0))
    out.putalpha(im.resize((t, t), Image.LANCZOS))
    out.save(OUT / nombre)


def linea(d, u, pts, g=2):
    pts = [(x * u, y * u) for x, y in pts]
    d.line(pts, fill=255, width=int(g * u), joint="curve")
    for x, y in pts:
        d.ellipse((x - g * u / 2, y - g * u / 2, x + g * u / 2, y + g * u / 2), fill=255)


icono("i_siguiente.png", lambda d, u: (d.polygon([(4 * u, 4 * u), (16 * u, 12 * u), (4 * u, 20 * u)], fill=255), d.rectangle([17.4 * u, 4 * u, 20 * u, 20 * u], fill=255)))
icono("i_luna.png", lambda d, u: (d.ellipse((3 * u, 3 * u, 21 * u, 21 * u), fill=255), d.ellipse((8.6 * u, .6 * u, 24.6 * u, 16.6 * u), fill=0)))
icono("i_persona.png", lambda d, u: (d.ellipse((7 * u, 2.5 * u, 17 * u, 12.5 * u), fill=255), d.pieslice((3 * u, 14 * u, 21 * u, 32 * u), 180, 360, fill=255)))
icono("punto_mascara.png", lambda d, u: d.ellipse((0, 0, 24 * u - 1, 24 * u - 1), fill=255), 220)
luna = Image.new("RGBA", (76, 76), (255, 255, 255, 0))  # la del reproductor, con el mismo aire que los demás botones
luna.paste(Image.open(OUT / "i_luna.png").resize((40, 40), Image.LANCZOS), (18, 18))
luna.save(OUT / "i_luna_osd.png")
icono("i_principio.png", lambda d, u: (d.rectangle([4 * u, 4 * u, 6.6 * u, 20 * u], fill=255), d.polygon([(20 * u, 4 * u), (8 * u, 12 * u), (20 * u, 20 * u)], fill=255)))
icono("i_play.png", lambda d, u: d.polygon([(6 * u, 3.5 * u), (20 * u, 12 * u), (6 * u, 20.5 * u)], fill=255))
icono("i_mas.png", lambda d, u: (linea(d, u, [(12, 4), (12, 20)]), linea(d, u, [(4, 12), (20, 12)])))
icono("i_ok.png", lambda d, u: linea(d, u, [(4, 12.5), (9.5, 18), (20, 6.5)], 2.4))


def info(d, u):
    d.ellipse((2.5 * u, 2.5 * u, 21.5 * u, 21.5 * u), outline=255, width=int(2 * u))
    d.ellipse((10.8 * u, 6.4 * u, 13.2 * u, 8.8 * u), fill=255)
    d.rectangle((11 * u, 10.8 * u, 13 * u, 17.4 * u), fill=255)


icono("i_info.png", info)
icono("i_capitulos.png", lambda d, u: [d.rounded_rectangle((3 * u, y * u, 21 * u, (y + 3.4) * u), u, fill=255) for y in (4, 10.3, 16.6)])
icono("i_lupa.png", lambda d, u: (d.ellipse((3.5 * u, 3.5 * u, 16 * u, 16 * u), outline=255, width=int(2.1 * u)), linea(d, u, [(14.6, 14.6), (20.5, 20.5)], 2.2)))
icono("i_estrella.png", lambda d, u: d.polygon([(x * u, y * u) for x, y in ((12, 2.5), (14.9, 8.8), (21.8, 9.6), (16.7, 14.3), (18.1, 21.1), (12, 17.7), (5.9, 21.1), (7.3, 14.3), (2.2, 9.6), (9.1, 8.8))], fill=255))


def claqueta(d, u):
    d.rounded_rectangle((3 * u, 5 * u, 21 * u, 19 * u), 2 * u, outline=255, width=int(2 * u))
    d.polygon([(10 * u, 8.6 * u), (15.4 * u, 12 * u), (10 * u, 15.4 * u)], fill=255)


icono("i_trailer.png", claqueta)
icono("i_version.png", lambda d, u: [(linea(d, u, [(3.5, y), (20.5, y)], 1.8), d.ellipse(((x - 2.6) * u, (y - 2.6) * u, (x + 2.6) * u, (y + 2.6) * u), fill=255)) for x, y in ((8, 6), (15.5, 12), (9.5, 18))])
icono("punto.png", lambda d, u: d.ellipse((2 * u, 2 * u, 22 * u, 22 * u), fill=255), 24)

# números del Top 10: hueco oscuro y contorno gris, para que la carátula se monte encima
ALTO = 372
for n in range(1, 11):
    f = fuente("Black", 430 * 2)
    txt = str(n)
    x0, y0, x1, y1 = f.getbbox(txt, stroke_width=9)
    sep = -70 if n == 10 else 0  # el 1 y el 0, más juntos
    im = Image.new("RGBA", (x1 - x0 + sep + 20, y1 - y0 + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x = 10 - x0
    for c in txt:
        d.text((x, 10 - y0), c, font=f, fill=(12, 12, 14, 255), stroke_width=9, stroke_fill=(112, 112, 118, 255))
        x += f.getlength(c) + sep
    e = ALTO * .86 / im.height
    im = im.resize((int(im.width * e), int(im.height * e)), Image.LANCZOS)
    if im.width > 296:
        im = im.resize((296, im.height), Image.LANCZOS)
    lienzo = Image.new("RGBA", (300, ALTO), (0, 0, 0, 0))
    lienzo.alpha_composite(im, (max(0, 300 - im.width - (20 if n < 10 else 4)), ALTO - im.height - 4))
    (OUT / "top").mkdir(exist_ok=True)
    lienzo.save(OUT / "top" / f"{n}.png")
print("dibujos v5:", len(list(OUT.rglob("*.png"))))
