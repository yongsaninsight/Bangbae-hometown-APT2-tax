# 방배현대홈타운2차 보유세 계산기

방배현대홈타운2차아파트(서울 서초구 방배동 2001) 384세대의 **재산세 + 종합부동산세**를
동·호수만 골라서 2025~2030년까지 보여 주는 한 장짜리 웹 계산기입니다.

- 공개 주소: https://yongsaninsight.github.io/Bangbae-hometown-APT2-tax/
  (2026-11-30 조직 yongsaninsight로 이전. 예전 주소 myline0601-jpg.github.io/Bangbae-hometown-APT2-tax/ 는 안내 페이지로 새 주소에 연결)
- 구조: `index.html` 한 파일 (CSS·JS 모두 인라인, 외부 라이브러리 없음)
- 배포: GitHub Pages (main 브랜치 루트)

---

## 1. 어떻게 만들었나

```
VWorld 공동주택가격 API ──► cache_complex.py ──► data/<단지명>.json
                                                      │
                     templates/template.html ──► build_web.py ──► index.html (APT_DATA 블록 교체)
```

| 단계 | 파일 (PC 기준) | 하는 일 |
|---|---|---|
| ① 공시가격 수집 | `Documents\AI\scripts\cache_complex.py` | 단지명 → 카카오 로컬 API로 주소·PNU(필지번호) 찾기 → VWorld `getApartHousingPriceAttr` API로 연도별(2025, 2026) 전 세대 공시가격 수집 → `data\방배현대홈타운2차아파트.json` 저장 |
| ② 계산기 생성 | `Documents\AI\scripts\build_web.py` | JSON을 압축 표(`APT_DATA`)로 바꿔 템플릿의 `/* === APT_DATA:BEGIN (auto-generated) === */` 블록에 끼워 넣음. 제목·설명·색상 테마·전화번호(`tel:`)도 같이 바꿈 |
| ③ 업로드 | GitHub 웹 화면 | `index.html`을 "Add files via upload"로 올림 (커밋 1개) |

- API 키(VWorld, 카카오)는 `Documents\AI\공시가격조회\.env`에 있습니다. **키는 저장소에 올리지 마세요.**
- 지금 저장소의 `index.html`은 `templates\template.html`(초기 버전)보다 가볍게 다듬어진 버전입니다.
  새로 생성할 때는 **이 저장소의 `index.html`을 템플릿으로** 쓰는 게 안전합니다.

### APT_DATA 형식

```js
const APT_DATA = {
  apt: "방배현대홈타운2차아파트", updated: "2026-08-24 15:58:42",
  years: [2025, 2026], dongs: ["201", ...], areas: [59.86, 84.94, ...], unit: 1000000,
  rows: [[동번호, 호, 층, 면적번호, 2025공시가(백만원), 2026공시가(백만원)], ...]
};
```

`dongs`, `areas`는 목록이고 `rows`에는 그 목록의 순번이 들어갑니다. 금액은 백만 원 단위(끝자리 버림)입니다.

---

## 2. 데이터 출처

- **공시가격**: 국토교통부 공동주택가격 (VWorld 오픈API `ned/data/getApartHousingPriceAttr`,
  [부동산 공시가격 알리미](https://www.realtyprice.kr)와 같은 원천)
  - 2025년·2026년 공시가격, 384세대, 6개 동(201~206), 4개 면적(59.86·84.94·114.74·147.26㎡)
  - 수집일: 2026-08-24
- **세법 규칙**: `index.html` 안의 `TaxEngine` (재산세·종부세 상수와 계산식)
- **2027년 이후 공시가격**: 실제 값이 아니라 가정한 상승률로 추정

---

## 3. 갱신 방법

### 매년 4월말 — 새 공시가격이 나오면

1. `cache_complex.py`의 `target_years`에 새 연도를 넣어 다시 수집
   ```powershell
   cd C:\Users\mlogi\Documents\AI
   python scripts\cache_complex.py "방배현대홈타운2차"
   ```
2. `build_web.py`로 `APT_DATA` 블록만 교체 (또는 JSON에서 `rows`를 만들어 손으로 교체)
3. `index.html`의 `LAST_ACTUAL_YEAR`, `YEARS`, 화면 문구의 "2026년"을 새 연도로 바꾸기
4. 아래 "검증 세대"로 결과가 상식적인지 확인 후 커밋·푸시

### 세법이 바뀌면 (세법개정안 발표 → 국회 통과 → 시행령)

- 2027년 이후 종부세 규칙은 `index.html` 위쪽의 **`TAX_RULES`** 한곳에 모여 있습니다.
  - 지금 이름표: `"2026 개정 세법(2026-12-02 국회 본회의 통과, 2027-01-01 시행)"` (대안 의안번호 2223417, 정부안 숫자 그대로)
  - 시행령이 확정되면 `label`, `asOf`, `status`와 바뀐 숫자만 고치면 됩니다 (세율표의 누진공제는 자동 계산).
  - `y2027`·`y2028` 안의 항목: 과세기준, 기본공제(실거주/비거주), 공동명의 공제(참고값), 다주택 공제,
    공정시장가액비율, 세액공제(연령·보유·거주, 합계 한도, 금액 한도), 세부담상한
  - 2025·2026년(현행법) 규칙은 `TaxEngine` 안 `CT_2026`에 있습니다.
- 유의사항 문구(`renderNotes`)는 `TAX_RULES.label`을 그대로 보여 주므로, 숫자가 바뀌면 문장 속 공제액도 같이 확인하세요.

### 2026 정부안 근거 (2026-11-30 정리)

| 항목 | 정부안 값 | 근거 |
|---|---|---|
| 1주택 과세기준 | 공시가 14억 초과 | 재정경제부 2026 세제개편안 상세본 p.60 |
| 1주택 기본공제 | 실거주 14억 / 비거주 **12억** | 상세본 p.61 (원안 비거주 9억) → 9/1 국무회의 정부안 12억 유지 |
| 부부 공동명의 | 실거주 각 9억 / 비거주 **각 6억** | 9/1 정부안 (원안 각 4억) — 계산기는 단독명의만 계산 |
| 다주택 기본공제 | 4억 + 5억 × 거주주택 비중 | 상세본 p.61 (9/1 변경 보도 없음) |
| 공정시장가액비율 | 2027 70% / 2028~ 70% (3주택↑·조정지역 80%) | 상세본 p.62 |
| 세율표 | 2027 주택수별, 2028~ 일원화 (6~12억 1.3%) | 상세본 p.63 |
| 세액공제 | 연령 20/30/40%, 2027 보유 10/20/25% vs 거주 20/40/50% 중 높은 쪽, 2028~ 거주만, 합계 80% | 상세본 p.64 |
| 세액공제 금액한도 | 2027 800만원 / 2028~ 600만원 | 상세본 p.64 |
| 세부담상한 | **150%** | 상세본 p.65 (원안 200%) → 9/1 정부안 150% 유지 |
- 출처는 기획재정부 보도자료(세법개정안), 국회 의안정보시스템(종합부동산세법 개정안)을 우선으로 하고 뉴스는 참고만
- 2026-12-04 국회 통과 대안(의안번호 2223417) 원문과 대조: 2027·2028 세율표, 세액공제 한도(80%, 800만/600만), 거주·보유 공제율 모두 위 표와 같음. 세부담상한(제10조)은 개정 대상이 아니어서 현행 150% 유지

### 다른 단지 버전 만들기

단지마다 바뀌는 것은 두 블록뿐입니다.

- **`SITE`** (스크립트 맨 위): 단지명, 페이지 제목, 상담 문구, 상담 버튼(카톡·전화 링크). 실명·상호는 넣지 않습니다.
- **`APT_DATA`**: 동·호·층·면적·공시가격

```powershell
# 1) 공시가격 수집 (API 키는 Documents\AI\공시가격조회\.env)
cd C:\Users\mlogi\Documents\AI
python scripts\cache_complex.py "단지명"
# 2) tools\site.example.json을 복사해 단지명만 바꾸고, 새 index.html 생성
python Bangbae-hometown-APT2-tax\tools\make_complex.py data\<단지명>.json site.<단지>.json <새 저장소>\index.html
```

주의: 한가람(6필지)·한강맨션(23필지)처럼 **여러 필지에 걸친 단지**는 `cache_complex.py`(필지 1개만 조회)로는 일부만 잡힙니다.
이촌 단지들은 이촌동 전체(법정동코드 `1117012900`)를 조회한 뒤 단지코드(`aphusCode`)로 골라 만들었습니다.
결과 JSON은 `Documents\AI\data\`(한가람아파트.json 등), 단지별 설정은 `Documents\AI\yongsaninsight\_sites\`에 있습니다.

| 단지 | 저장소 | 단지코드 |
|---|---|---|
| 이촌르엘(현 현대맨숀) | yongsaninsight/ichon-leel-tax | 875 |
| 한강맨션 | yongsaninsight/hangang-mansion-tax | 874 |
| 한가람 | yongsaninsight/ichon-hangaram-tax | 872 |
| 이촌코오롱 | yongsaninsight/ichon-kolon-tax | 861, 50201 |
| 강촌 | yongsaninsight/ichon-gangchon-tax | 841 |
| 래미안첼리투스 | yongsaninsight/raemian-chellitus-tax | 20330969 |
| 이촌대림 | yongsaninsight/ichon-daelim-tax | 844 |
| 이촌동부센트레빌 | yongsaninsight/ichon-dongbu-centreville-tax | 846 |
| 이촌동아그린 | yongsaninsight/ichon-donga-green-tax | 847 |
| 이촌반도 | yongsaninsight/ichon-bando-tax | 852 |
| 북한강성원 | yongsaninsight/ichon-bukhangang-tax | 853 |
| 이촌삼익 | yongsaninsight/ichon-samik-tax | 855 |
| 이촌왕궁 | yongsaninsight/ichon-wanggung-tax | 859 |
| 이촌삼성리버스위트 | yongsaninsight/ichon-samsung-riversweet-tax | 877 |
| 이촌우성 | yongsaninsight/ichon-woosung-tax | 860 |
| 중산1차시범 | yongsaninsight/ichon-jungsan-sibeom-tax | 866 |
| 한강대우 | yongsaninsight/ichon-hangang-daewoo-tax | 873 |
| 현대한강 | yongsaninsight/ichon-hyundai-hangang-tax | 876 |
| LG한강자이 | yongsaninsight/ichon-lg-hangang-xi-tax | 52913 |

데이터 갱신·재생성 때는 이촌동 전체 조회 결과에서 위 단지코드로 골라 `Documents\AI\data\<단지명>.json`을 다시 만들고,
`_sites\site.<키>.json`과 함께 `make_complex.py`에 넣으면 됩니다.

`make_complex.py`는 이 저장소의 `index.html`을 틀로 써서 `SITE`, `APT_DATA`, `<title>`, description만 바꿉니다.
세법 규칙(`TAX_RULES`)과 화면은 모든 단지가 같으므로, 세법이 바뀌면 틀을 고친 뒤 각 단지를 다시 생성하면 됩니다.

### 공시가격 상승률 가정

2027년 이후 공시가격은 `GROWTH_OPTIONS`(0%, 5%, 10%) 중 화면에서 고르며, 기본값은 `GROWTH_DEFAULT`(5%)입니다.

### 링크 미리보기 (네이버 블로그·카톡 카드)

- `make_complex.py`가 단지 페이지를 만들 때 `<head>`에 OG 태그(og:title·description·image 등, `<!-- OG:BEGIN -->`~`<!-- OG:END -->`)를 넣고,
  같은 폴더에 **`og.png`(1200×630)** 를 만듭니다. 그래서 단지를 새로 만들거나 세법 갱신 후 다시 생성해도 그대로 유지됩니다.
- 제목 "○○ 보유세 계산기", 설명 "○,○○○세대 동·호수별 2026 공시가격 반영. 우리 집 2027 보유세를 30초 만에 확인하세요."
- og:url·og:image 주소는 `https://yongsaninsight.github.io/<저장소 폴더 이름>/` (출력 폴더 이름이 저장소 이름과 같아야 함)
- 이미지: 파랑 계열 배경, Noto Sans KR, 모든 글자 가운데 정렬. 글자는 가운데 900px(`OG_TEXT_WIDTH`) 안에만 둡니다 (네이버 블로그 카드가 양옆을 자름).
  큰 글씨 "○○ 보유세 계산기"(단지명이 길면 72px까지 줄이고, 그래도 넘치면 두 줄), 작은 글씨 "○,○○○세대 · 우리 집 2027 보유세 30초 확인", 맨 아래 가운데 "용산 인사이트".
  색·글꼴·브랜드 문구는 `make_complex.py`의 `OG_COLORS`, `OG_FONTS`, `OG_BRAND`에서 바꿉니다.
- 이미지 생성에 Pillow가 필요합니다: `python -m pip install pillow`
- 매년 갱신 시 이미지의 "2027 보유세"와 og:description의 연도("2026 공시가격", "2027 보유세")를 `make_complex.py`에서 같이 바꾸세요.
- 방배 페이지(이 저장소)에는 아직 OG 태그·이미지가 없습니다.
- 네이버 블로그는 미리보기를 캐시하므로, 바꾼 뒤 예전 카드가 보이면 링크를 다시 붙여 넣거나 주소 끝에 `?v=2`를 붙이세요.

### 저작권 표시

- 모든 페이지 하단(세대 선택 화면, 유의사항 아래)에 `COPYRIGHT` 문구가 나옵니다: "© 2026 용산 인사이트. All rights reserved. …"
- 문구는 `index.html`의 `COPYRIGHT` 한 줄에서 바꾸며, `make_complex.py`로 만든 모든 단지에 그대로 들어갑니다.
- 각 저장소에는 같은 내용의 `LICENSE` 파일이 있습니다 (복제·재배포 금지, 페이지 이용·주소 공유는 허용).

### 결과 화면

- 맨 위 큰 숫자는 **2027년 예상 보유세**(국회 통과안 기준), 배지는 2026년(올해 고지분 계산)과의 차이
- 2026년 내역은 "2026년 계산 과정 보기" 안에 "2026년 보유세 (올해 고지분 계산)"으로 접어 둠
- 공시가격 상승률(0/5/10%)은 2027년부터 매년 적용 (2027 = 2026 공시가 × (1+상승률))

### 검증 세대

- 206동 1203호 (84.94㎡, 2025 15.40억 → 2026 18.22억)
- 조건: 1주택, 60세 미만, 보유 5~9년, 실거주/비거주 각각
