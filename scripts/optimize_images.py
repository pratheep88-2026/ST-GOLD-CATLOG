#!/usr/bin/env python3
"""Create high-quality, size-limited WebP copies of catalogue photographs."""

import argparse
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageCms, ImageOps


IMAGE_EXTENSIONS = {".avif", ".bmp", ".gif", ".jpeg", ".jpg", ".png", ".tif", ".tiff", ".webp"}


def optimize_image(source: Path, destination: Path, quality: int, max_dimension: int) -> tuple[int, int]:
    with Image.open(source) as original:
        original.load()
        image = ImageOps.exif_transpose(original)
        image.thumbnail((max_dimension, max_dimension), Image.Resampling.LANCZOS)

        has_alpha = "A" in image.getbands() or "transparency" in image.info
        icc_profile = image.info.get("icc_profile")
        output_icc_profile = icc_profile

        if image.mode == "CMYK" and icc_profile:
            srgb_profile = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB"))
            image = ImageCms.profileToProfile(
                image,
                ImageCms.ImageCmsProfile(BytesIO(icc_profile)),
                srgb_profile,
                outputMode="RGB",
            )
            output_icc_profile = srgb_profile.tobytes()
        else:
            image = image.convert("RGBA" if has_alpha else "RGB")

        destination.parent.mkdir(parents=True, exist_ok=True)
        image.save(
            destination,
            "WEBP",
            quality=quality,
            method=6,
            icc_profile=output_icc_profile,
        )

    return image.width, image.height


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, default=Path("GOD JEWELL"), help="Original image root")
    parser.add_argument("--output", type=Path, default=Path("optimized"), help="Optimized image root")
    parser.add_argument("--quality", type=int, default=90, help="WebP quality (1-100, default: 90)")
    parser.add_argument("--max-dimension", type=int, default=1200, help="Maximum image edge in pixels (default: 1200)")
    args = parser.parse_args()

    asset_root = args.assets.resolve()
    output_root = args.output.resolve()
    if not asset_root.is_dir():
        parser.error(f"image root does not exist: {asset_root}")
    if not 1 <= args.quality <= 100:
        parser.error("quality must be between 1 and 100")
    if args.max_dimension < 1:
        parser.error("max-dimension must be positive")
    if asset_root == output_root or asset_root in output_root.parents or output_root in asset_root.parents:
        parser.error("image input and output roots must not overlap")

    sources = sorted(
        (path for path in asset_root.rglob("*") if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS),
        key=lambda path: path.relative_to(asset_root).as_posix().casefold(),
    )
    if not sources:
        parser.error(f"no supported images found under: {asset_root}")

    destinations = [output_root / source.relative_to(asset_root).with_suffix(".webp") for source in sources]
    if len(set(destinations)) != len(destinations):
        parser.error("multiple source images would produce the same WebP path")

    total_source_bytes = 0
    total_output_bytes = 0
    for source, destination in zip(sources, destinations):
        source_bytes = source.stat().st_size
        total_source_bytes += source_bytes
        width, height = optimize_image(source, destination, args.quality, args.max_dimension)
        output_bytes = destination.stat().st_size
        total_output_bytes += output_bytes
        print(
            f"{source.relative_to(asset_root)}: {source_bytes:,} -> "
            f"{destination.relative_to(output_root)}: {output_bytes:,} bytes "
            f"({width}x{height})"
        )

    print(
        f"Optimized {len(sources)} images: {total_source_bytes:,} -> "
        f"{total_output_bytes:,} bytes at quality {args.quality} "
        f"(maximum edge {args.max_dimension}px)"
    )


if __name__ == "__main__":
    main()
