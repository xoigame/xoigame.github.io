"""Sinh trang tai game: /get/ (moi game) va link ngan /<short>/ (vd xoigame.com/duck) tu assets/games.json.
Them game: trong assets/games.json them "short": "ten", "iosUrl" neu co App Store, "video": "YYYY-MM-DD" (ngay len video, moi nhat nam tren cung).
Chay o goc repo: python get/build.py        (can Pillow + opencv-python; icon 512 px dau tien tim thay se duoc thu nho)
Kiem moi link store con song:  python get/build.py check"""
import html, json, sys, urllib.request
from pathlib import Path

R = Path(__file__).resolve().parents[1]
SITE = "https://xoigame.com"
PLAY = "https://play.google.com/store/apps/details?id="
GAMES = [g for g in json.loads((R / "assets/games.json").read_text(encoding="utf-8")) if g.get("short")]
GAMES.sort(key=lambda g: (g.get("video") or "", g.get("released") or ""), reverse=True)
NEWEST = max((g.get("video") or "" for g in GAMES), default="")
E = html.escape


def icon(g):
    out = R / "get/icons" / f"{g['short']}.webp"
    if not out.exists():
        from PIL import Image
        src = [g.get("icon"), (g.get("play") or {}).get("icon"), f"/{g['slug']}/icon.png", f"/assets/games/{g['slug']}-icon.png"]
        p = next((R / s.lstrip("/") for s in src if s and (R / s.lstrip("/")).exists()), None)
        assert p, f"thieu icon: {g['slug']} (dat san get/icons/{g['short']}.webp)"
        Image.open(p).convert("RGB").resize((256, 256), Image.LANCZOS).save(out, quality=86)
    return f"/get/icons/{g['short']}.webp"


def qr(url):
    """Ma QR dang SVG; giai ma lai ngay de chac quet duoc."""
    import cv2
    import numpy as np
    m = cv2.QRCodeEncoder.create().encode(url)
    m = m[np.ix_((m < 128).any(1), (m < 128).any(0))]
    n = len(m); big = cv2.copyMakeBorder(cv2.resize(m, None, fx=10, fy=10, interpolation=cv2.INTER_NEAREST), 40, 40, 40, 40, cv2.BORDER_CONSTANT, value=255)
    assert cv2.QRCodeDetector().detectAndDecode(big)[0] == url, url
    d = "".join(f"M{x} {y}h1v1h-1z" for y in range(n) for x in range(n) if m[y][x] < 128)
    return f'<svg class="qr" viewBox="-3 -3 {n + 6} {n + 6}" role="img" aria-label="QR code: {E(url)}" shape-rendering="crispEdges"><path fill="#fff" d="M-3-3h{n + 6}v{n + 6}h-{n + 6}z"/><path d="{d}"/></svg>'


CSS = """
:root{--bg:#0b1220;--card:#141d31;--line:#24304b;--text:#f3f6fb;--muted:#a3b0c9;--go:#1f9d57;--ios:#f3f6fb}
*{box-sizing:border-box}[hidden]{display:none!important}
body{margin:0;background:var(--bg);color:var(--text);font:17px/1.4 "Nunito","Segoe UI",system-ui,-apple-system,Roboto,sans-serif;-webkit-tap-highlight-color:transparent}
main{max-width:560px;margin:0 auto;padding:calc(20px + env(safe-area-inset-top)) 16px calc(32px + env(safe-area-inset-bottom))}
h1{font-size:28px;line-height:1.15;margin:0 0 6px;text-wrap:balance}h2{font-size:17px;color:var(--muted);margin:30px 0 10px}p{margin:0 0 16px;color:var(--muted)}
a{color:inherit}.btn{display:flex;align-items:center;justify-content:center;min-height:52px;padding:10px 18px;border-radius:16px;font-weight:800;text-decoration:none;text-align:center}
.btn:active{transform:scale(.97)}.btn:focus-visible{outline:3px solid #ffd166;outline-offset:3px}
.and{background:var(--go);color:#fff}.ios{background:var(--ios);color:#0b1220}.web{background:#ffd166;color:#0b1220}
.one{text-align:center}.one .icon{width:168px;height:168px;border-radius:38px;margin:12px auto 18px;display:block}
.one .btn{min-height:68px;font-size:22px;margin:0 0 12px;border-radius:20px}.one .more{background:none;border:1px solid var(--line);font-size:17px;min-height:52px}
.note{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:14px 16px;color:var(--text)}
.row{display:grid;grid-template-columns:76px 1fr;gap:12px 14px;align-items:center;background:var(--card);border:1px solid var(--line);border-radius:22px;padding:14px;margin:0 0 12px}
.row .icon{width:76px;height:76px;border-radius:18px;display:block}.row h3{margin:0;font-size:19px;line-height:1.2}.row small{color:var(--muted)}
.acts{grid-column:1/-1;display:flex;flex-wrap:wrap;gap:10px}.acts .btn{flex:1 1 150px}
.scan{display:none}.pc .scan{display:flex;align-items:center;gap:18px;text-align:left;margin:20px 0}.qr{width:148px;height:148px;border-radius:12px;flex:none}
footer{margin-top:28px;color:var(--muted);font-size:14px;text-align:center}
"""
# May nao hien nut do. Nguon: ?s=yt|x|fb|qr, khong co thi doan theo trinh duyet/trang truoc -> referrer cua Google Play.
JS = """
(function(){
var q=new URLSearchParams(location.search),ua=navigator.userAgent||"",r=document.referrer||"",d=document,$=function(s){return [].slice.call(d.querySelectorAll(s))};
var ios=/iPhone|iPad|iPod/i.test(ua)||(navigator.platform==="MacIntel"&&navigator.maxTouchPoints>1),and=/Android/i.test(ua);
var s={yt:"youtube",x:"x",fb:"facebook",qr:"qr"}[q.get("s")]||(/FBAN|FBAV/.test(ua)?"facebook":/Twitter/.test(ua)||/\\/\\/(t\\.co|x\\.com)/.test(r)?"x":/youtube|youtu\\.be/.test(r+ua)?"youtube":"direct");
$("a.and").forEach(function(a){a.href+="&referrer="+encodeURIComponent("utm_source="+s+"&utm_medium=video&utm_campaign=get_"+a.dataset.g)});
d.documentElement.className=ios?"i":and?"a":"pc";
$(".g").forEach(function(g){var a=g.querySelector("a.and"),i=g.querySelector("a.ios"),w=g.querySelector("a.web"),n=g.querySelector(".no");
 if(and){if(i)i.hidden=true}
 if(ios&&i)a.hidden=true;
 if(ios&&!i){a.hidden=true;if(n)n.hidden=false;if(w)w.hidden=false}});
if(ios)$(".list").forEach(function(l){$("#"+l.id+" .g").forEach(function(g){if(!g.querySelector("a.ios"))l.appendChild(g)})});
if(ios&&d.body.dataset.one&&!d.querySelector(".one a.ios"))$(".alt").forEach(function(e){e.hidden=false});
if(d.body.dataset.one&&q.get("stay")===null){var t=d.querySelector(and?".one a.and":ios?".one a.ios":"none");if(t)location.replace(t.href)}
})();
"""


def btns(g):
    s, n = g["short"], g["name"].split(":")[0]
    b = f'<a class="btn and" data-g="{s}" href="{PLAY}{g["package"]}" aria-label="Get {E(n)} on Google Play">Google Play</a>'
    if g.get("iosUrl"): b += f'<a class="btn ios" href="{E(g["iosUrl"])}" aria-label="Get {E(n)} on the App Store">App Store</a>'
    elif (g.get("play") or {}).get("demo"): b += f'<a class="btn web" hidden href="{E(g["play"]["url"])}">Try it in the browser</a>'
    return b


def row(g):
    no = "" if g.get("iosUrl") else '<br><small class="no" hidden>Android only for now</small>'
    return f'<article class="row g"><img class="icon" src="{icon(g)}" alt="" width="76" height="76" loading="lazy"><div><h3>{E(g["name"].split(":")[0])}</h3><small>{E(g["genre"])}</small>{no}</div><div class="acts">{btns(g)}</div></article>'


def page(title, desc, url, img, body, attr=""):
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{E(title)}</title><meta name="description" content="{E(desc)}"><meta name="robots" content="noindex"><meta name="theme-color" content="#0b1220"><link rel="icon" href="/assets/brand.png">
<meta property="og:type" content="website"><meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}"><meta property="og:url" content="{url}"><meta property="og:image" content="{SITE}{img}"><meta name="twitter:card" content="summary_large_image">
<style>{CSS}</style></head><body{attr}><main>
{body}
<footer>XOI GAME · <a href="/privacy.html">Privacy</a></footer></main><script>{JS}</script></body></html>
"""


def write(d, s):
    p = R / d; p.mkdir(exist_ok=True); (p / "index.html").write_text(s, encoding="utf-8", newline="\n")


def build():
    ios = [g for g in GAMES if g.get("iosUrl")]
    for g in GAMES:
        assert (R / g["short"] / "index.html").exists() is False or "get/icons" in (R / g["short"] / "index.html").read_text(encoding="utf-8"), f"trung thu muc: {g['short']}"
        n = g["name"].split(":")[0]; u = f"{SITE}/{g['short']}"
        alt = "" if g.get("iosUrl") else f'<div class="alt" hidden><h2>On iPhone and iPad now</h2><div class="list" id="alt">{"".join(row(x) for x in ios[:4])}</div></div>'
        no = "" if g.get("iosUrl") else f'<p class="no note" hidden>{E(n)} is on Android only for now.</p>'
        body = f"""<section class="one g"><img class="icon" src="{icon(g)}" alt="" width="168" height="168"><h1>{E(n)}</h1><p>{E(g["genre"])}</p>
{no}{btns(g)}
<div class="scan">{qr(u + "/?s=qr")}<p>On a computer? Point your phone camera here to install it on your phone.</p></div></section>
{alt}<div class="one"><a class="btn more" href="/get/">All games</a></div>"""
        write(g["short"], page(f"Get {n}", g["description"], u, g["image"], body, ' data-one="1"'))
    new = [g for g in GAMES if NEWEST and g.get("video") == NEWEST]; rest = [g for g in GAMES if g not in new]
    body = f"""<h1>Get the games from the video</h1><p>Tap a button and your phone opens the store.</p>
<div class="scan">{qr(SITE + "/get/?s=qr")}<p>On a computer? Point your phone camera here to open this page on your phone.</p></div>
<h2>In the latest video</h2><div class="list" id="new">{"".join(map(row, new))}</div>
<h2>More games</h2><div class="list" id="rest">{"".join(map(row, rest))}</div>"""
    write("get", page("Get the games · XOI GAME", "Every game from the video, one tap away on Google Play and the App Store.", SITE + "/get", new[0]["image"] if new else "/assets/brand.png", body))
    print("ok", len(GAMES), "game;", len(ios), "co App Store")


def check():
    bad = 0
    for g in GAMES:
        for u in filter(None, [PLAY + g["package"], g.get("iosUrl")]):
            try: s = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=20).status
            except Exception as e: s = getattr(e, "code", e)
            if s != 200: bad += 1; print("CHET", s, u)
        if not g.get("iosUrl"):
            r = json.load(urllib.request.urlopen("https://itunes.apple.com/lookup?bundleId=" + g["package"], timeout=20))
            if r["resultCount"]: bad += 1; print("App Store da co, them iosUrl:", g["slug"], r["results"][0]["trackViewUrl"].split("?")[0])
    print("xong,", bad, "loi"); sys.exit(bool(bad))


if __name__ == "__main__": check() if sys.argv[1:] == ["check"] else build()
