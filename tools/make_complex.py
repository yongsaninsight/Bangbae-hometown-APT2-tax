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
OG_TEXT_WIDTH = 900                                # 글자 영역 폭 (가운데 정렬)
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
    W, H = 1200, 630
    rgb = lambda h: tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
    c1, c2 = rgb(OG_COLORS["bg1"]), rgb(OG_COLORS["bg2"])
    img = Image.new("RGB", (W, H))
    v = Image.linear_gradient("L")                     # 위→아래
    grad = ImageChops.add(v, v.rotate(90), scale=2).resize((W, H))   # 왼쪽 위 → 오른쪽 아래 대각선
    img.paste(Image.composite(Image.new("RGB", (W, H), c2), Image.new("RGB", (W, H), c1), grad))
    d = ImageDraw.Draw(img)

    TW = OG_TEXT_WIDTH                                  # 글자는 가운데 이 폭 안에만 (블로그 카드가 양옆을 자름)
    cx = W / 2

    def width(text, f):
        return d.textlength(text, font=f)

    def split2(text):
        """두 줄로 나누기: '(' 앞 → 가운데에 가까운 띄어쓰기 → 글자 수 절반."""
        if "(" in text and text.index("(") > 0:
            i = text.index("(")
            return [text[:i].strip(), text[i:].strip()]
        sp = [i for i, ch in enumerate(text) if ch == " "]
        i = min(sp, key=lambda k: abs(k - len(text) / 2)) if sp else len(text) // 2
        return [text[:i].strip(), text[i:].strip()]

    # 큰 글씨: 단지명 (길면 96→72px로 줄이고, 그래도 넘치면 두 줄) + "보유세 계산기"
    lines, size = [apt_name], 96
    while size > 72 and width(apt_name, _font(size, 800)) > TW:
        size -= 4
    if width(apt_name, _font(size, 800)) > TW:
        lines, size = split2(apt_name), 88
        while size > 48 and max(width(t, _font(size, 800)) for t in lines) > TW:
            size -= 4
    title_lines = lines + ["보유세 계산기"]
    f_title = _font(size, 800)
    line_h = int(size * 1.25)

    # 작은 글씨
    sub = f"{households:,}세대 · 우리 집 2027 보유세 30초 확인"
    sub_size = 38
    while sub_size > 24 and width(sub, _font(sub_size, 500)) > TW:
        sub_size -= 2
    f_sub = _font(sub_size, 500)

    # 세로 가운데 정렬 (맨 아래 브랜드 자리는 빼고)
    brand_y = H - 52
    gap = 34
    block_h = line_h * len(title_lines) + gap + sub_size
    y = (brand_y - 30 - block_h) / 2 + 10
    for t in title_lines:
        d.text((cx, y), t, font=f_title, fill=OG_COLORS["fg"], anchor="ma")
        y += line_h
    d.text((cx, y + gap), sub, font=f_sub, fill=OG_COLORS["sub"], anchor="ma")
    # 맨 아래 가운데 작게
    d.text((cx, brand_y), OG_BRAND, font=_font(34, 600), fill=OG_COLORS["sub"], anchor="mm")
    img.save(out_png, optimize=True)


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
