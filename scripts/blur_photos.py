"""Makes the pre-blurred page backgrounds: frontend/public/photos/bg/<name>.jpg.

The app used a CSS blur on a full-screen photo, which the browser recomputed on every scroll frame.
Blurred once here, the photo is just drawn. Run again after replacing a photo:

    python scripts/blur_photos.py        (needs Pillow: pip install pillow)
"""

from pathlib import Path

from PIL import Image, ImageEnhance, ImageFilter

PHOTOS = Path(__file__).resolve().parents[1] / "frontend" / "public" / "photos"
WIDTH = 960


def main() -> None:
    out = PHOTOS / "bg"
    out.mkdir(exist_ok=True)
    for path in sorted(PHOTOS.glob("*.jpg")):
        image = Image.open(path).convert("RGB")
        image = image.resize((WIDTH, round(image.height * WIDTH / image.width)), Image.LANCZOS)
        image = ImageEnhance.Color(image.filter(ImageFilter.GaussianBlur(9))).enhance(1.15)
        image.save(out / path.name, quality=78, optimize=True, progressive=True)
        print(out / path.name)


if __name__ == "__main__":
    main()
