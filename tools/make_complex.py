"""다른 단지 버전의 index.html 만들기.

이 저장소의 index.html을 틀(템플릿)로 써서 아래 세 곳만 바꿉니다.
  1) SITE 설정 블록 (단지명, 제목, 상담 문구·버튼)
  2) APT_DATA 블록 (동·호·면적·공시가격)
  3) <head>의 <title>, description

사용법:
  python tools/make_complex.py <공시가격 JSON> <설정 JSON> <출력 index.html>

  - 공시가격 JSON: Documents/AI/scripts/cache_complex.py가 만든 파일
    (complex_name, cached_at, target_years, dongs{동:{호:{floor, area_m2, prices{연도:원}}}})
  - 설정 JSON 예시 (site.example.json 참고):
    {"aptName": "...", "pageTitle": "... 전용 보유세 계산기",
     "contact": {"lead": "...", "buttons": [{"kind": "kakao", "label": "...", "sub": "...",
                                             "href": "https://...", "newTab": true}, ...]}}
API 키는 이 스크립트에 필요 없습니다.
"""
import json
import re
import sys
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent.parent / "index.html"
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass


def num(s, default=0):
    m = re.findall(r"\d+", str(s))
    return int(m[0]) if m else default


def ho_num(s):
    """호수: '1203' → 1203, '10층1001호' → 1001 (마지막 숫자)."""
    m = re.findall(r"\d+", str(s))
    return int(m[-1]) if m else 0


def build_apt_data(cache):
    years = sorted({int(y) for y in cache.get("target_years", [])} | {2025, 2026})
    dongs = sorted(cache["dongs"].keys(), key=lambda d: (num(d), d))
    areas = sorted({round(float(u["area_m2"]), 2) for d in dongs for u in cache["dongs"][d].values()})
    rows = []
    for di, d in enumerate(dongs):
        hos = cache["dongs"][d]
        for h in sorted(hos, key=lambda x: (ho_num(x), x)):
            u = hos[h]
            ho = ho_num(h)
            floor = num(u.get("floor"), max(1, ho // 100))
            prices = [int(u["prices"].get(str(y), u.get("latest_price", 0)) // 1_000_000) for y in years]
            rows.append([di, ho, floor, areas.index(round(float(u["area_m2"]), 2))] + prices)
    keys = [(r[0], r[1]) for r in rows]
    if len(keys) != len(set(keys)):
        sys.exit(f"[!] 같은 동·호가 두 번 나옵니다 ({len(keys) - len(set(keys))}건). 호수 형식을 확인하세요.")
    return {"apt": cache["complex_name"], "updated": cache.get("cached_at", ""), "years": years,
            "dongs": dongs, "areas": areas, "unit": 1_000_000, "rows": rows}


def main(cache_path, site_path, out_path):
    html = TEMPLATE.read_text(encoding="utf-8")
    cache = json.loads(Path(cache_path).read_text(encoding="utf-8"))
    site = json.loads(Path(site_path).read_text(encoding="utf-8"))
    apt = build_apt_data(cache)

    site_js = json.dumps(site, ensure_ascii=False, indent=2).replace("\n", "\n")
    html, n1 = re.subn(r"const SITE = \{[\s\S]*?\n\};", lambda _: f"const SITE = {site_js};", html, count=1)
    data_js = json.dumps(apt, ensure_ascii=False, separators=(",", ":"))
    html, n2 = re.subn(r"(/\* === APT_DATA:BEGIN \(auto-generated\) === \*/\s*)const APT_DATA = \{.*?\};",
                       lambda m: m.group(1) + f"const APT_DATA = {data_js};", html, count=1, flags=re.S)
    html, n3 = re.subn(r"<title>.*?</title>", lambda _: f"<title>{site['pageTitle']}</title>", html, count=1)
    desc = f"{site['aptName']} {len(apt['rows']):,}세대 전용 보유세(재산세+종합부동산세) 계산기."
    html, n4 = re.subn(r'<meta name="description" content="[^"]*">',
                       lambda _: f'<meta name="description" content="{desc}">', html, count=1)
    html, n5 = re.subn(r'(<span id="lead-apt">)[^<]*(</span>)', lambda m: m.group(1) + site["aptName"] + m.group(2), html, count=1)
    if (n1, n2, n3, n4, n5) != (1, 1, 1, 1, 1):
        sys.exit(f"[!] 템플릿에서 바꿀 곳을 못 찾았습니다: SITE={n1} APT_DATA={n2} title={n3} desc={n4} lead={n5}")

    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    Path(out_path).write_text(html, encoding="utf-8", newline="\n")
    print(f"[+] {site['aptName']}: {len(apt['rows']):,}세대, {len(apt['dongs'])}개동, 연도 {apt['years']} → {out_path}")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
