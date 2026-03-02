"""
debug_test.py — Quick diagnostic for YVR Easy Type
Run: python debug_test.py
"""
import asyncio, sys, os

# Windows asyncio fix
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import Config
from corrector import correct
from app_detector import get_active_app_name, should_skip, _DEFAULT_SKIP

config = Config()

print("=" * 55)
print("  YVR Easy Type — Debug Diagnostic")
print("=" * 55)
print(f"  Enabled       : {config.get('enabled', True)}")
print(f"  Spell Check   : {config.get('spell_check', True)}")
print(f"  Grammar Check : {config.get('grammar_check', True)}")
print(f"  Engine        : {config.get('engine', 'languagetool')}")
print(f"  Gemini Key    : {'SET ✅' if config.get('gemini_key','') else 'EMPTY ❌'}")
print(f"  Gemini Model  : {config.get('gemini_model', 'gemini-2.0-flash')}")
print(f"  Language      : {config.get('lang', 'en')}")
print(f"  Skip Apps     : {config.get('skip_apps', [])}")
print()

active_app = get_active_app_name()
skipped = should_skip(active_app, config.get("skip_apps", []))
default_skipped = active_app in _DEFAULT_SKIP
print(f"  Active App    : {active_app or '(unknown)'}")
print(f"  Skipped?      : {'YES ⛔ (DEFAULT skip — terminal/IDE)' if default_skipped else ('YES ⛔ (custom skip list)' if skipped else 'NO ✅ — corrections will fire here')}")
print()

TEST_WORDS = ["hwo", "teh", "speling", "recieve", "adress"]

print("  Testing corrector engine with misspelled words...")
print("-" * 55)

async def run_tests():
    for word in TEST_WORDS:
        try:
            result = await correct(word, config)
            if result:
                print(f"  '{word}' → '{result}'  ✅")
            else:
                print(f"  '{word}' → (already correct / no suggestion)  ⚠️")
        except Exception as e:
            print(f"  '{word}' → ERROR: {e}  ❌")

asyncio.run(run_tests())

print("-" * 55)
print()
print("  ⛔ DEFAULT SKIPPED APPS (no corrections in these):")
for a in sorted(_DEFAULT_SKIP):
    print(f"    • {a}")
print()
print("  ℹ️  Terminals (powershell.exe, windowsterminal.exe) are")
print("     intentionally skipped — corrections only work in")
print("     regular apps like Notepad, Word, browsers, chat etc.")
print("=" * 55)
