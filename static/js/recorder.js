/* Author: Francois Oratile Kgatlhanye
 * Date: 2026-12-10
 * Description: Shared microphone recorder used by posts, comments, replies and chat.
 *   Markup: <div class="vc" data-voice-composer data-url=".." data-field="media"
 *                data-extra="#caption" data-autosend data-no-redirect> … </div>
 */
(function () {
  'use strict';

  const MAX_SECONDS = 300;
  const MIME_CANDIDATES = ['audio/webm;codecs=opus', 'audio/webm', 'audio/mp4', 'audio/ogg;codecs=opus'];

  const pickMime = () => (window.MediaRecorder ? MIME_CANDIDATES.find((t) => MediaRecorder.isTypeSupported(t)) || '' : '');
  const extFor = (mime) => (mime.includes('mp4') ? 'm4a' : mime.includes('ogg') ? 'ogg' : 'webm');
  const fmt = (s) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;

  class VoiceComposer {
    constructor(root) {
      this.root = root;
      this.q = (role) => root.querySelector(`[data-role="${role}"]`);
      this.set('idle');
      this.q('record').addEventListener('click', () => this.start());
      this.q('cancel').addEventListener('click', () => this.reset());
      this.q('stop').addEventListener('click', () => this.stop());
      this.q('discard')?.addEventListener('click', () => this.reset());
      this.q('submit')?.addEventListener('click', () => this.upload());
    }

    set(state) { this.root.dataset.state = state; }

    error(msg) {
      let el = this.root.querySelector('.vc-error');
      if (!el) { el = document.createElement('span'); el.className = 'vc-error'; this.root.appendChild(el); }
      el.textContent = msg;
      setTimeout(() => { if (el.textContent === msg) el.textContent = ''; }, 6000);
    }

    async start() {
      if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
        return this.error('Recording is not supported in this browser.');
      }
      try {
        this.stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      } catch (_) {
        return this.error('Microphone access was blocked.');
      }
      const mime = pickMime();
      this.chunks = [];
      this.cancelled = false;
      this.recorder = new MediaRecorder(this.stream, mime ? { mimeType: mime } : undefined);
      this.recorder.ondataavailable = (e) => { if (e.data.size) this.chunks.push(e.data); };
      this.recorder.onstop = () => this.finish();
      this.recorder.start();
      this.seconds = 0;
      this.q('timer').textContent = '0:00';
      this.timer = setInterval(() => {
        this.seconds += 1;
        this.q('timer').textContent = fmt(this.seconds);
        if (this.seconds >= MAX_SECONDS) this.stop();
      }, 1000);
      this.set('recording');
    }

    stop() {
      if (this.recorder && this.recorder.state !== 'inactive') this.recorder.stop();
    }

    release() {
      clearInterval(this.timer);
      this.stream?.getTracks().forEach((t) => t.stop());   // switch the mic indicator off
    }

    finish() {
      this.release();
      if (this.cancelled) return;
      const type = this.recorder.mimeType || pickMime() || 'audio/webm';
      this.blob = new Blob(this.chunks, { type });
      if (this.root.hasAttribute('data-autosend')) { this.upload(); return; }
      const vn = this.root.querySelector('.vn');
      if (vn) {                                           // preview before posting
        if (this.url) URL.revokeObjectURL(this.url);
        this.url = URL.createObjectURL(this.blob);
        vn.dataset.src = this.url;
        if (vn._vn) { vn._vn.audio?.pause(); vn._vn.audio = null; vn._vn.setPlaying(false); }
      }
      this.set('review');
    }

    reset() {
      this.cancelled = true;
      if (this.recorder && this.recorder.state !== 'inactive') this.recorder.stop();
      this.release();
      this.blob = null;
      this.set('idle');
    }

    async upload() {
      if (!this.blob) return;
      const submit = this.q('submit');
      if (submit) submit.disabled = true;
      const fd = new FormData();
      fd.append(this.root.dataset.field || 'media', this.blob, `voice.${extFor(this.blob.type)}`);
      if (this.root.dataset.extra) {
        document.querySelectorAll(this.root.dataset.extra).forEach((el) => el.name && fd.append(el.name, el.value));
      }
      try {
        const res = await fetch(this.root.dataset.url, { method: 'POST', headers: window.Oradio.xhrHeaders(), body: fd });
        if (res.redirected) { location.href = res.url; return; }
        const data = await res.json();
        if (!data.ok) throw new Error(data.error || 'Upload failed.');
        this.blob = null;
        this.set('idle');
        this.root.dispatchEvent(new CustomEvent('voice:sent', { bubbles: true, detail: data }));
        if (data.redirect && !this.root.hasAttribute('data-no-redirect')) location.href = data.redirect;
      } catch (err) {
        this.error(err.message || 'Upload failed.');
        this.set(this.root.hasAttribute('data-autosend') ? 'idle' : 'review');
      } finally {
        if (submit) submit.disabled = false;
      }
    }
  }

  document.querySelectorAll('[data-voice-composer]').forEach((el) => new VoiceComposer(el));
})();
