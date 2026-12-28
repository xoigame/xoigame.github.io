// XOI GAME web: MỘT chỗ cấu hình quảng cáo cho cả trang. Mặc định TẮT.
// mode: 'off' (không có ô, không gọi gì) · 'sample' (ô mẫu ghi "Ad", không gọi mạng) · 'live' (AdSense/H5, cần client).
// Bản thử Cloudflare do tools/web/build.py ghi đè file này trong dist/ (không sửa file gốc).
window.XOI_CONFIG = {
  ads: {
    mode: 'off',
    client: '',                                 // mã AdSense, điền sau khi được duyệt
    test: false,                                // true: Google hiện quảng cáo thử (data-adbreak-test), dùng để kiểm trước khi chạy thật
    slots: { 'home-mid': '', 'game-mid': '' },  // mã từng ô (data-ad-slot)
    interstitialGapSec: 90,                     // quảng cáo xen màn cách nhau tối thiểu
    frequencyHint: '120s'                       // H5 Games Ads: data-ad-frequency-hint
  }
};
