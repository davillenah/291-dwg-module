"""Renders pages of a private PDF to PNG with ``pdftoppm`` (Poppler), for systems other than Windows.

Usage: python tools/render_pdf_pages.py <pdf> <output folder> <page> [<page> ...]
"""
import shutil
import subprocess
import sys
from pathlib import Path


def command(program, pdf, out, page, width=1400):
    return [program, "-png", "-singlefile", "-f", str(page), "-l", str(page), "-scale-to-x", str(width),
            "-scale-to-y", "-1", str(pdf), str(Path(out) / f"p{page:03d}")]


def main(arguments, run=subprocess.run, find=shutil.which):
    if len(arguments) < 3:
        print(__doc__)
        return 2
    program = find("pdftoppm")
    if program is None:
        print("pdftoppm was not found: install Poppler, or use tools/render_pdf_pages.ps1 on Windows")
        return 1
    pdf, out, *pages = arguments
    Path(out).mkdir(parents=True, exist_ok=True)
    for page in pages:
        run(command(program, pdf, out, int(page)), check=True)
    print(f"rendered {len(pages)} pages")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
