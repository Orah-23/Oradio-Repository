/* Author: Francois Oratile Kgatlhanye
 * Date: 2026-12-10
 * Description: Chat thread — send text, live polling, read receipts, auto-scroll.
 */
(function () {
  'use strict';
  const thread = document.getElementById('thread');
  if (!thread) return;

  const scroller = document.getElementById('thread-scroll');
  const form = document.getElementById('chat-form');
  const input = form.elements.body;
  const status = document.getElementById('chat-status');
  let lastId = Number(thread.dataset.lastId) || 0;
  let busy = false;

  const scrollDown = () => { scroller.scrollTop = scroller.scrollHeight; };
  const nearBottom = () => scroller.scrollHeight - scroller.scrollTop - scroller.clientHeight < 120;
  const bump = (id) => { lastId = Math.max(lastId, Number(id) || 0); };

  function append(html, force) {
    if (!html) return;
    const stick = force || nearBottom();
    const tpl = document.createElement('template');
    tpl.innerHTML = html.trim();
    tpl.content.querySelectorAll('.msg-wrap[data-id]').forEach((n) => {
      if (thread.querySelector(`.msg-wrap[data-id="${n.dataset.id}"]`)) n.remove();   // de-dupe
      else n.classList.add('is-new');
    });
    thread.appendChild(tpl.content);
    document.getElementById('thread-empty')?.remove();
    window.Oradio.initVoiceNotes(thread);
    if (stick) scrollDown();
  }

  // Mic ⇄ send button swap, like WhatsApp.
  input.addEventListener('input', () => form.classList.toggle('has-text', input.value.trim() !== ''));

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const text = input.value.trim();
    if (!text) return;
    input.value = '';
    form.classList.remove('has-text');
    const fd = new FormData();
    fd.append('body', text);
    try {
      const res = await fetch(form.action, { method: 'POST', headers: window.Oradio.xhrHeaders(), body: fd });
      const data = await res.json();
      if (!data.ok) throw new Error(data.error);
      append(data.html, true);
      bump(data.id);
    } catch (_) {
      input.value = text;                      // hand the text back so nothing is lost
      form.classList.add('has-text');
    }
    input.focus();
  });

  document.addEventListener('voice:sent', (e) => {
    if (e.detail.html) { append(e.detail.html, true); bump(e.detail.id); }
  });

  async function poll() {
    if (busy || document.hidden) return;
    busy = true;
    try {
      const pending = [...thread.querySelectorAll('.msg--out[data-read="0"]')].map((n) => n.dataset.id).join(',');
      const res = await fetch(`${thread.dataset.pollUrl}?after=${lastId}&pending=${pending}`, { headers: window.Oradio.xhrHeaders() });
      if (res.redirected) { location.href = res.url; return; }
      const data = await res.json();
      append(data.html);
      bump(data.last_id);
      data.read_ids.forEach((id) => {
        const m = thread.querySelector(`.msg--out[data-id="${id}"]`);
        if (m) m.dataset.read = '1';
      });
      status.textContent = data.status;
      status.classList.toggle('is-online', data.online);
    } catch (_) { /* offline — try again next tick */ }
    busy = false;
  }

  setInterval(poll, 3000);
  document.addEventListener('visibilitychange', poll);
  scrollDown();
})();
