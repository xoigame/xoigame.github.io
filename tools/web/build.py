"""Dựng thư mục phát hành cho Cloudflare Pages (mặc định: BẢN THỬ, noindex, ô quảng cáo mẫu).

    python tools/web/build.py                  # bản thử -> dist/
    python tools/web/build.py --split          # cắt file nặng thành mảnh < 25 MiB (chạy đủ game, không cần R2)
    python tools/web/build.py --production     # bản thật: cho Google lập chỉ mục, quảng cáo theo assets/xoi-config.js

File > 25 MiB không lên được Pages:
  * có ASSET_BASE (tools/web/web.config.json hoặc biến môi trường XOI_ASSET_BASE) -> trỏ sang đó (R2),
    các file cần tải lên R2 được liệt kê trong dist-r2.txt;
  * --split -> cắt mảnh, trang chơi tự ghép lại khi tải;
  * không có cả hai -> game đó được ghi "Not in this preview yet".
Chỉ lấy file git theo dõi (hoặc mới chưa bị ignore); file không sửa được chép đúng từng byte như trong git.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LIMIT = 25 * 1024 * 1024        # trần một file của Cloudflare Pages
CHUNK = 24 * 1024 * 1024
MAX_FILES = 20000               # trần số file gói miễn phí
SKIP_TOP = {"tools", "docs", "dist", "CNAME", "AgentRules", "KnowledgeBase"}   # tài liệu nội bộ không đưa lên
PART = re.compile(r"^(?P<whole>.+)\.part(?P<n>\d+)$")


def git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(ROOT), *args], check=True, capture_output=True, text=True,
                          encoding="utf-8").stdout


def source_files() -> list[str]:
    names = git("ls-files", "-co", "--exclude-standard", "-z").split("\0")
    keep = []
    for name in names:
        if not name or not (ROOT / name).is_file():
            continue
        top = name.split("/", 1)[0]
        if top in SKIP_TOP or any(part.startswith(".") for part in name.split("/")):
            continue
        keep.append(name)
    return keep


def copy_all(names: list[str], out: Path) -> None:
    """Chép sang out. File không đổi so với HEAD lấy thẳng từ git (khỏi bị autocrlf đổi xuống dòng)."""
    changed = set(git("diff", "HEAD", "--name-only", "-z").split("\0"))
    blobs = {}
    for row in git("ls-tree", "-r", "-z", "HEAD").split("\0"):
        if row:
            meta, name = row.split("\t", 1)
            blobs[name] = meta.split()[2]
    reader = subprocess.Popen(["git", "-C", str(ROOT), "cat-file", "--batch"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    try:
        for name in names:
            target = out / name
            target.parent.mkdir(parents=True, exist_ok=True)
            if name in changed or name not in blobs:
                data = (ROOT / name).read_bytes()
                if b"\0" not in data[:8000]:
                    data = data.replace(b"\r\n", b"\n")
                target.write_bytes(data)
                continue
            reader.stdin.write((blobs[name] + "\n").encode())
            reader.stdin.flush()
            size = int(reader.stdout.readline().split()[2])
            target.write_bytes(reader.stdout.read(size))
            reader.stdout.read(1)
    finally:
        reader.stdin.close()
        reader.wait()


def heavy_files(out: Path) -> dict[str, list[Path]]:
    """{đường dẫn logic (bỏ .partN): các file thật} cho mọi file có ít nhất một mảnh > 25 MiB."""
    groups: dict[str, list[Path]] = {}
    for path in out.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(out).as_posix()
        match = PART.match(rel)
        groups.setdefault(match["whole"] if match else rel, []).append(path)
    return {k: sorted(v, key=lambda p: int(PART.match(p.name)["n"]) if PART.match(p.name) else 0)
            for k, v in groups.items() if any(p.stat().st_size > LIMIT for p in v)}


SHIM = """<script>/* xoi-split: ghep file da cat (Cloudflare Pages chan file > 25 MiB) */
(function () {
  var P = %s, f0 = window.fetch.bind(window);
  window.fetch = function (u, o) {
    var url = typeof u === "string" ? u : (u && u.url) || "";
    var path = url.split("?")[0];
    var key = Object.keys(P).filter(function (k) { return path === k || path.slice(-k.length - 1) === "/" + k; })[0];
    if (!key) return f0(u, o);
    var e = P[key], i = 0, rd = null;
    var stream = new ReadableStream({
      pull: function (c) {
        function step() {
          if (!rd) {
            if (i >= e.n) { c.close(); return; }
            return f0(path + ".part" + i).then(function (r) {
              if (!r.ok) throw new Error("part " + i + " HTTP " + r.status);
              rd = r.body.getReader();
              return step();
            });
          }
          return rd.read().then(function (x) {
            if (x.done) { rd = null; i++; return step(); }
            c.enqueue(x.value);
          });
        }
        return step();
      }
    });
    return Promise.resolve(new Response(stream, { status: 200, headers: { "Content-Length": String(e.size), "Content-Type": e.type } }));
  };
})();
</script>
"""
OLD_SHIM = re.compile(r"[ \t]*<script>/\* xoi-split:.*?</script>\n", re.S)


def split_game(out: Path, slug: str, logical: list[str], groups: dict[str, list[Path]]) -> None:
    """Cắt lại file nặng của một game thành mảnh CHUNK và thay đoạn ghép trong trang chơi."""
    play = out / slug / "play"
    index = play / "index.html"
    page = index.read_text(encoding="utf-8")
    table: dict[str, dict] = {}
    old = OLD_SHIM.search(page)
    if old:
        table = json.loads(re.search(r"var P = (\{.*?\}), f0", old[0])[1])
        page = page[:old.start()] + page[old.end():]
    for name in logical:
        parts = groups[name]
        data = b"".join(p.read_bytes() for p in parts)
        for p in parts:
            p.unlink()
        count = 0
        for start in range(0, len(data), CHUNK):
            (out / f"{name}.part{count}").write_bytes(data[start:start + CHUNK])
            count += 1
        kind = "application/wasm" if name.endswith(".wasm") else "application/octet-stream"
        table[name.removeprefix(f"{slug}/play/")] = {"n": count, "size": len(data), "type": kind}
    for entry in table.values():
        entry.setdefault("type", "application/octet-stream")
    page = page.replace("<head>\n", "<head>\n" + SHIM % json.dumps(table), 1)
    index.write_bytes(page.encode("utf-8"))


NOTICE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex"><title>Not in this preview yet — XOI GAME</title><link rel="icon" href="/assets/brand.png">
<style>body{{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;background:#11120f;color:#f5f2e9;font:16px/1.5 system-ui,sans-serif;text-align:center;padding:24px;box-sizing:border-box}}main{{max-width:380px}}a{{color:#d9f66f;font-weight:800}}</style></head>
<body><main><h1>Not in this preview yet</h1><p>{name} needs extra file storage (R2) that is not set up for this preview.</p><p><a href="/{slug}/" target="_top">Back to the game page</a></p></main></body></html>
"""


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(ROOT / "dist"))
    ap.add_argument("--split", action="store_true", help="cắt file nặng thay vì cần R2")
    ap.add_argument("--production", action="store_true", help="bản thật (không noindex, không ép quảng cáo mẫu)")
    ap.add_argument("--ads", choices=["off", "sample", "asis"], help="mặc định: sample (bản thử), asis (bản thật)")
    args = ap.parse_args()
    out = Path(args.out).resolve()
    if out == ROOT or out in ROOT.parents:
        raise SystemExit("--out không được là thư mục gốc repo")
    ads = args.ads or ("asis" if args.production else "sample")

    config = json.loads((ROOT / "tools" / "web" / "web.config.json").read_text(encoding="utf-8"))
    base = os.environ.get("XOI_ASSET_BASE", config.get("assetBase", "")).strip().rstrip("/")
    if base and not base.startswith("https://"):
        raise SystemExit("ASSET_BASE phải bắt đầu bằng https://")

    if out.exists():
        if any(out.iterdir()) and not (out / "_headers").exists():
            raise SystemExit(f"{out} có sẵn nội dung không phải bản build, không xoá")
        shutil.rmtree(out)
    out.mkdir(parents=True)
    (out / "_headers").write_text("", encoding="utf-8")   # đánh dấu sớm: đây là thư mục build
    copy_all(source_files(), out)

    games = json.loads((out / "assets" / "games.json").read_text(encoding="utf-8"))
    groups = heavy_files(out)
    by_game: dict[str, list[str]] = {}
    for name in groups:
        match = re.match(r"^([^/]+)/play/", name)
        if not match:
            raise SystemExit(f"File > 25 MiB ngoài thư mục play/: {name} (Pages sẽ từ chối)")
        by_game.setdefault(match[1], []).append(name)

    unavailable, to_r2 = [], []
    for slug, logical in sorted(by_game.items()):
        if args.split:
            split_game(out, slug, logical, groups)
            continue
        index = out / slug / "play" / "index.html"
        game = next((g for g in games if g["slug"] == slug), {"name": slug})
        if base:
            page = index.read_text(encoding="utf-8")
            for name in logical:
                rel = name.removeprefix(f"{slug}/play/")
                page, n = re.subn(rf'((?:dataUrl|frameworkUrl|codeUrl):\s*)"{re.escape(rel)}"',
                                  lambda m: f'{m[1]}"{base}/{name}"', page)
                if n != 1:
                    raise SystemExit(f"{slug}: không thấy {rel} trong config Unity của trang chơi")
                for part in groups[name]:
                    to_r2.append(part.relative_to(out).as_posix())
                    part.unlink()
            index.write_bytes(page.encode("utf-8"))
            continue
        for name in logical:
            for part in groups[name]:
                part.unlink()
        index.write_bytes(NOTICE.format(name=game["name"], slug=slug).encode("utf-8"))
        unavailable.append(slug)

    if unavailable and args.production:
        raise SystemExit("Bản thật còn game chưa có chỗ chứa file nặng (thêm --split hoặc ASSET_BASE): " + ", ".join(unavailable))
    if unavailable:
        for game in games:
            if game["slug"] in unavailable:
                game["play"]["unavailable"] = True
                page = out / game["slug"] / "index.html"
                text = page.read_text(encoding="utf-8")
                page.write_bytes(text.replace('<div class="xp-stage" ', '<div class="xp-stage" data-unavailable ', 1).encode("utf-8"))
        (out / "assets" / "games.json").write_bytes((json.dumps(games, indent=1, ensure_ascii=False) + "\n").encode("utf-8"))

    if ads != "asis":
        cfg = out / "assets" / "xoi-config.js"
        cfg.write_bytes(f"// Ghi bởi tools/web/build.py\nwindow.XOI_CONFIG = {{ ads: {{ mode: '{ads}', client: '', slots: {{}}, interstitialGapSec: 20 }} }};\n".encode("utf-8"))

    headers = (ROOT / "tools" / "web" / "cloudflare" / "_headers").read_text(encoding="utf-8")
    if not args.production:
        headers = "# BẢN THỬ: không cho lập chỉ mục\n/*\n  X-Robots-Tag: noindex, nofollow\n\n" + headers
    (out / "_headers").write_bytes(headers.encode("utf-8"))
    shutil.copyfile(ROOT / "tools" / "web" / "cloudflare" / "_redirects", out / "_redirects")
    shutil.copyfile(ROOT / "tools" / "web" / "cloudflare" / "404.html", out / "404.html")

    r2_list = out.parent / f"{out.name}-r2.txt"
    r2_list.write_text("".join(f"{n}\n" for n in to_r2), encoding="utf-8")

    files = [p for p in out.rglob("*") if p.is_file()]
    big = [p for p in files if p.stat().st_size > LIMIT]
    if big or len(files) > MAX_FILES:
        raise SystemExit(f"Không hợp Pages: {len(files)} file, quá cỡ: {[str(p) for p in big]}")
    total = sum(p.stat().st_size for p in files) / 1024 / 1024
    print(f"Xong: {out} · {len(files)} file · {total:.0f} MB · {'BẢN THẬT' if args.production else 'bản thử noindex'} · quảng cáo: {ads}")
    if args.split:
        print("Đã cắt file nặng của:", ", ".join(sorted(by_game)) or "không game nào")
    if to_r2:
        print(f"Cần tải {len(to_r2)} file lên R2 ({base}), danh sách: {r2_list}")
    if unavailable:
        print("CHƯA chơi được (thiếu R2):", ", ".join(unavailable))
    return 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    sys.exit(main())
