const $ = s => document.querySelector(s);
const el = (t, x, c) => { const e = document.createElement(t); if (x) e.textContent = x; if (c) e.className = c; return e; };
const LABEL = {new: 'Not read yet', draft: 'Needs review', approved: 'Visible to students', hidden: 'Hidden'};
const FIELDS = [['summary_en', 'Summary in English', 3], ['summary_gu', 'Summary in Gujarati', 3], ['key_dates', 'Key dates, one per line', 3], ['details_en', 'Rules and details', 9]];
async function call(path, body) {
  const r = await fetch(path, body === undefined ? {} : {method: 'POST', headers: {'Content-Type': 'application/json', 'X-Requested-With': 'pilot-admin'}, body: JSON.stringify(body)});
  const d = await r.json().catch(() => ({})); if (!r.ok) throw new Error(typeof d.detail === 'string' ? d.detail : 'That did not work. Please try again.'); return d;
}
function card(c) {
  const d = el('details'), s = el('summary'); s.append(el('span', LABEL[c.status], 'tag ' + c.status), `${c.title}, no. ${c.number}, dated ${c.issued_on.split('-').reverse().join('-')}`); d.append(s);
  const a = el('a', 'Open the original PDF'); a.href = '/admin/pdf/' + c.id; a.target = '_blank'; d.append(a);
  if (c.error) d.append(el('p', 'The AI could not read this: ' + c.error, 'error'));
  if (c.unclear) d.append(el('p', 'Check carefully: ' + c.unclear, 'error'));
  const inputs = {};
  FIELDS.forEach(([k, label, rows]) => { const l = el('label', label), t = el('textarea'); t.rows = rows; t.value = c[k]; inputs[k] = t; l.append(t); d.append(l); });
  const row = el('div', '', 'actions'), msg = el('span', '', 'soft'); msg.setAttribute('role', 'status');
  const act = (label, status, cls) => { const b = el('button', label, cls); b.onclick = async () => { b.disabled = true;
    try { await call('/admin/circulars/' + c.id, {status, ...Object.fromEntries(Object.entries(inputs).map(([k, t]) => [k, t.value]))});
      c.status = status; s.firstChild.textContent = LABEL[status]; s.firstChild.className = 'tag ' + status; msg.textContent = 'Saved.'; }
    catch (e) { msg.textContent = e.message; } b.disabled = false; }; row.append(b); };
  act('Approve for students', 'approved', 'main'); act('Save as draft', 'draft'); act('Hide', 'hidden'); row.append(msg); d.append(row); return d;
}
async function load() {
  const d = await call('/admin/data'), n = d.stats;
  $('#stats').textContent = `${n.asked} questions in ${n.students} chats. ${n.helpful} marked helpful, ${n.not_helpful} not helpful, ${n.referred} referred to the office, ${n.failed} not answered.`;
  $('#note').textContent = d.check ? `Last check ${d.check.at} UTC: ${d.check.ok ? '' : 'PROBLEM. '}${d.check.note}` : 'The university site has not been checked yet.';
  $('#list').replaceChildren(...d.circulars.map(card)); if (!d.circulars.length) $('#list').textContent = 'No circulars yet. Use the button above to fetch them.';
  if (!d.gaps.length) { $('#gaps').textContent = 'None yet. Questions the assistant could not answer, or that students marked not helpful, appear here.'; return d; }
  const t = el('table'), h = el('tr'); ['Question', 'Missing information', 'Asked (UTC)'].forEach(x => h.append(el('th', x))); t.append(h);
  d.gaps.forEach(g => { const r = el('tr'); [g.question, g.referred || 'Marked not helpful', g.created_at].forEach(x => r.append(el('td', x))); t.append(r); }); $('#gaps').replaceChildren(t); return d;
}
async function watch() {
  const b = $('#check'); b.disabled = true; $('#note').textContent = 'Checking the site and reading new circulars. This can take several minutes; you can keep working here.';
  try {
    let d; do { await new Promise(r => setTimeout(r, 3000)); d = await call('/admin/data'); } while (d.checking);
    const editing = $('#list details[open]');  // do not throw away unsaved edits
    if (!editing) await load();
    $('#note').textContent = (d.check_note || 'Check finished.') + (editing ? ' Save your edits, then reload the page to see changes.' : '');
  } catch (e) { $('#note').textContent = e.message; }
  b.disabled = false;
}
$('#check').onclick = () => call('/admin/check', {}).then(watch, e => { $('#note').textContent = e.message; });
load().then(d => { if (d.checking) watch(); }, e => { $('#note').textContent = e.message; });
