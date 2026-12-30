# Firework Observer

[ブラウザで遊ぶ](https://sejiseji.github.io/firework-observer/) · [English](README.md)

**GALA** (F)で密度・重なり・尾を強化。**STAR** (J) は低い開幕から大輪までのスターマイン。日本時間1月1〜10日だけ新年の粒子文字が終盤に登場。火花は通常屋上の上空で薄く消えます（タワーは無視）。Rust/WASM描画、非対応時Pythonへフォールバック。[操作・実測・検証](docs/GALA_STAR.ja.md)。

English: [README.md](README.md)

Firework Observer は、Pyxel で作られた花火鑑賞用の小さな作品です。
直方体の観察空間の中に、ワイヤーフレームの街並み、星、UFO、そして複数種類の花火が現れます。
スコアやクリア条件はなく、カメラを回しながら静かに花火を眺めることを目的にしています。

## スクリーンショット

公開用スクリーンショットはまだ選定中です。

## 必要環境

- Python 3.12 以降
- Pyxel 2.0 以降
- 開発時は `uv` の利用を推奨

依存関係は `pyproject.toml` を参照してください。

## 起動方法

通常の起動:

```bash
python3 main.py
```

Pyxel の実行形式:

```bash
pyxel run main.py
```

開発環境でプロファイルを明示する場合:

```bash
.venv/bin/python main.py --profile iphone16_balanced
```

明示的な runtime launcher:

```bash
.venv/bin/python scripts/run_runtime_app.py --profile iphone16_balanced
```

`main.py` が公開用の標準入口です。
`scripts/run_runtime_app.py` は開発用の明示的な runtime launcher です。
`tools/preview_firework_box.py` は手動確認用の preview harness であり、公開用の入口ではありません。

## 操作方法

| キー | 操作 |
| --- | --- |
| `SPACE` | 花火の種類を切り替え |
| `Z` | 花火を1発打ち上げ |
| `R` | ランダム花火モード |
| `H` | 花火の高さ変化 ON/OFF |
| `1` | 1発ずつの継続サルボ |
| `2`-`5` | 固定数サルボ |
| `0` | ランダム数サルボ |
| `6` | 外側から中央へ閉じる mirrored inward pair salvo |
| `V` | 自動打ち上げ ON/OFF |
| `X` | 自動回転 ON/OFF |
| `Q` | 自動回転速度切り替え |
| `T` | 箱内の星 ON/OFF |
| `U` | UFO ambient ON/OFF |
| `M` | 音 ON/OFF |
| `B` | 街並み表示 ON/OFF |
| `G` | 背景/街並み切り替え |
| `D` | デバッグ HUD ON/OFF |
| `A` / `S` | ズーム |
| マウスホイール | ズーム |
| 矢印キー | カメラ回転 |
| `C` | カメラリセット |

スマホ / タッチ操作:

- 画面をドラッグまたはフリック: カメラ回転
- 右上の `MENU`: モバイル操作パネルを開く / 閉じる
- パネル内チェック: random、height、auto、rotate、stars、UFO、audio / BGM、city / HIDE を即時反映。HIDE は全体を覆う直方体のうち、カメラに最も近い縦辺を非表示にします
- `COUNT`: サルボ発射数を 1 / 2 / 3 / 4 / 5 / 6 / RND で切り替え。`6` は外側から中央へ閉じる mirrored inward pair salvo。`RND` でも `6` が選ばれる
- `random`: 花火種別だけをランダム化。現在の `COUNT` は変更せず、発射数のランダム化は `COUNT RND` で指定
- `speed`: 自動回転速度の切り替え
- `LAUNCH`: 花火を1発打ち上げ
- 花火名ボタン: 現在の花火名を表示し、タップで種類を切り替え
- `SALVO START`: `COUNT` で選んだ発射数のサルボ開始
- `ZOOM+` / `ZOOM-`: ゲーム画面の拡大 / 縮小
- `CLOSE`: パネルを閉じる

パネル内のチェックはタップした時点でメニュー裏のゲーム画面へ反映されます。
`audio` は全体の音を ON/OFF し、`BGM` は花火爆発音を残したまま BGM だけを ON/OFF します。
iPhone で音が出ない場合は、まずサイレントモードがオフか確認してください。
公開用の Pyxel Web 版では、Pyxel 標準の仮想十字キー / ボタンを無効化し、作品内のモバイル操作パネルをスマホ向け操作面として使います。
パネル内の文字はスマホで読めるように、通常の HUD より大きく表示しています。
パネルは背後のズーム状態を確認しやすいように縦を短めにし、`ZOOM+` / `ZOOM-` / `CLOSE` を下段に横並びで配置しています。

## 主な機能

- 直方体の 3D 観察空間
- ワイヤーフレームの街並み
- 中央大通り、タワー、観覧車、看板、窓
- 箱の内側に貼り付いた星
- まれに通過する無音の 3D ワイヤーフレーム UFO
- オルゴール風 BGM
- 低めで控えめな花火爆発音
- 複数種類の花火
  - Kiku
  - Sphere Bloom
  - Smile
  - Ring
  - Spiral
  - Willow
  - Long Willow
  - Peony
  - Multi-ring
  - Senrin
  - Halo
- MENU の花火名ボタンで粒子数多めの大きな 3D 球状花火 `Grand Sphere` を選べます。選択時は `COUNT 1` に強制されます
- 花火ごとの 3 種類の deterministic color palette
- Kiku / Sphere Bloom / Peony / Multi-ring の delayed mini-burst garnish
- random / salvo show modes
- `6` mirrored inward pair salvo: 横一列の10発射位置を、外側から中央へ向かう5組の左右ペアとして打ち上げ

`Sphere Bloom` は、素直な球状花火として読めることを目的にした花火です。
`Grand Sphere` は、単発確認用の大きめの 3D 球状花火です。multi-shot salvo には混ざりません。Grand Sphere 選択中に `COUNT` を `1` 以外へ動かすと、花火種は通常サイクルへ戻ります。Height ON 時は deterministic な3段階高度から選ばれます。
`Long Willow` は、通常の Willow より長く枝垂れる柳花火です。
`Smile` は、目と口の弧で構成された顔型の花火です。

## 開発・検証コマンド

```bash
python3 scripts/check_public_safety.py
python3 -m compileall src tests scripts tools main.py
.venv/bin/python -m pytest
.venv/bin/python -m ruff check .
python3 scripts/check_all.py
uv run python scripts/capture_smoke.py
```

`scripts/check_all.py` には public safety check が含まれています。
`scripts/check_public_safety.py` は、tracked files にローカル絶対パス、ローカル PC 名、ユーザー名などが混入していないかを確認します。

## 公開前チェック

公開前には少なくとも以下を確認します。

- `python3 main.py` で起動できる
- `pyxel run main.py` で起動できる
- `python3 scripts/check_public_safety.py` が通る
- `.venv/bin/python -m pytest` が通る
- `.venv/bin/python -m ruff check .` が通る
- `uv run python scripts/capture_smoke.py` が通る
- README と docs にローカル絶対パスを含めない

公開用のパス表記は、`docs/...`、`src/...`、`scripts/...` のような repository-relative path を使います。

## 公開方式メモ

現時点では GitHub 公開を想定しています。
Pyxel Web、`.pyxapp`、itch.io などの配布形式は今後整理します。

`reports/` の smoke report や開発用ログを公開対象に含めるかは、リリース前に確認してください。

## ライセンス / ステータス

- ステータス: prototype
- ライセンス: 未定

公開前に、利用するライセンスを決めて `LICENSE` を追加してください。
