"""다른 단지 버전의 index.html 만들기.

이 저장소의 index.html을 틀(템플릿)로 써서 아래 세 곳만 바꿉니다.
  1) SITE 설정 블록 (단지명, 제목, 상담 문구·버튼)
  2) APT_DATA 블록 (동·호·면적·공시가격)
  3) <head>의 <title>, description
  4) 링크 미리보기용 OG 태그 (<!-- OG:BEGIN -->~<!-- OG:END -->, 없으면 description 아래에 추가)
그리고 출력 폴더에 미리보기 이미지 og.png(1200×630)를 같이 만듭니다.
  - og:url / og:image 주소 = PAGES_BASE + "/<출력 폴더 이름>/" (설정 JSON에 "pageUrl"이 있으면 그 값)
  - 이미지 색·글꼴·브랜드 문구는 아래 OG_COLORS, OG_FONTS, OG_BRAND에서 바꿉니다.
  - Pillow 필요: python -m pip install pillow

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

    out = Path(out_path)
    page_url = site.get("pageUrl") or f"{PAGES_BASE}/{out.resolve().parent.name}/"
    households = len(apt["rows"])
    html = insert_og_tags(html, site["aptName"], households, page_url)

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8", newline="\n")
    make_og_image(site["aptName"], households, out.parent / "og.png")
    print(f"[+] {site['aptName']}: {households:,}세대, {len(apt['dongs'])}개동, 연도 {apt['years']} → {out_path} (+ og.png)")


# ── 링크 미리보기 (네이버 블로그·카톡 카드): OG 태그 + og.png ──────────────
PAGES_BASE = "https://yongsaninsight.github.io"   # GitHub Pages 주소 (저장소 폴더 이름이 뒤에 붙음)
OG_BRAND = "용산 인사이트"                         # 이미지 오른쪽 아래 표시 (실명·상호 금지)
OG_COLORS = {"bg1": "#0066FF", "bg2": "#00429E", "fg": "#FFFFFF", "sub": "#C9DEFE",
             "pill_bg": "#FFFFFF", "pill_fg": "#0054D1"}   # 계산기 화면의 --blue 계열
OG_FONTS = [r"C:\Windows\Fonts\NotoSansKR-VF.ttf", r"C:\Windows\Fonts\malgunbd.ttf"]


def insert_og_tags(html, apt_name, households, page_url):
    """<!-- OG:BEGIN -->~<!-- OG:END --> 블록을 넣거나 교체 (description 메타 바로 아래)."""
    from html import escape
    title = f"{apt_name} 보유세 계산기"
    desc = f"{households:,}세대 동·호수별 2026 공시가격 반영. 우리 집 2027 보유세를 30초 만에 확인하세요."
    tags = [("property", "og:type", "website"), ("property", "og:url", page_url),
            ("property", "og:title", title), ("property", "og:description", desc),
            ("property", "og:image", page_url + "og.png"),
            ("property", "og:image:width", "1200"), ("property", "og:image:height", "630"),
            ("name", "twitter:card", "summary_large_image")]
    block = "<!-- OG:BEGIN -->\n" + "".join(
        f'<meta {a}="{k}" content="{escape(v, quote=True)}">\n' for a, k, v in tags) + "<!-- OG:END -->"
    if "<!-- OG:BEGIN -->" in html:
        return re.sub(r"<!-- OG:BEGIN -->[\s\S]*?<!-- OG:END -->", lambda _: block, html, count=1)
    return re.sub(r'(<meta name="description" content="[^"]*">)', lambda m: m.group(1) + "\n" + block, html, count=1)


def _font(size, weight):
    from PIL import ImageFont
    for p in OG_FONTS:
        if Path(p).exists():
            f = ImageFont.truetype(p, size)
            try:
                f.set_variation_by_axes([weight])   # Noto Sans KR 가변 글꼴 굵기
            except Exception:
                pass
            return f
    sys.exit("[!] 한글 글꼴을 찾지 못했습니다 (OG_FONTS 확인)")


def make_og_image(apt_name, households, out_png):
    """1200×630 미리보기 이미지. Pillow 필요: python -m pip install pillow"""
    from PIL import Image, ImageChops, ImageDraw
    W, H, M = 1200, 630, 80
    rgb = lambda h: tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
    c1, c2 = rgb(OG_COLORS["bg1"]), rgb(OG_COLORS["bg2"])
    img = Image.new("RGB", (W, H))
    v = Image.linear_gradient("L")                     # 위→아래
    grad = ImageChops.add(v, v.rotate(90), scale=2).resize((W, H))   # 왼쪽 위 → 오른쪽 아래 대각선
    img.paste(Image.composite(Image.new("RGB", (W, H), c2), Image.new("RGB", (W, H), c1), grad))
    d = ImageDraw.Draw(img)

    def fit(text, size, weight, max_w):
        while size > 30:
            f = _font(size, weight)
            if d.textlength(text, font=f) <= max_w:
                return f
            size -= 4
        return _font(size, weight)

    # 큰 글씨: 1줄 단지명, 2줄 "보유세 계산기"
    f1 = fit(apt_name, 96, 800, W - 2 * M)
    d.text((M, 92), apt_name, font=f1, fill=OG_COLORS["fg"])
    d.text((M, 92 + f1.size + 22), "보유세 계산기", font=_font(96, 800), fill=OG_COLORS["fg"])
    # 작은 글씨
    sub = f"{households:,}세대 · 2026 공시가격 반영 · 2027 정부안 기준 예측"
    d.text((M, 92 + f1.size + 22 + 96 + 40), sub, font=fit(sub, 36, 500, W - 2 * M), fill=OG_COLORS["sub"])
    # 아래: 알약 모양 버튼
    fp = _font(38, 700)
    pill = "동·호수만 고르면 30초"
    tw = d.textlength(pill, font=fp)
    x0, y0, ph = M, H - M - 76, 76
    d.rounded_rectangle((x0, y0, x0 + tw + 64, y0 + ph), radius=ph // 2, fill=OG_COLORS["pill_bg"])
    d.text((x0 + 32, y0 + ph / 2), pill, font=fp, fill=OG_COLORS["pill_fg"], anchor="lm")
    # 오른쪽 아래 작게
    d.text((W - M, y0 + ph / 2), OG_BRAND, font=_font(30, 600), fill=OG_COLORS["sub"], anchor="rm")
    img.save(out_png, optimize=True)


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
