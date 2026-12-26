"""Gắn khung chơi vào trang game /<slug>/ theo assets/games.json (game có trường `play`).

Chạy lại bao nhiêu lần cũng được: chỉ thay phần nằm giữa các dấu <!-- xoi:... -->.
Game mới chưa có trang (ví dụ game XOI engine): thêm một mục vào games.json rồi chạy tool là có trang + dòng sitemap.

    python tools/web/gen_pages.py
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SITE = "https://xoigame.com"
CSS_V = "2"
CATEGORY_GENRE = {"puzzle": "Puzzle", "brain": "Puzzle", "action": "Action"}


def esc(text: str) -> str:
    return html.escape(text, quote=True)


def put(page: str, name: str, body: str, before: str) -> str:
    """Đặt khối có dấu `name`; đã có thì thay, chưa có thì chèn trước `before`."""
    block = f"<!-- xoi:{name} -->\n{body}\n<!-- /xoi:{name} -->\n"
    old = re.compile(rf"<!-- xoi:{name} -->.*?<!-- /xoi:{name} -->\n", re.S)
    if old.search(page):
        return old.sub(lambda _: block, page)
    if before not in page:
        raise SystemExit(f"Không tìm thấy chỗ chèn {name!r}: {before!r}")
    return page.replace(before, block + before, 1)


def aspect(game: dict) -> str:
    play = game["play"]
    if play.get("aspect"):
        return play["aspect"]
    if play.get("demo"):
        return "9/16"
    index = ROOT / game["slug"] / "play" / "index.html"
    if index.exists():
        found = re.search(r"var wantLandscape = (\d+) > (\d+);", index.read_text(encoding="utf-8"))
        if found:
            return f"{found[1]}/{found[2]}"
    return "16/9" if play.get("orientation") == "landscape" else "9/16"


def frame_src(game: dict) -> str:
    play = game["play"]
    if play.get("frame"):
        return play["frame"]
    return f"/{game['slug']}/play/quick.html" if play.get("demo") else play["url"]


def head_block(game: dict) -> str:
    return (f'<link rel="stylesheet" href="/assets/play.css?v={CSS_V}">\n'
            '<script src="/assets/xoi-config.js"></script><script src="/assets/ads.js"></script>')


PHONE_ICON = ('<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path fill="currentColor" d="M7 1h10a2 2 0 0 1 2 2v18a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V3'
              'a2 2 0 0 1 2-2Zm0 4v13h10V5H7Zm5 14.2a1.2 1.2 0 1 0 0 2.4 1.2 1.2 0 0 0 0-2.4Z"/></svg>')


def store_links(game: dict) -> str:
    """Nút sang bản Android / iOS: chỉ hiện nền nào có link store trong games.json."""
    out = ""
    for key, label, where in (("playUrl", "Android", "Google Play"), ("iosUrl", "iOS", "the App Store")):
        if game.get(key):
            out += (f'<a class="xp-store" href="{esc(game[key])}" target="_blank" rel="noopener" '
                    f'aria-label="Get {esc(game["name"])} for {label} on {where}">{PHONE_ICON}<span>{label}</span></a>')
    return out


def poster(game: dict) -> str:
    """Khung dọc dùng ảnh chụp dọc (nếu có) thay vì cắt ảnh bìa ngang."""
    width, height = map(float, aspect(game).split("/"))
    shot = f"/assets/games/{game['slug']}-01.jpg"
    return shot if height > width and (ROOT / shot[1:]).exists() else game["image"]


def stage_block(game: dict) -> str:
    slug, name, play = game["slug"], game["name"], game["play"]
    note = "Free · plays instantly" if play.get("demo") else f"Free · downloads {play.get('size', 'the game')} once"
    stores = store_links(game)
    return f'''<section class="xp" id="play-now" aria-label="Play {esc(name)}">
<div class="xp-stage" id="xp-{slug}" style="--xp-ar:{aspect(game)}" data-slug="{slug}" data-name="{esc(name)}" data-src="{esc(frame_src(game))}" data-android="{esc(game.get('playUrl') or '')}" data-ios="{esc(game.get('iosUrl') or '')}">
<button class="xp-start" type="button" data-xoi-autostart style="background-image:url('{esc(poster(game))}')"><span class="xp-btn">▶ Play</span><span class="xp-note">{esc(note)}</span></button>
<div class="xp-top"><button class="xp-exit" type="button" aria-label="Close full screen">✕</button>{stores}</div>
<button class="xp-again" type="button" hidden>↻ Play again</button>
</div>
<div class="xp-bar"><strong>{esc(name)}</strong><button type="button" data-xoi-full="xp-{slug}">⛶ Full screen</button>{stores}</div>
</section>'''


def info_block(game: dict, wrap: bool) -> str:
    parts = []
    steps = game["play"].get("howTo")
    if steps:
        items = "".join(f"<li>{esc(s)}</li>" for s in steps)
        cls = "wrap section xp-howto" if wrap else "xp-howto"
        parts.append(f'<section class="{cls}" id="how-to-play" aria-labelledby="howto-title">'
                     f'<h2 id="howto-title">How to play</h2><ol>{items}</ol></section>')
    if game.get("audience") != "kids":
        parts.append('<aside class="ad-slot" data-ad-slot="game-mid" aria-label="Advertisement"></aside>')
    return "\n".join(parts)


def json_ld(page: str, game: dict) -> str:
    found = re.search(r'<script type="application/ld\+json">(.*?)</script>', page, re.S)
    if found:
        data = json.loads(found[1])
    else:
        url = f"{SITE}/{game['slug']}/"
        data = {"@context": "https://schema.org", "@type": "VideoGame", "name": game["name"],
                "description": game["description"], "url": url, "image": SITE + game["image"],
                "genre": CATEGORY_GENRE.get(game["play"].get("category"), "Game"),
                "applicationCategory": "GameApplication",
                "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
                "publisher": {"@type": "Organization", "name": "XOI GAME", "url": SITE}}
    data["gamePlatform"] = ["Web browser"] + (["Android"] if game.get("playUrl") else []) + (["iOS"] if game.get("iosUrl") else [])
    tag = f'<script type="application/ld+json">{json.dumps(data, ensure_ascii=False)}</script>'
    if found:
        return page[:found.start()] + tag + page[found.end():]
    return page.replace("</head>", tag + "\n</head>", 1)


def new_page(game: dict, games: list[dict]) -> str:
    """Trang tối thiểu cho game chưa có trang giới thiệu."""
    slug, name, desc = game["slug"], game["name"], game["description"]
    url = f"{SITE}/{slug}/"
    others = [g for g in games if g.get("play") and g["slug"] != slug and g.get("audience") != "kids"]
    others.sort(key=lambda g: g["play"].get("category") != game["play"].get("category"))
    related = "".join(f'<a class="button secondary" href="/{g["slug"]}/">{esc(g["name"])}</a>' for g in others[:4])
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"><meta name="theme-color" content="#11120f">
<title>{esc(name)} — XOI GAME</title><meta name="description" content="{esc(desc)}"><link rel="canonical" href="{url}"><meta property="og:type" content="website"><meta property="og:title" content="{esc(name)} — XOI GAME"><meta property="og:description" content="{esc(desc)}"><meta property="og:url" content="{url}"><meta property="og:image" content="{SITE}{esc(game['image'])}"><meta name="twitter:card" content="summary_large_image"><link rel="icon" href="/assets/brand.png"><link rel="stylesheet" href="/assets/site.css?v=catalog-oct15">
</head><body class="catalog-game" style="--accent:{esc(game.get('accent', '#d9f66f'))}"><a class="skip-link" href="#main">Skip to content</a>
<header class="site-header"><div class="wrap"><a class="brand" href="/" aria-label="XOI GAME home"><img class="brand-mark" src="/assets/brand.png" width="44" height="44" alt=""><span>XOI GAME</span></a><nav class="nav" aria-label="Main navigation"><a href="/#play">Our games</a></nav></div></header>
<main id="main"><div class="wrap breadcrumb"><a href="/">Home</a><span aria-hidden="true"> / </span><span>{esc(name)}</span></div>
<section class="wrap section" id="about"><p class="eyebrow">{esc(game.get('genre', 'Game'))}</p><h1>{esc(name)}</h1><p class="muted">{esc(desc)}</p><img src="{esc(game['image'])}" alt="{esc(name)} artwork" width="1280" height="720" loading="lazy" style="max-width:640px;height:auto;border-radius:20px"></section>
<section class="wrap section" aria-labelledby="related-title"><h2 id="related-title">More games</h2><div class="hero-actions">{related}</div></section></main>
<footer class="site-footer"><div class="wrap"><a class="brand" href="/">XOI GAME</a><p>© 2026 XOI GAME.</p><nav class="footer-links" aria-label="Footer"><a href="/">Home</a><a href="/privacy-common.html">Privacy policy</a></nav></div></footer></body></html>
'''


def build_page(game: dict, games: list[dict]) -> str:
    path = ROOT / game["slug"] / "index.html"
    page = path.read_text(encoding="utf-8") if path.exists() else new_page(game, games)
    page = put(page, "head", head_block(game), "</head>")
    if game.get("audience") == "kids" and "data-audience" not in page:
        page = page.replace("<body", '<body data-audience="kids"', 1)

    if 'class="wrap breadcrumb"' in page:
        crumb = re.search(r'<div class="wrap breadcrumb">.*?</div>\n', page)
        if "<!-- xoi:stage -->" not in page:
            page = page[:crumb.end()] + "<!-- xoi:stage -->\n<!-- /xoi:stage -->\n" + page[crumb.end():]
        page = put(page, "stage", stage_block(game), "")
        page = put(page, "info", info_block(game, True), '<section class="wrap section" id="about"')
    else:
        # Trang kiểu cũ (Number Hunt): khung chơi ngay sau header, ô quảng cáo trước phần game khác.
        page = put(page, "stage", stage_block(game), '<section class="hero">')
        page = put(page, "info", info_block(game, False), "  <h2>More ")

    page = put(page, "script", '<script src="/assets/play.js?v=%s" defer></script>' % CSS_V, "</body>")
    return json_ld(page, game)


def add_store_buttons(game: dict) -> None:
    """Trang game chỉ có app: thiếu nút store nào (theo games.json) thì chèn vào cụm nút đầu trang."""
    path = ROOT / game["slug"] / "index.html"
    page = old = path.read_text(encoding="utf-8")
    for key, label in (("playUrl", "Get it on Google Play ↗"), ("iosUrl", "Download on the App Store ↗")):
        url, about = game.get(key), '<a class="button secondary" href="#about">'
        if url and esc(url) not in page and about in page:
            page = page.replace(about, f'<a class="button primary" href="{esc(url)}">{label}</a>' + about, 1)
    if page != old:
        path.write_text(page, encoding="utf-8", newline="\n")
        print("thêm nút store", game["slug"])


def main() -> None:
    games = json.loads((ROOT / "assets" / "games.json").read_text(encoding="utf-8"))
    sitemap_path = ROOT / "sitemap.xml"
    sitemap = sitemap_path.read_text(encoding="utf-8")
    for game in games:
        if not game.get("play"):
            add_store_buttons(game)
            continue
        path = ROOT / game["slug"] / "index.html"
        page = build_page(game, games)
        for need in ("<title>", 'name="description"', 'rel="canonical"'):
            if need not in page:
                raise SystemExit(f"{game['slug']}: thiếu {need}")
        path.parent.mkdir(exist_ok=True)
        if not path.exists() or path.read_text(encoding="utf-8") != page:
            path.write_text(page, encoding="utf-8", newline="\n")
            print("ghi", path.relative_to(ROOT).as_posix())
        url = f"{SITE}/{game['slug']}/"
        if f"<loc>{url}</loc>" not in sitemap:
            sitemap = sitemap.replace("</urlset>", f"  <url><loc>{url}</loc></url>\n</urlset>")
            sitemap_path.write_text(sitemap, encoding="utf-8", newline="\n")
            print("thêm sitemap", url)


if __name__ == "__main__":
    main()
