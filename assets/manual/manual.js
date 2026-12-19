/* 스쿨보드 매뉴얼 — 화면 동작 (외부 라이브러리 없음) */
(() => {
  'use strict';
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const root = document.documentElement;
  const main = $('#main');
  const SB = window.SB;
  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  const store = {
    get(k, d) { try { const v = localStorage.getItem('sbm.' + k); return v === null ? d : JSON.parse(v); } catch (e) { return d; } },
    set(k, v) { try { localStorage.setItem('sbm.' + k, JSON.stringify(v)); } catch (e) { /* 저장 불가 환경 */ } },
  };

  const chapters = $$('article.chapter:not(.home)');
  const chapterIds = chapters.map((a) => a.id);
  const homeTitle = document.title;
  let current = null;

  /* ───────── 똑똑이 스프라이트 ───────── */
  const sprites = new Set();
  function sprite(el, name, opts = {}) {
    const c = SB.mascot.clips[name];
    if (!el || !c) return null;
    const rows = Math.ceil(c.frames / c.cols);
    el.style.backgroundImage = `url("${c.src}")`;
    el.style.backgroundSize = `${c.cols * 100}% ${rows * 100}%`;
    const s = { el, c, rows, f: opts.startFrame || 0, loop: opts.loop ?? c.loop, playing: opts.play ?? true, onEnd: opts.onEnd, visible: true, acc: 0 };
    draw(s);
    sprites.add(s);
    if ('IntersectionObserver' in window) {
      new IntersectionObserver((es) => { s.visible = es[0].isIntersecting; }).observe(el);
    }
    return s;
  }
  function draw(s) {
    const col = s.f % s.c.cols, row = Math.floor(s.f / s.c.cols);
    s.el.style.backgroundPosition = `${s.c.cols > 1 ? (col / (s.c.cols - 1)) * 100 : 0}% ${s.rows > 1 ? (row / (s.rows - 1)) * 100 : 0}%`;
  }
  function play(s, { loop, onEnd, from = 0 } = {}) {
    if (!s) return;
    s.f = from; s.playing = true; s.acc = 0;
    if (loop !== undefined) s.loop = loop;
    s.onEnd = onEnd;
    if (reduceMotion) { s.f = s.loop ? 0 : s.c.frames - 1; s.playing = false; draw(s); onEnd && onEnd(); }
  }
  let last = performance.now();
  const frameMs = 1000 / (SB.mascot.fps || 24);
  function tick(now) {
    const dt = Math.min(100, now - last); last = now;
    if (!document.hidden && !reduceMotion) {
      sprites.forEach((s) => {
        if (!s.playing || !s.visible || !s.el.isConnected || s.el.offsetParent === null) return;
        s.acc += dt;
        while (s.acc >= frameMs) {
          s.acc -= frameMs;
          s.f += 1;
          if (s.f >= s.c.frames) {
            if (s.loop) s.f = 0;
            else { s.f = s.c.frames - 1; s.playing = false; const cb = s.onEnd; s.onEnd = null; cb && cb(); break; }
          }
        }
        draw(s);
      });
    }
    requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);

  // 팁 상자 속 똑똑이
  root.style.setProperty('--ddok-explain', `url("${new URL(SB.mascot.stills['ddok-explain'].src, document.baseURI).href}")`);
  $$('img[data-still]').forEach((img) => { const st = SB.mascot.stills[img.dataset.still]; if (st) img.src = st.src; });

  /* ───────── 사이드바 똑똑이: 한마디 ───────── */
  const tips = [
    '왼쪽 차례에서 장을 고르면 섹션 목록이 펼쳐져요.',
    '<b>Ctrl+K</b>를 누르면 기능 이름으로 바로 찾을 수 있어요.',
    '따라 한 단계의 번호를 누르면 체크 표시가 남아요.',
    '오른쪽 위 팔레트 버튼으로 앱과 같은 테마를 골라 보세요.',
    '글자가 작으면 오른쪽 위 <b>가</b> 버튼으로 키워요.',
    '그림을 누르면 크게 볼 수 있어요.',
    '장을 다 읽으면 맨 아래 <b>이 장 완료</b>를 눌러 주세요.',
    '스쿨보드에서는 저를 두 번 클릭하면 칠판이 열려요!',
  ];
  let tipIdx = 0;
  const bubble = $('.sb-bubble');
  const sbDdok = $('.sb-ddok');
  const sbSprite = sprite(sbDdok, 'idle', { loop: true });
  function nextTip() {
    if (!bubble) return;
    bubble.classList.add('fade');
    setTimeout(() => { tipIdx = (tipIdx + 1) % tips.length; bubble.innerHTML = tips[tipIdx]; bubble.classList.remove('fade'); }, 250);
  }
  let tipTimer = setInterval(nextTip, 14000);
  sbDdok && sbDdok.addEventListener('click', () => {
    clearInterval(tipTimer); nextTip(); tipTimer = setInterval(nextTip, 14000);
    if (sbSprite) {
      sbSprite.el.style.backgroundImage = `url("${SB.mascot.clips.wave.src}")`;
      const w = SB.mascot.clips.wave; sbSprite.c = w; sbSprite.rows = Math.ceil(w.frames / w.cols);
      sbDdok.style.backgroundSize = `${w.cols * 100}% ${sbSprite.rows * 100}%`;
      play(sbSprite, { loop: false, onEnd: () => {
        const i = SB.mascot.clips.idle; sbSprite.c = i; sbSprite.rows = Math.ceil(i.frames / i.cols);
        sbDdok.style.backgroundImage = `url("${i.src}")`; sbDdok.style.backgroundSize = `${i.cols * 100}% ${sbSprite.rows * 100}%`;
        play(sbSprite, { loop: true });
      } });
    }
  });

  sprite($('.hero-ddok'), 'wave', { loop: true });

  /* ───────── 진행 상태 ───────── */
  let doneCh = new Set(store.get('done', []).filter((id) => chapterIds.includes(id)));
  let doneSteps = new Set(store.get('steps', []));
  const doneSprites = new Map();

  function renderProgress() {
    const n = doneCh.size, total = chapterIds.length;
    $$('[data-done-count]').forEach((e) => { e.textContent = n; });
    $$('[data-total-count]').forEach((e) => { e.textContent = total; });
    const ratio = total ? n / total : 0;
    const bar = $('.sb-prog i'); if (bar) bar.style.width = `${ratio * 100}%`;
    const ring = $('.ring-fg'); if (ring) ring.style.strokeDashoffset = String(94.25 * (1 - ratio));
    chapterIds.forEach((id) => {
      const d = doneCh.has(id);
      $(`.nav-grp[data-ch="${id}"]`)?.classList.toggle('done', d);
      const art = document.getElementById(id);
      art.classList.toggle('is-done', d);
      const btn = $('.done-btn span', art); if (btn) btn.textContent = d ? '완료했어요 · 다시 누르면 취소' : '이 장 완료';
      $$(`.part-list a[href="#${id}"]`).forEach((a) => a.classList.toggle('done', d));
    });
  }

  $$('.done-btn').forEach((btn) => {
    const art = btn.closest('article');
    const sp = sprite($('.done-mascot', art), 'thumbs', { loop: false, play: false });
    doneSprites.set(art.id, sp);
    if (sp && doneCh.has(art.id)) { sp.f = sp.c.frames - 1; draw(sp); }
    btn.addEventListener('click', () => {
      const id = btn.dataset.ch;
      if (doneCh.has(id)) {
        doneCh.delete(id);
        if (sp) { sp.f = 0; sp.playing = false; draw(sp); }
      } else {
        doneCh.add(id);
        play(sp, { loop: false });
        if (doneCh.size === chapterIds.length && !store.get('celebrated', false)) {
          store.set('celebrated', true);
          setTimeout(openCelebrate, 900);
        }
      }
      store.set('done', [...doneCh]);
      renderProgress();
    });
  });

  // 단계 체크
  $$('.step').forEach((li) => {
    const id = li.dataset.step;
    const btn = $('.step-no', li);
    const set = (on) => { li.classList.toggle('is-done', on); btn.setAttribute('aria-pressed', String(on)); btn.title = on ? '완료 표시 지우기' : '눌러서 완료 표시'; };
    set(doneSteps.has(id));
    btn.addEventListener('click', () => {
      const on = !doneSteps.has(id);
      on ? doneSteps.add(id) : doneSteps.delete(id);
      set(on);
      store.set('steps', [...doneSteps]);
    });
  });

  /* ───────── 이동 ───────── */
  function scrollToEl(el, smooth) {
    const top = el.getBoundingClientRect().top - main.getBoundingClientRect().top + main.scrollTop - 18;
    main.scrollTo({ top: Math.max(0, top), behavior: smooth && !reduceMotion ? 'smooth' : 'auto' });
  }
  function show(art) {
    if (current === art) return;
    $$('article.chapter').forEach((a) => { a.hidden = a !== art; });
    current = art;
    const id = art.id;
    $$('.nav-item').forEach((a) => a.classList.toggle('active', a.dataset.ch === id));
    $$('.nav-grp').forEach((g) => g.classList.toggle('open', g.dataset.ch === id));
    const navActive = $(`.nav-item[data-ch="${id}"]`);
    if (navActive) {
      const sb = $('#sidebar');
      const r = navActive.getBoundingClientRect(), sr = sb.getBoundingClientRect();
      if (r.top < sr.top + 40 || r.bottom > sr.bottom - 160) sb.scrollTo({ top: sb.scrollTop + r.top - sr.top - 80, behavior: 'auto' });
    }
    const title = id === 'home' ? '' : ($('h1', art)?.textContent || '');
    document.title = title ? `${title} · 스쿨보드 매뉴얼` : homeTitle;
    const sp = doneSprites.get(id);
    if (sp && doneCh.has(id)) { sp.f = sp.c.frames - 1; draw(sp); }
  }
  function route(smooth) {
    let id = '';
    try { id = decodeURIComponent(location.hash.slice(1)); } catch (e) { id = ''; }
    let target = id ? document.getElementById(id) : null;
    let art = target ? (target.matches('article.chapter') ? target : target.closest('article.chapter')) : null;
    if (!art) { art = $('#home'); target = art; }
    const changed = current !== art;
    show(art);
    if (target === art) { main.scrollTo({ top: 0, behavior: 'auto' }); }
    else {
      requestAnimationFrame(() => {
        scrollToEl(target, smooth && !changed);
        target.classList.remove('flash'); void target.offsetWidth; target.classList.add('flash');
      });
    }
    closeNav();
    closePop();
    onScroll();
    if (changed) main.focus({ preventScroll: true });
  }
  window.addEventListener('hashchange', () => route(true));

  /* 스크롤: 읽는 위치 표시 */
  let ticking = false;
  function onScroll() {
    ticking = false;
    const max = main.scrollHeight - main.clientHeight;
    const bar = $('.readbar i'); if (bar) bar.style.width = `${max > 0 ? (main.scrollTop / max) * 100 : 0}%`;
    if (!current || current.id === 'home') return;
    const secs = $$('.sec', current);
    const line = main.getBoundingClientRect().top + 130;
    let active = null;
    for (const s of secs) { if (s.getBoundingClientRect().top <= line) active = s; else break; }
    if (main.scrollTop + main.clientHeight >= main.scrollHeight - 4 && secs.length) active = secs[secs.length - 1];
    const aid = active ? active.id : '';
    $$(`.nav-grp[data-ch="${current.id}"] .nav-sub`).forEach((a) => a.classList.toggle('active', a.dataset.sec === aid));
  }
  main.addEventListener('scroll', () => { if (!ticking) { ticking = true; requestAnimationFrame(onScroll); } }, { passive: true });

  /* ───────── 모바일 차례 ───────── */
  function closeNav() { root.classList.remove('nav-open'); }

  /* ───────── 테마·글자 크기 ───────── */
  function applyTheme(id) {
    if (!id || id === 'default-light') root.removeAttribute('data-theme'); else root.setAttribute('data-theme', id);
    store.set('theme', id || 'default-light');
    $$('.sw').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.theme === (id || 'default-light'))));
  }
  $$('[data-swatches]').forEach((box) => {
    box.innerHTML = SB.themes.map((t) => `<button class="sw" type="button" data-theme="${t.id}" title="${t.name}" aria-pressed="false" style="--sw-bg:${t.bg};--sw-p:${t.primary}"><i></i><span>${t.name}</span></button>`).join('');
  });
  $$('.sw').forEach((b) => b.addEventListener('click', () => applyTheme(b.dataset.theme)));
  applyTheme(store.get('theme', 'default-light'));

  const fontBox = $('[data-font-steps]');
  if (fontBox) {
    const sizes = [14, 15, 16, 17, 18.5, 20];
    fontBox.innerHTML = sizes.map((px, i) => `<button class="fs" type="button" data-font="${i + 1}" aria-pressed="false"><b style="font-size:${px}px">가</b><small>${i + 1}단계</small></button>`).join('');
  }
  function applyFont(n) {
    n = Number(n) || 4;
    if (n === 4) root.removeAttribute('data-font'); else root.setAttribute('data-font', String(n));
    store.set('font', n);
    $$('.fs').forEach((b) => b.setAttribute('aria-pressed', String(Number(b.dataset.font) === n)));
  }
  $$('.fs').forEach((b) => b.addEventListener('click', () => applyFont(b.dataset.font)));
  applyFont(store.get('font', 4));

  /* 팝오버 */
  let openPop = null;
  function closePop() {
    if (!openPop) return;
    openPop.pop.hidden = true; openPop.btn.setAttribute('aria-expanded', 'false'); openPop = null;
  }
  $$('[data-pop]').forEach((btn) => btn.addEventListener('click', (e) => {
    e.stopPropagation();
    const pop = document.getElementById('pop-' + btn.dataset.pop);
    if (openPop && openPop.pop === pop) { closePop(); return; }
    closePop();
    const r = btn.getBoundingClientRect();
    pop.style.top = `${r.bottom + 8}px`;
    pop.style.right = `${Math.max(8, window.innerWidth - r.right - 6)}px`;
    pop.hidden = false; btn.setAttribute('aria-expanded', 'true');
    openPop = { pop, btn };
  }));
  document.addEventListener('click', (e) => { if (openPop && !openPop.pop.contains(e.target)) closePop(); });

  /* ───────── 검색 ───────── */
  const CHO = 'ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ';
  const chosung = (s) => Array.from(s).map((ch) => {
    const c = ch.charCodeAt(0) - 0xac00;
    return c >= 0 && c < 11172 ? CHO[Math.floor(c / 588)] : ch;
  }).join('');
  const norm = (s) => s.toLowerCase().replace(/\s+/g, '');
  const isCho = (q) => /^[ㄱ-ㅎ]+$/.test(q);
  let index = null;
  function buildIndex() {
    index = [];
    chapters.forEach((art) => {
      const nav = $(`.nav-item[data-ch="${art.id}"]`);
      const color = nav ? nav.style.getPropertyValue('--c') : 'var(--primary)';
      const ic = nav ? $('svg', nav).outerHTML : '';
      const chTitle = $('h1', art).textContent;
      index.push({ id: art.id, title: chTitle, ch: $('.ch-part', art).textContent + ' · ' + $('.ch-num', art).textContent, text: $('.lead', art).textContent, color, ic, weight: 1.5 });
      $$('.sec', art).forEach((sec) => {
        const t = sec.dataset.title;
        const body = $$('p, .list > li, td, th, h3, figcaption', sec).map((n) => n.textContent.trim()).join(' ').replace(/\s+/g, ' ');
        index.push({ id: sec.id, title: t, ch: chTitle, text: body, color, ic, weight: 1 });
      });
    });
    index.forEach((it) => { it.nt = norm(it.title); it.nx = norm(it.text); it.ct = chosung(it.nt); });
  }
  const esc = (s) => s.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  function highlight(text, terms) {
    let out = esc(text);
    terms.forEach((t) => {
      if (!t || isCho(t)) return;
      const re = new RegExp(t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), 'gi');
      out = out.replace(re, (m) => `<mark>${m}</mark>`);
    });
    return out;
  }
  function snippet(text, term) {
    if (!term || isCho(term)) return text.slice(0, 110);
    const i = text.toLowerCase().indexOf(term.toLowerCase());
    if (i < 0) return text.slice(0, 110);
    const s = Math.max(0, i - 36);
    return (s > 0 ? '…' : '') + text.slice(s, s + 120);
  }
  const modal = $('#search');
  const input = $('input', modal);
  const results = $('.results', modal);
  let sel = 0, hits = [];
  function search(q) {
    if (!index) buildIndex();
    const terms = q.trim().split(/\s+/).filter(Boolean);
    if (!terms.length) {
      hits = index.filter((it) => it.weight > 1).slice(0, 30);
    } else {
      hits = index.map((it) => {
        let score = 0;
        for (const raw of terms) {
          const t = norm(raw);
          let s = 0;
          if (isCho(t)) { if (it.ct.includes(t)) s = 6; }
          else {
            if (it.nt.includes(t)) s += it.nt.startsWith(t) ? 10 : 7;
            if (it.nx.includes(t)) s += 2 + Math.min(3, it.nx.split(t).length - 2);
          }
          if (!s) return null;
          score += s;
        }
        return { it, score: score * it.weight };
      }).filter(Boolean).sort((a, b) => b.score - a.score).slice(0, 40).map((x) => x.it);
    }
    sel = 0;
    if (!hits.length) { results.innerHTML = '<div class="res-empty">찾는 내용이 없어요. 다른 말로 찾아보세요. (예: 출석, 좌석, 품의)</div>'; return; }
    results.innerHTML = hits.map((it, i) => `<a class="res${i === 0 ? ' sel' : ''}" href="#${it.id}" role="option" style="--c:${it.color}">
      <span class="ri">${it.ic}</span><span><span class="res-c">${esc(it.ch)}</span><div class="res-t">${highlight(it.title, terms)}</div><div class="res-s">${highlight(snippet(it.text, terms[0] || ''), terms)}</div></span></a>`).join('');
  }
  function moveSel(d) {
    const items = $$('.res', results); if (!items.length) return;
    items[sel]?.classList.remove('sel');
    sel = (sel + d + items.length) % items.length;
    items[sel].classList.add('sel'); items[sel].scrollIntoView({ block: 'nearest' });
  }
  function openSearch() {
    closePop(); modal.hidden = false; input.value = ''; search(''); setTimeout(() => input.focus(), 10);
  }
  function closeSearch() { modal.hidden = true; }
  input.addEventListener('input', () => search(input.value));
  input.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowDown') { e.preventDefault(); moveSel(1); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); moveSel(-1); }
    else if (e.key === 'Enter') { e.preventDefault(); const a = $$('.res', results)[sel]; if (a) { closeSearch(); location.hash = a.getAttribute('href'); } }
  });
  results.addEventListener('click', (e) => { if (e.target.closest('.res')) closeSearch(); });
  modal.addEventListener('click', (e) => { if (e.target === modal) closeSearch(); });

  /* ───────── 그림 크게 보기 ───────── */
  const lb = $('#lightbox');
  document.addEventListener('click', (e) => {
    const f = e.target.closest('.fig-frame');
    if (!f) return;
    const img = $('img', f);
    $('img', lb).src = img.src; $('img', lb).alt = img.alt;
    $('figcaption', lb).textContent = f.closest('figure').querySelector('figcaption')?.textContent || '';
    lb.hidden = false;
  });
  lb.addEventListener('click', () => { lb.hidden = true; });

  /* ───────── 축하 ───────── */
  const celSprite = sprite($('.cel-ddok'), 'celebrate', { loop: false, play: false });
  function openCelebrate() { $('#celebrate').hidden = false; play(celSprite, { loop: false }); }
  $('#celebrate').addEventListener('click', (e) => { if (e.target.id === 'celebrate' || e.target.closest('[data-action="cel-close"]')) $('#celebrate').hidden = true; });

  /* ───────── 인쇄 ───────── */
  // 그림은 보일 때 받으므로 인쇄하기 전에 모두 받아 둔다
  async function printAll(btn) {
    if (btn.disabled) return;
    btn.disabled = true;
    try {
      const imgs = $$('.fig img');
      imgs.forEach((i) => { i.loading = 'eager'; });
      await Promise.all(imgs.map((i) => i.decode().catch(() => {})));
    } finally { btn.disabled = false; }
    window.print();
  }

  /* ───────── 버튼 동작 ───────── */
  document.addEventListener('click', (e) => {
    const a = e.target.closest('[data-action]');
    if (!a) return;
    const act = a.dataset.action;
    if (act === 'search') openSearch();
    else if (act === 'print') printAll(a);
    else if (act === 'nav') root.classList.toggle('nav-open');
    else if (act === 'nav-close') closeNav();
    else if (act === 'collapse') { const c = root.classList.toggle('sb-collapsed'); store.set('collapsed', c); }
  });

  document.addEventListener('keydown', (e) => {
    const typing = /^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement?.tagName || '');
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); modal.hidden ? openSearch() : closeSearch(); return; }
    if (e.key === '/' && !typing && modal.hidden) { e.preventDefault(); openSearch(); return; }
    if (e.key === 'Escape') {
      if (!lb.hidden) lb.hidden = true;
      else if (!modal.hidden) closeSearch();
      else if (!$('#celebrate').hidden) $('#celebrate').hidden = true;
      else if (openPop) closePop();
      else closeNav();
    }
  });

  /* 표지 시계 */
  function tickClock() {
    const d = new Date();
    const t = $('[data-now-time]'); if (t) t.textContent = `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`;
    const dd = $('[data-now-date]'); if (dd) dd.textContent = `${d.getMonth() + 1}월 ${d.getDate()}일 ${'일월화수목금토'[d.getDay()]}요일`;
  }
  tickClock(); setInterval(tickClock, 30000);

  renderProgress();
  route(false);
})();
