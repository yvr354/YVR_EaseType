'use strict';
const $ = id => document.getElementById(id);

const DEFAULTS = {
  enabled: true, spell: true, grammar: true, silent_mode: false,
  engine: 'languagetool', lang: 'en',
  gemini_key: '', gemini_model: 'gemini-2.0-flash',
  ollama_url: 'http://localhost:11434', ollama_model: 'mistral',
  lmstudio_url: 'http://localhost:1234', lmstudio_model: '',
  corrections: 0, today: 0, today_date: '',
};

chrome.storage.sync.get(DEFAULTS, (s) => {
  $('statusDot').className    = 'status-dot' + (s.enabled ? '' : ' off');
  $('statusText').textContent = s.enabled ? 'Active' : 'Paused';
  $('spellToggle').checked    = s.spell;
  $('grammarToggle').checked  = s.grammar;
  $('silentToggle').checked   = s.silent_mode;
  $('engineSelect').value     = s.engine;
  $('langSelect').value       = s.lang;
  $('geminiKey').value        = s.gemini_key;
  $('geminiModel').value      = s.gemini_model;
  $('ollamaUrl').value        = s.ollama_url;
  $('ollamaModel').value      = s.ollama_model;
  $('lmstudioUrl').value      = s.lmstudio_url;
  $('lmstudioModel').value    = s.lmstudio_model;
  $('corrCount').textContent  = s.corrections;
  const today = new Date().toDateString();
  $('todayCount').textContent = (s.today_date === today) ? s.today : 0;
  showEngineFields(s.engine);
});

$('masterToggle').addEventListener('click', () => {
  chrome.storage.sync.get(['enabled'], (s) => {
    const next = !s.enabled;
    chrome.storage.sync.set({ enabled: next });
    $('statusDot').className    = 'status-dot' + (next ? '' : ' off');
    $('statusText').textContent = next ? 'Active' : 'Paused';
  });
});

function showEngineFields(engine) {
  $('geminiFields').classList.toggle('visible',   engine === 'gemini');
  $('ollamaFields').classList.toggle('visible',   engine === 'ollama');
  $('lmstudioFields').classList.toggle('visible', engine === 'lmstudio');
}
$('engineSelect').addEventListener('change', e => showEngineFields(e.target.value));

$('saveBtn').addEventListener('click', () => {
  chrome.storage.sync.set({
    spell:          $('spellToggle').checked,
    grammar:        $('grammarToggle').checked,
    silent_mode:    $('silentToggle').checked,
    engine:         $('engineSelect').value,
    lang:           $('langSelect').value,
    gemini_key:     $('geminiKey').value.trim(),
    gemini_model:   $('geminiModel').value,
    ollama_url:     $('ollamaUrl').value.trim(),
    ollama_model:   $('ollamaModel').value.trim(),
    lmstudio_url:   $('lmstudioUrl').value.trim(),
    lmstudio_model: $('lmstudioModel').value.trim(),
  }, () => {
    $('saveBtn').textContent = '✅ Saved!';
    $('saveBtn').classList.add('saved');
    setTimeout(() => {
      $('saveBtn').textContent = '💾 Save Settings';
      $('saveBtn').classList.remove('saved');
    }, 1800);
  });
});
