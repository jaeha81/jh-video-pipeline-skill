from __future__ import annotations

import json
import re
from pathlib import Path

from server.db import DATA_DIR


SENSITIVE = {
    "전화번호": r"(?:\+?82[- ]?)?01[016789][- ]?\d{3,4}[- ]?\d{4}",
    "이메일": r"[\w.+-]+@[\w.-]+\.\w+",
    "API 키": r"(?:sk-|AIza|ghp_|xox[baprs]-)[A-Za-z0-9_-]+|\b[A-Za-z_][A-Za-z0-9_]*_API_KEY\b",
    "내부 주소": r"localhost|127\.0\.0\.1|192\.168\.|:8790\b|trycloudflare|[A-Za-z]:[\\/]",
    "채널 ID": r"UC[A-Za-z0-9_-]{22}",
    "상품 번호": r"상품 번호\s*[:#]?\s*\d+",
}


def public_brief(text: str) -> str:
    return re.sub(r"(?ms)^## 공개 금지\b.*?(?=^## |\Z)", "", text)


def run(ctx, report):
    root = DATA_DIR / "projects" / str(ctx["id"])
    brief_path = root / "brief.md"
    if not brief_path.is_file():
        report(100, "시트 없음")
        return {"skipped": True}
    brief = public_brief(brief_path.read_text(encoding="utf-8"))
    allowed_numbers = {value.replace(",", "") for value in re.findall(r"\d[\d,]*", brief)}
    script = json.loads((root / "script.json").read_text(encoding="utf-8"))
    banned_path = DATA_DIR / "story_banned.txt"
    banned = [line.strip() for line in banned_path.read_text(encoding="utf-8").splitlines() if line.strip()] if banned_path.is_file() else []
    violations, number_count = [], 0
    for paragraph in script:
        text = "\n".join(str(paragraph.get(key, "")) for key in ("title", "text"))
        for value in re.findall(r"\d[\d,]*", text):
            clean = value.replace(",", "")
            if len(clean) > 1:
                number_count += 1
                if clean not in allowed_numbers:
                    violations.append(f"숫자 {value}")
        for name, pattern in SENSITIVE.items():
            if re.search(pattern, text, re.I):
                violations.append(name)
        if re.search(r"\$\s*\d|달러", text):
            # 채널 주인이 공개를 승인하기 전에는 금액 공개를 막는다.
            violations.append("금액")
        violations.extend(f"금지어 {word}" for word in banned if word in text)
    if violations:
        (root / "story_check.json").write_text(json.dumps(violations, ensure_ascii=False), encoding="utf-8")
        raise RuntimeError(f"스토리 검수 실패 {len(violations)}건: {', '.join(violations[:3])}")
    report(100, "스토리 검수 통과")
    return {"pass": True, "numbers": number_count}
