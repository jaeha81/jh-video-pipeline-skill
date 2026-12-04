import os
import shutil
import subprocess
from server.db import DATA_DIR


def run(ctx, report):
    root = DATA_DIR / "projects" / str(ctx["id"]); root.mkdir(parents=True, exist_ok=True)
    if ctx["license_status"] != "allowed":
        report(100, "사용 허락 미확인: 원본을 내려받지 않음")
        return {"subtitle_lines": 0, "cuts": 0, "duration_s": 0, "captures": [], "skipped": "사용 허락 미확인 — 원본 0%, 나레이션+무료 소재로 진행"}
    if os.getenv("STUDIO_FAKE") == "1":
        report(100, "가짜 모드 완료")
        return {"subtitle_lines": 329, "cuts": 149, "duration_s": 901, "captures": []}
    ytdlp = shutil.which("yt-dlp")
    if not ytdlp: raise RuntimeError("yt-dlp를 찾을 수 없습니다.")
    report(10, "원본 다운로드")
    try:
        subprocess.run([ytdlp, "-f", "bestvideo[height<=720]+bestaudio/best[height<=720]", "--write-auto-subs", "--write-subs", "--sub-langs", "ko,en", "--sub-format", "vtt", "-o", str(root / "source.%(ext)s"), ctx["source_url"]], check=True, timeout=600, capture_output=True, text=True)
    except (subprocess.TimeoutExpired, subprocess.CalledProcessError) as exc: raise RuntimeError("원본 다운로드에 실패했습니다.") from exc
    source = root / "source.mp4"
    if not source.exists():
        found = next(root.glob("source.*"), None)
        if not found: raise RuntimeError("다운로드한 원본 파일을 찾을 수 없습니다.")
        found.rename(source)
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nk=1:nw=1", str(source)], check=True, capture_output=True, text=True, timeout=30).stdout
    report(100, "원본 완료")
    return {"subtitle_lines": sum(len(p.read_text(encoding="utf-8", errors="ignore").splitlines()) for p in root.glob("*.vtt")), "cuts": 0, "duration_s": float(out.strip()), "captures": []}
