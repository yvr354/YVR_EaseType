import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from corrector import clean_llm_output

# Test cases from user's logs showing Mistral outputs
cases = [
    ("cret", " create"),
    ("iisue", " issue"),
    ("whats is ,", " what's"),
    ("tobe ok fro whats is ,", " to be okay for what's is,"),
    ("speling", " The corrected word is: spelling"),
    ("hello", "unchanged"),
]

for orig, out in cases:
    cleaned = clean_llm_output(orig, out)
    print(f"Orig: {orig!r}")
    print(f"Raw LM: {out!r}")
    print(f"Cleaned: {cleaned!r}")
    print("-" * 40)
