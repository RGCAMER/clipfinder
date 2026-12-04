# clipfinder

Find the best 15 to 60 second moments in a long video, using only its subtitle file.

AI clipping tools are everywhere right now. Most need a GPU, an account, or a subscription. `clipfinder` does the first, cheap step offline: it reads an `.srt` transcript and tells you **which timestamps are worth cutting** for TikTok, Reels and Shorts. No dependencies, pure Python 3.10+.

## How it scores a clip

Every run of consecutive subtitle lines inside your length range is a candidate. Each gets points for:

- a strong opening (a question, or a word like "why", "stop", "never", "this")
- high-stakes words (scam, free, mistake, hacked, secret...) and concrete numbers
- a good speaking pace, and a penalty for dead air
- ending on a full sentence instead of cutting mid-thought
- a length near the middle of your allowed range

The best non-overlapping clips are returned. The "why" line tells you what drove each score, so you can judge it yourself.

## Install and run

```bash
git clone https://github.com/RGCAMER/clipfinder.git
cd clipfinder
python3 -m clipfinder examples/account-safety.srt --min 10 --max 40 --top 2
# or: pip install . && clipfinder talk.srt --json
```

Output on the included example:

```text
#1  00:00:08.600 -> 00:00:35.300  (27s)  score 10.682
    why: strong opening hook, 3 high-stakes word(s), contains a concrete number, good speaking pace, ends on a full sentence
    "Why do accounts get hacked in 2026? Because 80 percent of people reuse the same password. That one mistake costs people their accounts every..."
#2  00:00:54.400 -> 00:01:19.200  (25s)  score 10.492
    why: strong opening hook, 5 high-stakes word(s), good speaking pace, ends on a full sentence
    "Never click a link from someone who says your page will be deleted. That is a scam, and the real platform never asks for your password. If y..."
```

Options: `--top N`, `--min SECONDS`, `--max SECONDS`, `--json`. Use `-` as the file to read from stdin. Exit code is 0 when clips were found, 1 when none fit, 2 on bad input.

Once you have the timestamps, cut with ffmpeg:

```bash
ffmpeg -ss 00:00:08.600 -to 00:00:35.300 -i talk.mp4 -c copy clip1.mp4
```

## Use as a library

```python
from clipfinder.core import parse_srt, find_clips
clips = find_clips(parse_srt(open("talk.srt").read()), min_len=15, max_len=45, top=3)
print(clips[0].start, clips[0].end, clips[0].reasons)
```

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## Limits

This is a text heuristic. It cannot see the video, so it will not catch a funny visual or a loud reaction. The keyword lists are English. Edit `HOOK_OPENERS` and `STAKES_WORDS` in `clipfinder/core.py` to tune it for your niche or language.

## License

MIT
