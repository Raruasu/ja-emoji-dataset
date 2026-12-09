#!/usr/bin/env python3
"""Build emoji_base.jsonl and kaomoji_base.jsonl for the emoji dataset.

Sources (downloaded into ./data/ by the commands in README.md):
  - emoji-test.txt            Unicode 18.0  (https://www.unicode.org/Public/emoji/latest/emoji-test.txt)
  - annotations-ja.json       CLDR 49.0.0   cldr-annotations-full (ja)
  - annotationsDerived-ja.json CLDR 49.0.0  cldr-annotations-derived-full (ja)

Reading derivation rule (mechanical, no invented readings):
  a keyword or name that consists solely of kana characters
  (hiragana / katakana / ー / ・) is treated as a reading candidate
  and normalized katakana -> hiragana.
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"

KANA_RE = re.compile(r"^[ぁ-ゖァ-ヶー・]+$")


def kata_to_hira(s: str) -> str:
    return "".join(
        chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in s
    )


def parse_emoji_test(path: Path):
    """Yield dicts for entries in emoji-test.txt, in file order."""
    group = subgroup = ""
    entries = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("# group:"):
            group = line.split(":", 1)[1].strip()
            continue
        if line.startswith("# subgroup:"):
            subgroup = line.split(":", 1)[1].strip()
            continue
        if not line.strip() or line.startswith("#"):
            continue
        # format: CODEPOINTS ; STATUS # EMOJI E<ver> NAME
        m = re.match(
            r"^([0-9A-F ]+);\s*([a-z-]+)\s*#\s*(\S+)\s+E[\d.]+\s*(.*)$", line
        )
        if not m:
            print(f"WARN: unparsed line: {line[:80]}", file=sys.stderr)
            continue
        cps = [f"U+{c}" for c in m.group(1).split()]
        entries.append(
            {
                "emoji": m.group(3),
                "codepoints": cps,
                "qualification": m.group(2),
                "name_en": m.group(4).strip(),
                "category": f"{group} / {subgroup}",
            }
        )
    return entries


def load_cldr():
    ann = json.loads((DATA / "annotations-ja.json").read_text(encoding="utf-8"))[
        "annotations"
    ]["annotations"]
    der = json.loads(
        (DATA / "annotationsDerived-ja.json").read_text(encoding="utf-8")
    )["annotationsDerived"]["annotations"]
    return ann, der


def main():
    ann, der = load_cldr()
    entries = parse_emoji_test(DATA / "emoji-test.txt")

    # Keep RGI forms: fully-qualified + minimally-qualified + component.
    # (unqualified entries in emoji-test.txt are non-RGI sequences.)
    keep = {"fully-qualified", "minimally-qualified", "component"}
    rows = []
    stats = {"total_in_file": len(entries)}
    kw_covered = 0
    for e in entries:
        if e["qualification"] not in keep:
            continue
        emoji = e["emoji"]
        sources = ["emoji-test.txt (Unicode 18.0)"]
        name_ja = ""
        keywords = []
        a = ann.get(emoji)
        if a:
            sources.append("cldr-annotations-ja (CLDR 49.0.0)")
            if a.get("tts"):
                name_ja = a["tts"][0]
            keywords.extend(a.get("default", []))
        d = der.get(emoji)
        if d:
            sources.append("cldr-annotationsDerived-ja (CLDR 49.0.0)")
            if not name_ja and d.get("tts"):
                name_ja = d["tts"][0]
            for kw in d.get("default", []):
                if kw not in keywords:
                    keywords.append(kw)
        if keywords:
            kw_covered += 1
        readings = []
        for cand in keywords + ([name_ja] if name_ja else []):
            if cand and KANA_RE.match(cand):
                h = kata_to_hira(cand)
                if h not in readings:
                    readings.append(h)
        rows.append(
            {
                "emoji": emoji,
                "codepoints": e["codepoints"],
                "name_ja": name_ja,
                "name_en": e["name_en"],
                "keywords_ja": keywords,
                "reading": readings,
                "category": e["category"],
                "qualification": e["qualification"],
                # 前後の表現 (example sentences in context) — later phase.
                "context_examples": [],
                "source": sources,
            }
        )
        stats[e["qualification"]] = stats.get(e["qualification"], 0) + 1

    out = HERE / "emoji_base.jsonl"
    with out.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    # Kaomoji starter list (hand-compiled, see kaomoji_list.py)
    sys.path.insert(0, str(HERE))
    from kaomoji_list import KAOMOJI

    # Dedupe kaomoji (keep first occurrence of each distinct string).
    seen = set()
    kao_rows = []
    for kao, reading, tags in KAOMOJI:
        if kao in seen:
            continue
        seen.add(kao)
        kao_rows.append((kao, reading, tags))

    kout = HERE / "kaomoji_base.jsonl"
    with kout.open("w", encoding="utf-8") as f:
        for kao, reading, tags in kao_rows:
            f.write(
                json.dumps(
                    {
                        "kaomoji": kao,
                        "reading": reading,
                        "emotion": tags,
                        "context_examples": [],
                        "source": "manual-starter",
                    },
                    ensure_ascii=False,
                )
                + "\n"
            )

    print(f"emoji-test entries in file : {stats['total_in_file']}")
    for k in ("fully-qualified", "minimally-qualified", "component"):
        print(f"  {k:22s}: {stats.get(k, 0)}")
    print(f"emoji_base.jsonl rows      : {len(rows)}")
    print(
        f"CLDR ja keyword coverage   : {kw_covered}/{len(rows)} "
        f"({kw_covered / len(rows) * 100:.1f}%)"
    )
    named = sum(1 for r in rows if r["name_ja"])
    print(f"name_ja (TTS) coverage     : {named}/{len(rows)} ({named / len(rows) * 100:.1f}%)")
    withread = sum(1 for r in rows if r["reading"])
    print(f"rows with reading          : {withread}")
    fq = [r for r in rows if r["qualification"] == "fully-qualified"]
    fq_kw = sum(1 for r in fq if r["keywords_ja"])
    print(
        f"fully-qualified kw coverage: {fq_kw}/{len(fq)} "
        f"({fq_kw / len(fq) * 100:.1f}%)"
    )
    print(f"kaomoji_base.jsonl rows    : {len(kao_rows)} (deduped from {len(KAOMOJI)})")


if __name__ == "__main__":
    main()
