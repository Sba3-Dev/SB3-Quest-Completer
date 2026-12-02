(() => {
  'use strict';
  const storage = (() => { try { const store = window.localStorage; return { get:(k,f)=>{try{return store.getItem(k)||f}catch(_){return f}}, set:(k,v)=>{try{store.setItem(k,v)}catch(_){}} }; } catch(_) { return { get:(_k,f)=>f, set:()=>{} }; } })();
  const state = { games: [], queue: [], query: '', page: 0, pageSize: 84, theme: storage.get('sb3-theme','red'), user: {}, avatar: '', badgeLoginActive: false };
  const $ = id => document.getElementById(id);
  const api = () => window.pywebview && window.pywebview.api ? window.pywebview.api : null;
  const text = (v, f='') => String(v ?? f);
  const initials = n => text(n,'SB').trim().split(/\s+/).map(x=>x[0]).join('').slice(0,2).toUpperCase() || 'SB';
  const TRANSLATIONS = {
    en: { login_desc:'Sign in with your Discord account to continue.', membership_desc:'Join the server, then return here to verify your membership.', settings_note:'Customize the app color and check for updates.', updates:'Updates', check_updates:'Check for updates', app_color:'App color', language:'Language', support_desc:'Join the official Discord server for help, updates and community support.' },
    ar: { login_desc:'سجّل الدخول بحساب Discord للمتابعة إلى الأداة.', membership_desc:'انضم إلى السيرفر، ثم ارجع إلى هنا للتحقق من عضويتك.', settings_note:'خصص لون الأداة وتحقق من التحديثات.', updates:'التحديثات', check_updates:'التحقق من التحديثات', app_color:'لون الأداة', language:'اللغة', support_desc:'انضم إلى سيرفر Discord الرسمي للحصول على الدعم والتحديثات ومشاركة المجتمع.' },
  };
  function applyLanguage(lang = 'en') {
    const locale = TRANSLATIONS[lang] ? lang : 'en';
    const dictionary = TRANSLATIONS[locale];
    document.documentElement.lang = locale;
    document.documentElement.dir = locale === 'ar' ? 'rtl' : 'ltr';
    document.documentElement.dataset.lang = locale;
    document.querySelectorAll('[data-i18n]').forEach(el => { const key = el.dataset.i18n; if (dictionary[key]) el.textContent = dictionary[key]; });
    document.querySelectorAll('[data-i18n-title]').forEach(el => { const key = el.dataset.i18nTitle; if (dictionary[key]) el.title = dictionary[key]; });
    document.querySelectorAll('.language-choice').forEach(b => b.classList.toggle('active', b.dataset.lang === locale));
  }
  const THEMES = { white:{accent:'#eeeeee',accent2:'#ffffff',danger:'#5b5b5b',line:'#4a4a4a',card:'#292929',cardHover:'#303030',panel:'#202020',input:'#151515',bg:'#0f0f0f',text:'#f2f2f2',dim:'#d4d4d4',muted:'#969696',success:'#9ac7a2'}, black:{accent:'#8b8f99',accent2:'#c3c7ce',danger:'#3c3f47',line:'#30333a',card:'#202124',cardHover:'#24272d',panel:'#15171b',input:'#0f1013',bg:'#090a0c',text:'#eceef2',dim:'#c5c9d1',muted:'#8f96a3',success:'#9abfa4'}, midnight:{accent:'#238fca',accent2:'#58b8e8',danger:'#263e5a',line:'#233e52',card:'#122b3b',cardHover:'#183750',panel:'#0d1d29',input:'#081720',bg:'#071018',text:'#e9f6ff',dim:'#b9d7e9',muted:'#7ea5b8',success:'#8ac4a0'}, graphite:{accent:'#477fbe',accent2:'#78a7df',danger:'#3a4659',line:'#34485e',card:'#17283a',cardHover:'#0b1118',panel:'#121c28',input:'#0d151f',bg:'#0b1118',text:'#e9f1fb',dim:'#bfd1e7',muted:'#8198b2',success:'#91b99e'}, silver:{accent:'#31a9c1',accent2:'#67d2e2',danger:'#31505a',line:'#2e5962',card:'#173339',cardHover:'#1d424b',panel:'#102326',input:'#0b191b',bg:'#081214',text:'#e9fbfd',dim:'#c1e1e5',muted:'#7ea8ad',success:'#8fc4a0'}, red:{accent:'#8f1d2d',accent2:'#b52a3c',danger:'#3a1017',line:'#4a2530',card:'#151011',cardHover:'#211316',panel:'#0d0b0c',input:'#090808',bg:'#100609',text:'#f4eeee',dim:'#c8b9ba',muted:'#8c797b',success:'#82a98c'}, purple:{accent:'#8f5ac2',accent2:'#bd8ae8',danger:'#442b5e',line:'#49365f',card:'#2a1b3b',cardHover:'#362447',panel:'#1b1026',input:'#120a19',bg:'#0e0915',text:'#f4edff',dim:'#d0bee5',muted:'#9d87b4',success:'#9cc3a4'}, turquoise:{accent:'#36a9a4',accent2:'#69d4c8',danger:'#285650',line:'#285953',card:'#163733',cardHover:'#1d4542',panel:'#0e2422',input:'#091614',bg:'#071211',text:'#e8fffc',dim:'#b8ded8',muted:'#7eaaa4',success:'#91c6a0'} };
  const hexRgb = v => { const hex=String(v||'').replace('#',''); return /^[0-9a-f]{6}$/i.test(hex)?`${parseInt(hex.slice(0,2),16)},${parseInt(hex.slice(2,4),16)},${parseInt(hex.slice(4,6),16)}`:'199,46,73'; };

  function applyTheme(name) {
    state.theme = THEMES[name] ? name : 'red';
    const t = THEMES[state.theme], r = document.documentElement;
    Object.entries(t).forEach(([k,v]) => {
      const c = k === 'accent2' ? 'accent-2' : k.replace(/[A-Z]/g, m => `-${m.toLowerCase()}`);
      r.style.setProperty(`--${c}`, v);
    });
    r.style.setProperty('--accent-rgb', hexRgb(t.accent));
    r.style.setProperty('--accent-2-rgb', hexRgb(t.accent2));
    document.documentElement.dataset.theme = state.theme;
    storage.set('sb3-theme', state.theme);
    api()?.save_theme?.(state.theme);
    document.querySelectorAll('[data-theme]').forEach(b => b.classList.toggle('active', b.dataset.theme === state.theme));
  }

  function toast(m) {
    const el = $('toast'); el.textContent = m; el.classList.add('show');
    clearTimeout(toast.timer); toast.timer = setTimeout(() => el.classList.remove('show'), 2400);
  }

  function showScreen(name) {
    state.screen = name;
    $('splash-screen').hidden = name !== 'splash';
    $('auth-screen').hidden = !['login','membership','update'].includes(name);
    $('dashboard').hidden = name !== 'main';
    $('login-panel').hidden = name !== 'login';
    $('membership-panel').hidden = name !== 'membership';
    $('update-panel').hidden = name !== 'update';
  }

  function setMembershipBusy(busy, message = '') {
    const button = $('refresh-membership');
    const status = $('membership-status');
    if (button) button.disabled = Boolean(busy);
    if (status && message) status.textContent = message;
  }

  function setAvatar(url, user = {}) {
    state.user = user; state.avatar = url || '';
    const img = $('account-avatar'), mi = $('menu-avatar'), fb = $('account-initials');
    const n = user.global_name || user.username || 'SB';
    fb.textContent = initials(n);
    $('menu-name').textContent = text(n, 'Discord user');
    $('menu-handle').textContent = (user.username && user.username !== n) ? `@${user.username}` : '';
    if (url) {
      img.src = url; mi.src = url; img.hidden = false; mi.hidden = false; fb.hidden = true;
      img.onerror = () => { img.hidden = true; fb.hidden = false; };
      mi.onerror = () => { mi.hidden = true; };
    }
  }

  function renderGames() {
    const grid = $('game-grid'), q = state.query.trim().toLowerCase();
    const src = q ? state.games : state.games.filter(x => x.hasIcon);
    const f = src.filter(x => `${x.name} ${x.id} ${x.platform||''}`.toLowerCase().includes(q));
    const end = Math.min(f.length, (state.page+1)*state.pageSize);
    grid.replaceChildren();
    if (!state.games.length) {
      for (let i=0;i<6;i++){const s=document.createElement('div');s.className='skeleton';grid.append(s)}
      return;
    }
    if (!f.length) {
      const e = document.createElement('div'); e.className='empty-queue'; e.textContent='No games match your search.';
      grid.append(e); return;
    }
    f.slice(0, end).forEach(game => {
      const c = document.createElement('article'); c.className='game-card';
      const ic = document.createElement('div'); ic.className='game-icon'; ic.textContent = initials(game.name);
      if (game.icon) {
        const im = document.createElement('img'); im.src = game.icon; im.alt = '';
        im.onerror = () => { game.hasIcon=false; if (q) { im.remove(); } else { c.remove(); } };
        ic.replaceChildren(im);
      }
      const t = document.createElement('h3'); t.textContent = text(game.name, 'Game');
      const m = document.createElement('p'); m.textContent = text(game.platform, 'Verified PC launcher');
      const b = document.createElement('button'); b.className='primary-button'; b.type='button'; b.textContent='Add';
      b.onclick = () => { api()?.add_to_queue?.(String(game.id)); addQueue(game); };
      c.append(ic, t, m, b); grid.append(c);
    });
    $('library-count').textContent = `Showing ${end.toLocaleString()} of ${f.length.toLocaleString()}`;
    $('load-more').hidden = end >= f.length;
  }

  function addQueue(game) {
    if (state.queue.some(x => String(x.id) === String(game.id))) return toast('Already in queue');
    state.queue.push(game); renderQueue(); toast(`Added: ${text(game.name, 'Game')}`);
  }

  function formatElapsed(s) {
    const t = Math.max(0, Math.floor(Number(s)||0));
    return `${String(Math.floor(t/60)).padStart(2,'0')}:${String(t%60).padStart(2,'0')}`;
  }

  function tickRunningTimers() {
    state.queue.forEach(game => {
      if (!game.running) return;
      game.elapsed = (Number(game.elapsed)||0) + 1;
      const el = document.querySelector(`[data-queue-id="${String(game.id)}"] .queue-state`);
      if (el) el.textContent = `Running · ${formatElapsed(game.elapsed)}`;
    });
  }

  function renderQueue() {
    const l = $('queue-list'); l.replaceChildren();
    $('queue-count').textContent = `${state.queue.length} selected`;
    $('stop-all').hidden = !state.queue.length;
    if (!state.queue.length) {
      const e = document.createElement('div'); e.className='empty-queue'; e.textContent='Your queue is empty.';
      l.append(e); return;
    }
    state.queue.forEach(game => {
      const r = document.createElement('div'); r.className='queue-item'; r.dataset.queueId = String(game.id);
      const info = document.createElement('div'); info.className='queue-info';
      const n = document.createElement('strong'); n.textContent = text(game.name, 'Game');
      const m = document.createElement('span'); m.className='queue-state';
      m.textContent = game.running ? `Running · ${formatElapsed(game.elapsed)}` : 'Ready';
      info.append(n, m);
      const run = document.createElement('button');
      run.className = `queue-action${game.running ? ' stop' : ''}`;
      run.textContent = game.running ? 'Stop' : 'Run';
      run.onclick = () => {
        const b = api();
        if (game.running) {
          b?.stop_quest?.(String(game.id)); game.running=false; game.elapsed=0;
        } else {
          const s = b?.run_quest?.(String(game.id));
          if (s === false) return;
          game.running = true; game.elapsed = 0;
        }
        renderQueue();
      };
      const rm = document.createElement('button');
      rm.className='remove-action'; rm.textContent='×';
      rm.onclick = () => {
        api()?.remove_from_queue?.(String(game.id));
        state.queue = state.queue.filter(x => String(x.id) !== String(game.id));
        renderQueue();
      };
      r.append(info, run, rm); l.append(r);
    });
  }

  function setGames(games) {
    state.games = (Array.isArray(games) ? games : []).map(g => ({
      id: g.id,
      name: g.name || g._public_name,
      platform: g.platform || g._platforms?.[0],
      icon: g.icon || g.icon_url,
      hasIcon: g.has_icon !== false && Boolean(g.icon || g.icon_url),
    }));
    state.page = 0; renderGames();
  }

  function bootstrap(data) {
    if (!data) return;
    if (data.theme && THEMES[data.theme]) applyTheme(data.theme);
    if (data.version) {
      $('version-text').textContent = `v${data.version}`;
      $('brand-version').textContent = `v${data.version}`;
      $('auth-version').textContent = `v${data.version}`;
      $('current-version').textContent = `v${data.version}`;
    }
    if ($('user-count-value') && Number.isFinite(Number(data.user_count))) {
      $('user-count-value').textContent = Number(data.user_count).toLocaleString();
    }
    if (data.games) setGames(data.games);
    if (data.queue) { state.queue = data.queue; renderQueue(); }
    setAvatar(data.avatar, data.user || {});
  }

  let healthInFlight = false;
  const AUTH_CHECK_TIMEOUT_MS = 45000;
  function resetToLoginAfterTimeout() {
    showScreen('login');
    const status = $('auth-status');
    if (status) status.textContent = 'The sign-in check timed out. Your session was kept. Please retry.';
    toast('Sign-in check timed out. Your session was kept.');
  }
  function applyHealth(r) {
    if (!r || r.status === 'hold') return;
    if (r.status === 'timeout') { resetToLoginAfterTimeout(); return; }
    if (r.latest) $('new-version').textContent = `v${r.latest}`;
    if (r.status === 'update') showScreen('update');
    else if (r.status === 'membership') showScreen('membership');
    else if (r.status === 'login') showScreen('login');
    else if (r.status === 'main') showScreen('main');
  }
  async function healthTick() {
    const b = api();
    if (!b?.health_check || healthInFlight || !['splash','login','membership','main','update'].includes(state.screen)) return;
    healthInFlight = true;
    let timeoutId;
    try {
      const result = await Promise.race([
        b.health_check(true),
        new Promise(resolve => { timeoutId = setTimeout(() => resolve({ status: 'timeout' }), AUTH_CHECK_TIMEOUT_MS); }),
      ]);
      applyHealth(result);
    }
    catch (e) { console.warn('Health check failed:', e); }
    finally {
      if (timeoutId) clearTimeout(timeoutId);
      healthInFlight = false;
    }
  }

  async function checkUpdates() {
    const s = $('settings-update-status'); s.textContent = 'Checking for updates…';
    try {
      const r = await api()?.check_updates?.();
      if (r?.status === 'update') { s.textContent = 'A new update is available.'; applyHealth(r); }
      else if (r?.status === 'up_to_date') s.textContent = 'You are up to date.';
      else s.textContent = 'Could not check for updates.';
    } catch (_e) { s.textContent = 'Could not check for updates.'; }
  }

  function showSupport() { $('support-modal').hidden = false; $('account-menu').hidden = true; }

  // ========== [نظام الشارات] ==========
  const badgeSelection = { variety: null, time: null, hypesquad: null };
  let badgeLoggedIn = false;
  let badgeRunning = false;
  let badgeScanData = null;

  function updateBadgeMeta(section) {
    const meta = $(section + '-meta'); if (!meta) return;
    const sel = badgeSelection[section];
    if (!sel) {
      meta.textContent = section === 'variety' ? '0 games' : section === 'time' ? '0 hrs' : 'None';
      return;
    }
    if (section === 'variety') meta.textContent = sel.value + ' games';
    else if (section === 'time') meta.textContent = parseInt(sel.value, 10).toLocaleString() + ' hrs';
    else meta.textContent = sel.name;
  }

  function bindBadgeTiles() {
    document.querySelectorAll('.badge-group').forEach(group => {
      const section = group.dataset.section;
      group.querySelectorAll('.badge-tile').forEach(tile => {
        tile.addEventListener('click', () => {
          if (tile.classList.contains('selected')) {
            tile.classList.remove('selected');
            badgeSelection[section] = null;
          } else {
            group.querySelectorAll('.badge-tile.selected').forEach(t => t.classList.remove('selected'));
            tile.classList.add('selected');
            badgeSelection[section] = {
              value: tile.dataset.value,
              name: tile.querySelector('.badge-name')?.textContent || tile.dataset.value,
            };
          }
          updateBadgeMeta(section);
          updateBadgesStatus();
        });
      });
    });
  }

  function setupBadgeCarousels() {
    document.querySelectorAll('.badge-row-wrapper').forEach(wrapper => {
      const row = wrapper.querySelector('.badge-row');
      const leftBtn = wrapper.querySelector('.badge-nav-left');
      const rightBtn = wrapper.querySelector('.badge-nav-right');
      if (!row || !leftBtn || !rightBtn) return;
      if (row.classList.contains('badge-row-3')) return;

      let lastX = null;
      const update = cx => {
        if (cx === null) { leftBtn.classList.remove('visible'); rightBtn.classList.remove('visible'); return; }
        const rect = wrapper.getBoundingClientRect();
        const x = cx - rect.left;
        const zone = rect.width * 0.35;
        const canLeft = row.scrollLeft > 2;
        const canRight = row.scrollLeft < (row.scrollWidth - row.clientWidth - 2);
        if (x < zone && canLeft) { leftBtn.classList.add('visible'); rightBtn.classList.remove('visible'); }
        else if (x > rect.width - zone && canRight) { rightBtn.classList.add('visible'); leftBtn.classList.remove('visible'); }
        else { leftBtn.classList.remove('visible'); rightBtn.classList.remove('visible'); }
      };
      wrapper.addEventListener('mousemove', e => { lastX = e.clientX; update(e.clientX); });
      wrapper.addEventListener('mouseleave', () => { lastX = null; update(null); });
      row.addEventListener('scroll', () => { if (lastX !== null) update(lastX); });
      const step = () => { const t = row.querySelector('.badge-tile'); return t ? t.offsetWidth + 8 : 100; };
      leftBtn.addEventListener('click', e => { e.stopPropagation(); row.scrollBy({ left: -step(), behavior: 'smooth' }); });
      rightBtn.addEventListener('click', e => { e.stopPropagation(); row.scrollBy({ left: step(), behavior: 'smooth' }); });
    });
  }

  function updateBadgesStatus() {
    const count = [badgeSelection.variety, badgeSelection.time, badgeSelection.hypesquad].filter(Boolean).length;
    const status = $('badges-status');
    if (!status || !$('badges-action-btn')) return;
    if (badgeRunning) return;
    status.textContent = count === 0 ? 'Select at least one badge to start.' : `Ready: ${count} section(s) selected.`;
  }

  function updateBadgesUserInfo() {
    const user = state.user || {};
    const name = user.global_name || user.username || 'User';
    const handle = user.username ? '@' + user.username : '';
    const ne = $('badges-user-name'), he = $('badges-user-handle'), ae = $('badges-user-avatar');
    if (ne) ne.textContent = name;
    if (he) he.textContent = handle;
    if (ae && state.avatar) ae.src = state.avatar;
  }

  function renderScanResult(data) {
    const wrap = $('badges-scan-result'), body = $('badges-scan-body');
    if (!wrap || !body) return;
    wrap.hidden = false;
    badgeScanData = data;

    if (!data || !data.ok) {
      body.innerHTML = `<div class="badges-scan-error">Scan failed: ${text(data?.error, 'unknown')}</div>`;
      return;
    }

    const v = data.variety || {};
    const t = data.time || {};
    const hs = data.hypesquad;

    const cell = (kind, value, unit) => `
      <span class="badges-stats-cell ${kind}">
        <b>${value}</b><small>${unit}</small>
      </span>`;

    const rows = [];

    if (data.catalog_error === 'catalog_404_need_newer_build') {
      rows.push(`<div class="badges-scan-hint" style="border-top:0; margin-top:0; padding-top:0;">
        Badge catalog is unavailable (needs newer Discord build). Showing local history only.
      </div>`);
    }

    rows.push(`
      <div class="badges-stats-row header">
        <span>Category</span>
        <span style="text-align:center">Earned</span>
        <span style="text-align:center">Pending</span>
        <span style="text-align:center">Remaining</span>
      </div>
    `);

    rows.push(`
      <div class="badges-stats-row">
        <span class="badges-stats-name">🎮 Variety</span>
        ${cell('earned', v.earned ?? 0, 'games')}
        ${cell('pending', v.pending ?? 0, 'games')}
        ${cell('remaining', v.remaining ?? 0, v.next_threshold ? '→ ' + v.next_threshold : '—')}
      </div>
    `);

    rows.push(`
      <div class="badges-stats-row">
        <span class="badges-stats-name">⏱️ Time</span>
        ${cell('earned', t.earned ?? 0, 'hrs')}
        ${cell('pending', t.pending ?? 0, 'hrs')}
        ${cell('remaining', t.remaining ?? 0, t.next_threshold ? '→ ' + t.next_threshold : '—')}
      </div>
    `);

    if (hs) {
      rows.push(`
        <div class="badges-stats-row">
          <span class="badges-stats-name">🛡️ HypeSquad</span>
          <span class="badges-stats-cell earned hypesquad-full"><b>✓ ${hs}</b><small>joined</small></span>
        </div>
      `);
    } else {
      rows.push(`
        <div class="badges-stats-row">
          <span class="badges-stats-name">🛡️ HypeSquad</span>
          <span class="badges-stats-cell pending hypesquad-full"><b>Not joined</b><small>—</small></span>
        </div>
      `);
    }

    rows.push(`
      <div class="badges-scan-hint">
        <b>Earned</b> = confirmed by Discord ·
        <b>Pending</b> = sent by this tool, not yet counted ·
        <b>Remaining</b> = until next tier. Pending badges usually appear in 1–3 days.
      </div>
    `);

    body.innerHTML = rows.join('');
  }

  async function scanAccountBadges() {
    const btn = $('badges-scan-btn');
    if (btn) { btn.disabled = true; btn.textContent = 'Scanning…'; }
    try {
      const bridge = api();
      if (!bridge?.check_account_badges) { toast('Bridge not ready.'); return; }
      const result = await bridge.check_account_badges();
      renderScanResult(result);
    } catch (e) {
      renderScanResult({ ok: false, error: e?.message || String(e) });
    } finally {
      if (btn) { btn.disabled = false; btn.textContent = 'Re-check'; }
    }
  }

  async function clearBadgeHistory() {
    const btn = $('badges-clear-btn'); if (!btn) return;
    if (!confirm('Clear local badge history? This will reset Pending to 0.')) return;
    btn.disabled = true; btn.textContent = 'Clearing…';
    try {
      const bridge = api();
      if (bridge?.clear_badge_history) {
        await bridge.clear_badge_history();
        toast('History cleared');
        await scanAccountBadges();
      }
    } catch (e) {
      toast('Error: ' + (e?.message || e));
    } finally {
      btn.disabled = false; btn.textContent = 'Clear history';
    }
  }

  function showBadgeLoginPanel() {
    badgeLoggedIn = false;
    $('badges-login-panel').hidden = false;
    $('badges-select-panel').hidden = true;
  }

  function showBadgeSelectPanel() {
    badgeLoggedIn = true;
    $('badges-login-panel').hidden = true;
    $('badges-select-panel').hidden = false;
    updateBadgesStatus();
    setupBadgeCarousels();
    if (!badgeScanData) scanAccountBadges();
  }

  function showBadges() {
    $('badges-modal').hidden = false;
    $('account-menu').hidden = true;
    updateBadgesUserInfo();
    try {
      const result = api()?.badge_login_state?.();
      if (result && typeof result.then === 'function') {
        result.then(r => {
          if (r?.authenticated) showBadgeSelectPanel(); else showBadgeLoginPanel();
        }).catch(() => showBadgeLoginPanel());
      } else if (result?.authenticated) {
        showBadgeSelectPanel();
      } else {
        showBadgeLoginPanel();
      }
    } catch (_) {
      showBadgeLoginPanel();
    }
  }

  async function loginDiscordWeb() {
    const btn = $('badges-login-btn'); if (!btn) return;
    btn.disabled = true; btn.textContent = 'Opening Discord login…';
    state.badgeLoginActive = true;
    document.body.classList.add('badge-login-active');
    try {
      const bridge = api();
      if (!bridge?.login_discord_web) {
        btn.disabled = false; btn.textContent = 'Login to Discord Web';
        state.badgeLoginActive = false;
        document.body.classList.remove('badge-login-active');
        toast('Bridge not ready.');
        return;
      }
      const result = await bridge.login_discord_web();
      if (!result?.ok) {
        toast('Login failed: ' + (result?.error || 'unknown'));
        btn.disabled = false; btn.textContent = 'Login to Discord Web';
        state.badgeLoginActive = false;
        document.body.classList.remove('badge-login-active');
      }
    } catch (e) {
      toast('Login error: ' + (e?.message || e));
      btn.disabled = false; btn.textContent = 'Login to Discord Web';
      state.badgeLoginActive = false;
      document.body.classList.remove('badge-login-active');
    }
  }

  function onBadgeLoginResult(result) {
    const btn = $('badges-login-btn');
    if (btn) { btn.disabled = false; btn.textContent = 'Login to Discord Web'; }
    state.badgeLoginActive = false;
    document.body.classList.remove('badge-login-active');
    if (result?.ok) {
      showBadgeSelectPanel();
      toast('Logged in to Discord Web');
    } else {
      showBadgeLoginPanel();
      const error = result?.error || 'unknown';
      if (error === 'empty_token') toast('Discord sign-in could not be confirmed. Close the Discord window and try again.');
      else if (error === 'timeout') toast('Discord sign-in timed out. Finish signing in in the Discord window and try again.');
      else if (error === 'no_result_file') toast('Discord login helper returned no result. Update the app and try again.');
      else if (error.startsWith('worker_exit_')) toast('Discord login helper stopped unexpectedly. Update the app and try again (' + error + ').');
      else toast('Login failed: ' + error);
    }
  }

  function setBadgeButton(mode) {
    const btn = $('badges-action-btn');
    if (!btn) return;
    if (mode === 'running') {
      btn.textContent = 'Cancel';
      btn.classList.add('cancel');
      badgeRunning = true;
    } else {
      btn.textContent = 'Start Selected Badges';
      btn.classList.remove('cancel');
      badgeRunning = false;
    }
  }

  function startBadgeCompletion() {
    const bridge = api();
    if (!bridge?.start_badge_completion) { toast('Bridge not ready.'); return; }
    if (!badgeLoggedIn) { toast('Please login to Discord Web first.'); return; }

    const sections = [];
    if (badgeSelection.variety) sections.push({ type: 'variety', value: parseInt(badgeSelection.variety.value, 10) });
    if (badgeSelection.time) sections.push({ type: 'time', value: parseInt(badgeSelection.time.value, 10) });
    if (badgeSelection.hypesquad) sections.push({ type: 'hypesquad', value: badgeSelection.hypesquad.value });
    if (!sections.length) { toast('Please select at least one badge'); return; }

    $('badges-progress-area').hidden = false;
    sections.forEach(s => { const row = $(s.type + '-progress-row'); if (row) row.hidden = false; });

    bridge.start_badge_completion({ sections }).then(response => {
      if (response && response.ok) {
        setBadgeButton('running');
        $('badges-status').textContent = 'Badge system running…';
        toast('Badge system started');
      } else {
        const err = response?.error || 'unknown';
        if (err === 'not_authenticated') {
          showBadgeLoginPanel();
          toast('Session expired. Please login again.');
        } else {
          toast('Error: ' + err);
        }
      }
    }).catch(err => toast('Error: ' + (err?.message || err)));
  }

  function cancelBadgeCompletion() {
    if (api()?.stop_badge_completion) api().stop_badge_completion();
    setBadgeButton('idle');
    $('badges-progress-area').hidden = true;
    $('badges-status').textContent = 'Cancelled.';
    toast('Badge system cancelled');
  }

  function onBadgeActionClick() {
    if (badgeRunning) cancelBadgeCompletion();
    else startBadgeCompletion();
  }

  window.updateBadgeProgress = function(section, current, total, remaining) {
    const row = $(section + '-progress-row'); if (row) row.hidden = false;
    const p = $(section + '-progress'), t = $(section + '-timer');
    if (p) { p.max = total; p.value = current; }
    if (t) t.textContent = remaining + 's';
  };

  window.showBadgeError = function(message) {
    toast('Badge Error: ' + message);
    setBadgeButton('idle');
    $('badges-progress-area').hidden = true;
    $('badges-status').textContent = 'Error: ' + message;
  };

  window.badgeCompletionDone = function() {
    setBadgeButton('idle');
    $('badges-progress-area').hidden = true;
    $('badges-status').textContent = 'Badge system completed. Check your Discord in 1-3 days.';
    toast('Badge system completed');
    scanAccountBadges();
  };
  // ========== [نهاية نظام الشارات] ==========

  function action(name) {
    if (name === 'logout') { $('logout-modal').hidden = false; $('account-menu').hidden = true; }
    else if (name === 'support') showSupport();
    else if (name === 'settings') { $('settings-modal').hidden = false; $('account-menu').hidden = true; }
  }

  // ---- Event bindings ----
  $('search').addEventListener('input', e => { state.query = e.target.value; state.page = 0; renderGames(); });
  $('load-more').addEventListener('click', () => { state.page++; renderGames(); });
  $('stop-all').addEventListener('click', () => { api()?.stop_all?.(); state.queue.forEach(x => x.running = false); renderQueue(); });
  $('account-button').onclick = () => { $('account-menu').hidden = !$('account-menu').hidden; };
  $('close-menu').onclick = () => { $('account-menu').hidden = true; };
  document.querySelectorAll('[data-account-action]').forEach(b => b.onclick = () => { action(b.dataset.accountAction); });
  $('close-settings').onclick = () => { $('settings-modal').hidden = true; };
  $('settings-modal').addEventListener('click', e => { if (e.target.id === 'settings-modal') $('settings-modal').hidden = true; });
  document.querySelectorAll('[data-theme]').forEach(b => b.onclick = () => applyTheme(b.dataset.theme));
  $('check-updates').onclick = checkUpdates;
  document.querySelectorAll('.language-choice').forEach(button => button.onclick = () => {
    const lang = button.dataset.lang || 'en';
    applyLanguage(lang);
    api()?.save_language?.(lang);
  });
  $('close-support').onclick = () => { $('support-modal').hidden = true; };
  $('support-modal').addEventListener('click', e => { if (e.target.id === 'support-modal') $('support-modal').hidden = true; });
  $('join-support').onclick = () => api()?.open_support?.() || toast('Opening support server');
  $('badges-button').onclick = showBadges;
  $('close-badges').onclick = () => { $('badges-modal').hidden = true; };
  $('badges-modal').addEventListener('click', e => { if (e.target.id === 'badges-modal') $('badges-modal').hidden = true; });
  $('badges-login-btn').addEventListener('click', loginDiscordWeb);
  $('badges-action-btn').addEventListener('click', onBadgeActionClick);
  const scanBtn = $('badges-scan-btn'); if (scanBtn) scanBtn.addEventListener('click', scanAccountBadges);
  const clearBtn = $('badges-clear-btn'); if (clearBtn) clearBtn.addEventListener('click', clearBadgeHistory);
  $('logout-button').onclick = () => { $('logout-modal').hidden = false; };
  $('confirm-logout').onclick = () => { $('logout-modal').hidden = true; api()?.logout?.(); showScreen('login'); };
  $('cancel-logout').onclick = () => { $('logout-modal').hidden = true; };
  $('logout-modal').addEventListener('click', e => { if (e.target.id === 'logout-modal') $('logout-modal').hidden = true; });
  $('login-button').onclick = () => api()?.open_login?.() || toast('Opening Discord login');
  $('join-button').onclick = () => api()?.open_support?.() || toast('Opening support server');
  $('refresh-membership').onclick = async () => {
    const bridge = api();
    if (!bridge?.refresh_membership) { toast('Bridge not ready.'); return; }
    setMembershipBusy(true, 'Checking your server membership…');
    try {
      const result = await bridge.refresh_membership();
      if (result?.ok === false) setMembershipBusy(false, result.error || 'Could not check membership.');
    } catch (e) {
      setMembershipBusy(false, 'Could not check membership.');
      toast(e?.message || 'Membership check failed');
    }
  };
  $('update-button').onclick = () => api()?.install_update?.() || toast('Starting update download');
  $('cancel-update').onclick = () => api()?.cancel_update?.() || toast('Cancelling update');
  $('window-minimize').onclick = () => api()?.minimize_window?.();
  $('window-maximize').onclick = () => api()?.toggle_maximize?.();
  $('window-close').onclick = () => api()?.close_window?.();

  // ========== [Global drag: drag from empty areas] ==========
  let dragState = null;
  const NON_DRAG = 'button, input, select, textarea, a, label, [contenteditable="true"], .badge-tile, .game-card, .queue-item, .window-controls, .account-menu, .theme-choice, .modal-backdrop, progress, video, audio, iframe, [data-no-drag], .badge-nav-arrow, .badges-scan-btn';
  document.addEventListener('mousedown', e => {
    if (e.button !== 0) return;
    if (e.target.closest(NON_DRAG)) return;
    if (window.getSelection && window.getSelection().toString()) return;
    dragState = { x: e.screenX, y: e.screenY };
    e.preventDefault();
  });
  document.addEventListener('mousemove', e => {
    if (!dragState) return;
    const dx = e.screenX - dragState.x, dy = e.screenY - dragState.y;
    if (dx || dy) {
      api()?.move_window?.(dx, dy);
      dragState = { x: e.screenX, y: e.screenY };
    }
  });
  document.addEventListener('mouseup', () => { dragState = null; });
  // ========== [End global drag] ==========

  window.sb3Web = {
    bootstrap,
    setGames,
    setQueue: q => { state.queue = q || []; renderQueue(); },
    notify: toast,
    showScreen,
    onBadgeLoginResult,
    setMembershipBusy,
  };

  applyTheme(state.theme);
  showScreen('splash');
  renderGames();
  renderQueue();
  bindBadgeTiles();
  setupBadgeCarousels();

  setInterval(() => {
    if (state.badgeLoginActive) return;
    tickRunningTimers();
    healthTick();
  }, 1000);

  let startupFallbackTimer = setTimeout(() => {
    if (state.screen === 'splash') {
      showScreen('login');
      toast('Starting sign-in…');
      healthTick();
    }
  }, 5000);

  window.addEventListener('pywebviewready', async () => {
    try {
      const bridge = api();
      if (!bridge?.bootstrap) throw new Error('WebView bridge is unavailable');
      const data = await bridge.bootstrap();
      if (!data || typeof data !== 'object') throw new Error('WebView bootstrap returned no state');
      clearTimeout(startupFallbackTimer);
      bootstrap(data);
      if (data.language && typeof applyLanguage === 'function') applyLanguage(data.language);
      bridge?.refresh_library?.();
      healthTick();
    } catch (e) {
      console.error('WebView startup failed:', e);
      showScreen('login');
      const status = $('auth-status');
      if (status) status.textContent = 'Could not initialize the app bridge. Check your connection and retry.';
      healthTick();
      toast('Web interface is running in safe preview mode');
    }
  });
})();
