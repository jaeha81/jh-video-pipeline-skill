import concurrent.futures, json, math, os, re, shutil, subprocess, tempfile, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path
from server.db import DATA_DIR

SCENE_S = 6
UA = {"User-Agent": "LongformStudio/0.2 (personal use; local PWA)"}


def credits_text(items):
    lines = ["영상·사진 출처 (무료 라이선스)"]
    for x in items:
        if x.get("kind") == "card":
            continue
        lines.append(f"- {x['source']} — {x['author']} ({x['page_url']})" + (f" [{x['license']}]" if x.get("license") else ""))
    return "\n".join(lines)


def env_key(name):
    key = os.environ.get(name)
    if not key and os.name == "nt":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as reg:
                key = winreg.QueryValueEx(reg, name)[0]
        except OSError:
            key = None
    return key


def pixabay_key():
    return env_key("PIXABAY_API_KEY")


def pexels_key():
    return env_key("PEXELS_API_KEY")


def footage_provider():
    return "Pexels" if pexels_key() else "Pixabay"


def get_json(url, tries=4, headers=None):
    for n in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={**UA, **(headers or {})}), timeout=30) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code != 429 or n == tries - 1:
                raise
            time.sleep(int(e.headers.get("Retry-After") or 0) or 5 * 2 ** n)


def download(url, path, tries=4):
    for n in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r, open(path, "wb") as f:
                while chunk := r.read(1 << 16):
                    f.write(chunk)
            return
        except urllib.error.HTTPError as e:
            if e.code != 429 or n == tries - 1:
                raise
            time.sleep(int(e.headers.get("Retry-After") or 0) or 5 * 2 ** n)


def best_video(videos):
    """1080p 이상 중 가장 작은 파일, 없으면 있는 것 중 가장 큰 파일. 720p 를 늘리면 흐려진다."""
    sizes = [videos[k] for k in ("tiny", "small", "medium", "large") if (videos.get(k) or {}).get("url")]
    return next((v for v in sizes if v.get("width", 0) >= 1920), sizes[-1] if sizes else None)


def pixabay_videos(key, query):
    data = get_json("https://pixabay.com/api/videos/?" + urllib.parse.urlencode({"key": key, "q": query, "per_page": 10, "safesearch": "true"}))
    for hit in data.get("hits", []):
        v = best_video(hit["videos"])
        if v:
            yield {"id": f"pv{hit['id']}", "url": v["url"], "ext": "mp4", "kind": "video", "source": "Pixabay", "author": hit.get("user", ""), "page_url": hit.get("pageURL", ""), "license": "Pixabay Content License", "tags": hit.get("tags", ""), "thumb": v.get("thumbnail") or (hit["videos"].get("small") or {}).get("thumbnail", "")}


def pixabay_photos(key, query):
    data = get_json("https://pixabay.com/api/?" + urllib.parse.urlencode({"key": key, "q": query, "per_page": 10, "image_type": "photo", "orientation": "horizontal", "safesearch": "true"}))
    for hit in data.get("hits", []):
        yield {"id": f"pp{hit['id']}", "url": hit["largeImageURL"], "ext": "jpg", "kind": "photo", "source": "Pixabay", "author": hit.get("user", ""), "page_url": hit.get("pageURL", ""), "license": "Pixabay Content License", "tags": hit.get("tags", ""), "thumb": hit.get("webformatURL", "")}


def pexels_videos(key, query):
    data = get_json("https://api.pexels.com/videos/search?" + urllib.parse.urlencode({"query": query, "per_page": 10, "orientation": "landscape"}), headers={"Authorization": key})
    for hit in data.get("videos", []):
        files = sorted((f for f in hit.get("video_files", []) if f.get("link") and f.get("file_type") == "video/mp4"), key=lambda f: f.get("width") or 0)
        v = next((f for f in files if (f.get("width") or 0) >= 1920), files[-1] if files else None)
        if v:
            yield {"id": f"xv{hit['id']}", "url": v["link"], "ext": "mp4", "kind": "video", "source": "Pexels", "author": (hit.get("user") or {}).get("name", ""), "page_url": hit.get("url", ""), "license": "Pexels License", "tags": hit.get("url", "").rstrip("/").rsplit("/", 1)[-1].replace("-", " "), "thumb": hit.get("image", "")}


def pexels_photos(key, query):
    data = get_json("https://api.pexels.com/v1/search?" + urllib.parse.urlencode({"query": query, "per_page": 10, "orientation": "landscape"}), headers={"Authorization": key})
    for hit in data.get("photos", []):
        src = hit.get("src") or {}
        if src.get("large2x") or src.get("original"):
            yield {"id": f"xp{hit['id']}", "url": src.get("large2x") or src["original"], "ext": "jpg", "kind": "photo", "source": "Pexels", "author": hit.get("photographer", ""), "page_url": hit.get("url", ""), "license": "Pexels License", "tags": hit.get("alt", ""), "thumb": src.get("medium", "")}


def wikimedia_photos(query):
    data = get_json("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({
        "action": "query", "format": "json", "generator": "search", "gsrnamespace": 6, "gsrlimit": 10,
        "gsrsearch": f"{query} filetype:bitmap", "prop": "imageinfo", "iiprop": "url|extmetadata|mime", "iiurlwidth": 1920}))
    for page in data.get("query", {}).get("pages", {}).values():
        info = (page.get("imageinfo") or [{}])[0]
        if info.get("mime") not in ("image/jpeg", "image/png"):
            continue
        meta = info.get("extmetadata", {})
        author = meta.get("Artist", {}).get("value", "")
        author = re.sub(r"<[^>]+>", "", author).strip() or "Wikimedia Commons contributor"
        thumb = (info.get("thumburl") or info["url"]).replace("/1920px-", "/480px-")
        yield {"id": f"wm{page['pageid']}", "url": info.get("thumburl") or info["url"], "ext": "jpg", "kind": "photo", "source": "Wikimedia Commons", "author": author, "page_url": info.get("descriptionurl", ""), "license": meta.get("LicenseShortName", {}).get("value", ""), "tags": page.get("title", ""), "thumb": thumb}


def candidates(key, query, pexels=None):
    if pexels:
        yield from pexels_videos(pexels, query)
        yield from pexels_photos(pexels, query)
    if key:
        yield from pixabay_videos(key, query)
        yield from pixabay_photos(key, query)
    yield from wikimedia_photos(query)


MODEL = "sonnet"  # 장면 설계·소재 판정은 이 정도면 충분하다. 좋은 모델은 대본에만 쓴다
STOP = {"the", "and", "with", "for", "from", "into", "people", "person", "scene", "view", "shot"}


def query_words(query):
    return [w for w in re.findall(r"[a-z]+", query.lower()) if len(w) >= 3 and w not in STOP]


def matches(cand, query):
    """결과 태그·제목에 검색어 낱말이 하나라도 있어야 쓴다 (엉뚱한 결과 거르기)."""
    text = (cand.get("tags") or "").lower()
    return any(w[:5] in text for w in query_words(query))


def pick_footage(queries, need, fetch, used):
    """검색어마다 몫을 나눠 고르고(첫 검색어로 다 채우지 않기), 태그가 안 맞는 결과는 버린다."""
    share = max(1, math.ceil(need / len(queries)))
    picked, pools = [], {}
    for limit in (share, need):
        for q in queries:
            if len(picked) >= need:
                break
            taken = sum(1 for pq, _ in picked if pq == q)
            try:
                pool = pools.setdefault(q, [c for c in fetch(q) if matches(c, q)])
            except OSError:
                pools[q] = pool = []
            for c in pool:
                if len(picked) >= need or taken >= limit:
                    break
                if c["id"] in used:
                    continue
                used.add(c["id"]); picked.append((q, c)); taken += 1
    return picked


def group_cues(cues, duration_s):
    """연속 문장을 최소 3초 장면으로 묶고, 긴 장면의 클립 수를 기록한다."""
    if not cues:
        return [{"start": 0.0, "end": float(duration_s), "text": "", "clips": max(1, math.ceil(float(duration_s) / 8))}]
    shots, pending = [], None
    for cue in cues:
        if pending is None:
            pending = {"start": float(cue["start"]), "end": float(cue["end"]), "text": cue.get("text", "")}
        else:
            pending["end"] = float(cue["end"]); pending["text"] += " " + cue.get("text", "")
        if pending["end"] - pending["start"] >= 3:
            pending["clips"] = max(1, math.ceil((pending["end"] - pending["start"]) / 8)); shots.append(pending); pending = None
    if pending:
        if shots:
            shots[-1]["end"] = pending["end"]; shots[-1]["text"] += " " + pending["text"]
            shots[-1]["clips"] = max(1, math.ceil((shots[-1]["end"] - shots[-1]["start"]) / 8))
        else:
            pending["clips"] = max(1, math.ceil((pending["end"] - pending["start"]) / 8)); shots.append(pending)
    return shots


def parse_json_object(text):
    match = re.search(r"\{.*\}", text, re.S)
    return json.loads(match.group(0)) if match else {}


def retry_queries(queries):
    """첫 판정에서 떨어진 장면: 한국 지명을 붙인 검색어를 먼저, 원래 검색어를 나중에."""
    local = [q if re.search(r"korea|seoul|busan", q, re.I) else f"Korea {q}" for q in queries]
    return list(dict.fromkeys(local + list(queries)))


def parse_answers(text):
    """판정 답을 {장면id: 번호} 로. {"s01_02":1} · [{"id":"s01_02","choice":1}] · {"s01_02":{"choice":1}} 모두 받는다."""
    match = re.search(r"[\[{].*[\]}]", text, re.S)
    try:
        data = json.loads(match.group(0)) if match else {}
    except json.JSONDecodeError:
        data = parse_json_object(text)
    if isinstance(data, dict) and "id" in data:
        data = [data]
    rows = data.items() if isinstance(data, dict) else [(x.get("id"), x) for x in data if isinstance(x, dict)]
    out = {}
    for key, value in rows:
        if isinstance(value, dict):
            value = next((value[k] for k in ("choice", "answer", "number", "pick", "index") if k in value), 0)
        try:
            out[str(key)] = int(value)
        except (TypeError, ValueError):
            out[str(key)] = 0
    return out


def choose_shot_candidates(shots, fetch, judge, used=None):
    """주입 가능한 검색/판정 경로. 0 판정은 다른 검색어로 한 번 재시도 후 카드가 된다."""
    used = used if used is not None else set(); result = []
    for shot in shots:
        selected = None; verdict = "card"
        for attempt in range(2):
            candidates_for_shot = []
            queries = shot.get("q", [])
            if attempt:
                queries = queries[1:] or queries
            try:
                for query in queries:
                    for cand in fetch(query):
                        if cand["id"] not in used and matches(cand, query):
                            candidates_for_shot.append(cand)
                            if len(candidates_for_shot) == 4: break
                    if len(candidates_for_shot) == 4: break
                answer = judge(shot, candidates_for_shot)
                index = int(answer) if str(answer).isdigit() else 0
            except Exception:
                index = 0
            if 1 <= index <= len(candidates_for_shot):
                selected = candidates_for_shot[index - 1]; used.add(selected["id"]); verdict = "pass" if not attempt else "retry_pass"; break
        if selected:
            result.append((shot, selected, verdict))
        else:
            result.append((shot, {"kind": "card", "text": shot.get("card", "핵심 내용"), "source": "자체 제작", "author": "", "page_url": "", "license": ""}, "card"))
    return result


def claude_shot_words(paragraphs, shots):
    cli = shutil.which("claude") or shutil.which("claude.cmd")
    if not cli:
        raise RuntimeError("claude CLI를 찾을 수 없습니다.")
    work = Path(tempfile.mkdtemp(prefix="studio_footage_"))
    try:
        prompt = "각 장면마다 영어 구체 명사구 검색어 3개와 한국어 핵심어(11자 이내, 문장 금지)를 JSON으로만 작성. 키는 id, 값은 {q:[...],card:'...'}다. " + json.dumps(shots, ensure_ascii=False)
        out = subprocess.run([cli, "-p", "--model", MODEL, "--output-format", "text", "--setting-sources", "", "--no-session-persistence", "--disable-slash-commands", "--strict-mcp-config", "--tools", "", "--system-prompt", "JSON만 출력"], input=prompt, cwd=work, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600, check=True).stdout
        return parse_json_object(out)
    finally:
        shutil.rmtree(work, ignore_errors=True)


def sheet_motion(root):
    """시리즈 시트 장면표에서 {문단 번호: 모션 종류}. 여기 든 문단은 사진을 찾지 않고 모션으로 만든다."""
    path = Path(root) / "brief.md"
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    rows = re.findall(r"^\|\s*(\d+)\s*\|[^|]*\|\s*([a-z]+)\s*\|", text, re.M)
    return {int(n): kind for n, kind in rows if kind in ("terminal", "steps", "compare", "flow")}


SCENE_RULES = """각 행의 text 는 이미 자막으로 나가는 대본이다. 화면은 그 문장을 옮기지 말고 뜻을 해석해 보여 준다.
JSON 객체 하나만 출력한다. 키는 id, 값은 장면이다. 컷마다 이 순서로 정한다.
1. relation: 이 말의 관계를 하나 고른다. 대비, 순서, 고리, 모음, 구조, 숫자, 인과, 비유, 강조(앞의 것이 아닐 때만).
2. type: 관계 모양의 틀을 고른다. 대비=compare 또는 bars, 비유=compare·keyword·hub·layers, 순서=steps·flow·layers·chat, 고리=loop, 모음=stack, 구조=hub, 인과=flow, 숫자=keyword 또는 bars, 강조=keyword.
   terminal 은 말 속에서 화면에 실제로 친 명령이나 묻고 답한 말을 재현할 때만 쓰고 relation 은 순서로 둔다.
3. 칸을 채운다.
keyword={relation,type:'keyword',word:'핵심어',sub:'보조 한 줄(없으면 칸을 뺀다)'}
compare={relation,type:'compare',title,left:{label,items:[1~3개]},right:{label,items:[1~3개]}}
steps={relation,type:'steps',title,items:[2~5개]}
flow={relation,type:'flow',title,items:[2~4개]}
terminal={relation,type:'terminal',title,lines:['$ 친 말','결과']}
loop={relation,type:'loop',title,items:[3~4개]} 끝없이 도는 일
chat={relation,type:'chat',items:['나: 한 말','GPT: 답한 말']} 말 속에서 실제로 주고받은 말
stack={relation,type:'stack',title,items:[2~5개]} 쌓이고 늘어나는 것
hub={relation,type:'hub',center,items:[2~6개],end:'끝 칸(없으면 뺀다)'} 하나가 여럿을 부리는 구조
layers={relation,type:'layers',title,items:[아래부터 2~4개]} 쌓아 올리는 순서
bars={relation,type:'bars',rows:[{label,value:0~100}]} 많고 없음의 비교
칸 글자 뒤에 @어구 를 붙이면 그 어구가 들릴 때 칸이 나온다. 어구는 말에 있는 그대로 쓴다. 예: '땅 파기@땅을'
규칙:
- 모든 칸은 공백 포함 11자 이내의 짧은 말이다. 숫자 관계는 숫자를 word 에 크게 쓴다.
- 자막과 같은 문장 금지. 문장을 12자 이상 이어서 옮기거나 칸으로 쪼개 옮기지 않는다. 말의 단어를 쓰는 것은 괜찮다.
- 빈 칸, '...' 같은 자리 채우기 금지.
- 가짜 도식 금지: 흐름·대비 관계가 없는 말을 상자와 화살표로 잇지 않는다. 그럴 때는 keyword 로 큰 글만 쓴다.
- 순서는 시간이나 단계가 실제로 이어질 때만 쓴다. 나란히 늘어놓은 말은 순서가 아니다. 있고 없음이 갈리면 대비, 아니면 강조다.
- title 은 이 컷의 요지를 쓴다. 'OO 대비'처럼 틀 이름을 쓰지 않는다.
- 말에 없는 사실은 넣지 않는다. 표현을 바꾸는 것은 좋다.
- 칸 글자는 혼자 읽어도 말의 뜻과 같아야 한다. 뜻을 뒤집거나 세게 만들지 않는다. 나쁜 예: '실패하면 재시도'를 '거부당함'으로 쓰기.
- 사람이 쓰는 자연스러운 우리말로 쓴다. 뜻이 어긋나는 축약 금지. 나쁜 예: '경력도 초보됨'. 좋은 예: 왼쪽 '19년 차' 오른쪽 '첫날 신입'.
- want 는 문단의 권장 틀일 뿐이다. 관계와 맞지 않으면 따르지 않는다.
- redo 가 있는 행은 지난 설계가 그 이유로 떨어졌다. 고쳐서 새로 설계한다.
"""


def ask_scenes(cli, rows):
    work = Path(tempfile.mkdtemp(prefix="studio_scenes_"))
    try:
        out = subprocess.run([cli, "-p", "--model", MODEL, "--output-format", "text", "--setting-sources", "", "--no-session-persistence",
                              "--disable-slash-commands", "--strict-mcp-config", "--tools", "", "--system-prompt", "JSON only"],
                             input=SCENE_RULES + json.dumps(rows, ensure_ascii=False), cwd=work, capture_output=True, text=True,
                             encoding="utf-8", errors="replace", timeout=600, check=True).stdout
        return parse_json_object(out)
    finally:
        shutil.rmtree(work, ignore_errors=True)


REVIEW_RULES = """아래 행은 자막 문장(text)과 화면 설계(scene)다. 한국어 편집자로서 검수한다.
뜻이 문장과 다르거나 세졌거나 뒤집힌 칸, 사람이 안 쓰는 어색한 말, 말에 없는 사실이 있는 행만 고른다.
JSON 객체 하나만 출력한다. 키는 id, 값은 고칠 이유 한 줄이다. 문제가 없으면 {} 를 낸다.
"""


def review_scenes(cli, rows):
    """설계된 칸의 뜻과 말투를 따로 검수해 {id: 이유} 로 돌려준다."""
    work = Path(tempfile.mkdtemp(prefix="studio_review_"))
    try:
        out = subprocess.run([cli, "-p", "--model", MODEL, "--output-format", "text", "--setting-sources", "", "--no-session-persistence",
                              "--disable-slash-commands", "--strict-mcp-config", "--tools", "", "--system-prompt", "JSON only"],
                             input=REVIEW_RULES + json.dumps(rows, ensure_ascii=False), cwd=work, capture_output=True, text=True,
                             encoding="utf-8", errors="replace", timeout=600, check=True).stdout
        return parse_json_object(out)
    finally:
        shutil.rmtree(work, ignore_errors=True)


def plan_scenes(entries):
    """Ask Claude to interpret each cut; failed rows are redesigned twice, then left to the keyword fallback."""
    if os.getenv("STUDIO_FAKE") == "1":
        return {}
    cli = shutil.which("claude") or shutil.which("claude.cmd")
    if not cli:
        return {}
    try:
        from skills.motion.run import scene_problem
    except Exception:
        return {}
    result, todo = {}, list(entries)
    for _ in range(3):
        retry = []
        for offset in range(0, len(todo), 30):
            rows = todo[offset:offset + 30]
            try:
                data = ask_scenes(cli, rows)
            except Exception:
                data = {}
            passed = []
            for entry in rows:
                scene = data.get(entry["id"]) if isinstance(data, dict) else None
                problem = scene_problem(scene, entry["text"])
                if problem:
                    retry.append({**entry, "redo": problem})
                else:
                    passed.append({**entry, "scene": scene})
            try:
                wrong = review_scenes(cli, [{"id": x["id"], "text": x["text"], "scene": x["scene"]} for x in passed]) if passed else {}
            except Exception:
                wrong = {}
            for entry in passed:
                scene = entry.pop("scene")
                if isinstance(wrong, dict) and entry["id"] in wrong:
                    retry.append({**entry, "redo": str(wrong[entry["id"]])[:200]})
                else:
                    result[entry["id"]] = scene
        todo = retry
        if not todo:
            break
    return result


def prepare_card_scenes(items, shot_text, motion=None):
    from skills.motion.run import keyword_scene
    motion = motion or {}
    for item in items:
        if item.get("judge") == "retry_pass":
            item.update({"kind": "card", "source": "\uc790\uccb4 \uc81c\uc791", "author": "", "page_url": "", "license": ""})
        if item.get("kind") == "card":
            item["sentence"] = shot_text.get((item["paragraph"], item["shot"]), item.get("text", ""))
    entries = [{"id": f"s{item['paragraph']:02d}_{item['shot']:02d}", "card": item.get("card", ""), "text": item["sentence"],
                **({"want": motion[item["paragraph"]]} if item["paragraph"] in motion else {})}
               for item in items if item.get("kind") == "card"]
    scenes = plan_scenes(entries)
    for item in items:
        if item.get("kind") == "card":
            scene = scenes.get(f"s{item['paragraph']:02d}_{item['shot']:02d}") or keyword_scene(item.get("card", ""), item["sentence"])
            item["scene"] = scene
            item["text"] = scene.get("word") or scene["title"]  # 정지 카드로 떨어져도 문장을 찍지 않는다


def judge_batch(root, batch):
    """후보 썸네일 1줄 그림을 만든 뒤 Read 전용 Claude에 번호 판정을 맡긴다."""
    cli = shutil.which("claude") or shutil.which("claude.cmd")
    if not cli:
        raise RuntimeError("claude CLI를 찾을 수 없습니다.")
    judge_dir = root / "judge"; judge_dir.mkdir(exist_ok=True)
    files, prompt_rows = [], []
    for shot, candidates_for_shot in batch:
        thumbs, kept = [], []
        for candidate in list(candidates_for_shot):
            local = judge_dir / f"{shot['id']}_{len(kept) + 1}.jpg"
            try:
                download(candidate["thumb"], local)
            except OSError:
                continue  # 못 받은 후보만 빼고 나머지로 판정
            thumbs.append(local); kept.append(candidate)
        candidates_for_shot[:] = kept  # 번호 = 남은 후보 순서 (부르는 쪽 목록도 같이 바뀜)
        if not thumbs:
            continue
        sheet = judge_dir / f"{shot['id']}.jpg"
        inputs = sum((["-i", path.name] for path in thumbs), [])
        overlay = "".join(f"[{i}:v]scale=480:270,drawtext=fontfile='C\\:/Windows/Fonts/malgunbd.ttf':text='{i + 1}':fontsize=44:fontcolor=white:x=20:y=20[v{i}];" for i in range(len(thumbs)))
        overlay += "".join(f"[v{i}]" for i in range(len(thumbs))) + f"hstack=inputs={len(thumbs)}"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", overlay, "-frames:v", "1", sheet.name], cwd=judge_dir, check=True, timeout=120)
        files.append(sheet.name); prompt_rows.append({"id": shot["id"], "narration": shot["text"], "image": sheet.name})
    if not prompt_rows:
        return {}
    prompt = "각 장면의 image 파일(이 폴더, 1~N번 후보가 가로로 붙은 그림)을 Read 로 직접 열어 보고, 나레이션과 실제 사진을 비교해 맞는 번호 또는 0만 JSON으로 출력. 한국 이야기의 외국 풍경, 엉뚱한 사물, AI/일러스트는 0. 출력은 정확히 이 모양 하나만: {\"<장면id>\": 번호, ...} 예 {\"s01_02\": 3, \"s01_03\": 0}. " + json.dumps(prompt_rows, ensure_ascii=False)
    prompt += " Reject any candidate with large embedded text, titles, captions, or watermarks; return 0 for it."
    out = subprocess.run([cli, "-p", "--model", MODEL, "--output-format", "text", "--setting-sources", "", "--no-session-persistence", "--disable-slash-commands", "--strict-mcp-config", "--tools", "Read", "--system-prompt", "JSON만 출력"], input=prompt, cwd=judge_dir, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600, check=True).stdout
    (judge_dir / f"answer_{batch[0][0]['id']}.txt").write_text(out, encoding="utf-8")
    return parse_answers(out)


def run(ctx, report):
    root = DATA_DIR / "projects" / str(ctx["id"])
    paragraphs = json.loads((root / "script.json").read_text(encoding="utf-8"))
    narration = {x["n"]: x for x in json.loads((root / "narration.json").read_text(encoding="utf-8"))}
    shots = []
    for para in paragraphs:
        voice = narration.get(para["n"], {})
        for index, shot in enumerate(group_cues(voice.get("cues", []), voice.get("duration_s", 30)), 1):
            shot.update({"id": f"s{para['n']:02d}_{index:02d}", "paragraph": para["n"], "shot": index, "hint": para.get("queries", []), "q": para.get("queries", [])[:3], "card": para.get("title", "핵심 내용")[:12]})
            shots.append(shot)
    paragraph_text = {para["n"]: para.get("text", "") for para in paragraphs}
    shot_text = {(shot["paragraph"], shot["shot"]): shot.get("text") or paragraph_text.get(shot["paragraph"], "") for shot in shots}
    motion = sheet_motion(root)
    if os.getenv("STUDIO_FAKE") == "1":
        items = [{"paragraph": shot["paragraph"], "shot": shot["shot"], "start": shot["start"], "end": shot["end"], "judge": "pass", "query": shot["q"][0] if shot["q"] else "placeholder", "kind": "photo", "source": "Pixabay", "author": "placeholder", "page_url": "https://pixabay.com/", "license": "Pixabay Content License", "file": ""} for shot in shots]
    else:
        key, pexels = pixabay_key(), pexels_key()
        (root / "footage").mkdir(exist_ok=True)
        try:
            words = claude_shot_words(paragraphs, shots)
            for shot in shots:
                data = words.get(shot["id"], {})
                if isinstance(data, dict):
                    shot["q"] = data.get("q") or shot["q"]
                    shot["card"] = data.get("card") or shot["card"]
        except Exception:
            pass
        used, items, accepted = set(), [], set()
        def fetch(query): return candidates(key, query, pexels)
        def retry_fetch(query):
            # 재검색은 한국 실사진이 많은 위키미디어를 먼저 본다
            yield from wikimedia_photos(query)
            if pexels:
                yield from pexels_videos(pexels, query)
                yield from pexels_photos(pexels, query)
            if key:
                yield from pixabay_videos(key, query)
                yield from pixabay_photos(key, query)
        # First pass collects and judges in six-shot groups. Any per-shot failure becomes a card.
        pools = []
        for shot in shots:
            candidates_for_shot = []
            try:
                for query in [] if shot["paragraph"] in motion else shot["q"]:
                    for candidate in fetch(query):
                        if candidate["id"] not in used and matches(candidate, query):
                            candidates_for_shot.append(candidate)
                            if len(candidates_for_shot) == 4: break
                    if len(candidates_for_shot) == 4: break
            except Exception:
                candidates_for_shot = []
            pools.append((shot, candidates_for_shot))
            report(int(len(pools) * 30 / len(shots)), f"장면 {len(pools)}/{len(shots)} 후보 모으기")
        answers = {}
        for offset in range(0, len(pools), 6):
            batch = [(shot, pool) for shot, pool in pools[offset:offset + 6] if pool]
            try: answers.update(judge_batch(root, batch))
            except Exception: pass
            report(30 + int(min(len(pools), offset + 6) * 30 / len(pools)), f"AI 판정 {min(len(pools), offset + 6)}/{len(pools)}")
        for shot, pool in pools:
            answer = answers.get(shot["id"], 0)
            selected, verdict = None, "card"
            if str(answer).isdigit() and 1 <= int(answer) <= len(pool) and pool[int(answer) - 1]["id"] not in used:
                selected, verdict = pool[int(answer) - 1], "pass"
            if selected is None and shot["paragraph"] not in motion:
                retry_pool = []
                try:
                    seen = {c["id"] for c in pool}
                    for query in retry_queries(shot["q"]):
                        for candidate in retry_fetch(query):
                            if candidate["id"] not in used and candidate["id"] not in seen and matches(candidate, query):
                                retry_pool.append(candidate)
                                if len(retry_pool) == 4: break
                        if len(retry_pool) == 4: break
                    retry_answer = judge_batch(root, [(shot, retry_pool)]).get(shot["id"], 0) if retry_pool else 0
                    if str(retry_answer).isdigit() and 1 <= int(retry_answer) <= len(retry_pool) and retry_pool[int(retry_answer) - 1]["id"] not in used:
                        selected, verdict = retry_pool[int(retry_answer) - 1], "retry_pass"
                except Exception:
                    pass
            if selected is None:
                selected = {"kind": "card", "text": shot["card"], "source": "자체 제작", "author": "", "page_url": "", "license": ""}
                verdict = "card"
            else:
                used.add(selected["id"])
            if selected["kind"] != "card":
                name = f"footage/{selected['id']}.{selected['ext']}"
                try: download(selected["url"], root / name); selected["file"] = name; accepted.add(shot["paragraph"])
                except OSError: selected = {"kind": "card", "text": shot["card"], "source": "자체 제작", "author": "", "page_url": "", "license": ""}; verdict = "card"
            report(60 + int((len(items) + 1) * 35 / len(pools)), f"장면 {len(items) + 1}/{len(pools)} 확정({verdict})")
            items.append({"paragraph": shot["paragraph"], "shot": shot["shot"], "start": shot["start"], "end": shot["end"], "judge": verdict, "query": (shot["q"] or [""])[0], "card": shot["card"], **selected})
        if sum(p["n"] not in accepted and p["n"] not in motion for p in paragraphs) > len(paragraphs) / 2:
            raise RuntimeError("합격 소재가 없는 문단이 절반을 넘었습니다.")
    prepare_card_scenes(items, shot_text, motion)
    text = credits_text(items)
    (root / "footage.json").write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")
    (root / "credits.json").write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
    (root / "credits.txt").write_text(text, encoding="utf-8")
    report(100, "크레딧 완료")
    return {"scenes_done": len(items), "scenes_total": len(items), "oss_video": sum(x["kind"] == "video" for x in items),
            "oss_photo": sum(x["kind"] == "photo" for x in items), "ai_image": 0,
            "judge_pass": sum(x.get("judge") == "pass" for x in items), "judge_retry": sum(x.get("judge") == "retry_pass" for x in items), "cards": sum(x.get("kind") == "card" for x in items),
            "scenes": {**{kind: sum(x.get("scene", {}).get("type") == kind for x in items) for kind in ("terminal", "steps", "compare", "flow")},
                       "keyword": sum(x.get("kind") == "card" and x.get("scene", {}).get("type", "keyword") == "keyword" for x in items)},
            "items": [{k: x[k] for k in ("paragraph", "query", "kind", "source", "author")} for x in items], "credits_text": text}
