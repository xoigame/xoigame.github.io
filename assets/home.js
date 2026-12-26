// Trang chủ = danh sách game: đọc /assets/games.json — game có trường `play` vào lưới đầu (bấm là vào trang chơi),
// game chỉ có app vào "More games for your phone", chưa có gì vào "Coming soon". Thêm game: sửa games.json, không sửa file này.
const playGrid = document.querySelector('#play-grid');
const soonGrid = document.querySelector('#soon-grid');
const appGrid = document.querySelector('#app-grid');

function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text) e.textContent = text;
  return e;
}

const CATEGORY_NAMES = { puzzle: 'Puzzle', brain: 'Brain', action: 'Action' };

// Icon vuông: `icon` riêng > bộ icon ở /get/icons (theo `short`) > icon của bản chơi > ảnh bìa.
function iconOf(game) {
  return game.icon || (game.short ? `/get/icons/${game.short}.webp` : game.play?.icon || game.image);
}

function tile(game, href, label, note) {
  const a = el('a', 'tile');
  a.href = href;
  a.setAttribute('aria-label', `${label} ${game.name}`);
  a.style.setProperty('--card-accent', game.accent);
  a.dataset.text = `${game.name} ${game.genre} ${CATEGORY_NAMES[game.play?.category] || ''}`.toLowerCase();
  a.dataset.category = game.play?.category || '';
  a.dataset.instant = game.play?.demo ? '1' : '';
  const art = el('span', 'tile-art');
  const img = el('img');
  img.alt = ''; img.loading = 'lazy'; img.width = 256; img.height = 256;
  img.addEventListener('error', () => { img.src = game.image; }, { once: true });
  img.src = iconOf(game);
  art.append(img);
  a.append(art, el('span', 'tile-name', game.name.split(':')[0]), el('span', 'tile-note', note));
  return a;
}

function playTile(game) {
  const p = game.play;
  // Bản thử Cloudflare thiếu R2: build.py đặt play.unavailable -> chỉ dẫn về trang giới thiệu.
  if (p.unavailable) return tile(game, `/${game.slug}/`, 'About', 'Not in this preview yet');
  return tile(game, `/${game.slug}/#playnow`, 'Play', p.demo ? 'Plays instantly' : `${p.size} download`);
}

function appTile(game) {
  const where = [game.playUrl && 'Android', game.iosUrl && 'iOS'].filter(Boolean).join(' · ');
  return tile(game, `/${game.slug}/`, 'About', where || game.genre);
}

// Tìm theo tên/thể loại + chip lọc. Chip sinh từ dữ liệu nên thêm thể loại mới không phải sửa trang.
function setUpFinder(playable) {
  const finder = document.querySelector('#finder');
  const search = document.querySelector('#game-search');
  const chips = document.querySelector('#game-chips');
  const empty = document.querySelector('#game-empty');
  const count = document.querySelector('#game-count');
  let filter = 'all';

  function apply() {
    const words = search.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
    let shown = 0;
    for (const card of playGrid.children) {
      const inFilter = filter === 'all' || (filter === 'instant' ? card.dataset.instant : card.dataset.category === filter);
      card.hidden = !(inFilter && words.every((w) => card.dataset.text.includes(w)));
      if (!card.hidden) shown += 1;
    }
    empty.hidden = shown > 0;
    count.textContent = `${shown} games`;
    for (const b of chips.children) b.setAttribute('aria-pressed', String(b.dataset.filter === filter));
  }

  const names = { all: 'All', instant: 'Instant', ...CATEGORY_NAMES };
  const present = new Set(playable.map((g) => g.play.category));
  const keys = ['all', ...(playable.some((g) => g.play.demo) ? ['instant'] : []), ...Object.keys(CATEGORY_NAMES).filter((k) => present.has(k))];
  chips.replaceChildren(...keys.map((key) => {
    const b = el('button', '', names[key]);
    b.type = 'button';
    b.dataset.filter = key;
    b.addEventListener('click', () => { filter = key; apply(); });
    return b;
  }));
  search.addEventListener('input', apply);
  document.querySelector('#game-reset').addEventListener('click', () => { filter = 'all'; search.value = ''; apply(); });
  finder.hidden = false;
  apply();
}

fetch('/assets/games.json?v=lobby-1')
  .then((r) => {
    if (!r.ok) throw new Error('catalog');
    return r.json();
  })
  .then((games) => {
    const playable = games.filter((g) => g.play);
    playGrid.replaceChildren(...playable.map(playTile));
    setUpFinder(playable);
    // Đã lên store mà chưa có bản web -> lưới "Get it on your phone"; chưa lên store -> "Coming soon" (ẩn khi rỗng).
    const onStore = (g) => g.playUrl || g.iosUrl;
    appGrid.replaceChildren(...games.filter((g) => !g.play && onStore(g)).sort((a, b) => (b.released || '').localeCompare(a.released || '')).map(appTile));
    const soon = games.filter((g) => !g.play && !onStore(g));
    soonGrid.replaceChildren(...soon.map(appTile));
    soonGrid.closest('section').hidden = !soon.length;
  })
  .catch(() => {
    playGrid.textContent = 'Could not load the game list. Please refresh the page.';
  });
