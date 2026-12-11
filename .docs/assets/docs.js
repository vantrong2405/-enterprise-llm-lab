// Shared shell for the .docs boilerplate: top bar, sidebar, doc header, on-page TOC, prev/next,
// ID cross-links, styles, Mermaid. Pages only hold <main class="doc">…</main>.
// One source of truth per fact:
//   - project name: PROJECT below (pages use <span data-project></span>)
//   - doc list and titles: DOCS below
//   - each doc's version / date / status: first data row of its <table class="history">
//   - where each ID is defined: ID_HOME below
// ponytail: Tailwind Play CDN + Mermaid + Google Fonts load from the internet (pages render unstyled offline);
// compile Tailwind with its CLI and vendor Mermaid if the docs must open without a network.

const PROJECT = 'LLM Doanh nghiệp';

const PHASES = {
  init: 'Khởi động (Initiation)',
  analysis: 'Phân tích (Analysis)',
  req: 'Yêu cầu (Requirements)',
  design: 'Thiết kế sơ bộ (Solution design)',
  track: 'Theo dõi suốt dự án (Tracking)',
};

// opt: optional for small projects. living: no version, updated continuously.
const DOCS = [
  { f: '01-project-charter.html', n: '01', p: 'init', vi: 'Điều lệ dự án & phương án kinh doanh', en: 'Project charter & business case',
    q: 'Vì sao làm dự án, mục tiêu đo được, phạm vi, phương án, chi phí, mốc, rủi ro lúc khởi động.' },
  { f: '02-stakeholders-raci.html', n: '02', p: 'init', vi: 'Các bên liên quan & phân vai', en: 'Stakeholder register & RACI',
    q: 'Ai liên quan, ai quyết, ai được hỏi, ai được báo; chân dung người dùng.' },
  { f: '03-elicitation.html', n: '03', p: 'analysis', vi: 'Tổng hợp thu thập yêu cầu', en: 'Elicitation summary',
    q: 'Đã hỏi ai, bằng cách nào, phát hiện gì, câu hỏi nào còn mở, điều gì hoãn lại, thuật ngữ dùng chung.' },
  { f: '04-as-is-to-be-gap.html', n: '04', p: 'analysis', vi: 'Hiện trạng, mong muốn & khoảng trống', en: 'As-is / To-be & gap analysis',
    q: 'Khách đang làm việc thế nào, muốn thành thế nào, khoảng cách nằm ở đâu.' },
  { f: '05-brd.html', n: '05', p: 'req', vi: 'Yêu cầu nghiệp vụ', en: 'Business requirements document (BRD)',
    q: 'Khách cần đạt gì về mặt kinh doanh, quy tắc nghiệp vụ luôn đúng, và việc cần làm để chuyển đổi.' },
  { f: '06-srs.html', n: '06', p: 'req', vi: 'Đặc tả yêu cầu phần mềm', en: 'Software requirements specification (SRS)',
    q: 'Hệ thống phải làm gì (chức năng), ai được làm gì, và phải đạt mức nào (phi chức năng).' },
  { f: '07-use-cases.html', n: '07', p: 'req', opt: true, vi: 'Đặc tả tình huống sử dụng', en: 'Use case specifications',
    q: 'Tình huống nhiều nhánh: ai làm, điều kiện trước/sau, luồng chính, thay thế, ngoại lệ.' },
  { f: '08-backlog-user-stories.html', n: '08', p: 'req', vi: 'Danh sách công việc & câu chuyện người dùng', en: 'Product backlog & user stories',
    q: 'Nhóm tính năng, story map, từng story và đợt phát hành, tiêu chí chấp nhận, sẵn sàng / hoàn thành.' },
  { f: '09-solution-data.html', n: '09', p: 'design', vi: 'Kiến trúc giải pháp & mô hình dữ liệu', en: 'Solution architecture & data model',
    q: 'Hệ thống gồm những khối nào, chạy ra sao ở chỗ dễ sai, lưu dữ liệu gì.' },
  { f: '10-wireframes-screen-flow.html', n: '10', p: 'design', vi: 'Phác thảo màn hình & luồng màn hình', en: 'Wireframes & screen flow',
    q: 'Có những màn nào, mỗi màn có gì, đi từ màn nào sang màn nào.' },
  { f: '13-deliverables-reuse.html', n: '13', p: 'design', vi: 'Đầu ra vật lý & quy trình dùng lại', en: 'Deliverables & reuse playbook',
    q: 'Cuối R&D cầm được gì, dùng lại cho doanh nghiệp khác thế nào, cái gì phải làm lại, giới hạn đã biết.' },
  { f: '14-tech-spike.html', n: '14', p: 'design', vi: 'Chốt công nghệ & spike kỹ thuật', en: 'Technology choices & technical spike',
    q: 'Dùng mô hình, công cụ nào, định dạng trích nguồn, ước tính tài nguyên, lược đồ dữ liệu, spike cần chạy trước.' },
  { f: '15-implementation-flow.html', n: '15', p: 'design', vi: 'Cấu trúc mã, luồng xử lý & đầu ra kiểm thử', en: 'Code structure, flow & acceptance output',
    q: 'Mã tổ chức ra sao, luồng 8 giai đoạn, và bạn sẽ kiểm thử đầu ra cuối bằng cách nào.' },
  { f: '16-plan-to-real-model.html', n: '16', p: 'design', vi: 'Kế hoạch tới mô hình dùng được', en: 'Plan to a usable model',
    q: 'Đầu vào, đầu ra cuối, hiện trạng đã đo, các bước và cổng kiểm, cách tránh chạy lại, rủi ro.' },
  { f: '11-requirements-register.html', n: '11', p: 'track', living: true, vi: 'Sổ đăng ký, truy vết & thay đổi', en: 'Register, traceability & change requests',
    q: 'Trạng thái của mọi mã yêu cầu, ma trận truy vết duy nhất, và mọi yêu cầu thay đổi.' },
  { f: '12-decision-log.html', n: '12', p: 'track', living: true, vi: 'Nhật ký quyết định & rủi ro', en: 'Decision & risk log',
    q: 'Đã chốt gì, khi nào, ai chốt, hệ quả; rủi ro đang theo dõi.' },
];

// Where each ID prefix is defined; every mention elsewhere links there.
const ID_HOME = {
  OBJ: '01-project-charter.html', SH: '02-stakeholders-raci.html', EL: '03-elicitation.html', Q: '03-elicitation.html',
  BR: '05-brd.html', BRL: '05-brd.html', TR: '05-brd.html', FR: '06-srs.html', NFR: '06-srs.html',
  UC: '07-use-cases.html', EP: '08-backlog-user-stories.html', US: '08-backlog-user-stories.html',
  W: '10-wireframes-screen-flow.html', CR: '11-requirements-register.html', D: '12-decision-log.html',
};
const PREFIXES = Object.keys(ID_HOME).sort((a, b) => b.length - a.length).join('|');
const ID_RE = new RegExp(`\\b(${PREFIXES})-\\d+\\b`, 'g');
const ID_AT_START = new RegExp(`^(?:\\d+(?:\\.\\d+)*\\.?\\s*)?((${PREFIXES})-\\d+)\\b`);

const STATUS_BADGE = { 'Đã duyệt': 'b-green', 'Đang review': 'b-amber', 'Nháp': 'b-gray', 'Đang cập nhật': 'b-blue' };
const STATUS_EN = { 'Đã duyệt': 'Approved', 'Đang review': 'In review', 'Nháp': 'Draft', 'Đang cập nhật': 'Living' };
const badge = (s) => `<span class="b ${STATUS_BADGE[s] || 'b-gray'}">${s} (${STATUS_EN[s] || s})</span>`;
const slug = (s) => s.normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/đ/gi, 'd').toLowerCase()
  .replace(/\(.*?\)/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');

// Latest revision = first data row of table.history: version | date | change | approver | result.
const readMeta = (root, d) => {
  if (d?.living) return { status: 'Đang cập nhật', version: '—', updated: '—' };
  const row = root.querySelector('table.history tr:nth-child(2)') || root.querySelector('table.history tbody tr:nth-child(2)');
  if (!row) return null;
  const c = [...row.cells].map((x) => x.textContent.trim());
  const status = /Đang review/i.test(c[4]) ? 'Đang review' : /Duyệt/i.test(c[4]) ? 'Đã duyệt' : 'Nháp';
  return { version: c[0], updated: c[1], status };
};

document.head.insertAdjacentHTML('beforeend', `
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;500;600;700&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet">
<style type="text/tailwindcss">
  body { font-family: 'Be Vietnam Pro', ui-sans-serif, system-ui, sans-serif; }
  code, .id, .mono { font-family: 'JetBrains Mono', ui-monospace, monospace; }
  .doc > h2 { @apply text-xl font-bold text-stone-900 mt-14 mb-4 scroll-mt-20 pb-2 border-b border-stone-200; }
  .doc > h2:first-child { @apply mt-0; }
  .doc h3 { @apply text-base font-semibold text-stone-900 mt-8 mb-3 scroll-mt-20; }
  .doc p, .doc li { @apply text-[15px] leading-7 text-stone-700; }
  .doc p { @apply mb-4; }
  .doc ul, .doc ol { @apply pl-6 mb-4 space-y-1; }
  .doc ul { @apply list-disc; }
  .doc ol { @apply list-decimal; }
  .doc :is(p, td, li, th, span) > a:not(.b):not(.xref) { @apply text-orange-700 underline decoration-orange-300 underline-offset-2 hover:decoration-orange-600; }
  .doc a.xref { @apply text-orange-700 hover:underline whitespace-nowrap; }
  .doc table { @apply w-full text-sm bg-white rounded-xl overflow-hidden ring-1 ring-stone-200 mb-6 border-separate border-spacing-0; }
  .doc th { @apply bg-stone-50 text-left text-xs font-semibold text-stone-600 px-4 py-3 align-top border-b border-stone-200; }
  .doc td { @apply px-4 py-3 align-top border-b border-stone-100 text-stone-700 leading-6; }
  .doc tr:last-child > td { @apply border-b-0; }
  .doc table.meta th { @apply w-56 bg-stone-50/60 text-sm font-medium text-stone-600 border-b border-stone-100; }
  .doc .scroll { @apply overflow-x-auto mb-6 rounded-xl; }
  .doc .scroll > table { @apply mb-0; }
  .doc .ph { @apply text-stone-500 italic; }
  .doc .card { @apply rounded-xl bg-white ring-1 ring-stone-200 p-5 mb-6; }
  .doc .grid-cards { @apply grid sm:grid-cols-2 gap-4 mb-6; }
  .doc .grid-3 { @apply grid sm:grid-cols-3 gap-4 mb-6; }
  .doc .mermaid { @apply block bg-white rounded-xl ring-1 ring-stone-200 p-6 mb-6 overflow-x-auto; }
  .doc .mermaid > svg { @apply mx-auto; }
  .doc pre.code { @apply bg-stone-900 text-stone-100 rounded-xl p-5 text-[13px] leading-6 overflow-x-auto mb-6 whitespace-pre; }
  .doc pre.code .kw { @apply text-orange-300 font-semibold; }
  .doc .guide { @apply relative rounded-xl bg-sky-50 ring-1 ring-sky-200 pl-12 pr-4 py-3 mb-5; }
  .doc .guide::before { content: 'i'; @apply absolute left-4 top-3.5 w-5 h-5 rounded-full bg-sky-600 text-white text-xs font-bold grid place-items-center; }
  .doc .guide p, .doc .guide li { @apply text-sm leading-6 text-sky-950 mb-1; }
  .doc .guide ul { @apply mb-1; }
  .doc .guide .gt { @apply block text-xs font-semibold uppercase tracking-wide text-sky-800 mb-1; }
  .doc .callout { @apply rounded-xl bg-amber-50 ring-1 ring-amber-200 p-4 mb-6 text-sm text-amber-950; }
  .b { @apply inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium ring-1 ring-inset whitespace-nowrap no-underline; }
  .b-green { @apply bg-emerald-50 text-emerald-800 ring-emerald-200; }
  .b-amber { @apply bg-amber-50 text-amber-900 ring-amber-200; }
  .b-red { @apply bg-rose-50 text-rose-800 ring-rose-200; }
  .b-blue { @apply bg-sky-50 text-sky-800 ring-sky-200; }
  .b-violet { @apply bg-violet-50 text-violet-800 ring-violet-200; }
  .b-orange { @apply bg-orange-50 text-orange-800 ring-orange-200; }
  .b-gray { @apply bg-stone-100 text-stone-700 ring-stone-200; }
  .id { @apply text-xs font-semibold text-orange-700 whitespace-nowrap scroll-mt-24; }
  .btn { @apply inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-sm font-medium text-stone-700 ring-1 ring-stone-200 bg-white hover:bg-stone-50; }
  .hide-guides .guide { display: none; }
  :target { @apply bg-amber-100 rounded; }
  @media print {
    #topbar, #side, #toc, #navfoot, #sample, .guide { display: none !important; }
    #layout { display: block !important; }
    body { background: white !important; }
    .doc .scroll, .doc .mermaid { overflow: visible !important; }
    .doc .mermaid svg { max-width: 100% !important; height: auto !important; }
    .doc table { font-size: 11px; }
  }
</style>`);

const main = document.querySelector('main.doc');
const here = location.pathname.split('/').pop() || 'index.html';
const idx = DOCS.findIndex((d) => d.f === here);
const doc = DOCS[idx];
document.title = `${doc ? `${doc.n} ${doc.vi}` : 'Tài liệu dự án'} — ${PROJECT}`;
main.querySelectorAll('[data-project]').forEach((el) => { el.textContent = PROJECT; });

// Optional sections: <h2 data-optional> gets a badge.
for (const h of main.querySelectorAll('[data-optional]')) {
  h.insertAdjacentHTML('beforeend', ' <span class="b b-gray align-middle">Tùy chọn (Optional)</span>');
}
// Every revision table gets the same guide, written once here.
for (const t of main.querySelectorAll('table.history')) {
  t.insertAdjacentHTML('beforebegin', `<div class="guide"><span class="gt">Hướng dẫn (Guide)</span>
    <p>Dòng mới nhất ở trên cùng; dòng này quyết định phiên bản, ngày và trạng thái ở đầu trang. Quy ước: 0.x nháp → 1.0 mốc chuẩn (baseline) khi được duyệt → 1.x mỗi lần sửa theo yêu cầu thay đổi. Cột kết quả ghi "Nháp", "Đang review" hoặc "Duyệt".</p></div>`);
}

// Sidebar
let side = '';
let phase = '';
for (const d of DOCS) {
  if (d.p !== phase) {
    phase = d.p;
    side += `<p class="text-[11px] font-semibold uppercase tracking-wider text-stone-500 mt-6 mb-2 px-3">${PHASES[phase]}</p>`;
  }
  const on = d.f === here;
  side += `<a href="${d.f}" ${on ? 'aria-current="page"' : ''} class="flex gap-2 rounded-lg px-3 py-1.5 text-sm ${on ? 'bg-orange-50 text-orange-800 font-medium' : 'text-stone-700 hover:bg-stone-100'}">
    <span class="mono text-xs pt-0.5 ${on ? 'text-orange-700' : 'text-stone-500'}">${d.n}</span>
    <span>${d.vi}<span class="block text-xs ${on ? 'text-orange-700' : 'text-stone-500'}">${d.en}${d.opt ? ' · tùy chọn' : ''}</span></span></a>`;
}

// Doc header
const meta = doc && readMeta(main, doc);
const header = doc ? `
<div class="rounded-2xl bg-white ring-1 ring-stone-200 p-6 sm:p-8 mb-8 shadow-sm">
  <div class="flex flex-wrap items-center gap-2">
    <span class="b b-orange">${PHASES[doc.p]}</span>
    ${doc.opt ? '<span class="b b-gray">Tùy chọn cho dự án nhỏ (Optional)</span>' : ''}
    <span class="text-xs text-stone-500">Tài liệu (Document) ${doc.n} / ${DOCS.length}</span>
  </div>
  <h1 class="mt-4 text-3xl font-bold tracking-tight text-stone-900">${doc.vi}</h1>
  <p class="mt-1 text-lg text-stone-500">${doc.en}</p>
  <p class="mt-4 text-[15px] text-stone-700 max-w-3xl">${doc.q}</p>
  ${meta ? `<dl class="mt-6 grid grid-cols-3 gap-4 text-sm border-t border-stone-100 pt-5">
    <div><dt class="text-xs text-stone-500">Trạng thái (Status)</dt><dd class="mt-1">${badge(meta.status)}</dd></div>
    <div><dt class="text-xs text-stone-500">Phiên bản (Version)</dt><dd class="mt-1 font-medium">${meta.version}</dd></div>
    <div><dt class="text-xs text-stone-500">Cập nhật (Updated)</dt><dd class="mt-1 font-medium">${meta.updated}</dd></div>
  </dl>` : ''}
</div>` : '';

const sample = main.hasAttribute('data-sample') ? `
<div id="sample" class="flex gap-3 items-start rounded-xl bg-amber-50 ring-1 ring-amber-200 px-4 py-3 mb-8 text-sm text-amber-950">
  <span class="b b-amber">Dữ liệu mẫu (Sample)</span>
  <span>Nội dung đang là ví dụ của dự án <b>${PROJECT}</b>. Thay bằng dữ liệu thật, giữ nguyên cấu trúc, rồi xóa thuộc tính <code>data-sample</code> trên thẻ <code>main</code>.</span>
</div>` : '';

const prev = DOCS[idx - 1];
const next = idx === -1 ? DOCS[0] : DOCS[idx + 1];
const navCard = (d, dir) => d ? `<a href="${d.f}" class="group flex-1 rounded-xl bg-white ring-1 ring-stone-200 p-4 hover:ring-orange-300 ${dir === 'next' ? 'text-right' : ''}">
  <span class="text-xs text-stone-500">${dir === 'next' ? 'Tiếp theo (Next) →' : '← Trước (Previous)'}</span>
  <span class="block mt-1 font-medium text-stone-800 group-hover:text-orange-700">${d.n} · ${d.vi}</span>
  <span class="block text-xs text-stone-500">${d.en}</span></a>` : '<span class="flex-1"></span>';

const shell = document.createElement('div');
shell.innerHTML = `
<header id="topbar" class="sticky top-0 z-30 bg-white/90 backdrop-blur border-b border-stone-200">
  <div class="max-w-[92rem] mx-auto px-4 h-14 flex items-center gap-3">
    <button id="menu-btn" class="btn lg:hidden" aria-controls="side" aria-expanded="false" aria-label="Danh sách tài liệu (Document menu)">☰</button>
    <a href="index.html" class="flex items-center gap-2.5">
      <span class="grid place-items-center w-8 h-8 rounded-lg bg-orange-600 text-white text-xs font-bold" aria-hidden="true">BA</span>
      <span class="font-semibold text-stone-900">${PROJECT}</span>
    </a>
    <span class="hidden sm:inline text-sm text-stone-500">/ Tài liệu dự án (Project documentation)</span>
    <div class="ml-auto flex gap-2">
      <button id="guide-btn" class="btn"></button>
      <button class="btn hidden sm:inline-flex" onclick="print()">In / PDF (Print)</button>
    </div>
  </div>
</header>
<div id="layout" class="max-w-[92rem] mx-auto px-4 lg:grid lg:grid-cols-[17rem_minmax(0,1fr)] xl:grid-cols-[17rem_minmax(0,1fr)_14rem] gap-10">
  <aside id="side" class="hidden lg:block lg:sticky top-14 lg:h-[calc(100vh-3.5rem)] overflow-y-auto pb-8 pt-2">
    <nav aria-label="Danh sách tài liệu (Documents)">
      <a href="index.html" ${idx === -1 ? 'aria-current="page"' : ''} class="flex gap-2 rounded-lg px-3 py-1.5 mt-4 text-sm ${idx === -1 ? 'bg-orange-50 text-orange-800 font-medium' : 'text-stone-700 hover:bg-stone-100'}">Tổng quan (Overview)</a>
      ${side}
    </nav>
  </aside>
  <div class="py-8 min-w-0">
    ${header}${sample}
    <div id="slot"></div>
    <nav id="navfoot" aria-label="Tài liệu trước / sau (Previous / next)" class="flex gap-4 mt-16">${navCard(prev, 'prev')}${navCard(next, 'next')}</nav>
  </div>
  <aside id="toc" class="hidden xl:block sticky top-14 h-[calc(100vh-3.5rem)] overflow-y-auto py-8"></aside>
</div>`;
main.replaceWith(shell);
shell.querySelector('#slot').replaceWith(main);
document.body.className = 'bg-stone-50 text-stone-800 antialiased';

// Every table scrolls sideways on narrow screens instead of widening the page.
for (const t of main.querySelectorAll('table')) {
  if (t.parentElement.classList.contains('scroll')) continue;
  const wrap = document.createElement('div');
  wrap.className = 'scroll';
  t.replaceWith(wrap);
  wrap.append(t);
}

// Anchor each ID on its home page, then link every other mention to it.
for (const el of main.querySelectorAll('.id, h2, h3')) {
  const m = el.textContent.trim().match(ID_AT_START);
  if (m && ID_HOME[m[2]] === here && !document.getElementById(m[1])) el.id = m[1];
}
const walker = document.createTreeWalker(main, NodeFilter.SHOW_TEXT, {
  acceptNode: (n) => n.parentElement.closest('a, pre, code, .mermaid, .id, h2, h3, script, style')
    ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT,
});
const texts = [];
const hasId = new RegExp(ID_RE.source); // non-global: .test() keeps no lastIndex state
while (walker.nextNode()) if (hasId.test(walker.currentNode.nodeValue)) texts.push(walker.currentNode);
for (const node of texts) {
  const html = node.nodeValue.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(ID_RE, (id, prefix) =>
    `<a class="xref" href="${ID_HOME[prefix] === here ? '' : ID_HOME[prefix]}#${id}">${id}</a>`);
  const span = document.createElement('span');
  span.innerHTML = html;
  node.replaceWith(...span.childNodes);
}

// Stable heading anchors from heading text + on-page TOC
const heads = [...main.querySelectorAll(':scope > h2')];
for (const h of main.querySelectorAll(':scope > h2, :scope > h3')) if (!h.id) h.id = slug(h.textContent) || 'muc';
if (heads.length) {
  document.getElementById('toc').innerHTML = `<p class="text-[11px] font-semibold uppercase tracking-wider text-stone-500 mb-3">Trên trang này (On this page)</p>` +
    heads.map((h) => `<a href="#${h.id}" class="block py-1 text-sm text-stone-600 hover:text-orange-700 leading-5">${h.textContent}</a>`).join('');
}
if (location.hash) document.getElementById(decodeURIComponent(location.hash.slice(1)))?.scrollIntoView();

// Mobile menu (overlay) + guide toggle
const sideEl = document.getElementById('side');
const menuBtn = document.getElementById('menu-btn');
const MOBILE_OPEN = ['!block', 'fixed', 'inset-x-0', 'bottom-0', 'z-20', 'bg-white', 'px-4', 'shadow-lg'];
menuBtn.onclick = () => {
  const open = !sideEl.classList.contains('fixed');
  MOBILE_OPEN.forEach((c) => sideEl.classList.toggle(c, open));
  menuBtn.setAttribute('aria-expanded', String(open));
};
const guideBtn = document.getElementById('guide-btn');
const setGuides = (hide) => {
  document.documentElement.classList.toggle('hide-guides', hide);
  guideBtn.textContent = hide ? 'Hiện hướng dẫn (Show guide)' : 'Ẩn hướng dẫn (Hide guide)';
  guideBtn.setAttribute('aria-pressed', String(hide));
  try { localStorage.setItem('docs-hide-guides', hide ? '1' : ''); } catch {}
};
let hidden = false;
try { hidden = localStorage.getItem('docs-hide-guides') === '1'; } catch {}
setGuides(hidden);
guideBtn.onclick = () => setGuides(!document.documentElement.classList.contains('hide-guides'));

// Index page: document catalogue; statuses are read from each doc's revision table (needs http, not file://).
const cat = document.getElementById('doc-index');
if (cat) {
  cat.innerHTML = Object.entries(PHASES).map(([key, label]) => `
    <h3>${label}</h3>
    <div class="grid sm:grid-cols-2 gap-4 mb-2">
      ${DOCS.filter((d) => d.p === key).map((d) => `
      <a href="${d.f}" class="group block rounded-xl bg-white ring-1 ring-stone-200 p-5 hover:ring-orange-300 hover:shadow-sm">
        <span class="flex items-center justify-between gap-2"><span class="mono text-xs text-stone-500">${d.n}${d.opt ? ' · tùy chọn' : ''}</span><span data-status="${d.f}"></span></span>
        <span class="block mt-2 font-semibold text-stone-900 group-hover:text-orange-700">${d.vi}</span>
        <span class="block text-xs text-stone-500 mb-2">${d.en}</span>
        <span class="block text-sm text-stone-700">${d.q}</span>
      </a>`).join('')}
    </div>`).join('');
  for (const d of DOCS) {
    const slot = cat.querySelector(`[data-status="${d.f}"]`);
    if (d.living) { slot.innerHTML = badge('Đang cập nhật'); continue; }
    fetch(d.f).then((r) => r.text()).then((html) => {
      const m = readMeta(new DOMParser().parseFromString(html, 'text/html'), d);
      if (m) slot.innerHTML = `${badge(m.status)} <span class="text-xs text-stone-500">v${m.version}</span>`;
    }).catch(() => {});
  }
}

// Diagrams: each gets a text alternative from its section heading.
const diagrams = [...main.querySelectorAll('.mermaid')];
for (const m of diagrams) {
  let h = m.previousElementSibling;
  while (h && !/^H[23]$/.test(h.tagName)) h = h.previousElementSibling;
  m.setAttribute('role', 'img');
  m.setAttribute('aria-label', m.dataset.alt || (h ? `Sơ đồ (Diagram): ${h.textContent}` : 'Sơ đồ (Diagram)'));
}
if (diagrams.length) {
  import('https://cdn.jsdelivr.net/npm/mermaid@11.4.1/dist/mermaid.esm.min.mjs').then(({ default: mermaid }) => {
    mermaid.initialize({
      startOnLoad: false,
      theme: 'base',
      // Keep natural size; wide diagrams scroll sideways instead of shrinking to unreadable text.
      flowchart: { useMaxWidth: false },
      er: { useMaxWidth: false },
      state: { useMaxWidth: false },
      sequence: { useMaxWidth: false },
      quadrantChart: { useMaxWidth: false },
      themeVariables: {
        fontFamily: 'Be Vietnam Pro, sans-serif', fontSize: '14px',
        primaryColor: '#fff7ed', primaryBorderColor: '#fb923c', primaryTextColor: '#292524',
        lineColor: '#78716c', secondaryColor: '#f0f9ff', tertiaryColor: '#fafaf9',
      },
    });
    mermaid.run();
  });
}
