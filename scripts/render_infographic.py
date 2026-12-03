"""Render the aiNOW product-family infographic from the public data file."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont


PACKAGE_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA = PACKAGE_ROOT / "data" / "products.json"
DEFAULT_OUTPUT = PACKAGE_ROOT / "sample" / "ainow-product-guide.png"
DEFAULT_RECEIPT = PACKAGE_ROOT / ".verification" / "receipt.json"

WIDTH, HEIGHT = 1080, 1620
MARGIN_X = 72
CONTENT_WIDTH = WIDTH - (2 * MARGIN_X)
WHITE = "#FFFFFF"
TEXT = "#111827"
MUTED = "#4B5563"
BLUE = "#1D4ED8"
RULE = "#D7E3F4"


def fnv1a32(value: str) -> int:
    result = 0x811C9DC5
    for byte in value.encode("utf-8"):
        result ^= byte
        result = (result * 0x01000193) & 0xFFFFFFFF
    return result


def normalized_text(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def text_width(draw: ImageDraw.ImageDraw, value: str, typeface: ImageFont.FreeTypeFont) -> int:
    if not value:
        return 0
    return int(draw.textbbox((0, 0), value, font=typeface)[2])


def draw_rule(draw: ImageDraw.ImageDraw, x: int, y: int, width: int, color: str = RULE, thickness: int = 2) -> None:
    draw.rectangle((x, y, x + width, y + thickness - 1), fill=color)


def _font_candidates(bold: bool) -> list[Path | str]:
    names = ["arialbd.ttf", "Arial Bold.ttf"] if bold else ["arial.ttf", "Arial.ttf"]
    candidates: list[Path | str] = []
    windows_root = os.environ.get("WINDIR")
    if windows_root:
        candidates.extend(Path(windows_root) / "Fonts" / name for name in names)
    candidates.extend([
        Path("/usr/share/fonts/truetype/msttcorefonts") / ("Arial_Bold.ttf" if bold else "Arial.ttf"),
        Path("/usr/share/fonts/truetype/liberation2") / ("LiberationSans-Bold.ttf" if bold else "LiberationSans-Regular.ttf"),
        Path("/usr/share/fonts/truetype/dejavu") / ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"),
    ])
    candidates.extend(["Arial.ttf" if not bold else "Arial Bold.ttf", "DejaVuSans.ttf" if not bold else "DejaVuSans-Bold.ttf"])
    return candidates


def load_font(size: int, *, bold: bool = False, override: str | None = None) -> ImageFont.FreeTypeFont:
    candidates: list[Path | str] = [Path(override)] if override else _font_candidates(bold)
    errors: list[str] = []
    for candidate in candidates:
        try:
            return ImageFont.truetype(str(candidate), size=size)
        except (OSError, ValueError) as error:
            errors.append(f"{candidate}: {error}")
    raise RuntimeError("No usable Arial or DejaVu Sans font was found. Use --font/--font-bold. " + " | ".join(errors))


def wrap_rich(
    draw: ImageDraw.ImageDraw,
    tokens: list[tuple[str, str, ImageFont.FreeTypeFont]],
    max_width: int,
) -> list[list[tuple[str, str, ImageFont.FreeTypeFont]]]:
    lines: list[list[tuple[str, str, ImageFont.FreeTypeFont]]] = []
    current: list[tuple[str, str, ImageFont.FreeTypeFont]] = []
    current_width = 0
    for token, color, typeface in tokens:
        token_width = text_width(draw, token, typeface)
        if current and current_width + token_width > max_width:
            lines.append(current)
            current = []
            current_width = 0
        current.append((token, color, typeface))
        current_width += token_width
    if current:
        lines.append(current)
    return lines


def draw_rich_paragraph(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    label: str,
    description: str,
    body_font: ImageFont.FreeTypeFont,
    label_font: ImageFont.FreeTypeFont,
    star: bool,
    line_height: int,
    max_width: int,
) -> dict[str, Any]:
    tokens: list[tuple[str, str, ImageFont.FreeTypeFont]] = [(label, BLUE, label_font)]
    if star:
        tokens.append(("*", BLUE, label_font))
    tokens.append((" ", TEXT, body_font))
    words = description.split()
    for index, word in enumerate(words):
        tokens.append((word + (" " if index < len(words) - 1 else ""), TEXT, body_font))

    lines = wrap_rich(draw, tokens, max_width)
    for line_index, line in enumerate(lines):
        line_y = y + (line_index * line_height)
        cursor_x = x
        for token, color, typeface in line:
            draw.text((cursor_x, line_y), token, font=typeface, fill=color)
            token_width = text_width(draw, token, typeface)
            if color == BLUE and token.strip() and token != "*":
                underline_y = line_y + int(typeface.size * 0.96)
                draw.line((cursor_x, underline_y, cursor_x + token_width, underline_y), fill=BLUE, width=2)
            cursor_x += token_width
    bottom = y + (len(lines) * line_height)
    return {
        "label": label,
        "description": description,
        "star": star,
        "text": f"{label}{'*' if star else ''} {description}",
        "bounds": {"left": x, "top": y, "right": x + max_width, "bottom": bottom},
        "line_count": len(lines),
    }


def load_public_data(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    brand = data.get("brand")
    groups = data.get("groups")
    if not isinstance(brand, dict) or not isinstance(groups, list) or len(groups) != 5:
        raise ValueError("Data must contain one brand umbrella and five product groups")
    products = [product for group in groups for product in group.get("products", [])]
    if len(products) != 20:
        raise ValueError(f"Expected 20 grouped products, got {len(products)}")
    rows = [brand, *products]
    names = [row.get("name") for row in rows]
    urls = [row.get("url") for row in rows]
    if len(set(names)) != 21 or any(not isinstance(name, str) or not name for name in names):
        raise ValueError("Expected 21 unique public product/brand names")
    if len(set(urls)) != 21 or any(not isinstance(url, str) or not url.startswith("https://") for url in urls):
        raise ValueError("Expected 21 unique HTTPS first-party URLs")
    if not all(url.endswith(".ge/") for url in urls):
        raise ValueError("Only first-party aiNOW product URLs are allowed")
    for group in groups:
        if not isinstance(group.get("name"), str) or not group.get("name"):
            raise ValueError("Every group needs a public name")
        for product in group.get("products", []):
            if not all(isinstance(product.get(key), str) and product[key] for key in ("name", "url", "description")):
                raise ValueError("Every product needs a name, URL and public description")
    return data


def render(data: dict[str, Any], output_path: Path, font_path: str | None = None, bold_font_path: str | None = None) -> dict[str, Any]:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (WIDTH, HEIGHT), WHITE)
    draw = ImageDraw.Draw(image)
    title_font = load_font(64, bold=True, override=bold_font_path)
    subtitle_font = load_font(31, override=font_path)
    heading_font = load_font(34, bold=True, override=bold_font_path)
    body_font = load_font(28, override=font_path)
    label_font = load_font(28, bold=True, override=bold_font_path)
    note_font = load_font(23, override=font_path)
    footer_font = load_font(26, bold=True, override=bold_font_path)
    line_height = 35

    draw_rule(draw, MARGIN_X, 66, 190, BLUE, thickness=6)
    draw.text((MARGIN_X, 112), data["brand"]["title"], font=title_font, fill=TEXT)
    draw.text((MARGIN_X, 198), data["brand"]["subtitle"], font=subtitle_font, fill=MUTED)
    draw_rule(draw, MARGIN_X, 266, CONTENT_WIDTH, RULE, thickness=2)

    y = 300
    groups_manifest: list[dict[str, Any]] = []
    star_names = {"aiCALL", "aiBRAIN", "aiMUSIC"}
    for group_index, group in enumerate(data["groups"]):
        heading = group["name"]
        heading_top = y
        draw.text((MARGIN_X, y), heading, font=heading_font, fill=TEXT)
        heading_bottom = y + 38
        draw_rule(draw, MARGIN_X, heading_bottom + 5, CONTENT_WIDTH, RULE, thickness=2)
        y = heading_bottom + 14
        rendered_items: list[dict[str, Any]] = []
        for product in group["products"]:
            rendered = draw_rich_paragraph(
                draw, MARGIN_X, y, product["name"], product["description"], body_font, label_font,
                product["name"] in star_names, line_height, CONTENT_WIDTH,
            )
            rendered_items.append({**rendered, "url": product["url"], "qualification": product.get("qualification")})
            y = rendered["bounds"]["bottom"] + 5
        groups_manifest.append({
            "heading": heading,
            "heading_bounds": {"left": MARGIN_X, "top": heading_top, "right": WIDTH - MARGIN_X, "bottom": heading_bottom},
            "items": rendered_items,
        })
        if group_index < len(data["groups"]) - 1:
            y += 6

    notes_top = max(y + 10, 1390)
    if notes_top + 142 > HEIGHT - 36:
        raise ValueError(f"Layout overflow: notes_top={notes_top}")
    draw_rule(draw, MARGIN_X, notes_top, CONTENT_WIDTH, RULE, thickness=2)
    notes = data["notes"]
    note_bounds: list[dict[str, int]] = []
    note_y = notes_top + 18
    for note in notes:
        draw.text((MARGIN_X, note_y), note, font=note_font, fill=MUTED)
        height = note_font.getbbox(note)[3] - note_font.getbbox(note)[1]
        note_bounds.append({"left": MARGIN_X, "top": note_y, "right": WIDTH - MARGIN_X, "bottom": note_y + height})
        note_y += 30

    footer_text = data["brand"]["footer"]
    footer_y = HEIGHT - 62
    draw.text((MARGIN_X, footer_y), footer_text, font=footer_font, fill=BLUE)
    footer_width = text_width(draw, footer_text, footer_font)
    draw.line((MARGIN_X, footer_y + 30, MARGIN_X + footer_width, footer_y + 30), fill=BLUE, width=2)

    image.save(output_path, format="PNG", optimize=True, dpi=(96, 96))
    product_rows = [product for group in data["groups"] for product in group["products"]]
    bounds_ok = all(
        0 <= item["bounds"]["left"] <= item["bounds"]["right"] <= WIDTH
        and 0 <= item["bounds"]["top"] <= item["bounds"]["bottom"] <= HEIGHT
        for group in groups_manifest for item in group["items"]
    ) and all(bound["bottom"] <= HEIGHT for bound in note_bounds)
    return {
        "width": image.width,
        "height": image.height,
        "font_family": "Arial when available, otherwise DejaVu Sans",
        "body_px": body_font.size,
        "product_count": len(product_rows),
        "product_urls": [product["url"] for product in product_rows],
        "brand_url": data["brand"]["url"],
        "all_text_bounds_inside_canvas": bounds_ok,
        "shadows": 0,
        "embedded_images": 0,
        "output_sha256": hashlib.sha256(output_path.read_bytes()).hexdigest(),
        "groups": groups_manifest,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA, help="Relative or absolute public product JSON path")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="PNG output path")
    parser.add_argument("--receipt", type=Path, default=DEFAULT_RECEIPT, help="Optional local verification receipt path")
    parser.add_argument("--font", help="Optional regular font path; default searches Arial then DejaVu Sans")
    parser.add_argument("--font-bold", help="Optional bold font path; default searches Arial Bold then DejaVu Sans Bold")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    data_path = args.data.resolve()
    output_path = args.output.resolve()
    receipt_path = args.receipt.resolve() if args.receipt else None
    data = load_public_data(data_path)
    result = render(data, output_path, args.font, args.font_bold)
    receipt = {
        "status": "LOCAL_RENDER_VERIFIED",
        "data": str(data_path.relative_to(PACKAGE_ROOT)) if data_path.is_relative_to(PACKAGE_ROOT) else str(args.data),
        "output": str(output_path.relative_to(PACKAGE_ROOT)) if output_path.is_relative_to(PACKAGE_ROOT) else str(args.output),
        "canvas": {"width": result["width"], "height": result["height"]},
        "body_px": result["body_px"],
        "product_count": result["product_count"],
        "url_coverage_exact": result["product_count"] == 20 and len(set(result["product_urls"] + [result["brand_url"]])) == 21,
        "all_text_bounds_inside_canvas": result["all_text_bounds_inside_canvas"],
        "shadows": result["shadows"],
        "embedded_images": result["embedded_images"],
        "output_sha256": result["output_sha256"],
    }
    if receipt_path:
        receipt_path.parent.mkdir(parents=True, exist_ok=True)
        receipt_path.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(receipt, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
