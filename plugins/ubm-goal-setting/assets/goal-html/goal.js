(() => {
  const modeButtons = [...document.querySelectorAll('[data-view-button]')];
  const tocDialog = document.querySelector('#toc-dialog');
  function changeView(view) {
    modeButtons.forEach(button => button.setAttribute('aria-pressed', String(button.dataset.viewButton === view)));
    document.querySelectorAll('[data-view]').forEach(panel => { panel.hidden = panel.dataset.view !== view; });
    document.querySelectorAll('.toc-link').forEach(link => link.removeAttribute('aria-current'));
  }
  function revealTarget(hash) {
    let id;
    try { id = decodeURIComponent(hash.replace(/^#/, '')); } catch { return; }
    const target = document.getElementById(id);
    if (!target) return;
    const view = target.closest('.reading-view');
    if (view) changeView(view.dataset.view);
    let parent = target;
    while (parent) { if (parent.tagName === 'DETAILS') parent.open = true; parent = parent.parentElement; }
    document.querySelectorAll('.mobile-index').forEach(index => index.removeAttribute('open'));
    if (tocDialog?.open) tocDialog.close();
    requestAnimationFrame(() => {
      target.scrollIntoView({block: 'start', behavior: 'auto'});
      const focusTarget = target.matches('details') ? target.querySelector('summary') : target;
      if (focusTarget?.hasAttribute('tabindex') || focusTarget?.tagName === 'SUMMARY') focusTarget.focus({preventScroll: true});
      document.querySelectorAll('.toc-link').forEach(link => {
        if (link.getAttribute('href') === '#' + id) link.setAttribute('aria-current', 'location');
        else link.removeAttribute('aria-current');
      });
    });
  }
  modeButtons.forEach(button => button.addEventListener('click', () => {
    changeView(button.dataset.viewButton);
    history.replaceState(null, '', location.pathname + location.search);
  }));
  document.querySelectorAll('.toc-link,.toc-category-link,.archive-index a,.chapter-shortcut,.topic-jump,.goal-peek-open,.snapshot-detail').forEach(link => link.addEventListener('click', () => revealTarget(link.hash)));
  document.querySelectorAll('.snapshot-source,.content-source').forEach(link => link.addEventListener('click', () => {
    if (link.pathname === location.pathname) revealTarget(link.hash);
  }));
  function selectGoal(view, kind) {
    document.querySelectorAll('[data-goal-select][data-goal-view="' + view + '"]').forEach(button => {
      const selected = button.dataset.goalSelect === kind;
      if (button.getAttribute('role') === 'tab') { button.setAttribute('aria-selected', String(selected)); button.tabIndex = selected ? 0 : -1; }
      else button.setAttribute('aria-pressed', String(selected));
    });
    document.querySelectorAll('[data-goal-panel][data-goal-view="' + view + '"]').forEach(panel => { panel.hidden = panel.dataset.goalPanel !== kind; });
    document.querySelectorAll('[data-goal-preview][data-goal-view="' + view + '"]').forEach(panel => { panel.hidden = panel.dataset.goalPreview !== kind; });
    document.querySelectorAll('.goal-peek-select[data-goal-view="' + view + '"]').forEach(select => { select.value = kind; });
  }
  document.querySelectorAll('[data-goal-select]').forEach(button => button.addEventListener('click', () => selectGoal(button.dataset.goalView, button.dataset.goalSelect)));
  document.querySelectorAll('.goal-peek-select').forEach(select => select.addEventListener('change', () => selectGoal(select.dataset.goalView, select.value)));
  document.querySelectorAll('.goal-target-tabs').forEach(tabs => tabs.addEventListener('keydown', event => {
    if (!['ArrowLeft','ArrowRight','Home','End'].includes(event.key)) return;
    const buttons = [...tabs.querySelectorAll('[role=tab]')];
    const current = buttons.indexOf(document.activeElement);
    if (current < 0) return;
    event.preventDefault();
    const next = event.key === 'Home' ? 0 : event.key === 'End' ? buttons.length - 1 : (current + (event.key === 'ArrowRight' ? 1 : -1) + buttons.length) % buttons.length;
    buttons[next].focus(); buttons[next].click();
  }));
  // 別頁から節へ直接来たときも、仮の高さではなく実寸の固定バーを避けて止める。
  function measureBars() {
    for (const [selector, name] of [['.period-toolbar', '--period-bar-height'], ['.app-header', '--header-height']]) {
      const bar = document.querySelector(selector);
      if (bar) document.documentElement.style.setProperty(name, bar.getBoundingClientRect().height + 'px');
    }
  }
  measureBars();
  addEventListener('hashchange', () => revealTarget(location.hash));
  if (location.hash) requestAnimationFrame(() => revealTarget(location.hash));
  function expandCurrent() { document.querySelectorAll('.reading-view:not([hidden]) details:not(.mobile-index)').forEach(details => { details.open = true; }); }
  document.querySelector('#expand-all')?.addEventListener('click', expandCurrent);
  let printState = null;
  function preparePrint() {
    if (printState) return;
    printState = [...document.querySelectorAll('.reading-view:not([hidden]) details:not(.mobile-index)')].map(details => [details, details.open]);
    expandCurrent();
  }
  function restorePrint() {
    if (!printState) return;
    printState.forEach(([details, open]) => { details.open = open; });
    printState = null;
  }
  addEventListener('beforeprint', preparePrint);
  addEventListener('afterprint', restorePrint);
  document.querySelector('#print')?.addEventListener('click', () => {
    preparePrint();
    try { window.print(); } finally { restorePrint(); }
  });
  document.querySelector('#period-open')?.addEventListener('click', () => {
    const target = document.querySelector('#period-jump')?.value;
    if (target) location.href = target;
  });
  document.querySelector('#mobile-toc-open')?.addEventListener('click', () => tocDialog?.showModal());
  document.querySelector('#close-toc')?.addEventListener('click', () => tocDialog?.close());
  const sections = [...document.querySelectorAll('.source-section,.section-body h4[id]')];
  let updatePending = false;
  function syncCurrentSection() {
    updatePending = false;
    const toolbar = document.querySelector('.period-toolbar');
    const header = document.querySelector('.app-header');
    const offset = (header?.getBoundingClientRect().bottom || 0) + (innerWidth > 639 ? toolbar?.getBoundingClientRect().height || 0 : 0) + 25;
    const visible = sections.filter(section => section.getClientRects().length);
    let current = visible.find(section => section.getBoundingClientRect().top > offset) || visible.at(-1);
    for (const section of visible) {
      if (section.getBoundingClientRect().top <= offset) current = section;
      else break;
    }
    if (current) document.querySelectorAll('.toc-link').forEach(link => {
      if (link.hash === '#' + current.id) link.setAttribute('aria-current', 'location');
      else link.removeAttribute('aria-current');
    });
    const chapters = [...document.querySelectorAll('.reading-view:not([hidden]) .chapter')];
    let chapter = chapters[0];
    for (const item of chapters) { if (item.getBoundingClientRect().top <= offset) chapter = item; else break; }
    document.querySelectorAll('.chapter-shortcut').forEach(link => {
      if (chapter && link.hash === '#' + chapter.id) link.setAttribute('aria-current', 'location');
      else link.removeAttribute('aria-current');
    });
  }
  addEventListener('scroll', () => {
    if (!updatePending) { updatePending = true; requestAnimationFrame(syncCurrentSection); }
  }, {passive: true});
  const search = document.querySelector('#record-search');
  const today = new Date();
  const todayText = [today.getFullYear(), String(today.getMonth() + 1).padStart(2, '0'), String(today.getDate()).padStart(2, '0')].join('-');
  const currentRows = [...document.querySelectorAll('.archive-row')].filter(row => row.dataset.start <= todayText && row.dataset.end >= todayText);
  currentRows.forEach(row => { row.querySelector('.current-period-label').hidden = false; });
  const kindNames = {weekly:'週間', monthly:'月間', quarterly:'3か月', yearly:'年間'};
  const currentLinks = document.querySelector('#current-record-links');
  for (const [kind, label] of Object.entries(kindNames)) {
    const rows = currentRows.filter(row => row.dataset.kind === kind).sort((a,b) => b.dataset.canonical.localeCompare(a.dataset.canonical) || b.dataset.start.localeCompare(a.dataset.start));
    if (!rows.length || !currentLinks) continue;
    const link = document.createElement('a');
    link.className = 'current-record'; link.href = rows[0].getAttribute('href');
    const title = document.createElement('strong'); title.textContent = label;
    const caption = document.createElement('span'); caption.textContent = rows[0].querySelector('.archive-period').textContent;
    link.append(title, caption); currentLinks.append(link);
  }
  if (currentLinks?.children.length) document.querySelector('#current-records').hidden = false;
  const toolbar = document.querySelector('.period-toolbar');
  if (toolbar && typeof ResizeObserver !== 'undefined') new ResizeObserver(measureBars).observe(toolbar);
  const appHeader = document.querySelector('.app-header');
  // Tab で画面内の要素に移ると、ブラウザは固定バーの裏でもスクロールしない。
  document.querySelector('.reading-main')?.addEventListener('focusin', ({target}) => {
    if (!target.matches('a,summary,button,[role="tabpanel"]') || target.closest('.period-toolbar,dialog')) return;
    requestAnimationFrame(() => {
      if (document.activeElement !== target || !target.matches(':focus-visible')) return;
      const rect = target.getBoundingClientRect();
      const bar = toolbar?.getBoundingClientRect();
      const position = toolbar && getComputedStyle(toolbar).position;
      const headerBottom = Math.max(0, appHeader?.getBoundingClientRect().bottom || 0);
      const top = headerBottom + (position === 'sticky' ? bar.height : 0) + 8;
      const bottom = (position === 'fixed' ? bar.top : innerHeight) - 8;
      if (rect.top < top || rect.height > bottom - top) scrollBy(0, rect.top - top);
      else if (rect.bottom > bottom) scrollBy(0, rect.bottom - bottom);
    });
  });
  if (appHeader && typeof ResizeObserver !== 'undefined') new ResizeObserver(measureBars).observe(appHeader);
  requestAnimationFrame(syncCurrentSection);
  search?.addEventListener('input', () => {
    const query = search.value.normalize('NFKC').trim().toLowerCase();
    let total = 0;
    document.querySelectorAll('.archive-group').forEach(group => {
      let count = 0;
      group.querySelectorAll('.archive-row').forEach(row => {
        row.hidden = !row.dataset.search.normalize('NFKC').toLowerCase().includes(query);
        if (!row.hidden) count++;
      });
      group.hidden = count === 0;
      group.querySelector('.record-count').textContent = count + '件';
      total += count;
    });
    document.querySelector('#search-empty').hidden = total !== 0;
  });
})();
