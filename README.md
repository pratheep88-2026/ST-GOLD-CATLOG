# ST Gold Covering catalogue

A responsive, static product catalogue for ST Gold Covering. The original jewellery images and logo remain in their supplied folders and are never altered.

## Run locally

The original high-resolution photographs remain in `GOD JEWELL` on your computer and are excluded from the published Git history. The website uses optimized WebP copies in `optimized`.

Install the image-processing dependency, generate the optimized copies and catalogue, then start a local web server from the project folder:

```powershell
python -m pip install -r requirements.txt
python scripts\optimize_images.py
python scripts\generate_catalog.py
python -m http.server 8000
```

Open [http://localhost:8000](http://localhost:8000). The catalogue is static and can also be hosted on any static web host, including GitHub Pages under the repository path. Relative asset URLs keep the site working from that subdirectory.

## Automatic product import

The optimizer recursively converts supported photographs from `GOD JEWELL` to WebP at quality 90, limiting the longest edge to 1200 pixels (within the 1600-pixel maximum). It keeps the original aspect ratio and embedded color profile where possible, and writes each copy under the same category in `optimized`.

The catalogue generator scans the original folders for product metadata and verifies the corresponding optimized copy before writing `catalog.json`. Product IDs, titles, references, and categories remain tied to the original source names; only the image URLs point to optimized copies. UUID and generated-image filenames receive a category-based design name; descriptive filenames are retained as product titles.

To use different source, optimized image, or manifest locations:

```powershell
python scripts\optimize_images.py --assets "GOD JEWELL" --output optimized
python scripts\generate_catalog.py --assets "GOD JEWELL" --optimized-assets optimized --output catalog.json
```

No product pricing or stock information is inferred. Design enquiries open WhatsApp with a prefilled message; visitors can choose a conversation in WhatsApp.
