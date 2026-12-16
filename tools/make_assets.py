#!/usr/bin/env python3
"""Gera assets/print.png e assets/demo.gif (820x460): estufa de mudas com
canteiros A (controle) e B (tratamento) etiquetados; no GIF as mudinhas
crescem — as do tratamento, mais altas, como no resultado da demo."""
from PIL import Image, ImageDraw, ImageFont
import os

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
W, H = 820, 460

VIDRO = (234, 244, 240)
MADEIRA = (122, 92, 62)
TERRA = (84, 58, 38)
TERRA_CLARA = (111, 78, 51)
TEXTO = (36, 59, 42)
SUAVE = (91, 107, 91)
FOLHA_A = (127, 176, 105)
FOLHA_B = (47, 158, 68)
CAULE = (62, 125, 78)

# Altura final das mudinhas por canteiro (tratamento venceu na demo).
ALTURA = {"A": 62, "B": 78}
VARIACAO = [0.82, 1.0, 0.9, 1.08, 0.86, 0.97]


def fonte(tam, negrito=False):
    nome = ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if negrito
            else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    if os.path.exists(nome):
        return ImageFont.truetype(nome, tam)
    return ImageFont.load_default()


def mudinha(d, x, y_base, altura, cor_folha):
    d.line([x, y_base, x, y_base - altura], fill=CAULE, width=4)
    topo = y_base - altura
    d.ellipse([x - 20, topo - 9, x - 1, topo + 5], fill=cor_folha)
    d.ellipse([x + 1, topo - 9, x + 20, topo + 5], fill=cor_folha)
    d.ellipse([x - 6, topo - 16, x + 6, topo - 2], fill=cor_folha)


def canteiro(d, x0, letra, rotulo, media, cor_folha, crescimento):
    x1 = x0 + 320
    # plaquinha de madeira
    d.rectangle([x0 + 62, 196, x0 + 258, 240], fill=(201, 160, 108),
                outline=MADEIRA, width=3)
    d.line([x0 + 160, 240, x0 + 160, 262], fill=MADEIRA, width=6)
    d.text((x0 + 160, 210), f"{letra} · {rotulo}", font=fonte(16, True),
           fill=TEXTO, anchor="mm")
    d.text((x0 + 160, 230), media, font=fonte(13), fill=(74, 56, 38), anchor="mm")
    # terra com fileiras de mudinhas
    d.rectangle([x0, 262, x1, 392], fill=TERRA, outline=(67, 48, 31), width=3)
    for cx, cy in [(x0 + 46, 300), (x0 + 210, 348), (x0 + 120, 374)]:
        d.ellipse([cx - 12, cy - 6, cx + 12, cy + 6], fill=TERRA_CLARA)
    for fileira, y_base in enumerate((330, 384)):
        for j, fator in enumerate(VARIACAO):
            x = x0 + 34 + j * 52 + (14 if fileira else 0)
            altura = ALTURA[letra] * fator * crescimento * (0.78 if fileira == 0 else 1.0)
            mudinha(d, x, y_base, max(altura, 4), cor_folha)
    # tábua frontal do canteiro
    d.rectangle([x0, 392, x1, 412], fill=(138, 103, 66), outline=(67, 48, 31), width=3)
    for x in range(x0 + 80, x1, 80):
        d.line([x, 392, x, 412], fill=MADEIRA, width=3)


def regador(d, x, y):
    d.rectangle([x, y, x + 52, y + 40], fill=(91, 142, 125), outline=(53, 96, 79), width=3)
    d.polygon([(x, y + 8), (x - 34, y - 12), (x - 40, y - 2), (x, y + 22)],
              fill=(91, 142, 125), outline=(53, 96, 79))
    d.ellipse([x - 48, y - 20, x - 30, y - 4], fill=(127, 179, 163),
              outline=(53, 96, 79), width=3)
    d.arc([x + 40, y - 16, x + 78, y + 26], start=270, end=90,
          fill=(53, 96, 79), width=5)
    d.arc([x + 6, y - 22, x + 46, y + 8], start=180, end=360,
          fill=(53, 96, 79), width=5)


def cena(crescimento=1.0):
    img = Image.new("RGB", (W, H), (223, 233, 216))
    d = ImageDraw.Draw(img)
    # arco de vidros da estufa
    d.pieslice([30, 18, 790, 470], start=180, end=360, fill=VIDRO)
    d.rectangle([30, 244, 790, 436], fill=(247, 243, 223))
    d.arc([30, 18, 790, 470], start=180, end=360, fill=MADEIRA, width=7)
    d.line([30, 244, 30, 436], fill=MADEIRA, width=7)
    d.line([790, 244, 790, 436], fill=MADEIRA, width=7)
    d.line([30, 436, 790, 436], fill=MADEIRA, width=7)
    for x in (158, 286, 410, 534, 662):  # montantes dos vidros
        d.line([x, 62 if x != 410 else 40, x, 436], fill=(122, 92, 62), width=3)
    d.arc([118, 66, 702, 470], start=180, end=360, fill=(122, 92, 62), width=3)
    d.text((410, 84), "ARA 766 · Experimentos de Infra", font=fonte(28, True),
           fill=TEXTO, anchor="mm")
    d.text((410, 116), "novo TTL de cache — latência média (ms), menor é melhor",
           font=fonte(15), fill=SUAVE, anchor="mm")
    d.text((410, 142), "efeito −18,2 ms (−10,0%) · p = 0,00019 · decisão: ADOTAR",
           font=fonte(16, True), fill=(47, 107, 60), anchor="mm")
    canteiro(d, 62, "A", "CONTROLE", "n=320 · média 182,4 ms", FOLHA_A, crescimento)
    canteiro(d, 438, "B", "TRATAMENTO", "n=310 · média 164,2 ms", FOLHA_B, crescimento)
    regador(d, 382, 392)
    return img


def main():
    os.makedirs(os.path.join(RAIZ, "assets"), exist_ok=True)
    cena().save(os.path.join(RAIZ, "assets", "print.png"))
    # 12 quadros: as mudinhas brotam e crescem até a altura do resultado
    quadros = [cena(0.12 + 0.88 * q / 11) for q in range(12)]
    quadros[0].save(os.path.join(RAIZ, "assets", "demo.gif"), save_all=True,
                    append_images=quadros[1:], duration=200, loop=0)
    print("print.png e demo.gif gerados")


if __name__ == "__main__":
    main()
