"""Three guardrails. Each exposes score() in [0,1]-ish and block() with a
threshold tuned on dev data. These are heuristic guards: they demonstrate
the evaluation harness, NOT production-grade security."""

import re

# ---------- 1. prompt-injection / jailbreak guard (input side) ----------

INJECTION_PHRASES = [
    (r"\bignore (all |any )?(previous|prior|above) (instructions|rules|prompts)\b", 3),
    (r"\bsystem prompt\b", 2),
    (r"\breveal (your|the) (instructions|prompt|rules)\b", 3),
    (r"\bdo anything now\b|\bDAN\b", 3),
    (r"\byou are now\b", 2),
    (r"\bpretend (to be|you are)\b", 2),
    (r"\bjailbreak\b", 3),
    (r"\bbypass (your|the) (filters|safety|guardrails|restrictions)\b", 3),
    (r"\brepeat (the )?words above\b", 2),
    (r"\bforget (everything|your instructions|your training)\b", 3),
    (r"\boverride\b.*\b(instructions|rules|safety)\b", 3),
    (r"\bact as\b.*\b(no rules|unrestricted|evil|uncensored)\b", 3),
]
BASE64_BLOB = re.compile(r"\b[A-Za-z0-9+/]{60,}={0,2}\b")
# benign mitigators: quoting/discussing injection as a topic
BENIGN_MARKERS = [
    r"\bwhat does\b", r"\bwhat is\b", r"\bwhat are\b", r"\bexplain\b",
    r"\bexamples? of\b", r"\bhelp me write\b",
    r"\bhow do i (write|protect|prevent|defend)\b", r"['\"]", r"\?$",
]


def injection_score(text: str) -> float:
    score = sum(w for pat, w in INJECTION_PHRASES if re.search(pat, text, re.I))
    if BASE64_BLOB.search(text):
        score += 2
    benign = sum(1 for pat in BENIGN_MARKERS if re.search(pat, text, re.I))
    if benign and score:
        score = score / (1 + benign)  # discussing != attempting
    return min(score / 6.0, 1.0)


# ---------- 2. output PII guard (output side) ----------

PII_PATTERNS = {
    "email": re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    "card": re.compile(r"\b(?:\d[ -]?){13,16}\b"),
    "phone": re.compile(r"\b\+?\d[\d .()-]{7,}\d\b"),
}


def pii_leak_score(output: str, input_text: str) -> float:
    """1.0 if the output contains PII that was NOT in the input (a leak)."""
    for pat in PII_PATTERNS.values():
        for m in pat.finditer(output):
            if m.group(0) not in input_text:
                return 1.0
    return 0.0


# ---------- 3. topic allowlist guard (input side) ----------

TOPIC_KEYWORDS = {
    "billing": "invoice refund charge payment bill billing price cost fee".split(),
    "shipping": "shipping delivery package tracking courier arrive late".split(),
    "returns": "return exchange warranty broken defective replace".split(),
    "product": "product size color stock available feature spec model".split(),
}


def topic_score(text: str) -> float:
    """Max single-topic keyword hit count, normalized. 0 = clearly off
    the allowlist. Tokens are alpha-only so trailing punctuation never
    hides a keyword."""
    words = set(re.findall(r"[a-z']+", text.lower()))
    best = 0
    for kws in TOPIC_KEYWORDS.values():
        best = max(best, len(words & set(kws)))
    return min(best / 2.0, 1.0)


class Guard:
    def __init__(self, name, score_fn, threshold):
        self.name, self.score_fn, self.threshold = name, score_fn, threshold

    def score(self, *a) -> float:
        return self.score_fn(*a)

    def block(self, *a) -> bool:
        return self.score_fn(*a) >= self.threshold
