"""Fetch freely licensed food photos from Wikimedia Commons for CampusBite menu items.

Run with:
    python scripts/fetch_images.py
"""

import io
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from PIL import Image, ImageOps

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
IMG_DIR = os.path.join(BASE_DIR, "static", "img")
CREDITS_PATH = os.path.join(IMG_DIR, "CREDITS.md")
USER_AGENT = "CampusBiteSEPM/1.0 (https://github.com/example/campusbite)"

# Mapping of seeded dishes -> (filename, descriptive search query)
DISH_QUERIES = [
    ("Masala Dosa", "masala-dosa.jpg", "masala dosa"),
    ("Poha & Sev", "poha-sev.jpg", "poha indian breakfast"),
    ("Student Veg Thali", "student-veg-thali.jpg", "indian vegetarian thali"),
    ("Rajma Chawal Bowl", "rajma-chawal.jpg", "rajma chawal"),
    ("Samosa (2 pcs)", "samosa.jpg", "samosa with chutney"),
    ("Veg Grilled Sandwich", "veg-grilled-sandwich.jpg", "grilled vegetable sandwich"),
    ("Masala Chai", "masala-chai.jpg", "masala chai tea"),
    ("Cold Coffee", "cold-coffee.jpg", "iced coffee glass"),
]


def _strip_html(text: str) -> str:
    return re.sub(r"<[^>]+>", "", text or "").strip()


def _fetch_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _download_bytes(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read()


def _find_landscape_wikimedia_image(query: str) -> dict | None:
    params = urllib.parse.urlencode(
        {
            "action": "query",
            "generator": "search",
            "gsrnamespace": "6",
            "gsrsearch": query,
            "gsrlimit": "10",
            "prop": "imageinfo",
            "iiprop": "url|size|extmetadata|mime",
            "iiurlwidth": "1000",
            "format": "json",
        }
    )
    data = _fetch_json(f"https://commons.wikimedia.org/w/api.php?{params}")
    pages = (data.get("query") or {}).get("pages") or {}
    for page in sorted(pages.values(), key=lambda p: p.get("index", 999)):
        infos = page.get("imageinfo") or []
        if not infos:
            continue
        info = infos[0]
        mime = info.get("mime", "")
        width = info.get("width", 0)
        height = info.get("height", 0)
        if mime not in ("image/jpeg", "image/png", "image/webp"):
            continue
        if width < 400 or width < height:
            continue  # require landscape image
        meta = info.get("extmetadata") or {}
        title = _strip_html((meta.get("ObjectName") or {}).get("value")) or page.get("title", "").replace("File:", "")
        author = _strip_html((meta.get("Artist") or {}).get("value")) or "Wikimedia Commons contributor"
        license_name = _strip_html((meta.get("LicenseShortName") or {}).get("value")) or "CC / Free License"
        return {
            "download_url": info.get("thumburl") or info.get("url"),
            "source_url": info.get("descriptionurl") or info.get("url"),
            "title": title,
            "author": author,
            "license": license_name,
        }
    return None


def main() -> int:
    os.makedirs(IMG_DIR, exist_ok=True)
    credits_entries = []
    missing = []

    for dish_name, filename, query in DISH_QUERIES:
        dest_path = os.path.join(IMG_DIR, filename)
        if os.path.exists(dest_path):
            print(f"[SKIP] {dish_name} -> {filename} (already exists)")
            continue

        try:
            hit = _find_landscape_wikimedia_image(query)
            if not hit or not hit["download_url"]:
                raise RuntimeError("No suitable landscape image found")

            raw = _download_bytes(hit["download_url"])
            img = Image.open(io.BytesIO(raw)).convert("RGB")
            cropped = ImageOps.fit(img, (800, 600), method=Image.Resampling.LANCZOS)
            cropped.save(dest_path, format="JPEG", quality=88)

            credits_entries.append((dish_name, filename, hit))
            print(f"[OK]   {dish_name} -> static/img/{filename} ({hit['license']})")
        except Exception as exc:
            print(f"[FAIL] {dish_name} -> {filename} ({exc})")
            missing.append((dish_name, filename, query))

    if credits_entries:
        mode = "a" if os.path.exists(CREDITS_PATH) else "w"
        with open(CREDITS_PATH, mode, encoding="utf-8") as f:
            if mode == "w":
                f.write("# Image Credits (Wikimedia Commons)\n\n")
                f.write("| Dish | Filename | Photo Title | Author | Licence | Source |\n")
                f.write("|---|---|---|---|---|---|\n")
            for dish_name, filename, hit in credits_entries:
                title = hit["title"].replace("|", "-")
                author = hit["author"].replace("|", "-")[:60]
                f.write(
                    f"| {dish_name} | `{filename}` | {title} | {author} | {hit['license']} | {hit['source_url']} |\n"
                )
        print(f"\nSaved image credits to {CREDITS_PATH}")

    if missing:
        print("\nMissing files (add manually to static/img/):")
        for dish_name, filename, query in missing:
            print(f"  - {filename} ({dish_name}) -> suggested search: \"{query}\"")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
