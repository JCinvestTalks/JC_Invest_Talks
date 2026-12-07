"""Institutional-style 1200x630 Facebook Post Card PNG generator for JC Invest Talks."""

from __future__ import annotations

import logging
import math
import tempfile
from pathlib import Path
from typing import Any

import requests

logger = logging.getLogger(__name__)

_FONT_CACHE_DIR = Path(tempfile.gettempdir()) / "jc_invest_talks_fonts"

_NOTO_REGULAR_URLS = (
    "https://raw.githubusercontent.com/notofonts/noto-cjk/main/Sans/OTF/TraditionalChineseHK/NotoSansCJKhk-Regular.otf",
    "https://cdn.jsdelivr.net/gh/notofonts/noto-cjk@main/Sans/OTF/TraditionalChineseHK/NotoSansCJKhk-Regular.otf",
)
_NOTO_BOLD_URLS = (
    "https://raw.githubusercontent.com/notofonts/noto-cjk/main/Sans/OTF/TraditionalChineseHK/NotoSansCJKhk-Bold.otf",
    "https://cdn.jsdelivr.net/gh/notofonts/noto-cjk@main/Sans/OTF/TraditionalChineseHK/NotoSansCJKhk-Bold.otf",
)

_MODE_LABELS_ZH: dict[str, str] = {
    "premarket_hk": "港股盤前必看 · HKT 08:30",
    "premarket_us": "美股盤前必看 · HKT 20:30",
    "weekly_article": "每週深度宏觀與買方筆記",
    "daily_focus_stocks": "全球 20 大焦點股每日速覽",
    "global_news_brief": "全球 20 條核心財經新聞解讀",
    "sunday_recap": "週日夜讀 · 全球市場覆盤報告",
}


def _resolve_cjk_font_path(*, bold: bool = False) -> str | None:
    """Find an installed CJK font (Windows/macOS/Linux) or download NotoSansCJKhk into temp cache."""
    win_candidates = (
        ["C:/Windows/Fonts/msjhbd.ttc", "C:/Windows/Fonts/msyhbd.ttc", "C:/Windows/Fonts/simhei.ttf"]
        if bold
        else ["C:/Windows/Fonts/msjh.ttc", "C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/mingliu.ttc"]
    )
    linux_candidates = (
        [
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
            "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
            "/usr/share/fonts/opentype/noto/NotoSansCJKtc-Bold.otf",
        ]
        if bold
        else [
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/opentype/noto/NotoSansCJKtc-Regular.otf",
        ]
    )
    for candidate in [*win_candidates, *linux_candidates]:
        if Path(candidate).exists():
            return candidate

    _FONT_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cached = _FONT_CACHE_DIR / ("NotoSansCJKhk-Bold.otf" if bold else "NotoSansCJKhk-Regular.otf")
    if cached.exists() and cached.stat().st_size > 1_000_000:
        return str(cached)

    urls = _NOTO_BOLD_URLS if bold else _NOTO_REGULAR_URLS
    for url in urls:
        try:
            resp = requests.get(url, timeout=20)
            if resp.status_code == 200 and len(resp.content) > 1_000_000:
                cached.write_bytes(resp.content)
                return str(cached)
        except Exception as exc:
            logger.warning("Font download fallback failed (%s): %s", url, exc)
    return None


def _load_font(size: int, *, bold: bool = False) -> Any:
    from PIL import ImageFont

    font_path = _resolve_cjk_font_path(bold=bold)
    if font_path:
        try:
            return ImageFont.truetype(font_path, size=size)
        except Exception as exc:
            logger.warning("Failed to load font %s: %s", font_path, exc)
    return ImageFont.load_default()


def _wrap_cjk_lines(draw: Any, text: str, font: Any, max_width: int, max_lines: int = 3) -> list[str]:
    """Character-aware line wrapper supporting mixed CJK + English tokens."""
    cleaned = " ".join(text.replace("\n", " ").split()).strip()
    if not cleaned:
        return []
    lines: list[str] = []
    cur = ""
    for ch in cleaned:
        test = cur + ch
        bbox = draw.textbbox((0, 0), test, font=font)
        if (bbox[2] - bbox[0]) <= max_width or not cur:
            cur = test
        else:
            lines.append(cur.strip())
            cur = ch
            if len(lines) >= max_lines:
                break
    if len(lines) < max_lines and cur.strip():
        lines.append(cur.strip())
    elif len(lines) == max_lines and cur.strip():
        last = lines[-1]
        lines[-1] = (last[:-1] + "…") if len(last) > 2 else last
    return lines


def generate_fb_card_png(
    *,
    output_path: Path,
    headline: str,
    mode: str,
    date_str: str,
    risk_indicator: dict[str, Any],
    market_snapshot: dict[str, Any],
) -> Path | None:
    """Render a 1200x630 (2x supersampled from 2400x1260) branded Facebook Post Card PNG."""
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        logger.warning("Pillow not installed; skipping FB card PNG generation.")
        return None

    scale = 2
    w, h = 1200 * scale, 630 * scale
    img = Image.new("RGBA", (w, h), (22, 16, 12, 255))
    draw = ImageDraw.Draw(img)

    # Subtle horizontal espresso gradient band + institutional research gridlines
    for x in range(0, w, 4):
        ratio = 1.0 - abs((x / w) - 0.5) * 2.0
        r = int(22 + 19 * ratio)
        g = int(16 + 13 * ratio)
        b = int(12 + 10 * ratio)
        draw.line([(x, 0), (x, h)], fill=(r, g, b, 255), width=4)

    grid_color = (212, 175, 106, 18)
    for gx in range(60 * scale, w, 56 * scale):
        draw.line([(gx, 0), (gx, h)], fill=grid_color, width=scale)
    for gy in range(48 * scale, h, 52 * scale):
        draw.line([(0, gy), (w, gy)], fill=grid_color, width=scale)

    # Outer gold frame
    pad = 34 * scale
    draw.rectangle([pad, pad, w - pad, h - pad], outline=(206, 166, 93, 145), width=2 * scale)
    draw.line([(pad + 24 * scale, 106 * scale), (w - pad - 24 * scale, 106 * scale)], fill=(206, 166, 93, 90), width=scale)
    draw.line([(pad + 24 * scale, h - 78 * scale), (w - pad - 24 * scale, h - 78 * scale)], fill=(206, 166, 93, 90), width=scale)

    font_brand = _load_font(28 * scale, bold=True)
    font_tag = _load_font(16 * scale, bold=True)
    font_headline = _load_font(32 * scale, bold=True)
    font_score = _load_font(62 * scale, bold=True)
    font_score_sub = _load_font(20 * scale, bold=True)
    font_zone = _load_font(18 * scale, bold=True)
    font_asset_name = _load_font(17 * scale, bold=False)
    font_asset_val = _load_font(24 * scale, bold=True)
    font_asset_chg = _load_font(17 * scale, bold=True)
    font_footer = _load_font(14 * scale, bold=False)

    # Header bar
    draw.text((62 * scale, 56 * scale), "JC 財策室  |  JC Invest Talks", font=font_brand, fill=(248, 242, 232, 255))
    mode_badge = f"{date_str}  ·  {_MODE_LABELS_ZH.get(mode, '宏觀與買方風控研究')}"
    mb_box = draw.textbbox((0, 0), mode_badge, font=font_tag)
    draw.text((w - 62 * scale - (mb_box[2] - mb_box[0]), 63 * scale), mode_badge, font=font_tag, fill=(214, 178, 112, 240))

    # Left Column Card: 0-100 Market Risk Semi-Circle Gauge
    left_box = [62 * scale, 132 * scale, 456 * scale, h - 102 * scale]
    draw.rounded_rectangle(left_box, radius=14 * scale, fill=(18, 13, 10, 215), outline=(206, 166, 93, 105), width=scale)

    lbl = "每日市場風險指標 (0–100)"
    lb = draw.textbbox((0, 0), lbl, font=font_asset_name)
    lx_center = (left_box[0] + left_box[2]) // 2
    draw.text((lx_center - (lb[2] - lb[0]) // 2, 156 * scale), lbl, font=font_asset_name, fill=(214, 178, 112, 235))

    # Draw Gauge Arc (180 deg -> 360 deg in Pillow angles: 180 is left, 270 is top, 360 is right)
    arc_r = 128 * scale
    arc_cy = 342 * scale
    arc_bbox = [lx_center - arc_r, arc_cy - arc_r, lx_center + arc_r, arc_cy + arc_r]
    arc_w = 22 * scale
    draw.arc(arc_bbox, start=180, end=243, fill=(52, 168, 116, 235), width=arc_w)   # 0-35 Green
    draw.arc(arc_bbox, start=245, end=297, fill=(217, 164, 65, 240), width=arc_w)   # 36-65 Gold/Amber
    draw.arc(arc_bbox, start=299, end=360, fill=(214, 87, 75, 235), width=arc_w)    # 66-100 Red

    score = max(0, min(100, int(risk_indicator.get("composite_score", 50))))
    zone = str(risk_indicator.get("zone", "YELLOW")).upper()
    zone_label = str(risk_indicator.get("zone_label_zh", "中性震盪（訊號分化區間）"))

    # Needle from center to score angle
    angle_rad = math.pi * (1.0 - score / 100.0)
    needle_len = 96 * scale
    nx = lx_center + int(math.cos(angle_rad) * needle_len)
    ny = arc_cy - int(math.sin(angle_rad) * needle_len)
    draw.line([(lx_center, arc_cy), (nx, ny)], fill=(248, 242, 232, 255), width=4 * scale)
    hub_r = 8 * scale
    draw.ellipse([lx_center - hub_r, arc_cy - hub_r, lx_center + hub_r, arc_cy + hub_r], fill=(214, 178, 112, 255))

    # Score text & Zone pill
    score_str = f"{score}"
    sb = draw.textbbox((0, 0), score_str, font=font_score)
    sub_b = draw.textbbox((0, 0), " / 100", font=font_score_sub)
    total_sw = (sb[2] - sb[0]) + (sub_b[2] - sub_b[0])
    sx = lx_center - total_sw // 2
    draw.text((sx, 362 * scale), score_str, font=font_score, fill=(248, 242, 232, 255))
    draw.text((sx + (sb[2] - sb[0]), 396 * scale), " / 100", font=font_score_sub, fill=(196, 178, 152, 230))

    zone_color = (
        (68, 189, 132, 255)
        if zone == "GREEN"
        else (228, 102, 88, 255)
        if zone == "RED"
        else (226, 178, 84, 255)
    )
    zb = draw.textbbox((0, 0), zone_label, font=font_zone)
    pill_w = (zb[2] - zb[0]) + 32 * scale
    pill_box = [lx_center - pill_w // 2, 452 * scale, lx_center + pill_w // 2, 492 * scale]
    draw.rounded_rectangle(pill_box, radius=18 * scale, fill=(38, 27, 20, 240), outline=zone_color, width=2 * scale)
    draw.text((lx_center - (zb[2] - zb[0]) // 2, 460 * scale), zone_label, font=font_zone, fill=zone_color)

    # Right Column: Headline + 4 Validated Cross-Asset Tiles
    rx_left = 488 * scale
    rx_right = w - 62 * scale
    max_hw = rx_right - rx_left

    draw.text((rx_left, 136 * scale), "BUY-SIDE RESEARCH SNAPSHOT · 買方研究焦點", font=font_tag, fill=(214, 178, 112, 225))
    wrapped_title = _wrap_cjk_lines(draw, headline, font_headline, max_hw, max_lines=3)
    ty = 172 * scale
    for line in wrapped_title:
        draw.text((rx_left, ty), line, font=font_headline, fill=(248, 242, 232, 255))
        ty += 44 * scale

    # Extract 4 key cross-assets from market_snapshot
    cross_list = market_snapshot.get("cross_asset") or []
    by_id = {str(item.get("id")): item for item in cross_list if isinstance(item, dict)}
    featured_specs = [
        ("sp500", "標普 500 指數"),
        ("hsi", "恒生指數"),
        ("us10y", "美國 10Y 債息"),
        ("gold", "現貨黃金"),
    ]
    tile_top_start = 324 * scale
    tile_gap_x = 18 * scale
    tile_gap_y = 16 * scale
    tile_w = (max_hw - tile_gap_x) // 2
    tile_h = 94 * scale

    for idx, (aid, label_zh) in enumerate(featured_specs):
        col = idx % 2
        row = idx // 2
        tx0 = rx_left + col * (tile_w + tile_gap_x)
        ty0 = tile_top_start + row * (tile_h + tile_gap_y)
        tx1 = tx0 + tile_w
        ty1 = ty0 + tile_h
        draw.rounded_rectangle([tx0, ty0, tx1, ty1], radius=10 * scale, fill=(18, 13, 10, 210), outline=(206, 166, 93, 85), width=scale)

        item = by_id.get(aid) or {}
        fmt = item.get("formatted") or {}
        close_str = str(fmt.get("close") or item.get("latest_close") or "—")
        daily_str = str(fmt.get("daily") or "—")
        chg_num = float(item.get("daily_chg_pct") or 0.0)
        chg_color = (76, 198, 138, 255) if chg_num > 0 else (232, 108, 96, 255) if chg_num < 0 else (200, 188, 170, 255)

        draw.text((tx0 + 18 * scale, ty0 + 14 * scale), label_zh, font=font_asset_name, fill=(198, 180, 155, 235))
        draw.text((tx0 + 18 * scale, ty0 + 44 * scale), close_str, font=font_asset_val, fill=(248, 242, 232, 255))
        cb = draw.textbbox((0, 0), daily_str, font=font_asset_chg)
        draw.text((tx1 - 18 * scale - (cb[2] - cb[0]), ty0 + 50 * scale), daily_str, font=font_asset_chg, fill=chg_color)

    # Footer bar
    draw.text(
        (62 * scale, h - 58 * scale),
        "jc-invest-talks-eight.vercel.app  ·  20 年買方視角 · 宏觀週期 × 量化風險指標 × 企業現金流",
        font=font_footer,
        fill=(214, 178, 112, 220),
    )
    disc_short = "一般財經教育與市場觀察 · 不構成投資建議（CE BXR415 個人名義營運）"
    db = draw.textbbox((0, 0), disc_short, font=font_footer)
    draw.text((w - 62 * scale - (db[2] - db[0]), h - 58 * scale), disc_short, font=font_footer, fill=(186, 170, 148, 210))

    final_img = img.convert("RGB").resize((1200, 630), resample=Image.Resampling.LANCZOS)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    final_img.save(output_path, format="PNG", optimize=True)
    return output_path
