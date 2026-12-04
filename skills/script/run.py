import json, os, shutil, subprocess, tempfile
import re
from pathlib import Path
from server.db import DATA_DIR

# 구독 CLI 를 「대본 작가」로만 쓴다: 프로젝트·사용자 설정을 싣지 않도록 빈 폴더에서, 설정·도구 없이 돌린다
WORKDIR = Path(tempfile.gettempdir()) / "studio_claude"
WORKDIR.mkdir(exist_ok=True)
ISOLATED = ["-p", "--output-format", "text", "--setting-sources", "", "--no-session-persistence", "--disable-slash-commands",
            "--strict-mcp-config", "--tools", "", "--system-prompt", "너는 유튜브 롱폼 나레이션 대본 작가다. 요청한 JSON 만 출력한다."]

STYLE = ("설명서가 아니라 끝까지 보게 만드는 이야기로 써라. 친한 친구가 신나서 얘기해 주는 구어체 존댓말로 쓴다. "
         "「안녕하세요」 같은 인사와 「이번 영상에서는」 「알아보겠습니다」 「다음으로」 같은 강의 말투를 쓰지 않는다. "
         "첫 두 문장은 시청자의 고민이나 뜻밖의 장면으로 바로 시작해 궁금증을 만든다. "
         "영상 전체에 주인공 한 명의 상황을 깔고 시도 → 막힘 → 해결로 흘러가게 한다. 주인공은 시청자이거나 「이런 사람이 있다고 해 봅시다」로 밝힌 가상 인물이다. 실제 사례처럼 꾸미지 않는다. "
         "문단은 정의가 아니라 장면·실수·비유로 시작한다. 정보는 그 장면을 풀어 주는 답으로 나온다. "
         "문단 끝은 다음 문단이 궁금해지는 말로 맺는다. 짧은 문장을 섞고, 시청자에게 묻고, 가벼운 농담을 영상 전체에 두세 번 넣는다.")


STORY_STYLE = ("화자 본인의 실제 이야기, 1인칭 구어체 존댓말로 쓴다. 임팩트와 위트를 우선하고 진중함은 줄이며 "
               "자기 실수는 웃음으로 쓴다. 시트의 「첫 한 방」으로 바로 시작하고 인사·강의 말투는 쓰지 않는다. "
               "시트의 구성(시작→시도→막힘→깨달음→떡밥) 순서와 장면표를 따른다. 시트에 없는 사실·숫자·인용을 추가하지 않고 "
               "가상 인물도 만들지 않는다. 「공개 금지」 항목은 쓰지 않는다. 「다음 편 떡밥」으로 끝낸다. "
               "🟡 사실은 단정하지 말고 「기억으론」 정도로 말한다.")


def narration_seconds(paragraphs):
    return sum(len("".join(c for c in p["text"] if not c.isspace() and c not in ".,!?")) for p in paragraphs) / 5.1


def unsourced(paragraphs):
    """Return factual-looking paragraphs whose claims lack a source."""
    issues = []
    for index, paragraph in enumerate(paragraphs, 1):
        text = paragraph.get("text", "")
        # Episode labels such as "1편" are structure, not factual claims.
        has_number = bool(re.search(r"(?<!\d)\d+(?!\d|\s*편)", text))
        has_quote = bool(re.search(r'["“”‘’「」]', text))
        if not (has_number or has_quote):
            continue
        claims = paragraph.get("claims", [])
        if not claims:
            issues.append(f"문단 {paragraph.get('n', index)}: 출처 없는 숫자 또는 인용")
        elif any(not str(claim.get("source", "")).strip() for claim in claims):
            issues.append(f"문단 {paragraph.get('n', index)}: 비어 있는 출처")
    return issues


def claim_issues(paragraphs, is_story):
    return [] if is_story else unsourced(paragraphs)

def run(ctx, report):
    root = DATA_DIR / "projects" / str(ctx["id"]); root.mkdir(parents=True, exist_ok=True)
    brief = root / "brief.md"
    original = min(float(ctx["steps"][0]["result"].get("duration_s", 0)) * .3, 270) if ctx["license_status"] == "allowed" else 0
    if os.getenv("STUDIO_FAKE") == "1":
        text = "외국인의 시선으로 한국 편의점 문화와 일상을 자세히 살펴봅니다. " * 60
        paragraphs = [{"n":n,"tag":"오프닝" if n == 1 else "이야기","title":f"{ctx['title']} {n}","text":text,"queries":["Korean convenience store","Korea street food"],"claims":[]} for n in range(1,9)]
    else:
        cli = shutil.which("claude") or shutil.which("claude.cmd")
        if not cli: raise RuntimeError("claude CLI를 찾을 수 없습니다.")
        paragraphs = None
        issues = []
        is_story = brief.is_file()
        for attempt in range(3):
            report(15 + attempt * 25, f"대본 요청 {attempt + 1}/3")
            style = STORY_STYLE if is_story else STYLE  # STYLE 의 가상 인물 지시가 서사 규칙과 부딪혀 둘을 섞지 않는다
            prompt = f"유튜브 롱폼 나레이션 대본을 써라. 주제: {ctx['title']}. {style} 문단 8~10개, 문단마다 450~550자(전체 4,000자 이상, 8분 넘게). 첫 문단 tag 는 오프닝, 마지막은 마무리. 사실이 불확실한 숫자·인용은 지어내지 말 것. 숫자·퍼센트·연도·누가 말했다는 인용이 있는 문단은 claims 에 그 문장 일부와 출처를 넣고, 그런 내용이 없는 문단은 빈 목록을 넣는다. claims.source 는 기관·날짜 또는 주소다. 문단마다 그 장면에 맞는 무료 스톡 영상 검색어를 영어 2~4개(짧은 명사구). 설명 없이 JSON만 출력: {{\"paragraphs\":[{{\"n\":1,\"tag\":\"오프닝\",\"title\":\"...\",\"text\":\"...\",\"queries\":[\"...\"],\"claims\":[{{\"text\":\"숫자·인용 문장 그대로 일부\",\"source\":\"기관·날짜 또는 주소\"}}]}}]}}" + (" 더 길게 작성하세요." if attempt else "")
            if is_story:
                prompt += "\n\n시리즈 편 시트:\n" + brief.read_text(encoding="utf-8")
            try:
                out = subprocess.run([cli, *ISOLATED], input=prompt, cwd=WORKDIR, capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=600,check=True).stdout
                paragraphs = json.loads(out[out.index("{"):out.rindex("}")+1])["paragraphs"]
                issues = claim_issues(paragraphs, is_story)
                if narration_seconds(paragraphs) + original >= 480 and not issues: break
            except (ValueError, json.JSONDecodeError, subprocess.SubprocessError) as exc:
                if attempt == 2: raise RuntimeError("Claude 대본 생성에 실패했습니다.") from exc
        if not paragraphs: raise RuntimeError("대본이 비어 있습니다.")
    if os.getenv("STUDIO_FAKE") == "1":
        issues = []
    narration, original = round(narration_seconds(paragraphs)), round(original)
    (root / "script.json").write_text(json.dumps(paragraphs,ensure_ascii=False),encoding="utf-8")
    report(100,"대본 길이 검수 완료")
    return {"est_total_s":narration+original,"narration_s":narration,"original_s":original,"min_s":480,"unsourced":issues,"pass":narration+original>=480 and not issues,"paragraphs":[{k:p[k] for k in ("n","tag","title")} for p in paragraphs]}
