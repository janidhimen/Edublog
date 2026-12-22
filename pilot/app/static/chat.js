const $ = s => document.querySelector(s);
const gate = $('#gate'), chat = $('.chat'), log = $('#log'), box = $('#q'), send = $('.composer button');
const newSession = () => { const id = Array.from(crypto.getRandomValues(new Uint8Array(16)), b => b.toString(16).padStart(2, '0')).join(''); localStorage.session = id; return id; };
let session = localStorage.session || newSession(), busy = false;

function el(tag, text, cls) { const e = document.createElement(tag); if (text) e.textContent = text; if (cls) e.className = cls; return e; }

async function post(path, body, code = localStorage.code || '') {
  let r;
  try { r = await fetch(path, {method: 'POST', headers: {'Content-Type': 'application/json', 'X-Class-Code': encodeURIComponent(code) === code ? code : ''}, body: JSON.stringify(body || {})}); }
  catch { throw Object.assign(new Error('No connection. Check your internet and try again.'), {status: 0}); }
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw Object.assign(new Error(typeof data.detail === 'string' ? data.detail : 'That did not work. Please try again.'), {status: r.status});
  return data;
}

// Small Markdown display. Text is only ever added as text nodes, so answers cannot inject HTML.
function inline(parent, text) {
  text.split(/(\*\*.+?\*\*)/).forEach(p => parent.append(/^\*\*.+\*\*$/.test(p) ? el('strong', p.slice(2, -2)) : p.replace(/`([^`]+)`/g, '$1')));
  return parent;
}
function render(text) {
  const out = el('div'), lines = text.split('\n'); let list = null;
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i].trim(); let m;
    if (line.startsWith('|') && /^\|[\s:|-]+\|?$/.test((lines[i + 1] || '').trim())) {
      const table = el('table'), wrap = el('div', '', 'scroll'); let head = true;
      for (; i < lines.length && lines[i].trim().startsWith('|'); i++) {
        if (/^\|[\s:|-]+\|?$/.test(lines[i].trim())) continue;
        const tr = el('tr'); lines[i].trim().replace(/^\||\|$/g, '').split('|').forEach(c => tr.append(inline(el(head ? 'th' : 'td'), c.trim())));
        table.append(tr); head = false;
      }
      i--; wrap.append(table); out.append(wrap); list = null;
    } else if ((m = line.match(/^#{1,4}\s+(.*)/))) { out.append(inline(el('h3'), m[1])); list = null; }
    else if ((m = line.match(/^([-*•]|(\d+)[.)])\s+(.*)/))) {
      const kind = m[2] ? 'OL' : 'UL';
      if (!list || list.tagName !== kind) { list = el(kind); if (m[2]) list.start = +m[2]; out.append(list); }
      list.append(inline(el('li'), m[3]));
    } else if (/^-{3,}$/.test(line)) list = null;
    else if (line) { out.append(inline(el('p'), line)); list = null; }
  }
  return out;
}

async function welcome() {
  log.replaceChildren(el('p', 'Ask about a topic, a numerical or an exam circular. Or start with a unit:'));
  try {
    const s = await (await fetch('/api/syllabus')).json();
    s.units.forEach(u => { const b = el('button', '', 'unit'); b.append(el('span', `${u.no}. ${u.title}`), el('span', u.weight + '%', 'soft'));
      b.onclick = () => ask(`Give me a short overview of Unit ${u.no}, ${u.title}, and what I should study first.`); log.append(b); });
  } catch { /* the question box still works */ }
}

function addReply(r) {
  const d = el('div', '', 'reply'); d.append(render(r.text));
  if (r.sources.length) {
    const s = el('div', 'Circulars used:', 'sources');
    r.sources.forEach(c => { const p = el('p'), a = el('a', `${c.title}, no. ${c.number}`); a.href = c.url; a.target = '_blank'; a.rel = 'noopener'; p.append(a, ` (dated ${c.issued_on.split('-').reverse().join('-')})`); s.append(p); });
    d.append(s);
  }
  const rate = el('div', '', 'rate');
  [['Helpful', true], ['Not helpful', false]].forEach(([label, helpful]) => { const b = el('button', label);
    b.onclick = () => post('/api/feedback', {session, id: r.id, helpful}).then(() => rate.replaceChildren(el('span', 'Thank you.', 'soft')), e => rate.append(el('span', e.message, 'soft'))); rate.append(b); });
  d.append(rate); return d;
}

async function ask(question) {
  if (busy) return;
  busy = send.disabled = true;
  if (!log.querySelector('.ask')) log.replaceChildren();
  const asked = el('div', question, 'ask'), wait = el('p', 'Working on it. Numericals can take up to a minute.', 'soft');
  log.append(asked, wait); asked.scrollIntoView();
  const mine = session;
  try { const r = await post('/api/ask', {session, question}); if (mine === session) { wait.replaceWith(addReply(r)); asked.scrollIntoView(); } }
  catch (e) {
    if (e.status === 401) { delete localStorage.code; show(e.message); }
    else if (mine === session) { wait.replaceWith(el('p', e.message, 'error')); if (!box.value) box.value = question; }
  } finally { busy = send.disabled = false; }
}

function show(problem) {
  gate.hidden = !!localStorage.code; chat.hidden = !localStorage.code;
  const err = $('#gate .error'); err.hidden = !problem; err.textContent = problem || '';
  if (localStorage.code && !log.children.length) welcome();
}
$('#gate form').onsubmit = async e => {
  e.preventDefault(); const code = $('#code').value.trim();
  try { await post('/api/check-code', null, code); localStorage.code = code; show(); } catch (x) { show(x.message); }
};
$('.composer').onsubmit = e => { e.preventDefault(); const q = box.value.trim(); if (q.length > 1 && !busy) { box.value = ''; box.style.height = ''; ask(q); } };
box.oninput = () => { box.style.height = ''; box.style.height = box.scrollHeight + 2 + 'px'; };
box.onkeydown = e => { if (e.key === 'Enter' && !e.shiftKey && !e.isComposing && matchMedia('(pointer:fine)').matches) { e.preventDefault(); $('.composer').requestSubmit(); } };
$('#fresh').onclick = () => { session = newSession(); welcome(); };
show();
