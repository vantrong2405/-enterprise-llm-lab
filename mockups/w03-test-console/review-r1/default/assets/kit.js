// Tiny runtime for exported kits. No framework: theme, dark mode, sidebar, tabs.
(() => {
  const root = document.documentElement;
  const store = { get: key => { try { return localStorage.getItem(key); } catch { return null; } }, set: (key, value) => { try { localStorage.setItem(key, value); } catch { /* private mode */ } } };

  // Theme, look and mode come from (highest first) the URL (?theme=&look=&mode=dark), the parent index page, saved choice.
  if (top !== self) root.classList.add('in-frame');
  const known = /^[a-z0-9-]+$/;
  const apply = ({ theme, look, mode }) => {
    if (theme && known.test(theme)) root.dataset.theme = theme;
    if (look && known.test(look) && root.dataset.style === 'dense') root.dataset.look = look;
    if (mode) root.classList.toggle('dark', mode === 'dark');
    document.querySelectorAll('[data-kit="theme"]').forEach(select => { select.value = root.dataset.theme; });
    document.querySelectorAll('[data-kit="look"]').forEach(select => { select.value = root.dataset.look; });
  };
  // The index page holds live iframes of every screen: tell them to follow the toolbar.
  const broadcast = state => document.querySelectorAll('iframe').forEach(frame => frame.contentWindow?.postMessage({ kit: state }, '*'));
  const params = new URLSearchParams(location.search);
  // data-fixed (review output): the page shows only the look it was rendered with, whatever this browser saved earlier.
  const fixed = root.hasAttribute('data-fixed');
  if (!fixed) {
    apply({ theme: store.get('kit-theme'), look: store.get('kit-look'), mode: store.get('kit-mode') });
    apply({ theme: params.get('theme'), look: params.get('look'), mode: params.get('mode') });
    addEventListener('message', event => { if (event.data?.kit) apply(event.data.kit); });
  }

  const toggleMode = () => {
    const mode = root.classList.contains('dark') ? 'light' : 'dark';
    apply({ mode }); store.set('kit-mode', mode); broadcast({ mode });
  };
  document.addEventListener('click', event => {
    if (event.target.closest('[data-kit="toggle-mode"]')) return fixed ? undefined : toggleMode();

    const trigger = event.target.closest('[data-sidebar="trigger"]');
    if (trigger) {
      const sidebar = document.querySelector('[data-slot="sidebar"]');
      if (matchMedia('(max-width: 767px)').matches) return document.body.classList.toggle('kit-drawer-open');
      if (!sidebar) return;
      if (root.dataset.shell === 'icon-hover' && window.__kitRail) return window.__kitRail.togglePin();
      const type = root.dataset.shell === 'icon-hover' ? 'icon' : 'offcanvas';
      const collapsed = sidebar.dataset.state === 'collapsed';
      sidebar.dataset.state = collapsed ? 'expanded' : 'collapsed';
      sidebar.dataset.collapsible = collapsed ? '' : type;
      return;
    }
    if (document.body.classList.contains('kit-drawer-open') && !event.target.closest('[data-slot="sidebar-container"]')) document.body.classList.remove('kit-drawer-open');

    const tab = event.target.closest('[role="tab"]');
    if (tab) tab.parentElement.querySelectorAll('[role="tab"]').forEach(other => other.setAttribute('aria-selected', String(other === tab)));
    const chip = event.target.closest('.chips [role="listitem"]');
    if (chip) chip.parentElement.querySelectorAll('[role="listitem"]').forEach(other => other.dataset.active = String(other === chip));
  });
  document.addEventListener('change', event => {
    const select = event.target.closest('[data-kit="theme"]');
    if (select) { apply({ theme: select.value }); store.set('kit-theme', select.value); broadcast({ theme: select.value }); }
    const lookSelect = event.target.closest('[data-kit="look"]');
    if (lookSelect) { apply({ look: lookSelect.value }); store.set('kit-look', lookSelect.value); broadcast({ look: lookSelect.value }); }
  });

  // Icon rail: opens over the page while the pointer or keyboard focus is inside it. The menu button pins it open
  // (pushing the page) and unpins it; a pinned rail ignores hover.
  const rail = document.querySelector('[data-slot="sidebar"]');
  const railBox = rail?.querySelector('[data-slot="sidebar-container"]');
  if (rail && railBox && root.dataset.shell === 'icon-hover') {
    let pinned = false;
    const open = () => { rail.dataset.state = 'expanded'; rail.dataset.collapsible = ''; };
    const close = () => { rail.dataset.state = 'collapsed'; rail.dataset.collapsible = 'icon'; };
    railBox.addEventListener('mouseenter', () => { if (!pinned) open(); });
    railBox.addEventListener('mouseleave', () => { if (!pinned) close(); });
    railBox.addEventListener('focusin', () => { if (!pinned) open(); });
    railBox.addEventListener('focusout', event => { if (!pinned && !railBox.contains(event.relatedTarget)) close(); });
    window.__kitRail = { togglePin() { pinned = !pinned; rail.dataset.pinned = String(pinned); if (pinned) open(); else close(); } };
  }
})();

(() => {
  // ---- Data binding: Kit.render(data) refills the page from JSON. ----
  // data-bind="$.a.b" absolute path, "label" relative to the nearest data-item, "." the item itself.
  // data-each + data-item repeat a row, card or option; data-progress="value|max"; data-tone-from="$.path" status colors.
  const get = (object, path) => (path === '.' ? object : path.split('.').reduce((value, key) => (value == null ? value : value[key]), object));
  const resolve = (path, scope, data) => (path.startsWith('$.') ? get(data, path.slice(2)) : get(scope, path));
  const templates = new WeakMap();

  function attributes(element, scope, data) {
    const hue = element.getAttribute('data-hue-from');
    if (hue) { const value = resolve(hue, scope, data); if (value) element.dataset.hue = value; }
    const image = element.getAttribute('data-image-from');
    if (image) { const value = resolve(image, scope, data); if (value) element.dataset.image = value; }
    const icon = element.getAttribute('data-icon-from');
    if (icon) { const name = resolve(icon, scope, data); const source = name && document.querySelector(`template[data-icon="${name}"]`); if (source) element.innerHTML = source.innerHTML; }
  }

  function bindNode(element, scope, data) {
    attributes(element, scope, data);
    if (element.hasAttribute('data-each')) return each(element, scope, data);
    if (element.hasAttribute('data-bind')) {
      const value = resolve(element.getAttribute('data-bind'), scope, data);
      if (element.tagName === 'IMG') { if (value) { element.dataset.photo = value; element.src = /^(https?:|data:|assets\/)/.test(value) ? value : `assets/${value.startsWith('photos/') ? value : `photos/${value}`}`; } return; }
      if (value !== undefined && value !== null) element.textContent = String(value);
      const toneMap = element.getAttribute('data-tone-from');
      if (toneMap) element.dataset.tone = get(data, toneMap.slice(2))?.[element.textContent] ?? 'neutral';
      return;
    }
    if (element.hasAttribute('data-progress')) progress(element, scope, data);
    for (const child of [...element.children]) bindNode(child, scope, data);
  }

  function each(container, scope, data) {
    const list = resolve(container.getAttribute('data-each'), scope, data);
    if (!Array.isArray(list)) return;
    if (!templates.has(container)) templates.set(container, container.querySelector(':scope > [data-item]').cloneNode(true));
    const olds = [...container.children].filter(child => child.hasAttribute('data-item'));
    const fresh = list.map(entry => { const node = templates.get(container).cloneNode(true); bindNode(node, entry, data); return node; });
    const anchor = olds[0] ?? null;
    fresh.forEach(node => container.insertBefore(node, anchor));
    olds.forEach(node => node.remove());
  }

  function progress(bar, scope, data) {
    const [value, max] = bar.getAttribute('data-progress').split('|').map(path => Number(resolve(path, scope, data)));
    const ratio = max > 0 ? Math.min(1, value / max) : 0;
    const indicator = bar.querySelector('[data-slot="progress-indicator"]');
    if (indicator) indicator.style.transform = `translateX(-${100 - ratio * 100}%)`;
    const budget = bar.closest('.budget');
    if (budget) budget.dataset.tone = ratio >= 1 ? 'error' : ratio >= 0.85 ? 'warning' : 'accent';
  }

  const source = document.getElementById('kit-data');
  const Kit = { data: source ? JSON.parse(source.textContent) : null };
  Kit.render = (data = Kit.data) => { Kit.data = data; bindNode(document.getElementById('root'), data, data); };
  window.Kit = Kit;
})();
