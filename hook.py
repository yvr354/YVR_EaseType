import time, threading, asyncio, ctypes
from pynput import keyboard
from corrector import correct
from app_detector import get_active_app_name, should_skip, is_ide
from win_input import send_backspaces, send_string

_SKIP_SHORT = {
    # English
    "i","a","an","the","is","it","in","on","at","to","do","go","be","by",
    "or","of","if","as","so","no","my","we","he","she","me","us","up","ok",
    "hi","am","vs","mr","ms","dr","tv","pc","ah","oh","uh","hm","etc",
    # Italian
    "il","lo","la","le","li","di","da","un","che","non","per","con","su",
    "ma","se","ci","ne","si","io","tu","lui","lei","noi","voi",
    # Spanish
    "el","yo","tu","es","en","de","que","por","con","sin","ser",
    # French
    "je","tu","il","le","la","de","et","en","un","que","pas","pour",
    # German
    "ich","du","er","sie","wir","ihr","das","der","die","und","ein",
}

def get_hwnd():
    return ctypes.windll.user32.GetForegroundWindow()


class KeyboardHook:
    def __init__(self, config, loop):
        self.config = config
        self.loop   = loop
        self.listener    = None
        # Per-window buffers: { hwnd: [chars...] }
        self._bufs       = {}   # word buffer per window
        self._sbufs      = {}   # sentence buffer per window
        self._lock       = threading.Lock()
        self._shift_held = False  # tracks Shift key state
        self._last_injection_time = 0
        self._sentence_check_id = 0

    def _get_buf(self, hwnd):
        """Get or create the word buffer for a specific window."""
        if hwnd not in self._bufs:
            self._bufs[hwnd] = []
        return self._bufs[hwnd]

    def _get_sbuf(self, hwnd):
        """Get or create the sentence buffer for a specific window."""
        if hwnd not in self._sbufs:
            self._sbufs[hwnd] = []
        return self._sbufs[hwnd]

    def _cleanup_old_windows(self):
        """Remove buffers for windows that are no longer relevant (keep max 50)."""
        if len(self._bufs) > 50:
            oldest = list(self._bufs.keys())[:25]
            for k in oldest:
                self._bufs.pop(k, None)
                self._sbufs.pop(k, None)

    def start(self):
        self.listener = keyboard.Listener(
            on_press=self._on_press,
            on_release=self._on_release,
        )
        self.listener.start()

    def stop(self):
        if self.listener:
            self.listener.stop()

    # ── Key release — only used for Shift tracking ──────────────────────────
    def _on_release(self, key):
        if key in (keyboard.Key.shift, keyboard.Key.shift_r):
            self._shift_held = False

    # ── Key press ───────────────────────────────────────────────────────────
    def _on_press(self, key):
        if not self.config.get("enabled", True):
            return
            
        # --- Lockout Check ---
        # If we are currently injecting (or just finished), ignore all physical 
        # keydown events to prevent the listener from hearing itself and looping.
        # We check against the dynamic future timestamp set during injection.
        if time.time() < self._last_injection_time:
            return

        app = get_active_app_name()
        if should_skip(app, self.config.get("skip_apps", [])):
            return
        self._in_ide = is_ide(app)

        # Track shift state
        if key in (keyboard.Key.shift, keyboard.Key.shift_r):
            self._shift_held = True
            return

        try:
            char = key.char
            if char:
                hwnd = get_hwnd()
                with self._lock:
                    buf = self._get_buf(hwnd)
                    sbuf = self._get_sbuf(hwnd)
                    buf.append(char)
                    sbuf.append(char)
                
                # ── Punctuation → grammar-check the sentence ────────────────
                if char in (".", ",", "?", "!"):
                    with self._lock:
                        sbuf = self._get_sbuf(hwnd)
                        # Grab the exact string currently in this window's memory
                        sentence = "".join(sbuf)
                        # Remove punctuation mark for the clean check string
                        clean_sentence = sentence[:-1].strip()
                        
                        # Clear only this window's sentence buffer
                        self._sbufs[hwnd] = sbuf[len(sentence):]
                        self._bufs[hwnd] = []
                        self._sentence_check_id += 1
                        check_id = self._sentence_check_id
                        self._cleanup_old_windows()
                        
                    if not self._in_ide and clean_sentence and len(clean_sentence) > 6 and self.config.get("grammar_check", True):
                        asyncio.run_coroutine_threadsafe(
                            self._do_sentence(sentence, hwnd, check_id), self.loop)
                return
        except AttributeError:
            pass

        # ── Space → spell-check current word ────────────────────────────────
        if key == keyboard.Key.space:
            hwnd = get_hwnd()
            with self._lock:
                buf = self._get_buf(hwnd)
                word = "".join(buf).strip()
                self._bufs[hwnd] = []
                self._get_sbuf(hwnd).append(" ")
            if self._in_ide:
                return
            if word and len(word) >= 3 and word.lower() not in _SKIP_SHORT:
                if self.config.get("spell_check", True):
                    asyncio.run_coroutine_threadsafe(
                        self._do_word(word, hwnd), self.loop)

        # ── Enter key ────────────────────────────────────────────────────────
        elif key == keyboard.Key.enter:
            hwnd = get_hwnd()
            with self._lock:
                self._sbufs[hwnd] = []
                self._bufs[hwnd]  = []

        # ── Backspace → remove last char from both buffers ──────────────────
        elif key == keyboard.Key.backspace:
            hwnd = get_hwnd()
            with self._lock:
                buf = self._get_buf(hwnd)
                sbuf = self._get_sbuf(hwnd)
                if buf:  buf.pop()
                if sbuf: sbuf.pop()

        # ── Tab / Esc → clear both buffers ──────────────────────────────────
        elif key in (keyboard.Key.tab, keyboard.Key.esc):
            hwnd = get_hwnd()
            with self._lock:
                self._bufs[hwnd]  = []
                self._sbufs[hwnd] = []

    # ── Async correction helpers ─────────────────────────────────────────────
    async def _do_word(self, word, hwnd):
        try:
            corrected = await correct(word, self.config)
            if corrected:
                threading.Thread(
                    target=self._apply_word,
                    args=(word, corrected, hwnd),
                    daemon=True,
                ).start()
        except Exception as e:
            print(f"[Word Error] {e}")

    async def _do_sentence(self, sentence, hwnd, check_id):
        try:
            corrected = await correct(sentence, self.config)
            if corrected:
                if self._sentence_check_id != check_id:
                    print(f"[Trace] Aborting older sentence check {check_id} (current is {self._sentence_check_id})")
                    return
                threading.Thread(
                    target=self._apply_sentence,
                    args=(sentence, corrected, hwnd),
                    daemon=True,
                ).start()
        except Exception as e:
            print(f"[Sentence Error] {e}")

    # ── Apply corrections ────────────────────────────────────────────────────
    def _apply_word(self, original, corrected, hwnd):
        time.sleep(0.07)
        if get_hwnd() != hwnd:
            return
        if should_skip(get_active_app_name(), self.config.get("skip_apps", [])):
            return
            
        try:
            # LOCK the listener BEFORE we start typing — this prevents it from
            # hearing our own backspaces/characters and triggering a new check
            self._last_injection_time = time.time() + 9999
            
            send_backspaces(len(original) + 1)   # +1 for the space that triggered it
            time.sleep(0.03)
            send_string(corrected + " ")
            
            # CRITICAL: We just changed the physical screen. 
            # We MUST update THIS WINDOW's sentence buffer so it matches!
            with self._lock:
                sbuf = self._get_sbuf(hwnd)
                s = "".join(sbuf)
                # Replace the last occurrence of the misspelled word
                if s.endswith(original + " "):
                    s = s[:-(len(original) + 1)] + corrected + " "
                    self._sbufs[hwnd] = list(s)
                else:
                    parts = s.rsplit(original + " ", 1)
                    if len(parts) == 2:
                        s = parts[0] + corrected + " " + parts[1]
                        self._sbufs[hwnd] = list(s)
                        
        finally:
            # Keep listener locked for 1.5s AFTER injection completes
            self._last_injection_time = time.time() + 1.5
            
        self.config.increment_stat()
        if not self.config.get("silent_mode", False):
            print(f"[Spell] '{original}' → '{corrected}'")

    def _apply_sentence(self, original, corrected, hwnd):
        # Punctuation was used — backspace over the whole sentence + the punctuation mark
        print(f"[Trace] _apply_sentence called for '{original}' -> '{corrected}' (target hwnd: {hwnd})")
        time.sleep(0.08)
        current_hwnd = get_hwnd()
        if current_hwnd != hwnd:
            print(f"[Trace] Aborting: Window focus changed (was {hwnd}, now {current_hwnd})")
            return
        active_app = get_active_app_name()
        if should_skip(active_app, self.config.get("skip_apps", [])):
            print(f"[Trace] Aborting: Active app '{active_app}' is skipped")
            return
        
        print(f"[Trace] Injecting {len(original)} backspaces and text '{corrected}'")
        try:
            # LOCK the listener BEFORE we start typing
            self._last_injection_time = time.time() + 9999
            
            send_backspaces(len(original))
            time.sleep(0.04)
            send_string(corrected)
        finally:
            # Keep listener locked for 2.0s AFTER injection completes
            self._last_injection_time = time.time() + 2.0
            
        self.config.increment_stat()
        if not self.config.get("silent_mode", False):
            preview = original[:40] + ("..." if len(original) > 40 else "")
            print(f"[Grammar] '{preview}' → fixed")
