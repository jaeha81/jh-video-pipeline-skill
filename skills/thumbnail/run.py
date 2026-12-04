"""현장 수첩 썸네일 한 장을 jpg 로 저장한다."""

import re
from pathlib import Path

from PIL import Image

ICONS = ("memo", "toolbox", "terminal", "phone", "stack", "blueprint")
HERE = Path(__file__).resolve().parent
TEMPLATE = HERE / "template.html"
MAX_BYTES = 2 * 1024 * 1024
# 「A + B = $금액」 같은 수익 숫자는 실제 근거가 있을 때만 쓴다
MONEY = re.compile(r"[$₩]|\d\s*(원|만\s*원|억|달러|불|k\b)|/\s*(month|mo|월)", re.IGNORECASE)


def _validate(spec: dict) -> None:
    if not isinstance(spec, dict):
        raise TypeError("spec 은 글자 묶음(dict)이어야 합니다")
    missing = [key for key in ("top", "bottom", "icon", "episode") if key not in spec]
    if missing:
        raise ValueError("spec 에 없는 항목: " + ", ".join(missing))
    top, bottom, icon, episode = spec["top"], spec["bottom"], spec["icon"], spec["episode"]
    if not isinstance(top, str) or not isinstance(bottom, str):
        raise TypeError("윗줄과 아랫줄은 글자여야 합니다")
    if not top.strip() or not bottom.strip():
        raise ValueError("윗줄 또는 아랫줄이 비어 있습니다")
    if any(ch in top or ch in bottom for ch in "\r\n\t"):
        raise ValueError("글자는 한 줄만 넣을 수 있습니다")
    if not isinstance(icon, str) or icon not in ICONS:
        raise ValueError("아이콘은 " + ", ".join(ICONS) + " 중 하나여야 합니다")
    if isinstance(episode, bool) or not isinstance(episode, int) or episode < 1:
        raise ValueError("편 번호는 1 이상의 정수여야 합니다")
    if MONEY.search(top + " " + bottom) and not str(spec.get("revenue_evidence") or "").strip():
        raise ValueError("썸네일에 금액이 있는데 수익 근거(revenue_evidence)가 없습니다 — 없는 숫자는 쓰지 않습니다")


def render_thumbnail(spec: dict, out: Path) -> None:
    """글자를 넣어 1280x720 jpg(품질 90, 2MB 미만)로 저장한다."""
    _validate(spec)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)

    from playwright.sync_api import sync_playwright

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="msedge")
        try:
            page = browser.new_page(viewport={"width": 1280, "height": 720}, device_scale_factor=1)
            page.goto(TEMPLATE.as_uri(), wait_until="load")
            page.evaluate("() => document.fonts.ready")
            try:
                layout = page.evaluate("(spec) => window.fill(spec)", spec)
            except Exception as exc:
                text = str(exc)
                if "글자가 칸을 넘습니다" in text:
                    line = text.splitlines()[0]
                    if "Error: " in line:
                        line = line.split("Error: ", 1)[1]
                    raise RuntimeError(line) from None
                raise
            page.locator("#stage").screenshot(path=str(out), type="jpeg", quality=90)
        finally:
            browser.close()

    render_thumbnail.last_layout = layout
    size = out.stat().st_size
    with Image.open(out) as image:
        width, height = image.size
        kind = image.format
    if kind != "JPEG" or (width, height) != (1280, 720) or size >= MAX_BYTES:
        out.unlink(missing_ok=True)
        raise RuntimeError(f"저장 결과가 조건과 다릅니다. 형식 {kind}, 크기 {width}x{height}, 용량 {size}바이트")
