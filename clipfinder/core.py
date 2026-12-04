"""Core logic: parse SRT, build candidate windows, score them, pick the best."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

TIME_RE = re.compile(
    r"(\d+):(\d{2}):(\d{2})[,.](\d{1,3})\s*-->\s*(\d+):(\d{2}):(\d{2})[,.](\d{1,3})"
)

# Words that tend to open a strong hook, and words that signal stakes or payoff.
HOOK_OPENERS = {
    "stop", "never", "don't", "dont", "why", "how", "what", "this", "here's",
    "heres", "warning", "secret", "mistake", "nobody", "everyone", "you",
}
STAKES_WORDS = {
    "free", "fast", "easy", "mistake", "danger", "scam", "hack", "hacked",
    "secret", "proven", "worst", "best", "never", "always", "stolen", "lost",
    "money", "warning", "fake", "risk", "stop", "truth", "wrong", "real",
}
SENTENCE_END = re.compile(r"[.!?]['\")\]]*$")


@dataclass
class Cue:
    start: float
    end: float
    text: str


@dataclass
class Clip:
    start: float
    end: float
    text: str
    score: float
    reasons: list = field(default_factory=list)

    @property
    def duration(self) -> float:
        return self.end - self.start


def _secs(h, m, s, ms) -> float:
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms.ljust(3, "0")) / 1000


def parse_srt(text: str) -> list[Cue]:
    """Parse SRT (or WebVTT-like) text into cues. Raises ValueError if none found."""
    cues: list[Cue] = []
    blocks = re.split(r"\n\s*\n", text.replace("\r\n", "\n").strip())
    for block in blocks:
        lines = [ln for ln in block.split("\n") if ln.strip()]
        for i, ln in enumerate(lines):
            m = TIME_RE.search(ln)
            if m:
                g = m.groups()
                start = _secs(*g[:4])
                end = _secs(*g[4:])
                body = " ".join(x.strip() for x in lines[i + 1:])
                body = re.sub(r"<[^>]+>", "", body).strip()
                if body and end > start:
                    cues.append(Cue(start, end, body))
                break
    if not cues:
        raise ValueError("no subtitle cues found")
    cues.sort(key=lambda c: c.start)
    return cues


def _words(text: str) -> list[str]:
    return re.findall(r"[\w']+", text.lower())


def score_window(cues: list[Cue], min_len: float, max_len: float):
    """Score a run of consecutive cues. Returns (score, reasons)."""
    text = " ".join(c.text for c in cues)
    words = _words(text)
    dur = cues[-1].end - cues[0].start
    if not words or dur <= 0:
        return 0.0, []
    score, reasons = 0.0, []

    first = _words(cues[0].text)[:3]
    if cues[0].text.rstrip().endswith("?") or (first and first[0] in HOOK_OPENERS):
        score += 3.0
        reasons.append("strong opening hook")

    stakes = sum(1 for w in words if w in STAKES_WORDS)
    if stakes:
        score += min(stakes, 4) * 0.75
        reasons.append(f"{stakes} high-stakes word(s)")

    if re.search(r"\d", text):
        score += 1.0
        reasons.append("contains a concrete number")

    wps = len(words) / dur
    if 2.0 <= wps <= 3.5:
        score += 1.5
        reasons.append("good speaking pace")
    elif wps < 1.2:
        score -= 2.0
        reasons.append("too much dead air")

    if SENTENCE_END.search(cues[-1].text.strip()):
        score += 1.5
        reasons.append("ends on a full sentence")
    else:
        score -= 1.0
        reasons.append("cuts mid-sentence")

    # Prefer the middle of the allowed length range.
    mid = (min_len + max_len) / 2
    score += 1.0 - min(abs(dur - mid) / mid, 1.0)

    # Reward a payoff question answered inside the window.
    if "?" in text and len(cues) > 1:
        score += 0.5
    return round(score, 3), reasons


def find_clips(cues, min_len=15.0, max_len=60.0, top=5, max_gap=2.0):
    """Return up to ``top`` non-overlapping clips, best score first."""
    if min_len <= 0 or max_len < min_len:
        raise ValueError("need 0 < min_len <= max_len")
    cands: list[Clip] = []
    n = len(cues)
    for i in range(n):
        for j in range(i, n):
            if j > i and cues[j].start - cues[j - 1].end > max_gap:
                break
            dur = cues[j].end - cues[i].start
            if dur > max_len:
                break
            if dur < min_len:
                continue
            window = cues[i:j + 1]
            s, why = score_window(window, min_len, max_len)
            cands.append(Clip(window[0].start, window[-1].end,
                              " ".join(c.text for c in window), s, why))
    cands.sort(key=lambda c: (-c.score, c.start))
    chosen: list[Clip] = []
    for c in cands:
        if all(c.end <= k.start or c.start >= k.end for k in chosen):
            chosen.append(c)
        if len(chosen) >= top:
            break
    return chosen


def fmt_time(t: float) -> str:
    h, rem = divmod(int(t), 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}.{int(round((t - int(t)) * 1000)):03d}"
