"""
generate_icon.py — генерация иконки KitagawaUtilits v8.1.

Рисует иконку целиком средствами Pillow (без интернета и внешних картинок):
  * фон — скруглённый квадрат #0a0a12 с мягким фиолетовым неоновым
    свечением по краю (градиент #8b5cf6 -> #a855f7);
  * в центре — стилизованная катана по диагонали (светлое лезвие,
    тёмная рукоять, гарда);
  * вокруг лезвия — фиолетовая молния #a855f7 с неоновым свечением
    (отдельный слой + GaussianBlur);
  * в правом нижнем углу — маленький зелёный Android-робот #3ddc84,
    полупрозрачный.

Результат:
  * icon.png  — 1024x1024 (RGBA);
  * app.ico   — размеры 16, 24, 32, 48, 64, 128, 256.

Запуск:  python generate_icon.py
"""

from PIL import Image, ImageDraw, ImageFilter

SIZE = 1024
MARGIN = 46           # отступ тела иконки от края холста
RADIUS = 220          # радиус скругления квадрата

BG_COLOR = (10, 10, 18)          # #0a0a12
GRAD_TOP = (0x8B, 0x5C, 0xF6)    # #8b5cf6
GRAD_BOTTOM = (0xA8, 0x55, 0xF7)  # #a855f7
BOLT_COLOR = (0xA8, 0x55, 0xF7)   # #a855f7
BOLT_CORE = (0xE9, 0xDC, 0xFF)    # светлое ядро молнии
ANDROID_COLOR = (0x3D, 0xDC, 0x84)  # #3ddc84


def _lerp(a: int, b: int, t: float) -> int:
    return int(round(a + (b - a) * t))


def make_background() -> Image.Image:
    """Скруглённый квадрат с фиолетовым неоновым свечением по краю."""
    # Тело иконки.
    body = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    ImageDraw.Draw(body).rounded_rectangle(
        [MARGIN, MARGIN, SIZE - MARGIN, SIZE - MARGIN],
        radius=RADIUS, fill=BG_COLOR + (255,),
    )

    # Вертикальный градиент #8b5cf6 -> #a855f7.
    gradient = Image.new("RGBA", (SIZE, SIZE))
    gdraw = ImageDraw.Draw(gradient)
    for y in range(SIZE):
        t = y / (SIZE - 1)
        color = (
            _lerp(GRAD_TOP[0], GRAD_BOTTOM[0], t),
            _lerp(GRAD_TOP[1], GRAD_BOTTOM[1], t),
            _lerp(GRAD_TOP[2], GRAD_BOTTOM[2], t),
            255,
        )
        gdraw.line([(0, y), (SIZE, y)], fill=color)

    # Маска рамки (контур скруглённого квадрата).
    border_mask = Image.new("L", (SIZE, SIZE), 0)
    ImageDraw.Draw(border_mask).rounded_rectangle(
        [MARGIN, MARGIN, SIZE - MARGIN, SIZE - MARGIN],
        radius=RADIUS, outline=255, width=24,
    )

    transparent = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    border = Image.composite(gradient, transparent, border_mask)

    # Мягкое свечение: размытая утолщённая рамка, уходит за пределы квадрата.
    glow_mask = Image.new("L", (SIZE, SIZE), 0)
    ImageDraw.Draw(glow_mask).rounded_rectangle(
        [MARGIN, MARGIN, SIZE - MARGIN, SIZE - MARGIN],
        radius=RADIUS, outline=255, width=40,
    )
    glow = Image.composite(gradient, transparent, glow_mask)
    glow = glow.filter(ImageFilter.GaussianBlur(34))

    body = Image.alpha_composite(body, glow)
    body = Image.alpha_composite(body, border)
    return body


def make_katana() -> Image.Image:
    """Стилизованная катана, повёрнутая по диагонали."""
    w, h = 240, 660
    katana = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(katana)
    cx = w // 2

    # Лезвие (острие вверху).
    blade = [
        (cx, 8),
        (cx + 30, 74),
        (cx + 26, 372),
        (cx - 26, 372),
        (cx - 30, 74),
    ]
    d.polygon(blade, fill=(228, 228, 240, 255))
    # Светлый блик по левой грани.
    d.polygon(
        [(cx - 30, 74), (cx - 26, 372), (cx - 8, 372), (cx - 6, 74)],
        fill=(248, 248, 253, 255),
    )
    # Тень по правой грани.
    d.polygon(
        [(cx + 30, 74), (cx + 26, 372), (cx + 8, 372), (cx + 10, 74)],
        fill=(168, 168, 190, 255),
    )
    # Декоративная линия «хамон» вдоль лезвия.
    d.line([(cx - 20, 90), (cx - 16, 360)], fill=(196, 196, 214, 255), width=3)

    # Гарда (цуба).
    d.rounded_rectangle(
        [cx - 48, 372, cx + 48, 398], radius=12,
        fill=(30, 30, 42, 255), outline=(126, 126, 148, 255), width=3,
    )

    # Рукоять (цука).
    d.rounded_rectangle([cx - 19, 400, cx + 19, 566], radius=9, fill=(43, 35, 32, 255))
    for yy in range(404, 562, 24):
        d.line([(cx - 19, yy), (cx + 19, yy + 12)], fill=(63, 50, 44, 255), width=4)
        d.line([(cx + 19, yy), (cx - 19, yy + 12)], fill=(63, 50, 44, 255), width=4)

    # Навершие.
    d.rounded_rectangle(
        [cx - 21, 566, cx + 21, 588], radius=7,
        fill=(30, 30, 42, 255), outline=(110, 110, 130, 255), width=2,
    )

    # Поворот: острие уходит в верхний правый угол.
    return katana.rotate(45, expand=True, resample=Image.BICUBIC)


def make_lightning() -> tuple[Image.Image, Image.Image]:
    """Молния: (слой свечения, чёткий слой)."""
    glow_layer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    sharp_layer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))

    bolt = [
        (392, 232), (512, 232), (452, 372),
        (548, 372), (360, 592), (440, 412),
        (344, 412),
    ]
    ImageDraw.Draw(glow_layer).polygon(bolt, fill=BOLT_COLOR + (255,))
    ImageDraw.Draw(sharp_layer).polygon(bolt, fill=BOLT_COLOR + (255,))

    # Неоновое свечение вокруг молнии.
    glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(26))
    # Ещё один, более широкий ореол.
    halo = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    ImageDraw.Draw(halo).polygon(bolt, fill=BOLT_COLOR + (140,))
    halo = halo.filter(ImageFilter.GaussianBlur(60))

    # Светлое ядро молнии.
    core = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    cdraw = ImageDraw.Draw(core)
    cx = sum(p[0] for p in bolt) / len(bolt)
    cy = sum(p[1] for p in bolt) / len(bolt)
    core_bolt = [
        (cx + (x - cx) * 0.55, cy + (y - cy) * 0.55) for x, y in bolt
    ]
    cdraw.polygon(core_bolt, fill=BOLT_CORE + (235,))

    combined = Image.alpha_composite(halo, glow_layer)
    combined = Image.alpha_composite(combined, sharp_layer)
    combined = Image.alpha_composite(combined, core)
    return combined, sharp_layer


def make_android(px: int = 190, alpha: int = 165) -> Image.Image:
    """Маленький зелёный Android-робот."""
    w = px
    h = int(px * 1.16)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    col = ANDROID_COLOR + (alpha,)
    dark = BG_COLOR + (alpha,)

    # Голова (полукруг).
    hw = int(w * 0.62)
    hh = int(h * 0.34)
    x0 = (w - hw) // 2
    y0 = int(h * 0.17)
    d.pieslice([x0, y0, x0 + hw, y0 + hh * 2], start=180, end=360, fill=col)

    # Глаза.
    er = max(2, hw // 11)
    for frac in (0.30, 0.70):
        ex = x0 + int(hw * frac)
        ey = y0 + int(hh * 0.95)
        d.ellipse([ex - er, ey - er, ex + er, ey + er], fill=dark)

    # Антенны.
    aw = max(2, hw // 20)
    d.line([(x0 + int(hw * 0.22), y0 + int(hh * 0.25)),
            (x0 + int(hw * 0.02), y0 - int(hh * 0.30))], fill=col, width=aw)
    d.line([(x0 + int(hw * 0.78), y0 + int(hh * 0.25)),
            (x0 + int(hw * 0.98), y0 - int(hh * 0.30))], fill=col, width=aw)

    # Корпус.
    by0 = y0 + hh
    bw = int(w * 0.62)
    bx0 = (w - bw) // 2
    bh = int(h * 0.34)
    d.rounded_rectangle([bx0, by0, bx0 + bw, by0 + bh],
                        radius=max(3, bw // 9), fill=col)

    # Руки.
    arm_w = max(3, bw // 8)
    d.rounded_rectangle([bx0 - arm_w, by0 + int(bh * 0.05), bx0,
                         by0 + int(bh * 0.80)], radius=arm_w // 2, fill=col)
    d.rounded_rectangle([bx0 + bw, by0 + int(bh * 0.05), bx0 + bw + arm_w,
                         by0 + int(bh * 0.80)], radius=arm_w // 2, fill=col)

    # Ноги.
    leg_w = max(3, bw // 7)
    leg_h = int(h * 0.13)
    for frac in (0.16, 0.62):
        lx = bx0 + int(bw * frac)
        d.rounded_rectangle([lx, by0 + bh, lx + leg_w, by0 + bh + leg_h],
                            radius=leg_w // 2, fill=col)
    return img


def build_icon() -> Image.Image:
    """Собирает итоговую иконку 1024x1024."""
    canvas = make_background()

    # Катана по центру.
    katana = make_katana()
    kx = (SIZE - katana.width) // 2
    ky = (SIZE - katana.height) // 2
    canvas.alpha_composite(katana, (kx, ky))

    # Молния поверх.
    lightning, _sharp = make_lightning()
    canvas.alpha_composite(lightning)

    # Android-робот в правом нижнем углу.
    android = make_android()
    ax = SIZE - MARGIN - android.width - 60
    ay = SIZE - MARGIN - android.height - 40
    canvas.alpha_composite(android, (ax, ay))
    return canvas


def main() -> None:
    icon = build_icon()

    icon.save("icon.png")

    sizes = [16, 24, 32, 48, 64, 128, 256]
    icon.save("app.ico", format="ICO", sizes=[(s, s) for s in sizes])

    print("OK: icon.png (1024x1024) и app.ico созданы.")
    print("Размеры .ico:", ", ".join(str(s) for s in sizes))


if __name__ == "__main__":
    main()
