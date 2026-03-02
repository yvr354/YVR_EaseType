"""
corrector.py — Multi-engine correction
Model is always read from config — never hardcoded.
"""

import aiohttp
import re

LANGUAGETOOL_URL = "https://api.languagetool.org/v2/check"
GEMINI_BASE      = "https://generativelanguage.googleapis.com/v1beta/models"

LANG_NAMES = {
    "en": "English", "it": "Italian", "es": "Spanish", "fr": "French",
    "de": "German", "pt": "Portuguese", "ru": "Russian", "nl": "Dutch",
    "pl": "Polish", "ar": "Arabic", "tr": "Turkish", "uk": "Ukrainian",
    "zh": "Chinese", "ja": "Japanese", "ko": "Korean",
}

SYSTEM_PROMPT = (
    "You are an automated backend grammar API for {lang_name}. "
    "You accept a raw string from the user written in {lang_name}. "
    "You output ONLY the grammatically corrected {lang_name} string. "
    "NEVER translate to another language. Keep the text in {lang_name}. "
    "You NEVER speak directly to the user. "
    "You NEVER output conversational filler or apologies. "
    "Adhere strictly to this output format."
)

PROMPT = (
    "Fix ONLY spelling and grammar errors in the following {lang_name} text. "
    "Return ONLY the corrected {lang_name} text. No explanation. No quotes. "
    "Do NOT translate to any other language. "
    "If already correct return the exact word: unchanged\n\nText: {text}"
)

LANG_MAP = {
    "en":"en-US","it":"it","es":"es","fr":"fr","de":"de-DE",
    "pt":"pt-BR","ru":"ru-RU","nl":"nl","pl":"pl-PL","ar":"ar",
    "tr":"tr","uk":"uk-UA","zh":"zh-CN","ja":"ja","ko":"ko-KR",
}

_SKIP = {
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

def clean_llm_output(original: str, output: str) -> str | None:
    if not output: return None
    out = output.strip()
    if out.lower() == "unchanged" or out.lower() == f'"{original.lower()}"':
        return None
    prefixes = ["the corrected text is:", "corrected text:", "correction:", "the corrected word is:"]
    out_lower = out.lower()
    for p in prefixes:
        if p in out_lower:
            out = out[out_lower.find(p) + len(p):].strip()
            break
    if len(out) >= 2 and ((out[0]=='"' and out[-1]=='"') or (out[0]=="'" and out[-1]=="'")):
        out = out[1:-1].strip()
        
    # Strip parenthetical garbage at the end like "(Correct)" or "(no changes needed)"
    out = re.sub(r'\s*\([^)]*\)\s*$', '', out).strip()
    
    # Anti-Chat Bouncer (Drop AI apologies and explanations)
    lower_out = out.lower()
    bot_phrases = [
        "as an ai", 
        "i am an ai",
        "i don't have the ability",
        "i cannot",
        "i can certainly help",
        "the text provided is already",
        "no changes are needed",
        "the output remains unchanged",
        "assuming it's a misspelled",
        "there is no error",
        "the text is already correct",
        "grammatically correct",
        'should be "'
    ]
    for phrase in bot_phrases:
        if phrase in lower_out:
            print(f"[Anti-Chat] Dropping obvious AI filler: {out[:30]}...")
            return None
            
    # Proportional Length Check
    # If the LLM generates a massive paragraph for a tiny sentence, discard it.
    if len(original) > 5 and len(out) > (len(original) * 2.5):
        print(f"[Anti-Chat] Dropping suspiciously long output ({len(out)} chars vs original {len(original)} chars)")
        return None

    if not out or out.lower() == original.lower() or out.lower() == "unchanged":
        return None
    if out != original:
        return out
    return None

async def correct(text: str, config) -> str | None:
    clean = text.strip()
    if not clean or len(clean) < 2:
        return None
    if clean.lower() in _SKIP:
        return None
    if clean.isupper() and len(clean) <= 4:
        return None

    engine         = config.get("engine",         "languagetool")
    gemini_key     = config.get("gemini_key",     "")
    gemini_model   = config.get("gemini_model",   "gemini-2.0-flash")
    ollama_url     = config.get("ollama_url",     "http://localhost:11434")
    ollama_model   = config.get("ollama_model",   "mistral")
    lms_url        = config.get("lmstudio_url",   "http://localhost:1234")
    lms_model      = config.get("lmstudio_model", "")
    lang           = config.get("lang",           "en")
    lang_name      = LANG_NAMES.get(lang, "English")

    corrected = None
    try:
        if engine == "gemini" and gemini_key:
            corrected = await _gemini(clean, gemini_key, gemini_model, lang_name)
        elif engine == "ollama":
            corrected = await _ollama(clean, ollama_url, ollama_model, lang_name)
        elif engine == "lmstudio":
            corrected = await _lmstudio(clean, lms_url, lms_model, lang_name)
        else:
            corrected = await _languagetool(clean, lang)
    except Exception as e:
        print(f"[{engine} failed] {e}")
        # We no longer fallback to LanguageTool for local LLMs
        return None

    if corrected:
        return clean_llm_output(clean, corrected)
    return None


async def _languagetool(text: str, lang: str) -> str:
    lt_lang = LANG_MAP.get(lang, "en-US")
    timeout = aiohttp.ClientTimeout(total=4)
    async with aiohttp.ClientSession(timeout=timeout) as s:
        async with s.post(LANGUAGETOOL_URL, data={"text": text, "language": lt_lang}) as r:
            if r.status != 200:
                return text
            data = await r.json()
    matches = data.get("matches", [])
    if not matches:
        return text
    result = list(text)
    shift  = 0
    for m in matches:
        reps = m.get("replacements", [])
        if not reps:
            continue
        best   = reps[0].get("value", "")
        offset = m["offset"] + shift
        length = m["length"]
        result[offset:offset+length] = list(best)
        shift += len(best) - length
    return "".join(result)


async def _gemini(text: str, api_key: str, model: str, lang_name: str = "English") -> str:
    url     = f"{GEMINI_BASE}/{model}:generateContent?key={api_key}"
    payload = {
        "contents": [{"parts": [{"text": PROMPT.format(text=text, lang_name=lang_name)}]}],
        "generationConfig": {"temperature": 0, "maxOutputTokens": 1024}
    }
    timeout = aiohttp.ClientTimeout(total=6)
    async with aiohttp.ClientSession(timeout=timeout) as s:
        async with s.post(url, json=payload) as r:
            if r.status != 200:
                raise Exception(f"Gemini HTTP {r.status}")
            data = await r.json()
    return data["candidates"][0]["content"]["parts"][0]["text"].strip()


async def _ollama(text: str, url: str, model: str, lang_name: str = "English") -> str:
    timeout = aiohttp.ClientTimeout(total=15)
    async with aiohttp.ClientSession(timeout=timeout) as s:
        async with s.post(f"{url}/api/generate",
                          json={"model": model, "prompt": PROMPT.format(text=text, lang_name=lang_name), "stream": False}) as r:
            if r.status != 200:
                raise Exception(f"Ollama HTTP {r.status}")
            data = await r.json()
    return data["response"].strip()


async def _lmstudio(text: str, url: str, model: str, lang_name: str = "English") -> str:
    body = {
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT.format(lang_name=lang_name)},
            {"role": "user",   "content": PROMPT.format(text=text, lang_name=lang_name)},
        ],
        "temperature": 0,
        "max_tokens":  1024,
    }
    if model:
        body["model"] = model
    timeout = aiohttp.ClientTimeout(total=15)
    async with aiohttp.ClientSession(timeout=timeout) as s:
        async with s.post(f"{url}/v1/chat/completions", json=body) as r:
            if r.status != 200:
                raise Exception(f"LMStudio HTTP {r.status}")
            data = await r.json()
    return data["choices"][0]["message"]["content"].strip()
