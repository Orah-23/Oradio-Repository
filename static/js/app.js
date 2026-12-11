/* Author: Francois Oratile Kgatlhanye
 * Date: 2026-12-10
 * Description: Site-wide behaviour — theme, voice-note player, AJAX toggles, filters.
 */
(function () {
  'use strict';

  const csrf = () => document.querySelector('meta[name="csrf-token"]')?.content || '';
  const xhrHeaders = () => ({ 'X-Requested-With': 'XMLHttpRequest', 'X-CSRFToken': csrf() });

  // ── Theme ──────────────────────────────────────────────────
  document.addEventListener('click', (e) => {
    if (!e.target.closest('[data-theme-toggle]')) return;
    const root = document.documentElement;
    const next = getComputedStyle(root).colorScheme === 'dark' ? 'light' : 'dark';
    root.dataset.theme = next;
    try { localStorage.setItem('oradio-theme', next); } catch (_) { /* private mode */ }
  });

  // ── Flash messages auto-dismiss ────────────────────────────
  setTimeout(() => document.querySelectorAll('.flash__item').forEach((n) => n.remove()), 5000);

  // ── Generic show/hide ──────────────────────────────────────
  document.addEventListener('click', (e) => {
    const btn = e.target.closest('[data-toggle-target]');
    if (!btn) return;
    const el = document.getElementById(btn.dataset.toggleTarget);
    if (el) el.hidden = !el.hidden;
  });

  // ── Live filter for lists ──────────────────────────────────
  document.addEventListener('input', (e) => {
    const box = e.target.closest('[data-filter]');
    if (!box) return;
    const q = box.value.trim().toLowerCase();
    document.querySelectorAll(box.dataset.filter).forEach((row) => {
      row.hidden = q !== '' && !row.textContent.toLowerCase().includes(q);
    });
  });

  // ── Avatar preview ─────────────────────────────────────────
  document.addEventListener('change', (e) => {
    const input = e.target.closest('input[type=file][data-preview]');
    const img = input && document.querySelector(input.dataset.preview);
    if (img && input.files[0]) img.src = URL.createObjectURL(input.files[0]);
  });

  // ── Reaction / follow toggles without a page reload ────────
  document.addEventListener('submit', async (e) => {
    const form = e.target.closest('form[data-toggle]');
    if (!form) return;
    e.preventDefault();
    try {
      const res = await fetch(form.action, { method: 'POST', headers: xhrHeaders(), body: new FormData(form) });
      if (res.redirected) { location.href = res.url; return; }
      const data = await res.json();
      const btn = form.querySelector('button');
      if (form.dataset.toggle === 'react') {
        btn.classList.toggle('is-on', data.reacted);
        btn.querySelector('.count').textContent = data.count;
      } else {
        btn.textContent = data.following ? 'Following' : 'Follow';
        btn.classList.toggle('btn--primary', !data.following);
        const fc = document.querySelector('[data-follower-count]');
        if (fc) fc.textContent = data.followers;
      }
    } catch (_) { form.submit(); }
  });

  // ── Voice-note player ──────────────────────────────────────
  const BARS = 30;
  const SPEEDS = [1, 1.5, 2];
  let playing = null;

  const fmt = (s) => (isFinite(s) ? `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}` : '0:00');

  function seeded(str) {            // stable pseudo-random bar heights per recording
    let h = 2166136261;
    for (let i = 0; i < str.length; i++) { h ^= str.charCodeAt(i); h = Math.imul(h, 16777619); }
    return () => {
      h += 0x6d2b79f5;
      let t = Math.imul(h ^ (h >>> 15), 1 | h);
      t ^= t + Math.imul(t ^ (t >>> 7), 61 | t);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  class VoiceNote {
    constructor(el) {
      this.el = el; this.audio = null; this.speed = 0;
      this.btn = el.querySelector('.vn__btn');
      this.wave = el.querySelector('.vn__wave');
      this.time = el.querySelector('.vn__time');
      this.speedBtn = el.querySelector('.vn__speed');
      const rnd = seeded(el.dataset.src || 'oradio');
      for (let i = 0; i < BARS; i++) {
        const b = document.createElement('i');
        b.style.height = `${20 + rnd() * 80}%`;
        this.wave.appendChild(b);
      }
      this.btn.addEventListener('click', () => this.toggle());
      this.speedBtn?.addEventListener('click', () => this.cycleSpeed());
      this.wave.addEventListener('click', (e) => this.seek(e));
      if (el.dataset.src && 'IntersectionObserver' in window) {
        const io = new IntersectionObserver((entries) => {
          if (entries.some((x) => x.isIntersecting)) { io.disconnect(); this.load(); }
        });
        io.observe(el);
      }
    }
    load() {
      const src = this.el.dataset.src;
      if (!src) return null;
      if (this.audio && this.audio.dataset.src === src) return this.audio;
      const a = new Audio();
      a.preload = 'metadata'; a.src = src; a.dataset.src = src;
      a.addEventListener('loadedmetadata', () => {
        // MediaRecorder files report Infinity until the end has been reached once.
        if (a.duration === Infinity) {
          a.currentTime = 1e101;
          a.addEventListener('timeupdate', () => { a.currentTime = 0; }, { once: true });
        }
        this.render();
      });
      a.addEventListener('durationchange', () => this.render());
      a.addEventListener('timeupdate', () => this.render());
      a.addEventListener('ended', () => { this.setPlaying(false); a.currentTime = 0; this.render(); });
      a.addEventListener('pause', () => this.setPlaying(false));
      a.addEventListener('play', () => this.setPlaying(true));
      this.audio = a;
      return a;
    }
    setPlaying(on) { this.el.classList.toggle('is-playing', on); }
    render() {
      const a = this.audio;
      if (!a) return;
      const dur = isFinite(a.duration) ? a.duration : 0;
      const p = dur ? a.currentTime / dur : 0;
      const bars = this.wave.children;
      for (let i = 0; i < bars.length; i++) bars[i].classList.toggle('on', i / bars.length < p);
      this.time.textContent = a.currentTime > 0 && !a.paused ? fmt(a.currentTime) : fmt(dur);
    }
    toggle() {
      const a = this.load();
      if (!a) return;
      if (a.paused) {
        if (playing && playing !== this && playing.audio) playing.audio.pause();   // one at a time
        a.playbackRate = SPEEDS[this.speed];
        a.play().catch(() => {});
        playing = this;
      } else a.pause();
    }
    seek(e) {
      const a = this.load();
      if (!a || !isFinite(a.duration)) return;
      const r = this.wave.getBoundingClientRect();
      a.currentTime = Math.min(1, Math.max(0, (e.clientX - r.left) / r.width)) * a.duration;
    }
    cycleSpeed() {
      this.speed = (this.speed + 1) % SPEEDS.length;
      this.speedBtn.textContent = `${SPEEDS[this.speed]}×`;
      if (this.audio) this.audio.playbackRate = SPEEDS[this.speed];
    }
  }

  function initVoiceNotes(root) {
    (root || document).querySelectorAll('.vn:not([data-ready])').forEach((el) => {
      el.dataset.ready = '1';
      el._vn = new VoiceNote(el);
    });
  }

  window.Oradio = { initVoiceNotes, xhrHeaders };
  initVoiceNotes();
})();
