#!/usr/bin/env python3
"""Word timings -> ASS captions in the toon-explainer style.

Input: JSON list of {"word": str, "start": seconds, "end": seconds}
(an object with a "words" list is also accepted).

Plain captions show 1-2 words at a time and build up word by word
("se" -> "se você"), white with a thin black outline, centred at ~69% of
the height. Keyword phrases (--keywords) are shown whole in yellow with a
thick black outline and a drop shadow, centred at ~79% of the height.

Burn in with:  ffmpeg -i in.mp4 -vf ass=captions.ass out.mp4
"""
import argparse
import json
import re
import sys
import unicodedata

REF_W = 720  # sizes below were measured on a 720-wide reference


def norm(w):
    w = unicodedata.normalize("NFKD", w.lower())
    w = "".join(c for c in w if not unicodedata.combining(c))
    return re.sub(r"[^\w']+", "", w)


def clean(w, keep_case=False):
    w = re.sub(r"[^\w'\-]+", "", w, flags=re.UNICODE)
    return w if keep_case else w.lower()


def ts(t):
    t = max(0.0, t)
    cs = int(round(t * 100))
    h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def load_words(path, keep_case_words=()):
    """Lowercase everything except proper names: words listed in keep_case_words,
    and capitalised words that don't start a sentence."""
    data = json.load(open(path, encoding="utf-8"))
    if isinstance(data, dict):
        data = data.get("words", [])
    data = sorted(data, key=lambda w: float(w["start"]))
    keep = {norm(k) for k in keep_case_words}
    words, sentence_start = [], True
    for w in data:
        raw = str(w["word"]).strip()
        bare = clean(raw, keep_case=True)
        proper = norm(bare) in keep or (bare[:1].isupper() and not sentence_start)
        text = clean(raw, keep_case=proper)
        if text:
            words.append({"text": text, "start": float(w["start"]), "end": float(w["end"])})
        if raw:
            sentence_start = raw[-1] in ".!?…"
    return words


def find_keywords(words, phrases):
    """Return list of (i, j) word index ranges (inclusive) that match a phrase."""
    keyed = [norm(w["text"]) for w in words]
    spans, taken, missing = [], set(), []
    for phrase in phrases:
        toks = [norm(t) for t in phrase.split() if norm(t)]
        n = len(toks)
        if not n:
            continue
        for i in range(len(words) - n + 1):
            if keyed[i:i + n] == toks and not taken.intersection(range(i, i + n)):
                spans.append((i, i + n - 1))
                taken.update(range(i, i + n))
                break
        else:
            missing.append(phrase)
    return sorted(spans), missing


def group_plain(idx, words, max_chars, max_gap):
    """Split a run of plain word indexes into groups of 1-2 words."""
    groups, i = [], 0
    while i < len(idx):
        a = idx[i]
        if i + 1 < len(idx):
            b = idx[i + 1]
            short = len(words[a]["text"]) + 1 + len(words[b]["text"]) <= max_chars
            close = words[b]["start"] - words[a]["end"] <= max_gap
            if short and close and b == a + 1:
                groups.append([a, b])
                i += 2
                continue
        groups.append([a])
        i += 1
    return groups


def build(words, phrases, width, height, font, key_font, max_chars, max_gap, hold):
    k = width / REF_W
    plain_size, key_size = round(52 * k), round(64 * k)
    plain_mv = round(height - (0.69 * height + 0.5 * plain_size))
    key_mv = round(height - (0.79 * height + 0.5 * key_size))

    spans, missing = find_keywords(words, phrases)
    in_key = {i for a, b in spans for i in range(a, b + 1)}

    # items: ("plain", [idx...]) or ("key", (a, b)) in time order
    items, run = [], []
    span_at = {a: (a, b) for a, b in spans}
    i = 0
    while i < len(words):
        if i in span_at:
            if run:
                items += [("plain", g) for g in group_plain(run, words, max_chars, max_gap)]
                run = []
            items.append(("key", span_at[i]))
            i = span_at[i][1] + 1
            continue
        if i not in in_key:
            run.append(i)
        i += 1
    if run:
        items += [("plain", g) for g in group_plain(run, words, max_chars, max_gap)]

    def item_start(it):
        return words[it[1][0]]["start"]

    events = []
    for n, it in enumerate(items):
        nxt = item_start(items[n + 1]) if n + 1 < len(items) else None
        kind, ref = it
        last = words[ref[-1] if kind == "plain" else ref[1]]["end"]
        end = min(nxt, last + hold) if nxt is not None and nxt - last < hold else last + hold
        if nxt is not None:
            end = min(end, nxt)
        if kind == "key":
            a, b = ref
            text = " ".join(words[j]["text"] for j in range(a, b + 1))
            events.append(("Key", words[a]["start"], end, r"{\fax-0.12\xshad0\yshad%d}" % max(2, round(4 * k)) + text))
        else:
            if len(ref) == 2:
                a, b = ref
                events.append(("Plain", words[a]["start"], words[b]["start"], words[a]["text"]))
                events.append(("Plain", words[b]["start"], end, words[a]["text"] + " " + words[b]["text"]))
            else:
                events.append(("Plain", words[ref[0]]["start"], end, words[ref[0]]["text"]))

    out = [
        "[Script Info]",
        "ScriptType: v4.00+",
        f"PlayResX: {width}",
        f"PlayResY: {height}",
        "WrapStyle: 2",
        "ScaledBorderAndShadow: yes",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
        "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Plain,{font},{plain_size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,{max(1, round(2 * k))},0,2,20,20,{plain_mv},1",
        f"Style: Key,{key_font},{key_size},&H003FD2FF,&H003FD2FF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,{max(2, round(4 * k))},{max(2, round(4 * k))},2,20,20,{key_mv},1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    for style, s, e, text in events:
        if e - s < 0.04:
            e = s + 0.04
        out.append(f"Dialogue: 0,{ts(s)},{ts(e)},{style},,0,0,0,,{text}")
    return "\n".join(out) + "\n", len(events), len(spans), missing


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("words", help="word timings JSON")
    p.add_argument("-o", "--out", default="captions.ass")
    p.add_argument("--keywords", nargs="*", default=[], help="phrases to show as yellow keyword captions (first match of each)")
    p.add_argument("--keep-case", nargs="*", default=[], help="proper names to keep capitalised (capitalised words mid-sentence are kept anyway)")
    p.add_argument("--width", type=int, default=720)
    p.add_argument("--height", type=int, default=1280)
    p.add_argument("--font", default="Poppins SemiBold")
    p.add_argument("--key-font", default="Lilita One")
    p.add_argument("--max-chars", type=int, default=12, help="longest two-word caption")
    p.add_argument("--max-gap", type=float, default=0.15, help="largest pause inside a two-word caption (s)")
    p.add_argument("--hold", type=float, default=0.35, help="how long a caption stays after its last word (s)")
    a = p.parse_args(argv)

    a.keywords = [k.replace("*", "").strip() for k in a.keywords if k.replace("*", "").strip()]
    words = load_words(a.words, a.keep_case)
    if not words:
        sys.exit("no words in input")
    ass, n_events, n_keys, missing = build(words, a.keywords, a.width, a.height, a.font, a.key_font,
                                  a.max_chars, a.max_gap, a.hold)
    open(a.out, "w", encoding="utf-8").write(ass)
    print(f"{a.out}: {n_events} caption events, {n_keys} keyword phrase(s) found")
    for m in missing:
        print(f"  keyword not found in the words: {m!r}")


if __name__ == "__main__":
    main()
