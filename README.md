<div align="center">

<img src="site/og.png" alt="Daily FSD" width="720">

# Daily FSD

**중국산 테슬라 FSD, 한국은 언제?**
상하이산 모델 3 · 모델 Y의 감독형 FSD 국내 허용을 매일 추적하는 오픈소스 트래커

[daily-fsd.pages.dev](https://daily-fsd.pages.dev) · [RSS](https://daily-fsd.pages.dev/feed.xml)

</div>

---

## 무엇을 보여주나

| 섹션 | 내용 |
| --- | --- |
| 오늘의 브리핑 | 그날 바뀐 것 한 줄 요약, 예상 변동(앞당겨짐 · 늦춰짐 · 변동 없음), 다음 자동 업데이트까지 남은 시간 |
| 네 갈래 경로 | ① 국토부 기술특례 ② 국내 DCAS 제도화 ③ 해외 승인 확산 ④ 미국산 판매 전환 — 경로별 단계 진행 상황과 다음 관전 포인트 |
| 쟁점 저울 | 허용 쪽 청신호와 지연 쪽 적신호를 중요도(1~3)로 매기고 출처를 붙임 |
| 타임라인 | 확정 · 예정 · 전망을 구분한 다음 단계 일정과 D-day, 지나온 길 |
| EU 표결 계산기 | 27개국 찬반 시나리오를 눌러 보며 가중다수결(15개국 · 인구 65%) 충족 여부 확인 |
| 내 차 확인 | 생산지(차대번호 앞 3자리)와 FSD 컴퓨터(HW3 · HW4)로 예상 시점 안내 |
| 최신 뉴스 | 국내외 기사를 매일 아침 자동 수집, 지역 · 주요 기사 필터 |
| 전망 | 시점별 확률 분포, 가장 유력한 시점, 단계별 소요 근거, 앞당기는/늦추는 신호, 매일 쌓이는 예상 추이 |
| 날짜별 브리핑 | `/brief/YYYY-MM-DD/` — 그날의 한 줄, 심사 단계, 예상 분포와 전날 대비 변화, 다가오는 일정, 그날 기사. 날짜마다 공유용 미리보기 이미지 |

## 어떻게 갱신되나

```
하루 한 번, 매일 아침
  분석 갱신 ─ collector/news.py   뉴스 수집(Google 뉴스 RSS)
            └ data/state.json    단계 · 쟁점 · 일정 · 예상 분포 · 오늘의 브리핑 수정 (기준: docs/UPDATING.md)
            └ collector/build.py data/*.json → site/ 정적 페이지 · RSS · OG 이미지
            └ 커밋 → Cloudflare Pages 자동 배포

07:33 (KST) 예비 실행
  GitHub Actions ─ 그날 뉴스 갱신이 없을 때만 수집 · 빌드 · 커밋
```

- 페이지 본문은 서버에서 미리 그려 검색엔진과 메신저 미리보기가 자바스크립트 없이도 내용을 읽습니다.
- 날짜 카운터(D+, D-)는 방문 시점의 한국 시간으로 다시 계산됩니다.
- 예상 분포는 매일 `data/history.json`에 한 줄씩 쌓여 추이 차트가 됩니다.

## 구조

```
data/
  state.json     분석 데이터(경로 · 단계 · 쟁점 · 일정 · 지역 · EU 표결 · 전망 · FAQ · 출처)
  news.json      자동 수집 뉴스(최근 90일)
  history.json   날짜별 예상 분포 기록
  briefs/        날짜별 브리핑 스냅숏(당일 것만 갱신, 지난 날은 보존)
  config.json    사이트 주소 · 갱신 시각
collector/
  news.py        뉴스 수집 · 분류
  build.py       정적 사이트 빌드
  briefs.py      날짜별 브리핑 페이지 · 목록
  og.py          미리보기 이미지 생성
templates/       페이지 · RSS 템플릿(Jinja2)
site/            배포 폴더(Cloudflare Pages 출력 디렉터리)
docs/UPDATING.md 분석 갱신 기준
```

## 로컬 실행

```bash
pip install -r requirements.txt
python collector/news.py      # 선택
python collector/build.py
python -m http.server -d site 8000
```

## 원칙

- 모든 사실에는 출처 링크를 붙입니다. 출처로 확인되지 않는 내용은 싣지 않습니다.
- 확률과 예상 시점은 공식 발표가 아닌 추정이며, 근거와 산출 방식을 함께 공개합니다.
- 특정 기업 · 기관의 입장을 대변하지 않습니다.

## 고지

테슬라, 국토교통부, 한국교통안전공단과 관련이 없는 비공식 프로젝트입니다. 구매 · 투자 판단의 근거로 쓰지 마세요.
코드는 MIT 라이선스, 글꼴은 Pretendard(SIL OFL 1.1)를 따릅니다.
