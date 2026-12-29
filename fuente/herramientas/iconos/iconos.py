# -*- coding: utf-8 -*-
"""Iconos de la barra lateral: una sola familia. Rejilla de 24, trazo de 2 con esquinas en ángulo y cortes rectos,
blancos sobre transparente (el color lo pone la skin) y todos de 96x96. Dos versiones de cada uno: en línea (reposo)
y maciza (seleccionado).

Los PNG ya están hechos; esto solo hace falta para cambiarlos:  pip install cairosvg pillow ; python iconos.py
"""
import io
import math
from pathlib import Path

import cairosvg
from PIL import Image, ImageChops

AQUI = Path(__file__).parent
# en cada icono: (línea, macizo, lo que se vacía en el macizo)
F = 'fill="#fff" stroke="none"'
FM = 'fill="#fff"'
CASA = "M4 9.6 12 3.4l8 6.2V20.5h-5.6v-6H9.6v6H4z"
ESTRELLA = "M12 3.2l2.7 6 6.5.65-4.9 4.35 1.4 6.4L12 17.3l-5.7 3.3 1.4-6.4-4.9-4.35 6.5-.65z"
TUERCA = "".join(("M" if n == 0 else "L") + f"{12 + r * math.sin(math.radians(a)):.2f} {12 - r * math.cos(math.radians(a)):.2f}"
                 for n, (a, r) in enumerate((45 * k + d, r) for k in range(8) for d, r in ((-11.5, 9.4), (11.5, 9.4), (15.5, 6.9), (29.5, 6.9)))) + "z"
CUATROK = ('<path d="M9.9 8.4v7.4M9.9 8.4 6.2 13.3v.4h5.6" stroke-width="1.9"/><path d="M14.4 8.4v7.4M18.6 8.4l-3.9 3.8 4.1 3.6" stroke-width="1.9"/>')
ICONOS = {
    "inicio": (f'<path d="{CASA}"/>', f'<path d="{CASA}" {FM}/>', ""),
    "estrenos": (f'<path d="{ESTRELLA}"/>', f'<path d="{ESTRELLA}" {FM}/>', ""),
    "peliculas": ('<path d="M3 4.5h18v15H3z"/><path d="M3 9.5h18M8.4 4.5l-2.6 5M13.6 4.5l-2.6 5M18.8 4.5l-2.6 5"/>',
                  f'<path d="M3 4.5h18v15H3z" {FM}/>', '<path d="M3.6 9.6h16.8" stroke-width="1.5"/><path d="M8.6 5l-2.2 4.2M13.8 5l-2.2 4.2M19 5l-2.2 4.2" stroke-width="1.5"/>'),
    "series": ('<path d="M3 4h18v12.5H3z"/><path d="M7.5 20.5h9"/>', f'<path d="M3 4h18v12.5H3z" {FM}/><path d="M7.5 20.5h9"/>', ""),
    "dibujos": (f'<circle cx="12" cy="12" r="9"/><path d="M8 8.6h2v2.8H8zM14 8.6h2v2.8h-2z" {F}/><path d="M7.4 13.6h9.2a4.6 4.6 0 0 1-9.2 0z" {F}/>',
                f'<circle cx="12" cy="12" r="10" {F}/>', f'<path d="M8 8.2h2V11H8zM14 8.2h2V11h-2z" {F}/><path d="M7.2 13.4h9.6a4.8 4.8 0 0 1-9.6 0z" {F}/>'),
    "anime": ('<path d="M2.2 4.6h19.6"/><path d="M4.4 10h15.2"/><path d="M7.2 4.6v16.9M16.8 4.6v16.9M12 4.6V10" />',
              '<path d="M1.8 5h20.4" stroke-width="3.4"/><path d="M3.8 10.9h16.4" stroke-width="2.8"/><path d="M7.2 5v16.5M16.8 5v16.5" stroke-width="3.4"/><path d="M12 5v6" stroke-width="2.6"/>', ""),
    "documentales": ('<circle cx="12" cy="12" r="9"/><ellipse cx="12" cy="12" rx="4" ry="9"/><path d="M3 12h18"/>',
                     f'<circle cx="12" cy="12" r="10" {F}/>', '<ellipse cx="12" cy="12" rx="4.3" ry="9.4" stroke-width="1.5"/><path d="M2 12h20" stroke-width="1.5"/>'),
    "4k": (f'<path d="M2.8 4.6h18.4v14.8H2.8z" stroke-width="1.8"/><g transform="translate(-.4 0)">{CUATROK}</g>', f'<path d="M2.8 4.6h18.4v14.8H2.8z" {FM} stroke-width="1.8"/>', f'<g transform="translate(-.4 0)">{CUATROK}</g>'),
    "sorprendeme": ('<path d="M2.5 7h4.6l7.4 10H20M2.5 17h4.6l2.2-3M12.3 10l2.2-3H20"/><path d="M17.2 3.4 20.8 7l-3.6 3.6M17.2 13.4l3.6 3.6-3.6 3.6"/>',
                    '<g stroke-width="3"><path d="M2.2 7h5l7.4 10H19M2.2 17h5l2.1-2.9M12.4 9.9 14.6 7H19"/></g>'
                    f'<path d="M17 1.8 22.4 7 17 12.2zM17 11.8l5.4 5.2-5.4 5.2z" {F}/>', ""),
    "descubre": (f'<circle cx="12" cy="12" r="9"/><path d="M16.6 7.4l-2.8 6.4-6.4 2.8 2.8-6.4z" {F}/>', f'<circle cx="12" cy="12" r="10" {F}/>', f'<path d="M17 7l-3 7-7 3 3-7z" {F}/>'),
    "milista": ('<path d="M12 3v18M3 12h18"/>', '<path d="M12 2.4v19.2M2.4 12h19.2" stroke-width="3.6"/>', ""),
    "complementos": ('<path d="M4 4h6v6H4zM4 14h6v6H4zM14 14h6v6h-6zM17 2.8v8.4M12.8 7h8.4"/>', f'<path d="M4 4h6v6H4zM4 14h6v6H4zM14 14h6v6h-6z" {FM}/><path d="M17 2.4v9.2M12.4 7h9.2" stroke-width="3"/>', ""),
    "apagar": ('<path d="M12 2.6v9.6"/><path d="M7 5.5a8.4 8.4 0 1 0 10 0"/>',) * 2 + ("",),
    "ajustes": (f'<path d="{TUERCA}"/><circle cx="12" cy="12" r="2.9"/>',) * 2 + ("",),
    "buscar": ('<circle cx="10.4" cy="10.4" r="7"/><path d="M15.4 15.4l6 6"/>',) * 2 + ("",),
    "filtrar": ('<path d="M2.6 5.4h8.6M17.4 5.4h4M2.6 12h2M10.8 12h10.6M2.6 18.6h9.6M18.4 18.6h3"/><circle cx="14.3" cy="5.4" r="2.6"/><circle cx="7.7" cy="12" r="2.6"/><circle cx="15.3" cy="18.6" r="2.6"/>',) * 2 + ("",),
}


def capa(cuerpo, lado):
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2" stroke-linejoin="miter" stroke-miterlimit="10">{cuerpo}</svg>'
    return Image.open(io.BytesIO(cairosvg.svg2png(svg.encode(), output_width=lado * 4, output_height=lado * 4))).convert("RGBA").getchannel("A")


def dibujar(cuerpo, vacio="", lado=96):
    a = capa(cuerpo, lado)
    if vacio:
        a = ImageChops.subtract(a, capa(vacio, lado))
    out = Image.new("RGBA", (lado, lado), (255, 255, 255, 0))
    out.putalpha(a.resize((lado, lado), Image.LANCZOS))
    return out


if __name__ == "__main__":
    (AQUI / "macizos").mkdir(exist_ok=True)
    for nombre, (linea, macizo, vacio) in ICONOS.items():
        dibujar(linea).save(AQUI / f"{nombre}.png")
        dibujar(macizo, vacio).save(AQUI / "macizos" / f"{nombre}.png")
    print(len(ICONOS), "iconos")
