/**
 * content.js — YVR content script
 * Runs inside every webpage. Watches ALL text inputs, textareas,
 * and contenteditable elements (Gmail, Claude, WhatsApp, etc.)
 * Sends text to background.js for correction, applies result silently.
 */

(function () {
  'use strict';

  let settings = {};
  let debounceTimer = null;
  let lastCorrected = '';
  let isApplying = false;

  // Load settings from storage
  chrome.storage.sync.get(null, (s) => { settings = s; });
  chrome.storage.onChanged.addListener((changes) => {
    for (const k in changes) settings[k] = changes[k].newValue;
  });

  // ── Find all editable elements ───────────────────────────────────────────

  function isEditable(el) {
    if (!el) return false;
    const tag = el.tagName;
    if (tag === 'INPUT') {
      const type = (el.type || '').toLowerCase();
      return ['text', 'search', 'email', 'url', ''].includes(type);
    }
    if (tag === 'TEXTAREA') return true;
    if (el.isContentEditable) return true;
    return false;
  }

  function getText(el) {
    if (el.isContentEditable) return el.innerText || '';
    return el.value || '';
  }

  function setText(el, text, cursorPos) {
    if (isApplying) return;
    isApplying = true;

    if (el.isContentEditable) {
      // For contenteditable (Gmail, Claude, WhatsApp Web)
      const sel = window.getSelection();
      if (!sel.rangeCount) { isApplying = false; return; }
      const range = sel.getRangeAt(0);
      const offset = range.startOffset;

      // Replace full text content
      el.innerText = text;

      // Restore cursor to end
      try {
        const newRange = document.createRange();
        const textNode = el.firstChild;
        if (textNode) {
          const pos = Math.min(cursorPos || offset, textNode.length);
          newRange.setStart(textNode, pos);
          newRange.collapse(true);
          sel.removeAllRanges();
          sel.addRange(newRange);
        }
      } catch (e) {}
    } else {
      // For input/textarea
      const start = el.selectionStart;
      el.value = text;
      try {
        el.selectionStart = cursorPos || start;
        el.selectionEnd   = cursorPos || start;
      } catch (e) {}
    }

    // Dispatch input event so the page knows content changed
    el.dispatchEvent(new Event('input', { bubbles: true }));
    el.dispatchEvent(new Event('change', { bubbles: true }));

    setTimeout(() => { isApplying = false; }, 100);
  }

  // ── Correction logic ─────────────────────────────────────────────────────

  function getCursorPosition(el) {
    if (el.isContentEditable) {
      const sel = window.getSelection();
      return sel.rangeCount ? sel.getRangeAt(0).startOffset : 0;
    }
    return el.selectionStart || 0;
  }

  function requestCorrection(el, text, cursorPos) {
    if (!text || text.trim().length < 3) return;
    if (text === lastCorrected) return;
    if (settings.enabled === false) return;

    chrome.runtime.sendMessage(
      { type: 'CORRECT', text, settings },
      (response) => {
        if (chrome.runtime.lastError) return;
        if (!response || !response.corrected) return;
        if (response.corrected === text) return;
        if (document.activeElement !== el) return; // user moved away

        lastCorrected = response.corrected;
        setText(el, response.corrected, cursorPos);

        // Show subtle indicator
        showIndicator(el);
      }
    );
  }

  // ── Debounced input handler ──────────────────────────────────────────────

  function onInput(e) {
    if (isApplying) return;
    const el = e.target;
    if (!isEditable(el)) return;

    clearTimeout(debounceTimer);

    const text      = getText(el);
    const cursorPos = getCursorPosition(el);
    const lastChar  = text[cursorPos - 1];

    // Trigger on space (word done) or punctuation (sentence done)
    if (lastChar === ' ' || lastChar === '.' || lastChar === '!' || lastChar === '?') {
      debounceTimer = setTimeout(() => {
        requestCorrection(el, text, cursorPos);
      }, 300); // 300ms debounce — fast but not intrusive
    }
  }

  // ── Visual indicator ─────────────────────────────────────────────────────

  function showIndicator(el) {
    if (settings.silent_mode) return;
    const rect = el.getBoundingClientRect();
    const div  = document.createElement('div');
    div.textContent = '✓ YVR';
    div.style.cssText = `
      position: fixed;
      bottom: ${window.innerHeight - rect.bottom + 8}px;
      left:   ${rect.left}px;
      background: #6366f1;
      color: white;
      padding: 3px 10px;
      border-radius: 20px;
      font-size: 11px;
      font-family: Segoe UI, sans-serif;
      z-index: 999999;
      pointer-events: none;
      opacity: 1;
      transition: opacity 0.5s;
    `;
    document.body.appendChild(div);
    setTimeout(() => { div.style.opacity = '0'; }, 1200);
    setTimeout(() => { div.remove(); }, 1800);
  }

  // ── Attach listeners ─────────────────────────────────────────────────────

  document.addEventListener('input', onInput, true);

  // Watch for dynamically added elements (SPAs like Gmail, Claude)
  const observer = new MutationObserver(() => {
    // Nothing needed — event delegation on document catches all inputs
  });
  observer.observe(document.body, { childList: true, subtree: true });

})();
