#!/usr/bin/env python3
"""
OpenMDW-1.1 の蒸留可能モデル (OpenRouter 無料枠) で絵文字の例文を生成する。

根拠:
  - 対象モデル nvidia/nemotron-3.5-lightning:free は OpenRouter の
    distillable 一覧に載り、ライセンスは OpenMDW-1.1。同ライセンスは
    出力の利用・改変・共有に制限を課さない (LICENSE_RESEARCH_NEMOTRON.md)。
  - リクエストには provider.enforce_distillable_text=true を付け、
    蒸留許可モデルにしかルーティングされないようにする。

入力:
  - emoji_clean.jsonl (CLDR/Unicode 由来の名前・キーワード・読みのみをプロンプトに使う)
  - synthetic_targets_batch01.txt (対象絵文字を1行1つ)

出力:
  - context_examples_synthetic_openmdw.jsonl
    {"emoji": ..., "examples": [...], "source": "openmdw-nemotron-3.5-lightning",
     "model": "nvidia/nemotron-3.5-lightning:free", "license": "OpenMDW-1.1"}
    クリーン版 (人間+CLDR) とは混ぜない別レイヤー。

注意:
  - プロンプトには例文の見本を一切入れない (ゼロショット)。
    入れるのは CLDR の事実データと自作の指示文のみ。
  - APIキーは環境変数 OPENROUTER_API_KEY から読む。キーが無ければ
    --dry-run でプロンプトだけ確認できる。無料モデルでもキー自体は必要で、
    キー側のクレジット上限を 0 にしておくと有料モデルは自動で弾かれる。
"""
import argparse
import json
import os
import sys
import time
import urllib.request
from pathlib import Path

BASE = Path(__file__).resolve().parent
MODEL = "nvidia/nemotron-3.5-lightning:free"
SOURCE = "openmdw-nemotron-3.5-lightning"
API_URL = "https://openrouter.ai/api/v1/chat/completions"

INSTRUCTION = (
    "あなたは日本語の絵文字の使い方を示す短い文を作るアシスタントです。\n"
    "与えられた絵文字について、その絵文字が自然に使われる日本語の文を3つ作ってください。\n"
    "条件:\n"
    "- 各文の末尾に、その絵文字を1つだけ置くこと\n"
    "- 各文は20文字以内を目安に短くすること\n"
    "- 日常会話で実際にありそうな文にすること\n"
    "- 出力は JSON 配列のみとし、説明や前置きは書かないこと\n"
)


def build_prompt(d):
    kws = "、".join(d.get("keywords_ja", []))
    readings = "、".join(d.get("reading", []))
    return (
        INSTRUCTION
        + f"\n絵文字: {d['emoji']}\n"
        + f"名前: {d.get('name_ja', '')}\n"
        + f"キーワード: {kws}\n"
        + f"読み: {readings}\n"
    )


def call_api(prompt, api_key):
    body = {
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "provider": {"enforce_distillable_text": True},
        "temperature": 0.8,
    }
    req = urllib.request.Request(
        API_URL,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if "error" in data:
        raise RuntimeError(f"API error: {json.dumps(data['error'], ensure_ascii=False)[:500]}")
    return data["choices"][0]["message"]["content"]


def parse_examples(text):
    text = text.strip()
    start, end = text.find("["), text.rfind("]")
    if start == -1 or end == -1:
        raise ValueError(f"JSON配列が見つかりません: {text[:200]}")
    arr = json.loads(text[start : end + 1])
    return [str(x).strip() for x in arr if str(x).strip()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--targets", default=str(BASE / "synthetic_targets_batch01.txt"))
    ap.add_argument("--dry-run", action="store_true", help="APIを呼ばずプロンプトだけ表示")
    ap.add_argument("--sleep", type=float, default=2.0, help="無料枠のレート制限対策の間隔(秒)")
    args = ap.parse_args()

    targets = [l.strip() for l in Path(args.targets).read_text(encoding="utf-8").splitlines() if l.strip()]
    by_emoji = {}
    for line in (BASE / "emoji_clean.jsonl").read_text(encoding="utf-8").splitlines():
        d = json.loads(line)
        by_emoji[d["emoji"]] = d

    api_key = os.environ.get("OPENROUTER_API_KEY", "")
    if not args.dry_run and not api_key:
        sys.exit("OPENROUTER_API_KEY が未設定です。--dry-run でプロンプト確認はできます。")

    out_path = BASE / "context_examples_synthetic_openmdw.jsonl"
    done = set()
    if out_path.exists():
        for line in out_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                done.add(json.loads(line)["emoji"])

    for emoji in targets:
        d = by_emoji.get(emoji)
        if d is None:
            print(f"skip (clean側に無い): {emoji}")
            continue
        prompt = build_prompt(d)
        if args.dry_run:
            print("=" * 40)
            print(prompt)
            continue
        if emoji in done:
            print(f"skip (生成済み): {emoji}")
            continue
        try:
            content = call_api(prompt, api_key)
            examples = parse_examples(content)
        except Exception as e:
            print(f"失敗 {emoji}: {e}")
            continue
        row = {
            "emoji": emoji,
            "examples": examples,
            "source": SOURCE,
            "model": MODEL,
            "license": "OpenMDW-1.1",
        }
        with open(out_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(f"OK {emoji}: {len(examples)}件")
        time.sleep(args.sleep)


if __name__ == "__main__":
    main()
