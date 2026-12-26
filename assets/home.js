// Trang chủ "vào là chơi": đọc /assets/games.json — game có trường `play` vào lưới "Play in your browser",
// game chưa có bản web vào "Coming soon". Thêm game: sửa games.json, không sửa file này.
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

function playCard(game) {
  const p = game.play;
  const card = el('article', 'play-card');
  card.style.setProperty('--card-accent', game.accent);
  card.dataset.text = `${game.name} ${game.genre} ${CATEGORY_NAMES[p.category] || ''}`.toLowerCase();
  card.dataset.category = p.category || '';
  card.dataset.instant = p.demo ? '1' : '';

  // Bản thử Cloudflare thiếu R2: build.py đặt play.unavailable -> chỉ dẫn về trang giới thiệu.
  const main = el('a', 'play-main');
  main.href = p.unavailable ? `/${game.slug}/` : `/${game.slug}/#playnow`;
  main.setAttribute('aria-label', p.unavailable ? `About ${game.name}` : `Play ${game.name}`);
  const img = el('img');
  img.src = game.image; img.alt = ''; img.loading = 'lazy'; img.width = 800; img.height = 450;
  const badges = el('span', 'play-badges');
  if (p.unavailable) badges.append(el('span', 'badge instant', 'Not in this preview yet'));
  badges.append(el('span', p.demo ? 'badge instant' : 'badge', p.demo ? '⚡ Instant demo' : `⬇ ${p.size}`));
  badges.append(el('span', 'badge', p.orientation === 'landscape' ? '↔ Landscape' : '↕ Portrait'));
  main.append(img, badges, el('span', 'play-chip', p.unavailable ? 'ABOUT' : '▶ PLAY'));

  const body = el('div', 'play-body');
  if (p.icon) {
    const icon = el('img', 'play-icon');
    icon.src = p.icon; icon.alt = ''; icon.loading = 'lazy'; icon.width = 52; icon.height = 52;
    body.append(icon);
  }
  const title = el('div', 'play-title');
  title.append(el('h3', '', game.name), el('p', '', game.genre));
  body.append(title);

  const links = el('div', 'play-links');
  if (game.playUrl) {
    const a = el('a', '', 'Get the app ↗');
    a.href = game.playUrl; a.rel = 'noopener';
    links.append(a);
  }
  const about = el('a', '', 'About the game');
  about.href = `/${game.slug}/`;
  links.append(about);

  card.append(main, body, links);
  return card;
}

function soonCard(game) {
  const a = el('a', 'soon-card');
  a.href = `/${game.slug}/`;
  const img = el('img');
  img.src = game.image; img.alt = ''; img.loading = 'lazy'; img.width = 640; img.height = 400;
  const d = el('div');
  d.append(el('h3', '', game.name), el('p', '', game.genre));
  a.append(img, d);
  return a;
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

  const names = { all: 'All', instant: '⚡ Instant', ...CATEGORY_NAMES };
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

// "Quick pick" không được trỏ vào game chưa chơi được.
function fixHeroPick(playable) {
  const pick = document.querySelector('#hero-pick');
  const current = playable.find((g) => g.slug === pick.dataset.slug);
  if (!current || !current.play.unavailable) return;
  const other = playable.find((g) => !g.play.unavailable);
  if (!other) return;
  pick.href = `/${other.slug}/#playnow`;
  pick.setAttribute('aria-label', `Play ${other.name} now`);
  pick.querySelector('img').src = other.image;
  pick.querySelector('strong').textContent = other.name;
}

fetch('/assets/games.json?v=20261226')
  .then((r) => {
    if (!r.ok) throw new Error('catalog');
    return r.json();
  })
  .then((games) => {
    const playable = games.filter((g) => g.play);
    playGrid.replaceChildren(...playable.map(playCard));
    setUpFinder(playable);
    fixHeroPick(playable);
    // Đã lên store mà chưa có bản web -> lưới "Get it on your phone"; chưa lên store -> "Coming soon" (ẩn khi rỗng).
    const onStore = (g) => g.playUrl || g.iosUrl;
    appGrid.replaceChildren(...games.filter((g) => !g.play && onStore(g)).sort((a, b) => (b.released || '').localeCompare(a.released || '')).map(soonCard));
    const soon = games.filter((g) => !g.play && !onStore(g));
    soonGrid.replaceChildren(...soon.map(soonCard));
    soonGrid.closest('section').hidden = !soon.length;
  })
  .catch(() => {
    playGrid.textContent = 'Could not load the game list. Please refresh the page.';
  });
