'use strict';

const LANGUAGETOOL_URL = 'https://api.languagetool.org/v2/check';
const GEMINI_BASE = 'https://generativelanguage.googleapis.com/v1beta/models';

const PROMPT = text =>
  `Fix ONLY spelling and grammar errors. Return ONLY the corrected text. No explanation. No quotes. If already correct return unchanged.\n\nText: ${text}`;

const LANG_MAP = {
  'en':'en-US','it':'it','es':'es','fr':'fr','de':'de-DE',
  'pt':'pt-BR','ru':'ru-RU','nl':'nl','pl':'pl-PL','ar':'ar',
  'tr':'tr','uk':'uk-UA','zh':'zh-CN','ja':'ja','ko':'ko-KR',
};

const SKIP = new Set([
  'i','a','an','the','is','it','in','on','at','to','do','go','be','by',
  'or','of','if','as','so','no','my','we','he','she','me','us','up','ok',
  'hi','am','vs','mr','ms','dr','tv','pc','ah','oh','uh','hm','etc',
]);

chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  if (msg.type === 'CORRECT') {
    const text = msg.text?.trim();
    if (!text || text.length < 2 || SKIP.has(text.toLowerCase())) {
      sendResponse({ corrected: null }); return true;
    }
    correctText(text, msg.settings)
      .then(corrected => sendResponse({ corrected }))
      .catch(() => sendResponse({ corrected: null }));
    return true;
  }
});

async function correctText(text, s = {}) {
  const engine = s.engine || 'languagetool';
  try {
    if (engine === 'gemini' && s.gemini_key)
      return await correctGemini(text, s.gemini_key, s.gemini_model || 'gemini-2.0-flash');
    if (engine === 'ollama')
      return await correctOllama(text, s.ollama_url, s.ollama_model || 'mistral');
    if (engine === 'lmstudio')
      return await correctLMStudio(text, s.lmstudio_url, s.lmstudio_model);
    return await correctLT(text, s.lang || 'en');
  } catch(e) {
    console.warn('[YVR] fallback to LT:', e.message);
    try { return await correctLT(text, s.lang || 'en'); } catch { return null; }
  }
}

async function correctLT(text, lang) {
  const body = new URLSearchParams({ text, language: LANG_MAP[lang] || 'en-US' });
  const res  = await fetch(LANGUAGETOOL_URL, {
    method: 'POST', headers: {'Content-Type':'application/x-www-form-urlencoded'}, body
  });
  if (!res.ok) return null;
  const data = await res.json();
  if (!data.matches?.length) return null;
  let result = text, shift = 0;
  for (const m of data.matches) {
    if (!m.replacements?.length) continue;
    const best = m.replacements[0].value;
    const off  = m.offset + shift;
    result = result.slice(0, off) + best + result.slice(off + m.length);
    shift += best.length - m.length;
  }
  return result !== text ? result : null;
}

async function correctGemini(text, apiKey, model) {
  const url = `${GEMINI_BASE}/${model}:generateContent?key=${apiKey}`;
  const res = await fetch(url, {
    method: 'POST', headers: {'Content-Type':'application/json'},
    body: JSON.stringify({
      contents: [{parts: [{text: PROMPT(text)}]}],
      generationConfig: {temperature: 0, maxOutputTokens: 1024}
    })
  });
  if (!res.ok) throw new Error(`Gemini ${res.status}`);
  const data = await res.json();
  const out  = data?.candidates?.[0]?.content?.parts?.[0]?.text?.trim();
  return (out && out !== text) ? out : null;
}

async function correctOllama(text, url = 'http://localhost:11434', model = 'mistral') {
  const res = await fetch(`${url}/api/generate`, {
    method: 'POST', headers: {'Content-Type':'application/json'},
    body: JSON.stringify({model, prompt: PROMPT(text), stream: false})
  });
  if (!res.ok) throw new Error(`Ollama ${res.status}`);
  const data = await res.json();
  const out  = data?.response?.trim();
  return (out && out !== text) ? out : null;
}

async function correctLMStudio(text, url = 'http://localhost:1234', model = '') {
  const body = {
    messages: [{role:'user', content: PROMPT(text)}],
    temperature: 0, max_tokens: 1024
  };
  if (model) body.model = model;
  const res = await fetch(`${url}/v1/chat/completions`, {
    method: 'POST', headers: {'Content-Type':'application/json'},
    body: JSON.stringify(body)
  });
  if (!res.ok) throw new Error(`LMStudio ${res.status}`);
  const data = await res.json();
  const out  = data?.choices?.[0]?.message?.content?.trim();
  return (out && out !== text) ? out : null;
}
