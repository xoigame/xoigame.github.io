# Web chơi game trên Cloudflare

Số liệu đọc từ tài liệu ngày 2026-12-26; xem lại link trước khi làm thật.

## Xem bản thử ở máy

```powershell
powershell -ExecutionPolicy Bypass -File tools\web\xem-thu.ps1 -Full
```

Mở `http://localhost:8787/`. `-Full` cắt file nặng để chơi được cả 5 game Unity. Bỏ `-Full` là đúng cách dựng "chưa có R2": 5 game đó ghi *Not in this preview yet*. Thêm `-Lan` để mở từ điện thoại cùng Wi-Fi.

| Lệnh | Ra gì |
|---|---|
| `python tools/web/build.py` | `dist/` bản thử: noindex toàn bộ, ô quảng cáo mẫu |
| `python tools/web/build.py --split` | như trên, file nặng cắt mảnh 24 MiB, không cần R2 |
| `python tools/web/build.py --production` | bản thật; còn game thiếu chỗ chứa file nặng thì dừng |

## Giới hạn gói miễn phí

| | Số | Nguồn |
|---|---|---|
| Pages: một file | 25 MiB | [Pages limits](https://developers.cloudflare.com/pages/platform/limits/) |
| Pages: số file mỗi site | 20.000 (bản dựng này ~1.700) | như trên |
| Pages: lượt build/tháng | 500 | như trên |
| R2: lưu trữ | 10 GB-tháng | [R2 pricing](https://developers.cloudflare.com/r2/pricing/) |
| R2: lượt ghi (Class A) / đọc (Class B) mỗi tháng | 1 triệu / 10 triệu | như trên |
| R2: băng thông ra | miễn phí | như trên |

R2 phải qua bước thanh toán để thêm gói (subscription), kể cả khi dùng trong mức miễn phí ([R2 get started](https://developers.cloudflare.com/r2/get-started/)). Cloudflare hiện khuyên site tĩnh mới dùng Workers Static Assets; bản này làm theo Pages ([Direct Upload](https://developers.cloudflare.com/pages/get-started/direct-upload/)).

## Đưa lên địa chỉ tạm `*.pages.dev` (chưa đụng tên miền)

Địa chỉ này công khai (có noindex). Đăng ký tài khoản tại dash.cloudflare.com, rồi:

```powershell
npx wrangler login
```
```powershell
python tools/web/build.py --split
```
```powershell
npx wrangler pages project create xoigame-web --production-branch main
```
```powershell
npx wrangler pages deploy dist --project-name xoigame-web --branch preview
```

Project tạo kiểu Direct Upload không chuyển sang nối Git được sau này. Muốn tự dựng khi push thì tạo project nối GitHub ngay từ đầu: build command `python tools/web/build.py --production --split`, output `dist`.

## File nặng: R2 hay cắt mảnh

5 game Unity đều có file quá 25 MiB.

* **Cắt mảnh** (`--split`): không cần R2, không cần thẻ. Đổi lại mỗi lần đăng tải lên nhiều hơn.
* **R2**: tạo bucket, gắn tên miền riêng (vd `files.xoigame.com`, tên miền phải nằm trong cùng tài khoản Cloudflare). Địa chỉ `r2.dev` bị bóp tốc độ, chỉ để thử ([public buckets](https://developers.cloudflare.com/r2/buckets/public-buckets/)).
  1. Điền `assetBase` trong `tools/web/web.config.json` (hoặc biến `XOI_ASSET_BASE`), chạy `build.py`.
  2. Tải các file liệt kê trong `dist-r2.txt` lên bucket, **giữ nguyên đường dẫn**. File lấy từ repo; `wrangler r2 object put` và trang dashboard có trần cỡ file, file lớn thì dùng `rclone`.
  3. Đặt CORS ([hướng dẫn](https://developers.cloudflare.com/r2/buckets/cors/)): `[{"AllowedOrigins":["https://xoigame.com","https://xoigame-web.pages.dev"],"AllowedMethods":["GET","HEAD"],"AllowedHeaders":["*"]}]`

## Chuyển thật xoigame.com (khi đã duyệt)

1. **Chép đủ DNS trước.** Ở Porkbun, lưu lại mọi bản ghi (chụp màn hình). Hiện có: 4 bản ghi A của GitHub Pages, CNAME `www` → `xoigame.github.io`, 2 MX `fwd1.porkbun.com` (10) và `fwd2.porkbun.com` (20), TXT ở gốc.
2. Trong Cloudflare: **Add a site** `xoigame.com` (gói Free). So từng bản ghi Cloudflare tự quét với ảnh vừa chụp, thêm cái thiếu, nhất là **MX và TXT**. MX để *DNS only*.
   Theo [Porkbun](https://kb.porkbun.com/article/47-how-to-use-porkbun-email-when-your-dns-is-hosted-elsewhere), chuyển tiếp email vẫn chạy khi DNS ở nơi khác nếu giữ 2 MX trên và TXT `v=spf1 include:_spf.porkbun.com ~all`.
3. Nếu Porkbun đang bật DNSSEC thì tắt, chờ hết hiệu lực.
4. Ở Porkbun, đổi nameserver sang 2 tên Cloudflare đưa. Chờ Cloudflare báo *Active*.
5. Pages project → **Custom domains** → thêm `xoigame.com` và `www.xoigame.com` ([custom domains](https://developers.cloudflare.com/pages/configuration/custom-domains/)). Cần có một bản deploy production trước.
6. Kiểm: trang chủ, một game, `/app-ads.txt`, `/privacy.html`, `/go/archer/`, gửi thử một thư vào địa chỉ chuyển tiếp.

Khác GitHub Pages: URL đuôi `.html` bị chuyển hướng sang không đuôi (`/privacy.html` → `/privacy`), link cũ vẫn mở được.

**Quay lui:** ở Porkbun đổi nameserver về lại `curitiba`, `fortaleza`, `maceio`, `salvador` (`.ns.porkbun.com`). Đừng tắt GitHub Pages và đừng xoá file `CNAME` cho tới khi bản Cloudflare chạy ổn vài tuần.

## Quảng cáo

Một chỗ cấu hình: `assets/xoi-config.js`, mặc định `mode: 'off'`.

* Ô hiện có: `home-mid` (trang chủ), `game-mid` (trang game, sau *How to play*). Trang game trẻ em không có ô nào.
* Trước khi bật `live`: AdSense được duyệt; thêm `ads.txt` ở gốc; bổ sung quảng cáo/cookie vào chính sách quyền riêng tư; bật bảng xin đồng ý trong AdSense → *Privacy & messaging* (EEA, UK, Thụy Sĩ).
* Xen màn và nhận thưởng: `XoiAds.adBreak({type:'next'|'reward', name, ...})` theo [Ad Placement API](https://developers.google.com/ad-placement). Tài liệu Google yêu cầu thẻ AdSense và game **cùng một trang** ([cấu trúc game](https://developers.google.com/ad-placement/docs/html5-game-structure)), nên game thật sự gắn quảng cáo phải nạp `xoi-config.js` + `ads.js` ngay trong trang chơi của nó. Cầu `postMessage {xoi:'adbreak'}` từ khung game lên trang ngoài chỉ nên coi là đường dự phòng. Chưa game Unity nào gọi.
* Game XOI engine khai `"webAds": true` trong `game.json` thì tự nạp hai file này từ `/assets/` sau vài lượt chơi; đổi mã ở `xoi-config.js` là mọi game nhận, không build lại. Bản ở `/choi-thu/` không bao giờ gọi quảng cáo thật.
* Các bước tác giả tự làm (AdSense, H5 Games Ads, `ads.txt`, bảng đồng ý): `docs/web-ads.md` của hub.
* `test: true` cùng `mode: 'live'`: Google hiện quảng cáo thử.
* Mã `live` trong `ads.js` đã chạy với API giả, **chưa chạy thử** với mạng quảng cáo thật.

## Thêm game (vd game XOI engine)

Chỉ game đã qua `gdh_ready.py` mới đăng.

1. Đặt bản web vào `/<slug>/play/`, ảnh vào `assets/games/`.
2. Thêm một mục vào `assets/games.json`: `slug`, `name`, `genre`, `description`, `image`, `accent`, `status`, `audience`, và `play`: `{"url": "/<slug>/play/", "size": "1 MB", "orientation": "portrait", "category": "puzzle", "howTo": ["..."]}`.
3. `python tools/web/gen_pages.py`: tạo hoặc cập nhật trang game và sitemap. Trang chủ tự có thẻ, bộ lọc.

## Đưa trang mới lên xoigame.com (chốt 2026-12-26)

- **Không cần đổi DNS:** trang chạy được ngay trên GitHub Pages đang dùng. Merge PR vào `main` là xoigame.com đổi thành trang danh sách game; quảng cáo vẫn tắt.
- Quay lại: revert commit merge đó.
- Chuyển sang Cloudflare (các bước ở trên) để sau, khi bật quảng cáo hoặc lượt chơi tăng: GitHub Pages giới hạn mềm 100 GB/tháng.
- Luồng: trang chủ là danh sách game, bấm vào game là vào trang chơi. Nút Android / iOS tự hiện theo `playUrl` / `iosUrl` trong `assets/games.json`; sửa xong chạy `python tools/web/gen_pages.py`.
