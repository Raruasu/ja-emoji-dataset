# NOTICE — データの出典とライセンスの層

このデータセットは層によってライセンスが異なります。全体を単一ライセンスで
上書きすることはできないため、公開時はこの表記の併記が必要です。

## 1. 絵文字の名前・キーワード（土台部分）

- 出典: Unicode 18.0 emoji-test.txt / CLDR 49.0.0 日本語注釈
- ライセンス: **Unicode License (Unicode-3.0)**
- 条件: 再配布時は Unicode の著作権表示とライセンス文を保持すること。
  - https://www.unicode.org/terms_of_use.html
  - https://www.unicode.org/license.txt

## 2. 加工部分・独自編纂部分

- JSONL 化、`reading` の機械的導出、分類の付与、顔文字リスト（手編み分）、
  および作成者本人の手書き例文
- ライセンス: **MIT License**（`LICENSE` 参照）
- ただし CLDR データの派生物にあたる部分については、上記 1. の Unicode 側の
  表示義務も併せて引き継ぎます。
- 顔文字そのものは広く流通している文化的表現であり、権利主張の対象とは
  しません。

## 3. 合成例文

- `context_examples_synthetic_openmdw.jsonl` の例文は、NVIDIA Nemotron 3.5
  Lightning（OpenRouter 経由、無料枠）で生成したものです。各行に
  `source: "openmdw-nemotron-3.5-lightning"` と `license: "OpenMDW-1.1"` を
  明記しています。
- OpenMDW-1.1 は、モデルの出力について「利用・改変・共有に制限や義務を
  課さない」と定めています。また同モデルは OpenRouter 上で蒸留可能
  （出力を他モデルの学習に使うことを作者が明示許可）として登録されています。
- 調査の経緯は `docs/LICENSE_RESEARCH_NEMOTRON.md` に記録しています。

## 4. Muse 例文レイヤー

- `context_examples_muse.jsonl`、`context_examples_muse_r2.jsonl`、
  `context_examples_muse_r3.jsonl` の例文は、Meta の Muse（Muse Spark）で
  生成したものです。各行に `source: "muse-manual"` と
  `model: "Muse Spark"` を明記しています。
- 2026-12-10 に Muse 補足規約（2026-11-17 適用）と Meta AI 規約（2026-05-13
  適用）を全文確認しました。Anthropic の規約にあるような「出力を使って競合
  する AI/ML 製品を開発すること」の禁止条項は、どちらの規約にも見当たりま
  せんでした。ただし、学習利用を明示的に許可する条項もありません。
  本レイヤーはこの確認に基づく実務判断として収録しています。
- 出自をファイルと行の両方で分離してあるため、将来規約の解釈が変わった
  場合でも、このレイヤーだけを除外できます。

## 5. 含まないもの

- SNS や Web からのスクレイピングによる文は含みません。
- 利用規約上、出力の学習利用が制限される LLM（Anthropic Claude 等）の
  生成文は含みません。
