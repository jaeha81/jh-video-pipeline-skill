# jh-video-pipeline-skill

유튜브 영상을 **단계별 파이썬 모듈**로 만드는 스킬 묶음입니다. 단계마다 `skills/<단계>/run.py` 하나와 설명서(`SKILL.md`)가 있고, `motion` 을 뺀 모든 단계가 같은 모양의 함수 `run(ctx, report)` 를 가집니다(`motion` 은 다른 단계가 불러 쓰는 장면 그리기 부품입니다).

| 단계 | 하는 일 |
|---|---|
| `source` | 원본 영상 자막·장면 정보 가져오기 (사용 허락이 확인된 경우만) |
| `script` | 대본 쓰기 (명령줄 AI 도구를 대본 작가로만 사용) |
| `narration` | 대본을 음성으로 만들기 (edge-tts) |
| `footage` | 무료 소재 영상 찾기 (Pixabay, Pexels) |
| `motion` | 글·도형 모션 장면 그리기 (OpenCV, Pillow) |
| `render` | 자막·음성·음악을 합쳐 영상 완성 (ffmpeg) |
| `thumbnail` | 글자만 바꿔 1280x720 썸네일 jpg 한 장 찍기 (`render_thumbnail(spec, out)`) |
| `shorts` | 롱폼에서 쇼츠 만들기 |
| `story_check` | 공개 전 점검: 금액·키·ID 같은 민감 글자 찾기 |
| `video_qc` | 완성본 검수: 정지 구간 측정과 시각 판정 |

## 준비물

- Python 3.11 이상
- `ffmpeg`, `ffprobe` (PATH 에 있어야 합니다)
- 파이썬 패키지: `numpy`, `opencv-python`, `Pillow`, `edge-tts`
- 선택: `yt-dlp` (source), 명령줄 AI 도구 `claude` (script·footage), `codex` (video_qc)
- 선택: 썸네일 단계는 `playwright` 와 Microsoft Edge 가 필요합니다. 틀의 글꼴은 Windows 의 「맑은 고딕 Bold」를 씁니다.
- 선택: 소재 검색 키 `PIXABAY_API_KEY`, `PEXELS_API_KEY` — `example.env` 를 참고해 본인 값을 환경변수로 설정합니다. 키는 저장소에 올리지 마세요.

## 실행 방법

각 단계는 `ctx`(딕셔너리, 최소 `id` 키 포함)와 진행 보고 함수 `report(퍼센트, 메시지)` 를 받습니다. 결과 파일은 `data/projects/<id>/` 아래에 쌓입니다(`VIDEO_SKILL_DATA_DIR` 로 위치 변경).

```python
from skills.script.run import run

run({"id": 1}, lambda pct, msg: print(pct, msg))
```

실제 영상을 만들기 전에 연결만 시험하려면 `STUDIO_FAKE=1` 을 설정하세요. 대부분의 단계가 가짜 결과를 돌려줍니다.
`ctx` 에 어떤 키가 더 필요한지는 단계별 `SKILL.md` 와 `run.py` 를 보세요.

## 이 저장소에 없는 것 (직접 채우세요)

공개용으로 정리하면서 아래는 넣지 않았습니다.

- `assets/logo.png` — 영상 모서리 로고. 없으면 로고 없이 만듭니다.
- `assets/music/bgm.m4a` — 배경음악. 저작권 있는 음악은 올리지 마세요.
- `skills/narration/pronounce.json` — 발음 사전. 비어 있는 `{}` 상태이며 `{"표기": "읽는 소리"}` 모양으로 채우면 됩니다.

`server/db.py` 는 데이터 폴더 위치(`DATA_DIR`)만 정하는 작은 도우미입니다.

## 주의

- 이 저장소는 **다른 사람의 영상을 허락 없이 가져다 쓰는 용도가 아닙니다.** `source` 단계는 사용 허락이 확인되지 않으면 원본을 내려받지 않도록 되어 있습니다.
- 사용자 환경에 맞춘 개인 프로젝트에서 나온 코드라, 모든 환경에서 바로 돌아간다는 보장은 없습니다.

## 라이선스

MIT — `LICENSE` 참고.
