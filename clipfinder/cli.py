import argparse
import json
import sys

from .core import find_clips, fmt_time, parse_srt


def main(argv=None) -> int:
    p = argparse.ArgumentParser(
        prog="clipfinder",
        description="Find the best short-form clip windows in an SRT subtitle file.")
    p.add_argument("srt", help="path to an .srt file, or - for stdin")
    p.add_argument("--top", type=int, default=5, help="how many clips (default 5)")
    p.add_argument("--min", type=float, default=15, dest="min_len", help="min seconds (default 15)")
    p.add_argument("--max", type=float, default=60, dest="max_len", help="max seconds (default 60)")
    p.add_argument("--json", action="store_true", help="print JSON instead of text")
    a = p.parse_args(argv)
    try:
        raw = sys.stdin.read() if a.srt == "-" else open(a.srt, encoding="utf-8-sig").read()
        clips = find_clips(parse_srt(raw), a.min_len, a.max_len, a.top)
    except (OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps([{
            "start": fmt_time(c.start), "end": fmt_time(c.end),
            "duration": round(c.duration, 2), "score": c.score,
            "reasons": c.reasons, "text": c.text} for c in clips], indent=2, ensure_ascii=False))
    else:
        for i, c in enumerate(clips, 1):
            print(f"#{i}  {fmt_time(c.start)} -> {fmt_time(c.end)}  ({c.duration:.0f}s)  score {c.score}")
            print(f"    why: {', '.join(c.reasons)}")
            print(f"    \"{c.text[:140]}{'...' if len(c.text) > 140 else ''}\"")
    return 0 if clips else 1


if __name__ == "__main__":
    raise SystemExit(main())
