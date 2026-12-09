# emoji-dataset

日本語の絵文字変換エンジン（ローカル完結）と AI 学習のための絵文字データセット。
テキスト→絵文字、絵文字→ラベル（名前・キーワード・読み・カテゴリ）の両方向を扱います。

SNS のスクレイピングや、利用規約上学習利用が制限される LLM の出力は含みません。
データの層ごとにライセンスが異なるため、利用前に `NOTICE.md` を読んでください。

## バージョン

v0.1（初回公開）

## ファイル構成

| ファイル | 内容 |
|---|---|
| `emoji_clean.jsonl` | 絵文字 5,001 件。出典は Unicode 18.0 emoji-test と CLDR 49.0.0 日本語注釈のみ。`context_examples` は全行空 |
| `kaomoji_clean.jsonl` | 顔文字 734 件（手作業で編んだスターターセット） |
| `emoji_reading_index_clean.csv` | 読み→絵文字の逆引き索引 6,357 行 |
| `context_examples_synthetic_openmdw.jsonl` | 合成例文 15 絵文字・45 文。OpenMDW-1.1 ライセンスのモデル（NVIDIA Nemotron 3.5 Lightning、OpenRouter 無料枠）で生成。出自は行ごとに明記 |
| `context_examples_manual.jsonl` | 作成者本人の手書き例文。現在は 0 件（空ファイル） |
| `learn/` | 学習用に変換したデータ（下記） |
| `build_learn_dataset.py` | クリーン版＋例文レイヤーから `learn/` を生成するスクリプト |
| `build_emoji_base.py` | Unicode / CLDR 公式データから土台を再生成するスクリプト |
| `generate_synthetic_examples.py` | OpenRouter の蒸留可能モデルで合成例文を生成するスクリプト |
| `docs/` | データの出自とライセンス調査の記録 |

## 学習用データ（learn/）

`build_learn_dataset.py` の出力です。絵文字単位で train / eval を 90/10 に分割し、
同じ絵文字が両方に漏れないようにしています。

| ファイル | 件数 | 内容 |
|---|---|---|
| `text_to_emoji_train.jsonl` | 28,523 | 語句（名前・キーワード・読み）および例文 → 絵文字 |
| `text_to_emoji_eval.jsonl` | 3,436 | 同上（評価用） |
| `emoji_to_label.jsonl` | 5,001 | 絵文字 → 名前・キーワード・読み・カテゴリ |
| `reading_to_emoji.csv` | 6,357 | 読み,絵文字,名前（IME 辞書形式の素案） |

## データの層とライセンス

- 絵文字の名前・キーワード: Unicode / CLDR 由来。**Unicode License** の表示義務を引き継ぎます
- 加工部分（JSONL 化、読みの機械的導出、分類）と独自編纂部分: **MIT License**（`LICENSE`）
- 合成例文: 生成モデルは **OpenMDW-1.1**。同ライセンスは出力の利用・改変・共有に制限を課しません
- 手書き例文: 作成者本人によるもので、MIT の範囲に含みます

詳細は `NOTICE.md` と `docs/` を参照してください。

## 既知の制限

- CLDR 日本語キーワードがあるのは 5,001 件中 3,739 件（74.8%）。新しい絵文字ほど空欄が残ります
- 読みは機械的導出のみで、付いているのは 2,728 件です
- 合成例文はまだ 15 絵文字分のみで、意味のずれた文が混ざることがあります。今後、無料枠の範囲で少しずつ増やしていきます
