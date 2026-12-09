# CLEAN_NOTES — Claudeデータを含まない版

決定: 2026-12-10 輝志本人「Claudeの含まないようにしよう。それならもっといい」

## 正本（公開・学習用に使う方）

| ファイル | 件数 | 出典 |
|---|---|---|
| `emoji_clean.jsonl` | 5,001 | Unicode 18.0 emoji-test.txt + CLDR 49.0.0 日本語注釈のみ。読みはかなキーワードからの機械的導出のみ（読みあり 2,728件）。`context_examples` は全行空 |
| `kaomoji_clean.jsonl` | 734 | `manual-starter` のみ。`context_examples` は全行空 |
| `emoji_reading_index_clean.csv` | 6,357行 | `emoji_clean.jsonl` の native 読みから再生成 |
| `context_examples_manual.jsonl` | （これから） | 輝志本人が書いた例文のみを `source: "user-manual"` で追記する |

検証（2026-12-10）: 上記3ファイル内に `claude` / `claude-manual` の文字列は 0件。

## 含めなかったもの（merged 側にだけ残置、使わない）

- `emoji_merged.jsonl` の `context_examples` 111件（`source: "claude-manual-v0.1"`、Claude生成の前後の表現199件由来）
- `kaomoji_merged.jsonl` の追加58件と文脈88件（同上）
- 向こうのデータセット経由の fugashi 読み補完 943行分 — 機械生成ではあるが、出自が向こうのデータセットのため、クリーン版には入れていない。読みカバレッジは merged の 3,671件ではなく base の 2,728件に戻る

merged ファイル自体は削除していない。比較・検証用のアーカイブとして残し、公開・学習には使わない。

## ライセンスへの影響

- 土台: Unicode License（CLDR 由来部分の表示義務は従来通り残る）
- 加工部分＋本人が書く例文: MIT（`LICENSE`、名義 Raruasu）
- 例文に関する Anthropic 規約の注意書きは、クリーン版については不要になる
