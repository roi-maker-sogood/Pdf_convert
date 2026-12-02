"""
convert_to_pdf.py - turn files (or whole folders) into PDFs.

Usage:
    python convert_to_pdf.py file1.pptx photo.jpg notes.txt
    python convert_to_pdf.py "C:\\Users\\You\\Documents\\MyFolder"

Or drag files / a folder onto this script in File Explorer.

PDFs are saved next to the original file.

One-time setup (run in Command Prompt):
    pip install pillow reportlab
And install LibreOffice (free) from libreoffice.org for Word/PowerPoint/Excel files.
"""

import shutil
import subprocess
import sys
import textwrap
from pathlib import Path

IMAGE_EXT = {".jpg", ".jpeg", ".png", ".bmp", ".gif", ".tiff", ".webp"}
TEXT_EXT = {".txt", ".md", ".csv", ".log", ".json", ".xml"}
OFFICE_EXT = {".doc", ".docx", ".ppt", ".pptx", ".xls", ".xlsx",
              ".odt", ".odp", ".ods", ".rtf", ".html", ".htm"}


def find_soffice():
    path = shutil.which("soffice") or shutil.which("soffice.exe")
    if path:
        return path
    for p in (r"C:\Program Files\LibreOffice\program\soffice.exe",
              r"C:\Program Files (x86)\LibreOffice\program\soffice.exe"):
        if Path(p).exists():
            return p
    return None


def convert_image(src, dst):
    from PIL import Image
    img = Image.open(src)
    if img.mode in ("RGBA", "P", "LA"):
        img = img.convert("RGB")
    img.save(dst, "PDF", resolution=150.0)


def convert_text(src, dst):
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    c = canvas.Canvas(str(dst), pagesize=A4)
    width, height = A4
    margin, line_h = 50, 14
    y = height - margin
    c.setFont("Courier", 10)
    text = src.read_text(encoding="utf-8", errors="replace")
    for raw in text.splitlines() or [""]:
        for line in textwrap.wrap(raw, 90) or [""]:
            if y < margin:
                c.showPage()
                c.setFont("Courier", 10)
                y = height - margin
            c.drawString(margin, y, line)
            y -= line_h
    c.save()


def convert_office(src, dst):
    soffice = find_soffice()
    if not soffice:
        raise RuntimeError("LibreOffice not found. Install it from libreoffice.org")
    # Private profile dir so LibreOffice works on read-only/containers hosts
    profile = (dst.parent / "lo_profile").as_uri()
    subprocess.run([soffice, f"-env:UserInstallation={profile}",
                    "--headless", "--convert-to", "pdf",
                    "--outdir", str(dst.parent), str(src)],
                   check=True, capture_output=True, timeout=180)


def convert(src: Path):
    ext = src.suffix.lower()
    dst = src.with_suffix(".pdf")
    if ext == ".pdf":
        return "skipped (already a PDF)"
    if ext in IMAGE_EXT:
        convert_image(src, dst)
    elif ext in TEXT_EXT:
        convert_text(src, dst)
    elif ext in OFFICE_EXT:
        convert_office(src, dst)
    else:
        return f"skipped (can't convert {ext or 'this'} files)"
    return f"OK -> {dst.name}"


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        input("Press Enter to close...")
        return
    files = []
    for arg in sys.argv[1:]:
        p = Path(arg)
        if p.is_dir():
            files += [f for f in p.rglob("*") if f.is_file()]
        elif p.is_file():
            files.append(p)
        else:
            print(f"Not found: {arg}")
    for f in files:
        try:
            print(f"{f.name}: {convert(f)}")
        except Exception as e:
            print(f"{f.name}: FAILED ({e})")
    input("\nDone. Press Enter to close...")


if __name__ == "__main__":
    main()
