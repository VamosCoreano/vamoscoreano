"""Zero-dependency headless Chrome/Edge PDF exporter with Playwright adapter hook."""

from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Final, Literal

BROWSER_CANDIDATES: Final[list[Path]] = [
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
]

_WHICH_CANDIDATES: Final[tuple[str, ...]] = (
    "chrome",
    "google-chrome",
    "msedge",
    "chromium",
)


def find_browser() -> Path:
    """Locate local Chrome/Edge executable for headless PDF generation."""
    for cand in BROWSER_CANDIDATES:
        if cand.is_file():
            return cand
    for name in _WHICH_CANDIDATES:
        found = shutil.which(name)
        if found:
            return Path(found)
    raise FileNotFoundError(
        "No se encontró un navegador Chromium local (Chrome o Edge) para generar el PDF."
    )


def render_pdf(
    html_path: Path,
    pdf_path: Path,
    *,
    engine: Literal["browser", "playwright"] = "browser",
    browser_exe: Path | None = None,
    timeout: int = 180,
) -> Path:
    """Render a standalone HTML workbook file to PDF using headless Chrome/Edge or Playwright."""
    src_html = Path(html_path).resolve()
    if not src_html.is_file():
        raise FileNotFoundError(f"Archivo HTML no encontrado: {src_html}")

    out_pdf = Path(pdf_path).resolve()
    out_pdf.parent.mkdir(parents=True, exist_ok=True)

    if engine == "browser":
        exe = browser_exe or find_browser()
        with tempfile.TemporaryDirectory(prefix="vc_wb_chrome_") as tmpdir:
            profile_dir = Path(tmpdir) / "profile"
            profile_dir.mkdir(parents=True, exist_ok=True)
            cmd = [
                str(exe),
                "--headless=new",
                "--disable-gpu",
                "--no-first-run",
                "--no-default-browser-check",
                "--no-pdf-header-footer",
                "--allow-file-access-from-files",
                "--run-all-compositor-stages-before-draw",
                "--virtual-time-budget=10000",
                f"--user-data-dir={profile_dir}",
                f"--print-to-pdf={out_pdf}",
                src_html.as_uri(),
            ]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
            if proc.returncode != 0 or not out_pdf.is_file() or out_pdf.stat().st_size == 0:
                raise RuntimeError(
                    f"Error al generar PDF con navegador (code={proc.returncode}): {proc.stderr.strip()}"
                )
        return out_pdf

    if engine == "playwright":
        try:
            from playwright.sync_api import sync_playwright  # type: ignore[import-not-found]
        except ImportError as exc:
            raise RuntimeError(
                "El motor 'playwright' requiere instalar el paquete 'playwright' y sus binarios."
            ) from exc

        with sync_playwright() as p:
            browser = p.chromium.launch()
            try:
                page = browser.new_page()
                page.goto(src_html.as_uri(), wait_until="networkidle", timeout=timeout * 1000)
                page.emulate_media(media="print")
                page.pdf(
                    path=str(out_pdf),
                    print_background=True,
                    prefer_css_page_size=True,
                )
            finally:
                browser.close()
        return out_pdf

    raise ValueError(f"Motor PDF no soportado: {engine!r}")


def count_pdf_pages(pdf_path: Path) -> int:
    """Count physical pages in a generated PDF via /Type /Page object markers."""
    raw = Path(pdf_path).read_bytes()
    return len(re.findall(rb"/Type\s*/Page(?!s)\b", raw))
