"""롱폼 영상 검수: 편집본을 재고(정지 구간), 낱장 묶음 그림을 만들어 시각 판정자 2명(코덱스·클로드)에게 채점시킨다.
사용: python -X utf8 -m skills.video_qc.run <영상.mp4> --out <폴더>   → 결과 JSON, 불합격이면 종료코드 1
그록은 판정자에서 뺀다(자기 영상 편애). 로컬 모델도 쓰지 않는다."""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from server.db import DATA_DIR

STILL_DIFF = 1.0  # 프레임 평균 밝기차(0~255). 이보다 작으면 「화면이 안 변함」
MAX_STILL_S = 6.0  # 가장 긴 정지가 이 초를 넘으면 불합격
BOTTOM_CUT = 0.28  # 아래 28%는 자막 자리라 측정에서 뺀다
PASS_ITEM, PASS_AVG = 3, 3.5
TIMEOUT_S = 600
SCORES = ("design", "motion", "variety", "meaning", "polish", "scale", "benchmark")
MIN_SCALE = 0.8  # 내용이 차지하는 화면 폭의 중앙값이 이보다 작으면 불합격
INK_DIFF = 24  # 배경색과 이만큼 다르면 내용으로 본다
FONT = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / "arial.ttf"
BENCH_DIR = DATA_DIR / "motion_reference"

RUBRIC = (
    "You are a senior motion designer reviewing an explainer motion-graphics video for YouTube. "
    "About half of what you review is rejected, so do not be polite. "
    "The video is shown as images: sheet_01.png to sheet_08.png are the video in 8 equal parts, each a 6x4 grid of frames at 6 fps covering 4 seconds, "
    "read left to right and top to bottom; the yellow number in each frame is the second of the video. "
    "overview.png is the whole video, one frame every 8 seconds, with the same yellow labels.{bench} "
    "Automatic measurement: the picture does not change for {still:.0%} of the time; the longest still stretch is {longest} s, starting at {at} s; "
    "the content spans {width:.0%} of the frame width and {height:.0%} of its height (medians, subtitle zone excluded). "
    "Score each item from 1 (bad) to 5 (excellent): "
    "design (graphic design quality); "
    "motion (do elements keep moving across consecutive frames? a slide that appears and then stops scores 2 or lower); "
    "variety (is the picture varied, not monotonous, not predictable?); "
    "meaning (do the pictures convey the point? a row of text boxes scores 2 or lower); "
    "polish (overlaps, cut-offs, broken shapes, leftover fragments); "
    "scale (is the content big enough on a phone? cards and text should fill about 90% of the frame width with large type; small thin boxes floating in empty space score 2 or lower); "
    "benchmark (compared with the BENCHMARK images, if any; otherwise null). "
    "problems: a list of \"seconds: problem\" strings. "
    "Reply with JSON only: {{\"design\":n,\"motion\":n,\"variety\":n,\"meaning\":n,\"polish\":n,\"scale\":n,\"benchmark\":n_or_null,\"problems\":[\"s: problem\"]}}. "
    "Do not answer yes/no questions."
)
BENCH_NOTE = " bench_*.png files are BENCHMARK: contact sheets of a reference video that sets the quality bar."


def ffmpeg(args: list[str], cwd: Path) -> None:
    done = subprocess.run(["ffmpeg", "-v", "error", "-y", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if done.returncode:
        raise RuntimeError("ffmpeg 실패: " + done.stderr[-300:])


def duration_s(video: Path) -> float:
    done = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)], capture_output=True, text=True, check=True)
    return float(done.stdout.strip())


def measure(video: Path, build: Path) -> dict:
    """4fps 회색 저해상도로 자막 자리를 뺀 화면의 정지 구간을 잰다."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-vf", f"crop=iw:ih*{1 - BOTTOM_CUT:.2f}:0:0,fps=4,scale=160:72,format=gray", "-f", "rawvideo", "-"], capture_output=True, cwd=build)
    if raw.returncode:
        raise RuntimeError("측정 실패: " + raw.stderr.decode("utf-8", "replace")[-300:])
    frames = np.frombuffer(raw.stdout, np.uint8).reshape(-1, 72, 160).astype(np.int16)
    if len(frames) < 2:
        raise RuntimeError("측정할 프레임이 부족합니다")
    still = np.abs(np.diff(frames, axis=0)).mean(axis=(1, 2)) < STILL_DIFF  # 연속한 두 프레임이 같으면 True
    best, run_start = (0, 0), None
    for i, flag in enumerate(still):
        if flag and run_start is None:
            run_start = i
        elif not flag and run_start is not None:
            best = max(best, (i - run_start, run_start)); run_start = None
    if run_start is not None:
        best = max(best, (len(still) - run_start, run_start))
    pairs, first = best
    return {"still_ratio": round(float(still.mean()), 3), "longest_still_s": round(pairs / 4, 2), "longest_still_at_s": round(first / 4, 2)}


def content_box(frame: np.ndarray) -> tuple[float, float]:
    """배경(가장 많은 밝기)과 다른 내용이 차지하는 폭·높이 비율. 띄엄띄엄한 잡티는 세지 않는다."""
    background = np.bincount(frame.ravel(), minlength=256).argmax()
    ink = np.abs(frame.astype(np.int16) - int(background)) > INK_DIFF
    spans = []
    for hits, limit in ((ink.mean(axis=0), .02), (ink.mean(axis=1), .02)):
        found = np.flatnonzero(hits > limit)
        spans.append((found[-1] - found[0] + 1) / hits.size if found.size else 0.0)
    return spans[0], spans[1]


def measure_scale(video: Path, build: Path) -> dict:
    """1초에 1장씩 자막 자리를 뺀 화면에서 내용 크기를 잰다."""
    width, height = 320, 144
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-vf", f"crop=iw:ih*{1 - BOTTOM_CUT:.2f}:0:0,fps=1,scale={width}:{height},format=gray", "-f", "rawvideo", "-"], capture_output=True, cwd=build)
    if raw.returncode:
        raise RuntimeError("크기 측정 실패: " + raw.stderr.decode("utf-8", "replace")[-300:])
    frames = np.frombuffer(raw.stdout, np.uint8).reshape(-1, height, width)
    boxes = np.array([box for box in map(content_box, frames) if box[0]] or [(1.0, 1.0)])  # 한 색뿐인 화면은 크기를 잴 수 없어 뺀다
    return {"content_width": round(float(np.median(boxes[:, 0])), 3), "content_height": round(float(np.median(boxes[:, 1])), 3)}


def grid(video: Path, build: Path, name: str, seek: float, span: float | None, fps: str, width: int, cols: int, rows: int) -> None:
    """프레임을 격자 한 장으로 만든다. 각 칸 왼쪽 위에 영상 안의 초를 적는다."""
    label = f"drawtext=fontfile=font.ttf:text='%{{eif\\:t+{seek:.2f}\\:d}}s':x=4:y=4:fontsize=16:fontcolor=yellow:box=1:boxcolor=black@0.6"
    args = ["-ss", f"{seek:.2f}", "-i", str(video)] + (["-t", f"{span:.2f}"] if span else [])
    args += ["-vf", f"fps={fps},scale={width}:-2,{label},tile={cols}x{rows}", "-frames:v", "1", name]
    ffmpeg(args, build)


def sheets(video: Path, build: Path) -> list[str]:
    total = duration_s(video)
    names = []
    for k in range(8):
        name = f"sheet_{k + 1:02d}.png"
        grid(video, build, name, seek=total * k / 8, span=4, fps="6", width=320, cols=6, rows=4)
        names.append(name)
    overview_rows = -(-(int(total // 8) + 1) // 6)  # 8초 간격 프레임을 6칸 줄로 담는다
    grid(video, build, "overview.png", seek=0, span=None, fps="1/8", width=240, cols=6, rows=overview_rows)
    return names + ["overview.png"]


def read_answer(text: str) -> dict:
    """답 글에서 마지막으로 제대로 읽히는 채점표를 쓴다. 지시문의 예시 줄은 숫자가 아니라 건너뛴다."""
    for found in reversed(re.findall(r"\{[^{}]*\"design\"[^{}]*\}", text, re.S)):
        try:
            answer = json.loads(found)
        except ValueError:
            continue
        if all(isinstance(answer.get(k), (int, float)) and 1 <= answer[k] <= 5 for k in SCORES[:-1]) and "problems" in answer:
            bench = answer.get("benchmark")
            if bench is None or (isinstance(bench, (int, float)) and 1 <= bench <= 5):
                return answer
    raise ValueError("답을 못 읽음: " + text[-200:])


def codex_judge(prompt: str, images: list[Path], work: Path) -> str:
    # 격리 실행: 이전 대화 주입 차단, 빈 폴더, 읽기 전용
    args = [shutil.which("codex") or "codex", "exec", "--ephemeral", "--ignore-user-config", "--skip-git-repo-check", "-s", "read-only", "-C", str(work)]
    for image in images:
        args += ["-i", str(image)]
    done = subprocess.run(args + ["--", prompt], stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=TIMEOUT_S)
    if done.returncode:
        raise RuntimeError(f"코덱스 종료코드 {done.returncode}")
    return done.stdout


def claude_judge(prompt: str, images: list[Path], work: Path) -> str:
    # --restricted: 사용자·프로젝트 설정(훅 포함)을 끄고 파일 읽기를 작업 폴더로 가둔다. 세션 기록·MCP·슬래시 명령도 끈다
    args = [shutil.which("claude") or "claude", "-p", "--restricted", "--tools", "Read", "--allowedTools", "Read",
            "--permission-mode", "dontAsk", "--add-dir", str(work), "--no-session-persistence", "--disable-slash-commands", "--strict-mcp-config"]
    done = subprocess.run(args, input=prompt, cwd=work, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=TIMEOUT_S)
    if done.returncode:
        raise RuntimeError(f"클로드 종료코드 {done.returncode}")
    return done.stdout


def judge(name: str, call, prompt: str, images: list[Path], work: Path) -> dict:
    try:
        answer = read_answer(call(prompt, images, work))
    except Exception as exc:  # 판정자 실패는 조용히 넘기지 않고 불합격으로 남긴다
        return {"judge": name, "answered": False, "pass": False, "scores": None, "problems": [], "error": str(exc)[:300]}
    scores = {k: answer.get(k) for k in SCORES}
    values = [v for v in scores.values() if v is not None]
    passed = min(values) >= PASS_ITEM and sum(values) / len(values) >= PASS_AVG
    return {"judge": name, "answered": True, "pass": passed, "scores": scores, "problems": [str(p) for p in answer["problems"]], "error": None}


def check(video: Path, out: Path, bench_dir: Path = BENCH_DIR) -> dict:
    build = Path(tempfile.mkdtemp(prefix="videoqc_build_"))
    work = Path(tempfile.mkdtemp(prefix="videoqc_judge_"))
    try:
        shutil.copyfile(FONT, build / "font.ttf")
        measured = {**measure(video, build), **measure_scale(video, build)}
        names = sheets(video, build)
        bench = sorted(bench_dir.glob("*.png")) if bench_dir.is_dir() else []
        for source in [build / n for n in names]:
            shutil.copyfile(source, work / source.name)
        bench_names = []
        for n, source in enumerate(bench, 1):
            shutil.copyfile(source, work / f"bench_{n:02d}.png"); bench_names.append(f"bench_{n:02d}.png")
        prompt = RUBRIC.format(bench=BENCH_NOTE if bench else "", still=measured["still_ratio"], longest=measured["longest_still_s"], at=measured["longest_still_at_s"], width=measured["content_width"], height=measured["content_height"])
        images = [work / n for n in names + bench_names]
        judges = [("codex", codex_judge), ("claude", claude_judge)]
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda item: judge(item[0], item[1], prompt, images, work), judges))
    finally:
        shutil.rmtree(build, ignore_errors=True)
        shutil.rmtree(work, ignore_errors=True)

    still_bad = measured["longest_still_s"] > MAX_STILL_S
    small = measured["content_width"] < MIN_SCALE
    issues = [p for r in results for p in r["problems"]]
    if small:
        issues.append(f"내용이 화면 폭의 {measured['content_width']:.0%} 뿐이라 작음")
    if still_bad:
        issues.append(f"{measured['longest_still_s']}초 동안 화면 정지 (시작 {measured['longest_still_at_s']}초)")
    for r in results:
        if not r["answered"]:
            issues.append(f"{r['judge']} 판정 실패: {r['error']}")
        elif not r["pass"]:
            low = [f"{k} {v}" for k, v in r["scores"].items() if v is not None and v < PASS_ITEM]
            issues.append(f"{r['judge']} 점수 미달" + (f": {', '.join(low)}" if low else " (평균 미달)"))
    passed = not still_bad and not small and all(r["pass"] for r in results)
    result = {
        "pass": passed,
        "video": video.name,
        "checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "measure": measured,
        "benchmark_missing": not bench,
        "judges": results,
        "message": "" if passed else "영상 검수 불합격: " + "; ".join(issues[:3]),
    }
    out.mkdir(parents=True, exist_ok=True)
    (out / "video_qc.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result


def run(ctx, report):
    if os.getenv("STUDIO_FAKE") == "1":
        report(100, "가짜 모드라 영상 검수를 건너뜀")
        return {"skipped": True}
    root = DATA_DIR / "projects" / str(ctx["id"])
    video = root / "final.mp4"
    if not video.is_file():
        raise RuntimeError("영상 검수 실패: final.mp4 가 없습니다")
    report(10, "측정과 낱장 묶음 만드는 중")
    result = check(video, root)
    if not result["pass"]:
        raise RuntimeError(result["message"])
    report(100, "영상 검수 통과")
    return {"pass": True, "benchmark_missing": result["benchmark_missing"]}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="롱폼 영상 검수")
    parser.add_argument("video", type=Path)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args(argv)
    result = check(args.video.resolve(), (args.out or args.video.parent).resolve())
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
