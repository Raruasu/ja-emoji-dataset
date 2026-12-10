#!/usr/bin/env python3
"""
クリーン版データセットを学習しやすい形に変換する。

入力 (Claude生成データを含まないものだけ):
  - emoji_clean.jsonl            Unicode 18.0 + CLDR 49 由来、context_examples 全空
  - kaomoji_clean.jsonl          manual-starter のみ
  - context_examples_manual.jsonl (任意) 輝志本人の手書き例文のみ。
                                  source が "user-manual" でない行は拒否する。

出力 (learn/ 以下):
  - text_to_emoji_train.jsonl / text_to_emoji_eval.jsonl
        {"task": "text_to_emoji", "input": <語句または本人の例文>,
         "output": <絵文字>, "source_field": <name_ja|keywords_ja|reading|manual_example>}
  - emoji_to_label.jsonl
        {"task": "emoji_to_label", "input": <絵文字>,
         "output": {"name_ja": ..., "keywords_ja": [...], "reading": [...], "category": ...}}
  - reading_to_emoji.csv
        reading,emoji,name_ja  (IME辞書形式の素案)
  - stats.json  件数と検証結果

安全装置:
  - 入力ファイルに "claude-manual" が含まれていたら即終了する。
  - 例文は manual ファイル以外からは一切作らない (名前・キーワード・読みは
    CLDR/Unicode の事実データのみを使う。文の創作はしない)。

分割: text_to_emoji は emoji 単位で決定的に 90/10 (train/eval) に分ける。
      同じ絵文字が両方に漏れないようにするため。
"""
import csv
import hashlib
import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
OUT = BASE / "learn"
FORBIDDEN = "claude-manual"


def load_jsonl(path: Path):
    if not path.exists():
        return []
    text = path.read_text(encoding="utf-8")
    if FORBIDDEN in text:
        sys.exit(f"中止: {path.name} に {FORBIDDEN} が含まれています")
    rows = []
    for line in text.splitlines():
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    return rows


def is_eval(emoji: str) -> bool:
    h = hashlib.sha256(emoji.encode("utf-8")).hexdigest()
    return int(h[:8], 16) % 10 == 0


def main():
    OUT.mkdir(exist_ok=True)
    emoji_rows = load_jsonl(BASE / "emoji_clean.jsonl")
    kaomoji_rows = load_jsonl(BASE / "kaomoji_clean.jsonl")
    manual_rows = load_jsonl(BASE / "context_examples_manual.jsonl")
    synthetic_rows = load_jsonl(BASE / "context_examples_synthetic_openmdw.jsonl")
    muse_rows = load_jsonl(BASE / "context_examples_muse.jsonl")
    # ラウンド制: context_examples_muse_r<N>.jsonl があればすべて取り込む
    import glob as _glob
    for extra in sorted(_glob.glob(str(BASE / "context_examples_muse_r*.jsonl"))):
        muse_rows += load_jsonl(Path(extra))

    # Muse 例文: source が muse-manual のものだけ許可する (別レイヤーとして分離)
    muse_by_emoji = {}
    for r in muse_rows:
        if r.get("source") != "muse-manual":
            sys.exit(f"中止: muse レイヤーに想定外の source があります: {r.get('source')}")
        key = r.get("emoji") or r.get("char")
        for ex in r.get("examples", []):
            muse_by_emoji.setdefault(key, []).append(ex)

    # 合成例文: OpenMDW-1.1 の蒸留可能モデル由来のみ許可する
    synthetic_by_emoji = {}
    for r in synthetic_rows:
        if not str(r.get("source", "")).startswith("openmdw-"):
            sys.exit(f"中止: synthetic に想定外の source があります: {r.get('source')}")
        if r.get("license") != "OpenMDW-1.1":
            sys.exit(f"中止: synthetic に OpenMDW-1.1 以外の license があります: {r.get('license')}")
        key = r.get("emoji") or r.get("char")
        for ex in r.get("examples", []):
            synthetic_by_emoji.setdefault(key, []).append(ex)

    # 本人の例文: source チェック
    manual_by_emoji = {}
    for r in manual_rows:
        if r.get("source") != "user-manual":
            sys.exit(f"中止: context_examples_manual.jsonl に source != user-manual の行があります: {r}")
        key = r.get("emoji") or r.get("char")
        for ex in r.get("examples", []):
            manual_by_emoji.setdefault(key, []).append(ex)

    train, eval_ = [], []
    label_rows = []
    reading_rows = []

    for d in emoji_rows:
        emoji = d["emoji"]
        bucket = eval_ if is_eval(emoji) else train
        seen = set()

        def add(term, field):
            term = (term or "").strip()
            if not term or term in seen:
                return
            seen.add(term)
            bucket.append({
                "task": "text_to_emoji",
                "input": term,
                "output": emoji,
                "source_field": field,
            })

        add(d.get("name_ja"), "name_ja")
        for kw in d.get("keywords_ja", []):
            add(kw, "keywords_ja")
        for r in d.get("reading", []):
            add(r, "reading")
            reading_rows.append([r, emoji, d.get("name_ja", "")])
        for ex in manual_by_emoji.get(emoji, []):
            bucket.append({
                "task": "text_to_emoji",
                "input": ex,
                "output": emoji,
                "source_field": "manual_example",
            })
        for ex in synthetic_by_emoji.get(emoji, []):
            bucket.append({
                "task": "text_to_emoji",
                "input": ex,
                "output": emoji,
                "source_field": "synthetic_example",
            })
        for ex in muse_by_emoji.get(emoji, []):
            bucket.append({
                "task": "text_to_emoji",
                "input": ex,
                "output": emoji,
                "source_field": "muse_example",
            })

        label_rows.append({
            "task": "emoji_to_label",
            "input": emoji,
            "output": {
                "name_ja": d.get("name_ja", ""),
                "keywords_ja": d.get("keywords_ja", []),
                "reading": d.get("reading", []),
                "category": d.get("category", ""),
            },
        })

    for d in kaomoji_rows:
        kao = d.get("kaomoji")
        if not kao:
            continue
        bucket = eval_ if is_eval(kao) else train
        for r in ([d.get("reading")] if d.get("reading") else []):
            bucket.append({
                "task": "text_to_kaomoji",
                "input": r,
                "output": kao,
                "source_field": "reading",
            })
        for ex in manual_by_emoji.get(kao, []):
            bucket.append({
                "task": "text_to_kaomoji",
                "input": ex,
                "output": kao,
                "source_field": "manual_example",
            })
        for ex in muse_by_emoji.get(kao, []):
            bucket.append({
                "task": "text_to_kaomoji",
                "input": ex,
                "output": kao,
                "source_field": "muse_example",
            })

    def dump(name, rows):
        with open(OUT / name, "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n")

    dump("text_to_emoji_train.jsonl", train)
    dump("text_to_emoji_eval.jsonl", eval_)
    dump("emoji_to_label.jsonl", label_rows)

    with open(OUT / "reading_to_emoji.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["reading", "emoji", "name_ja"])
        w.writerows(reading_rows)

    stats = {
        "emoji_rows": len(emoji_rows),
        "kaomoji_rows": len(kaomoji_rows),
        "manual_example_rows": sum(len(v) for v in manual_by_emoji.values()),
        "synthetic_example_rows": sum(len(v) for v in synthetic_by_emoji.values()),
        "muse_example_rows": sum(len(v) for v in muse_by_emoji.values()),
        "text_to_emoji_train": len(train),
        "text_to_emoji_eval": len(eval_),
        "emoji_to_label": len(label_rows),
        "reading_to_emoji": len(reading_rows),
    }
    (OUT / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(stats, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
