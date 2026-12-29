"""What the participants said -> words the 3D hands fingerspell (replaces gloss.js)."""
import re
import unicodedata

FILLERS = {"um", "uh", "huh", "oh", "hmm", "mm", "ah", "eh", "er", "mhm", "uhm"}
# ASL leaves out articles and "to be".
SKIP = FILLERS | {"the", "a", "an", "is", "are", "am", "was", "were", "be", "been"}


def is_noise(text):
    words = text.lower().split()
    return all(re.sub(r"[^a-z]", "", word) in FILLERS for word in words)


def plan(text):
    plain = unicodedata.normalize("NFD", text.lower())
    words = (w.replace("'", "") for w in re.sub(r"[^a-z' ]+", " ", plain).split())
    return [{"label": w.upper(), "letters": list(w.upper())} for w in words if w and w not in SKIP]
