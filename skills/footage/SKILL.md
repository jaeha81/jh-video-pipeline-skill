# Footage stage

1. script.json 문단마다 queries 로 무료 소재를 찾는다. 장면 수 = 나레이션 길이 ÷ 6초.
2. 순서: Pixabay 영상 → Pixabay 사진 → 위키미디어 공용 사진(키 불필요).
3. 키는 PIXABAY_API_KEY(프로세스 env, 없으면 HKCU\Environment). 값은 절대 출력하지 않는다.
4. 파일은 footage/ 에 내려받는다(핫링크 금지). 같은 소재 중복 금지.
5. 출처 장부 credits.json, 설명란용 credits.txt(credits_text) 를 만든다.
6. 문단에 소재가 하나도 없으면 한국어 에러로 멈춘다.
