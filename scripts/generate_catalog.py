#!/usr/bin/env python3
"""Build a static catalogue manifest from the original jewellery photographs."""

import argparse
import json
import re
from pathlib import Path
from urllib.parse import quote


IMAGE_EXTENSIONS = {".avif", ".bmp", ".gif", ".jpeg", ".jpg", ".png", ".tif", ".tiff", ".webp"}
UUID_PATTERN = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.IGNORECASE)
GENERATED_PATTERN = re.compile(r"^Gemini_Generated_Image_.+$", re.IGNORECASE)


def has_valid_signature(path):
    """Reject extension-only matches and trivially truncated image files."""
    try:
        with path.open("rb") as image:
            header = image.read(32)
            image.seek(0, 2)
            size = image.tell()
    except OSError:
        return False

    if size < 12:
        return False

    suffix = path.suffix.lower()
    if suffix == ".png":
        return header.startswith(b"\x89PNG\r\n\x1a\n") and header[12:16] == b"IHDR"
    if suffix in {".jpg", ".jpeg"}:
        return header.startswith(b"\xff\xd8\xff")
    if suffix == ".webp":
        return header[:4] == b"RIFF" and header[8:12] == b"WEBP"
    if suffix == ".gif":
        return header[:6] in {b"GIF87a", b"GIF89a"}
    if suffix == ".bmp":
        return header[:2] == b"BM"
    if suffix in {".tif", ".tiff"}:
        return header[:4] in {b"II*\x00", b"MM\x00*"}
    if suffix == ".avif":
        return header[4:8] == b"ftyp" and (b"avif" in header[8:32] or b"avis" in header[8:32])
    return False


def readable_title(stem, category, sequence):
    if UUID_PATTERN.fullmatch(stem) or GENERATED_PATTERN.fullmatch(stem):
        return f"{category} Design {sequence:03d}"
    title = re.sub(r"\s*\(\d+\)$", "", stem)
    title = title.replace("_", " ").strip()
    title = re.sub(r"\s+", " ", title)
    return title


def discover_products(asset_root, optimized_root):
    products = []
    project_root = asset_root.parent
    categories = sorted(
        (folder for folder in asset_root.iterdir() if folder.is_dir()),
        key=lambda folder: folder.name.casefold(),
    )
    for category_folder in categories:
        sequence = 0
        image_paths = sorted(
            (path for path in category_folder.rglob("*") if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS),
            key=lambda path: path.relative_to(category_folder).as_posix().casefold(),
        )
        for path in image_paths:
            if not has_valid_signature(path):
                print(f"Skipping invalid image: {path.relative_to(asset_root.parent)}")
                continue
            sequence += 1
            optimized_path = optimized_root / path.relative_to(asset_root).with_suffix(".webp")
            if not optimized_path.is_file():
                raise FileNotFoundError(
                    f"Optimized image is missing: {optimized_path}. "
                    "Run scripts/optimize_images.py first."
                )
            if not has_valid_signature(optimized_path):
                raise ValueError(f"Optimized image is invalid: {optimized_path}")

            relative_path = optimized_path.relative_to(project_root).as_posix()
            product_id = path.relative_to(asset_root.parent).as_posix()
            reference = f"ST-{re.sub(r'[^A-Z0-9]+', '', category_folder.name.upper())[:5]}-{sequence:03d}"
            products.append(
                {
                    "id": product_id,
                    "category": category_folder.name,
                    "title": readable_title(path.stem, category_folder.name, sequence),
                    "reference": reference,
                    "image": quote(relative_path, safe="/"),
                }
            )
    return products


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, default=Path("GOD JEWELL"), help="Product image root (default: GOD JEWELL)")
    parser.add_argument("--optimized-assets", type=Path, default=Path("optimized"), help="Optimized image root (default: optimized)")
    parser.add_argument("--output", type=Path, default=Path("catalog.json"), help="Manifest output file (default: catalog.json)")
    args = parser.parse_args()

    asset_root = args.assets.resolve()
    optimized_root = args.optimized_assets.resolve()
    if not asset_root.is_dir():
        parser.error(f"image root does not exist: {asset_root}")

    products = discover_products(asset_root, optimized_root)
    if not products:
        parser.error(f"no valid product images found under: {asset_root}")

    counts = {}
    for product in products:
        counts[product["category"]] = counts.get(product["category"], 0) + 1

    manifest = {"productCount": len(products), "categories": counts, "products": products}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Generated {len(products)} products in {len(counts)} categories -> {args.output}")
    for category, total in counts.items():
        print(f"  {category}: {total}")


if __name__ == "__main__":
    main()
