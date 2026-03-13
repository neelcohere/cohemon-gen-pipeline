from __future__ import annotations

import math
import textwrap
from functools import lru_cache
from io import BytesIO
from pathlib import Path

import cairosvg
from PIL import Image, ImageDraw, ImageFont

from cohemon_gen_pipeline.models import (
    COHEMON_TYPE_COLORS,
    CohemonCard,
    CohemonType,
)

CARD_WIDTH = 630
CARD_HEIGHT = 880
BORDER_RADIUS = 20
BORDER_WIDTH = 13

_WHITE = (255, 255, 255)
_BLACK = (20, 20, 20)
_DARK_GRAY = (50, 50, 50)
_BORDER_COLOR = (30, 30, 30)

_ASSETS_DIR = Path(__file__).parent / "assets"
_TYPE_ICONS_DIR = _ASSETS_DIR / "type_icons"


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = (
        [_ASSETS_DIR / "font-bold.ttf"] if bold else []
    ) + [
        _ASSETS_DIR / "font.ttf",
    ]
    for path in candidates:
        if path.exists():
            return ImageFont.truetype(str(path), size)
    try:
        return ImageFont.truetype("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf", size)
    except OSError:
        return ImageFont.load_default(size)


@lru_cache(maxsize=64)
def _load_type_icon(type_name: str, size: int) -> Image.Image | None:
    """Load an SVG type icon and rasterize it to the requested size."""
    svg_path = _TYPE_ICONS_DIR / f"{type_name.lower()}.svg"
    if not svg_path.exists():
        return None
    png_bytes = cairosvg.svg2png(
        url=str(svg_path),
        output_width=size,
        output_height=size,
    )
    return Image.open(BytesIO(png_bytes)).convert("RGBA")


def _darken(color: tuple[int, int, int], factor: float = 0.6) -> tuple[int, int, int]:
    return tuple(max(0, int(c * factor)) for c in color)  # type: ignore[return-value]


def _crop_to_fill(img: Image.Image, target_w: int, target_h: int) -> Image.Image:
    src_w, src_h = img.size
    target_ratio = target_w / target_h
    src_ratio = src_w / src_h

    if src_ratio > target_ratio:
        new_h = target_h
        new_w = int(src_w * (target_h / src_h))
    else:
        new_w = target_w
        new_h = int(src_h * (target_w / src_w))

    resized = img.resize((new_w, new_h), Image.LANCZOS)
    left = (new_w - target_w) // 2
    top = (new_h - target_h) // 2
    return resized.crop((left, top, left + target_w, top + target_h))


def _draw_text_outlined(
    draw: ImageDraw.ImageDraw,
    xy: tuple[int, int],
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int],
    stroke_width: int = 3,
    stroke_fill: tuple[int, int, int] = _WHITE,
) -> None:
    draw.text(
        xy, text, font=font, fill=fill,
        stroke_width=stroke_width, stroke_fill=stroke_fill,
    )


def _text_width(font: ImageFont.FreeTypeFont, text: str) -> int:
    bbox = font.getbbox(text)
    return bbox[2] - bbox[0]


def _draw_star(
    draw: ImageDraw.ImageDraw,
    cx: int,
    cy: int,
    outer_r: int,
    inner_r: int,
    fill: tuple[int, int, int],
    outline: tuple[int, int, int] | None = None,
) -> None:
    points: list[tuple[float, float]] = []
    for i in range(10):
        angle = math.radians(i * 36 - 90)
        r = outer_r if i % 2 == 0 else inner_r
        points.append((cx + r * math.cos(angle), cy + r * math.sin(angle)))
    draw.polygon(points, fill=fill, outline=outline)


def _paste_icon(
    img: Image.Image,
    icon: Image.Image,
    cx: int,
    cy: int,
) -> None:
    """Paste an icon centered at (cx, cy)."""
    x = cx - icon.width // 2
    y = cy - icon.height // 2
    img.paste(icon, (x, y), icon)


class CardRenderer:
    """Renders full-art Cohemon cards matching the reference card style."""

    def __init__(self) -> None:
        self._font_type_badge = _load_font(13, bold=True)
        self._font_name = _load_font(30, bold=True)
        self._font_hp_label = _load_font(16, bold=True)
        self._font_hp_number = _load_font(28, bold=True)
        self._font_dept = _load_font(26, bold=True)
        self._font_attack_desc = _load_font(18)
        self._font_bottom_label = _load_font(12)
        self._font_bottom_value = _load_font(14, bold=True)
        self._font_role = _load_font(12)

    def render(self, card: CohemonCard) -> Image.Image:
        type_color = COHEMON_TYPE_COLORS.get(card.cohemon_type, (176, 168, 144))
        art_w = CARD_WIDTH - BORDER_WIDTH * 2
        art_h = CARD_HEIGHT - BORDER_WIDTH * 2

        img = Image.new("RGBA", (CARD_WIDTH, CARD_HEIGHT), _BORDER_COLOR)

        if card.anime_image_path and card.anime_image_path.exists():
            art = Image.open(card.anime_image_path).convert("RGBA")
            art = _crop_to_fill(art, art_w, art_h)
        else:
            art = Image.new("RGBA", (art_w, art_h), (200, 200, 200, 255))

        mask = Image.new("L", (art_w, art_h), 0)
        mask_draw = ImageDraw.Draw(mask)
        r = BORDER_RADIUS - BORDER_WIDTH
        mask_draw.rounded_rectangle((0, 0, art_w - 1, art_h - 1), radius=max(r, 0), fill=255)
        art_canvas = Image.new("RGBA", (art_w, art_h), (0, 0, 0, 0))
        art_canvas.paste(art, (0, 0), mask)

        self._draw_bottom_gradient(art_canvas, art_w, art_h)

        img.paste(art_canvas, (BORDER_WIDTH, BORDER_WIDTH), art_canvas)

        draw = ImageDraw.Draw(img)

        draw.rounded_rectangle(
            (0, 0, CARD_WIDTH - 1, CARD_HEIGHT - 1),
            radius=BORDER_RADIUS,
            outline=_BORDER_COLOR,
            width=BORDER_WIDTH,
        )

        self._draw_header(img, draw, card, type_color)
        self._draw_bottom_info(img, draw, card, type_color)

        return img

    def render_to_bytes(self, card: CohemonCard) -> bytes:
        img = self.render(card)
        buf = BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue()

    def _draw_bottom_gradient(
        self, art: Image.Image, w: int, h: int
    ) -> None:
        gradient_h = int(h * 0.40)
        gradient = Image.new("RGBA", (w, gradient_h), (0, 0, 0, 0))
        grad_draw = ImageDraw.Draw(gradient)
        for y in range(gradient_h):
            alpha = int(210 * (y / gradient_h) ** 1.5)
            alpha = min(alpha, 220)
            grad_draw.line([(0, y), (w - 1, y)], fill=(0, 0, 0, alpha))
        art.paste(gradient, (0, h - gradient_h), gradient)

    def _draw_header(
        self,
        img: Image.Image,
        draw: ImageDraw.ImageDraw,
        card: CohemonCard,
        type_color: tuple[int, int, int],
    ) -> None:
        x_left = BORDER_WIDTH + 16
        row_cy = BORDER_WIDTH + 32

        name_text = card.employee.name
        name_bbox = self._font_name.getbbox(name_text)
        name_h = name_bbox[3] - name_bbox[1]

        badge_text = card.cohemon_type.value.upper()
        badge_bbox = self._font_type_badge.getbbox(badge_text)
        badge_w = badge_bbox[2] - badge_bbox[0] + 18
        badge_h = badge_bbox[3] - badge_bbox[1] + 10
        badge_y = row_cy - badge_h // 2
        draw.rounded_rectangle(
            (x_left, badge_y, x_left + badge_w, badge_y + badge_h),
            radius=badge_h // 2,
            fill=type_color,
            outline=_darken(type_color),
            width=1,
        )
        draw.text(
            (x_left + 9, badge_y + 3),
            badge_text,
            fill=_WHITE,
            font=self._font_type_badge,
        )

        name_x = x_left + badge_w + 10
        name_y = row_cy - name_h // 2
        _draw_text_outlined(
            draw, (name_x, name_y),
            name_text,
            self._font_name,
            fill=_BLACK,
            stroke_width=2,
            stroke_fill=_WHITE,
        )

        icon_size = 34
        type_icon = _load_type_icon(card.cohemon_type.value, icon_size)

        hp_number = str(card.hp)
        hp_num_bbox = self._font_hp_number.getbbox(hp_number)
        hp_num_w = hp_num_bbox[2] - hp_num_bbox[0]
        hp_num_h = hp_num_bbox[3] - hp_num_bbox[1]
        hp_label_bbox = self._font_hp_label.getbbox("HP")
        hp_label_w = hp_label_bbox[2] - hp_label_bbox[0]
        hp_label_h = hp_label_bbox[3] - hp_label_bbox[1]

        icon_cx = CARD_WIDTH - BORDER_WIDTH - 16 - icon_size // 2

        if type_icon:
            _paste_icon(img, type_icon, icon_cx, row_cy)
        else:
            draw.ellipse(
                (icon_cx - icon_size // 2, row_cy - icon_size // 2,
                 icon_cx + icon_size // 2, row_cy + icon_size // 2),
                fill=type_color,
                outline=_darken(type_color),
                width=2,
            )

        hp_num_x = icon_cx - icon_size // 2 - hp_num_w - 6
        hp_num_y = row_cy - hp_num_h // 2

        hp_baseline_y = hp_num_y + hp_num_h
        hp_label_y = hp_baseline_y - hp_label_h
        hp_label_x = hp_num_x - hp_label_w - 3

        _draw_text_outlined(
            draw, (hp_label_x, hp_label_y),
            "HP",
            self._font_hp_label,
            fill=_BLACK,
            stroke_width=2,
            stroke_fill=_WHITE,
        )
        _draw_text_outlined(
            draw, (hp_num_x, hp_num_y),
            hp_number,
            self._font_hp_number,
            fill=_BLACK,
            stroke_width=2,
            stroke_fill=_WHITE,
        )

    def _draw_bottom_info(
        self,
        img: Image.Image,
        draw: ImageDraw.ImageDraw,
        card: CohemonCard,
        type_color: tuple[int, int, int],
    ) -> None:
        x_left = BORDER_WIDTH + 20
        x_right = CARD_WIDTH - BORDER_WIDTH - 20
        content_w = x_right - x_left

        attack_line = card.attack.description
        wrapped = textwrap.wrap(attack_line, width=48)
        attack_line_h = 24
        attack_block_h = len(wrapped) * attack_line_h

        icon_size = 24
        stats_h = 38
        role_h = 20
        stars_h = 22
        name_h = 36
        energy_row_h = icon_size + 4
        separator_pad = 10
        bottom_pad = 16

        total_bottom = (
            energy_row_h + name_h + attack_block_h + separator_pad
            + stats_h + role_h + stars_h + bottom_pad
        )

        y_cursor = CARD_HEIGHT - BORDER_WIDTH - total_bottom

        energy_x = x_left
        for sym in card.attack.energy_symbols:
            icon = _load_type_icon(sym, icon_size)
            cy = y_cursor + icon_size // 2
            if icon:
                _paste_icon(img, icon, energy_x + icon_size // 2, cy)
            else:
                draw.ellipse(
                    (energy_x, y_cursor, energy_x + icon_size, y_cursor + icon_size),
                    fill=type_color,
                    outline=_darken(type_color),
                    width=2,
                )
            energy_x += icon_size + 4
        y_cursor += energy_row_h

        _draw_text_outlined(
            draw, (x_left, y_cursor - 2),
            card.attack.name,
            self._font_dept,
            fill=_WHITE,
            stroke_width=3,
            stroke_fill=_BLACK,
        )
        y_cursor += name_h

        for line in wrapped:
            _draw_text_outlined(
                draw, (x_left, y_cursor),
                line,
                self._font_attack_desc,
                fill=_WHITE,
                stroke_width=2,
                stroke_fill=_BLACK,
            )
            y_cursor += attack_line_h
        y_cursor += separator_pad

        draw.line(
            [(x_left, y_cursor), (x_right, y_cursor)],
            fill=(255, 255, 255, 120),
            width=1,
        )
        y_cursor += 8

        col_w = content_w // 3

        draw.text((x_left, y_cursor), "weakness", fill=(200, 200, 200), font=self._font_bottom_label)
        weakness_icon = _load_type_icon(card.cohemon_type.value, 14)
        if weakness_icon:
            _paste_icon(img, weakness_icon, x_left + 8, y_cursor + 24)
        draw.text((x_left + 20, y_cursor + 17), "x10", fill=_WHITE, font=self._font_bottom_value)

        mid_x = x_left + col_w
        draw.text((mid_x, y_cursor), "resistance", fill=(200, 200, 200), font=self._font_bottom_label)
        draw.text((mid_x, y_cursor + 17), "--", fill=_WHITE, font=self._font_bottom_value)

        ret_x = x_left + col_w * 2
        draw.text((ret_x, y_cursor), "retreat", fill=(200, 200, 200), font=self._font_bottom_label)
        retreat_cost = min(max(card.hp // 40, 1), 4)
        rx = ret_x
        for _ in range(retreat_cost):
            normal_icon = _load_type_icon("normal", 14)
            if normal_icon:
                _paste_icon(img, normal_icon, rx + 7, y_cursor + 25)
            else:
                _draw_star(draw, rx + 7, y_cursor + 25, outer_r=6, inner_r=3, fill=_WHITE)
            rx += 18

        y_cursor += stats_h

        role_team_parts = []
        if card.employee.role:
            role_team_parts.append(card.employee.role)
        if card.employee.team:
            role_team_parts.append(card.employee.team)
        if card.employee.department:
            role_team_parts.append(card.employee.department)
        role_team = " \u00b7 ".join(role_team_parts)
        _draw_text_outlined(
            draw, (x_left, y_cursor),
            role_team,
            self._font_role,
            fill=(220, 220, 220),
            stroke_width=1,
            stroke_fill=_BLACK,
        )

        emp_num = f"#{card.employee.employee_number:04d}"
        num_w = _text_width(self._font_role, emp_num)
        _draw_text_outlined(
            draw, (x_right - num_w, y_cursor),
            emp_num,
            self._font_role,
            fill=(220, 220, 220),
            stroke_width=1,
            stroke_fill=_BLACK,
        )
        y_cursor += role_h

        rarity = min(1 + card.hp // 30, 5)
        total_star_w = 5 * 18
        star_start_x = (CARD_WIDTH - total_star_w) // 2
        for i in range(5):
            sx = star_start_x + i * 18 + 7
            sy = y_cursor + 8
            if i < rarity:
                _draw_star(draw, sx, sy, outer_r=7, inner_r=3, fill=(255, 215, 0), outline=(180, 150, 0))
            else:
                _draw_star(draw, sx, sy, outer_r=7, inner_r=3, fill=(80, 80, 80), outline=(50, 50, 50))
