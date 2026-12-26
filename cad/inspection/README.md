# 実製作品の検品

3Dプリントに出した部品が届いたとき、**実物を測って設計へ返す**ための道具。

手順そのものは `docs/print-inspection.md`。ここにあるのは、そのシートに載せる
数値を `.wproj` から**計算し直す**スクリプト（数字を手で写さないため）。

| ファイル | 内容 |
|---|---|
| `inspection_values.py` | 採寸表の設計値・判定帯・**実測との判定**、フェイシングカーブ表、ビーク高さの測り方（精度要求）とバッフル天井に当たる下限、**対テナー比の散らばり**、ウィンドウ長の上限、**ティップ端→窓の後縁と、そこから派生するティップレール幅**、**`bore_length` と合う挿し込み量**、**実測形状どうしの Δin_tune と「その差を作れるつまみがあるか」の全域掃引**、**実測の挿し込み位置と実用域**、**音別の感度**、篏合と音響の予測値、質量 |
| `analyze_recording.py` | 録音（`.m4a` など）から **F0 と倍音比** |
| `rebase_sheet.py` | **記入用紙（基準の取り直し）**。狙いが `survey_sheet.py` と別で、相手は**マウスピースそのもの** —— 外形を 1 点ずつ／**窓から天井の深さ**（デプスバー。`_CAVITY_C` と `baffle_height` に付く最初の外部の相手）／窓幅とリード面の外幅／テーブルの実幅／**届かなかった物の宣言**。1 サイズ 4 ページ、既定はテナーだけ |
| `rear_sheet.py` | **記入用紙（第 6 便、外形の後ろ側）**。基準個体の最大径を 2 方向（左右 ／ テーブル面→背）・最大径の位置（シャンク端から）・テーブル終端（ティップ端から）・普段のリガチャー。テナーを Jody へ移して残った 2 つの外れ（テーブル終端が踵の所見から外れる／最大径の採寸が 30.0 と 31.2 で食い違う）を決着させる。1 ページ、各欄 2 回読み |
| `body_sheet.py` | **記入用紙（第 7 便、胴の外径とテーブル平面）**。基準個体の外径（左右）とテーブル面→背を、テーブル実幅を測った z に揃えて読む ——2 つの読みから実幅が計算できるので、既測の実幅がそのまま照合になる（胴は真円という前提も一緒に確かめる）。肩の外径 2 点（第 6 便で解いた肩の張りの照合）と、帯の後端のテーブル実幅（テナーのリード適合が warn を出している所）も。1 ページ、各欄 2 回読み |
| `survey_sheet.py` | **記入用紙**（印刷用 HTML）。リードの採寸 9 欄（採寸フォームと同じ欄・同じ並び）、**同じ z での窓幅とリード幅**（10 点まで）、**テーブルの実幅**（リガチャーが締める区間。3 サイズとも未実測）、**リードを載せて光にかざす ○×**。1 サイズ 3 ページ ＋ マウスピースの外形を刷るサイズは 4 ページ |

```bash
.venv/Scripts/python.exe cad/inspection/inspection_values.py <project.wproj>
.venv/Scripts/python.exe cad/inspection/inspection_values.py --size alto
.venv/Scripts/python.exe cad/inspection/inspection_values.py --size alto --reed-seat
.venv/Scripts/python.exe cad/inspection/inspection_values.py --size soprano --reed-seat
.venv/Scripts/python.exe cad/inspection/analyze_recording.py <file.m4a> [--a4 440] [--notes]
```

`survey_sheet.py` は **OCCT が要るので WSL2 で回す**（`survey_targets` を読むために
コンポーネントを作る）。`wsl` は Windows 側の作業ディレクトリを引き継ぐので、
**リポジトリ直下から呼べば出力はそのままここへ落ちる**（`--out` の既定が
`cad/inspection/survey_sheet.html`）:

```bash
wsl bash -lc "PYTHONPATH=. ~/mp_design/.venv/bin/python cad/inspection/survey_sheet.py"
```

```bash
wsl bash -lc "PYTHONPATH=. ~/mp_design/.venv/bin/python cad/inspection/rebase_sheet.py"
```

```bash
wsl bash -lc "PYTHONPATH=. ~/mp_design/.venv/bin/python cad/inspection/rear_sheet.py"
```

```bash
wsl bash -lc "PYTHONPATH=. ~/mp_design/.venv/bin/python cad/inspection/body_sheet.py"
```

`rebase_sheet.py` は `survey_sheet.py` を import して CSS・見出し・脚注・z の格子・
判定帯を使い回す（**しきい値も法則も 2 か所に置かない**）。だから
`survey_sheet.py` の測る場所を変えると、こちらの紙も一緒に動く。

**用紙の数字も手で写さない。** 設計値は registry、判定帯は `inspection_values.bands()`
（＝`Component.survey_card` と同じ式）、窓幅とリード幅の予測は
`profiles.window_open_half_width` / `reed_profiles.width`。設計やテンプレートを
変えたら刷り直す。生成物 `survey_sheet.html` も追跡する（`verify_report.md` と同じ扱い）。

**実測値は `inspection_values.py` にだけ書く**（印刷品の検品は `MEASURED`、リードが載るかの採寸は `REED_SURVEY` / `MP_SURVEY` / `WINDOW_WIDTH_AT_Z` / `REED_WIDTH_AT_Z` / `LIGHT_TEST` をサイズ別に、アルト 2026-09-21・ソプラノ 09-22・テナー 09-23）。`--reed-seat` はそちらだけを出す（同じ z の窓幅とリード幅、実物どうしのかかり代、直線からの残差）。 判定・差・比の
一覧はそこと `.wproj` から計算する。シートに手写しの数字を置かないため。

**判定は「印刷した個体の `.wproj`」に対して回す**（`PRINTED_FROM`）。
テンプレートは実測を取り込んで動くので、`--size alto` で回すと印刷品の列が
「外れ」に見える —— 印刷したのは更新前の設計だから当然で、プリンタの話ではない。
相手が違うとスクリプトが警告を出す。

### 録音解析について

**F0 と倍音比の 2 つだけ出す。** 比べる相手（時間領域合成、
`cad/windycity/README.md`「3 サイズ × 3 アンブシュア」）が出しているのがこの 2 つ
だから。

**絶対音程を指標にしない理由は「感度が小さいから」ではない。**
モデルの 0.49 セント/mm は**全閉最低音の値**で、`_assemble_resonator` は
トーンホールを持たない。感度は 1/L で伸びるので、**録音に入っている音では
1.6〜5.0 セント/mm**（`inspection_values.py` の「感度は音ごとに違う」）。
つまり**数 mm の差し直しで 10 セント動く** —— だから挿し込み量を記録しない限り
絶対音程は解釈できない。指標にならない理由はそちら（`docs/print-inspection.md`
§11.6 の訂正）。

- **圧縮録音でよい。** 48kHz / 約 200kbps の AAC なら F0 と f0 の 1〜8 倍は保たれる。
  潰れるのは 16kHz 以上と極小レベルのノイズ床なので、**音程と倍音バランスには
  使えるが、息のノイズ・雑音の比較には使えない**
- **クリップは致命的。** 振り切れた標本が 0.05% を超えたら倍音比を出さない
  ——**クリップが作る高次とマウスピースの倍音は区別できない**（初号機の 1 本目が
  0.85% でこれに当たった）。F0 は読める
- **判定は出さない。** しきい値をここで作らない（シートの規則）
- `av`（PyAV）が要る。**関数の中で import する**ので、無い環境でも
  `inspection_values.py` は動く

```bash
VIRTUAL_ENV="$(pwd)/.venv" uv pip install av
```

**判定帯は自前のしきい値ではない。** `Component.survey_card` が使っているのと
同じ規則（一致 `max(0.6·step, 0.05)` / 軽微 `max(2.5·step, 0.2)`）を読んでいる。
しきい値を 2 か所に置くと必ず食い違うので、ここでは持たない。

図（どの寸法がどこか）は `cad/windycity/measure_soprano.py --size alto` が出す
`cad/windycity/measure_alto.svg`。
