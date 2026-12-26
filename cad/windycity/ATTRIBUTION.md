# 基準形状の出所（WindyCity Tenor 3MF）

このフォルダの道具は、**他人が作って CC BY-NC-SA で公開した 3D モデル**を実測して、
SaxSketch のマウスピース構成式を起こすためのものである。出所をここ 1 か所に置く。

## 原典

| 項目 | 値 |
|---|---|
| 題 | Windy City Woodwinds "72" Tenor Saxophone Mouthpiece |
| 作者 | WindyCityWoodwinds（Windy City Woodwinds） |
| 公開 | 2024-06-03 |
| URL | https://www.thingiverse.com/thing:6645240 |
| ライセンス | **Creative Commons — Attribution · Non-Commercial · Share Alike (CC BY-NC-SA)** |
| 取得 | 2026-07-20（ファイル名 `WindyCity-Tenor-72-100-LS.3mf`、240,658 bytes） |

Windy City Woodwinds は 2024 年半ばに廃業し、そのときに設計を公開した。
上の Thingiverse 投稿がその公開である（Series 56 / 64 / 72 の各サイズが
別々の thing として出ている）。

## 来歴（どう手元に来たか）

**2026-10-15 に確認した証跡**:

1. ダウンロード元は NTFS 代替データストリームに残っていた ——
   `Downloads/WindyCity-Tenor-72-100-LS.3mf:Zone.Identifier` が
   `[ZoneTransfer] ZoneId=3 HostUrl=https://www.thingiverse.com/`。
2. 手元のファイルは**原作者の投稿そのものではなく、誰かが Bambu Studio で
   開いて書き出し直した版**である。`Metadata/model_settings.config` に
   第三者のローカルパス
   `C:\Users\<第三者>\OneDrive\Documents\Printables\Printable Mpc -  SAX\WindyCity-Tenor-72-100-LS.3mf`
   が残っている（Printables 経由で入手した物を再書き出ししたらしい）。
   **利用者名は伏せた** —— 来歴の論点は「Printables 経由の再書き出し
   である」ことであって、見ず知らずの人の名前ではない（原本は手元の 3mf にある）。
3. **その経路でメッシュは改変されていない** ——
   `mesh_stat edges_fixed="0" degenerate_facets="0" facets_removed="0"
   facets_reversed="0" backwards_edges="0"`。
4. 3MF に埋め込まれた `License` / `Designer` / `Copyright` は**すべて空**。
   `Title` は `Alto_64_0.072` だが、これは別案件から持ち越された残りかすで、
   形状は全長 107.5mm のテナー（ファイル名の「Series 72 / .100" / Long Shank」と整合）。

→ ライセンスの根拠は**原作者本人のアカウントにある同じ型の投稿**（上の URL）に置く。
再書き出し経路のライセンス表記は空なので、そちらは根拠にしない。

## このリポジトリでの扱い

### 配っていない物

モデルのファイルそのものは**リポジトリに入れていない**（116 コミットの履歴にも
一度も入っていない）。`.gitignore` で `*.3mf` `*.stl` `*.step` `*.stp` `*.FCStd` を
除外し、トラックされていないことを `tests/test_saxsketch.py` が固定している。
具体的には次の 3 つがローカル生成物として存在するが、どれも非公開である:

| ファイル | なぜ配れないか |
|---|---|
| `reference_aligned.stl` | 原メッシュを整列しただけ。複製そのもの |
| `base_tenor.FCStd` | **原メッシュを同梱している**（重ね表示のため） |
| `WindyCity-Tenor-72-100-LS.3mf` | 原ファイル |

### CC BY-NC-SA で提供する画像（5 枚）

次の 5 つは `reference_aligned.stl` から直接描いた図なので、
**リポジトリ本体の Apache-2.0 ではなく、原典と同じ CC BY-NC-SA** で提供する。

- `overlay_base.png` —— 表面 20 万点の散布（`render_overlay.py`）
- `sections_xy.png` —— Z 一定の横断面 10 枚（`render_sections.py`）
- `sections_yz_xz.png` —— 縦断面・水平断面
- `window_outline.png` —— リード面から見た開口の輪郭
- `tip_rail.png` —— ティップレールの平面視・レール幅・先端の縦断面

同じ `cad/` の下でも、**モデル自身の形状しか描いていない図は Apache-2.0 のまま**
である（`cad/ligature/ref_overlay.png`、`cad/baffle/baffle_types.png`、
`cad/baffle/baffle_handles.png`、`cad/reed/*.png`）。これらは
`comp.build(params)` が作った SaxSketch のメッシュを描いている。

### 構成式の数表について

`profiles.py` の `_CAVITY_W` / `_CAVITY_C` / `_CAVITY_D`、`table_angle = 4.18`、
`templates/*.json` の既定値は、上のメッシュを**測って得た数値**である。
寸法は事実であり、σ 正規化の取り方・station の置き方・33 本のパラメータ化は
こちらの表現なので、これらを CC BY-NC-SA の適応物としては扱っていない。
ただしこの読みは争える余地があり、**収益化するなら賭けない**ことにしている
（下記）。

## 再現したい人へ

`align_reference.py` は環境変数 `WINDYCITY_3MF` で原ファイルの場所を受け取る。

```bash
export WINDYCITY_3MF=/path/to/WindyCity-Tenor-72-100-LS.3mf
PYTHONPATH=. python cad/windycity/align_reference.py
```

ファイルは上の Thingiverse から各自入手すること。こちらからは配れない
（NC-SA の再配布は可能だが、原作者の配布ページを迂回させる理由が無く、
版の取り違えも起きる）。

## 収益化するときに必要なこと

NC 条項があるので、**この基準に依存したまま有償化はできない**。
決着させる道は 1 つで、**手元にある個体（Jody Jazz GIANT 6☆）で基準を取り直す**こと。

- 4 点の実測ではモデルとの差が +0.52 / −0.13 / −0.42 / −0.73 と符号を変えるので、
  一様なずれ（`side_rail_width` 1 本で吸える）か形の誤りかが分けられない。
  `cad/inspection/survey_sheet.py` が出す採寸シートは、そのために z を 10 点へ密にしてある。
- `_CAVITY_W` は σ で正規化した 1 つの表を 3 サイズが共有しているので、
  形の誤りだった場合は「表をサイズごとに分けるか」も同時に決まる。
- 取り直したら、このフォルダは歴史記述へ退避し、**上の 5 枚は撮り直して差し替える**。

### 2026-12-20: テナーの空洞と外形 5 つを Jody へ移した（便 3a・3b）

**形の誤りだった。** 2026-12-19 に受け取った Jody の実測（窓幅 9 点・天井の深さ 10 点・
外形 7 点）では、窓幅の差は z で符号を変え、天井は `baffle_height` 1 本では説明
できなかった（z≥20 は可動域の外）。そこで空洞の表を**個体ごと**に持つ器
（`profiles.PROFILES`、パラメータ `cavity_profile`）を作り、テナーの表を Jody の
実測から解いた（`cad/inspection/jody_profile.py` → `cavity_profiles/jody.json`）。
テナーの既定は窓幅 9 点・天井 9 点を分解能 0.05mm の内で再現する
（`test_the_tenor_template_reproduces_its_reference_jody`）。**3mf の表は読んでいない。**
3mf から起こした当時の値は `tenor_base_a.json` に凍結し、3mf と突き合わせる検品
（`verify_base.py`・`build_base.py`）とテストはそれで組む。

**それでも NC はまだ切れない。** 3mf 由来で残っているものの棚卸し:

| 項目 | 場所 | テナー | アルト・ソプラノ | 取り直す道 |
|---|---|---|---|---|
| 空洞の表 W・C・D（と `d_zero`・`flat`・`rail_ref`・`rail_weight`） | `profiles.PROFILES` | **Jody** | 3mf（基準 A。ボア半径を掛けて当てている） | 同じ紙（`rebase_sheet.py --size`）で PHROX / 刻印 4 を測る |
| 外形パラメータ 5 つ（全長・最大径・シャンク端面径・ボア径・ビーク高さ）と窓の後縁 | `templates/tenor.json` | **Jody** | — | （済） |
| 外形の表（胴の膨らみ・肩）`_BODY_PROFILE`・`_SHOULDER_PROFILE` | `profiles.py`（大域） | 3mf | 3mf | z ごとの外径をノギスで。いま外幅は 0.5〜0.9、テーブル実幅は後ろで 0.5 まで合っていない（`inspection_values.JODY_KNOWN_MISMATCH`。テーブル実幅の外れはリードの適合カードに warn として出ている） |
| テーブル傾斜 `table_angle` 4.18 | `templates/*.json` | 3mf | 3mf | テーブル面の高さを z 2 点で（ノギスで届く） |
| シャンク長・肩の比・肩の張り（＝最大径とテーブル終端の位置、肩の曲がり方） | `templates/tenor.json` | **Jody**（2026-12-26、第 6 便。3mf の 17.5 / 0.139 / 0 → 14.5 / 0.1006 / 1.30。`jody_profile.solve_rear`） | 最大径の位置はノギスの実測（刻印 4・PHROX）、肩の張りは 3mf の 0 | （済）。ただし肩の張りは外径 1 点とテーブル終端から解いたので、**肩の形に照合は残っていない**。肩の曲がり方の型（`_SHOULDER_PROFILE`）は上の行のとおり 3mf |
| フェイシング（ティップ開き・フェイシング長・カーブ）、`tip_rail_width`・`tip_rail_thickness`・`tip_chamfer` | `templates/*.json` | 3mf | 3mf | **隙間ゲージ**（残りの門） |
| 断面の族 `_SECTION_NX/NY`、天井の横アーチ `_TOP_ARCH` | `profiles.py`（大域） | 3mf | 3mf | 窓から天井の深さを x をずらして測る（アーチのサグ） |
| `_TIP_GAP_FREE_RATIO`（ティップの天井とバッフルの基準を揃える比） | `profiles.py`（大域） | 3mf | 3mf | Jody ではもう揃っていない（ティップの天井と z=3 から解いた `baffle_height` が別の高さ）。自前の約束へ置き換えられる |
| 上の 5 枚の図 | このフォルダ | 3mf | — | 撮り直し |

**測れていない区間は自前で決めた**（`jody_profile.DESIGN`）: 窓の後縁からボアまでの
閉じた区間 2.0mm、天井の段の幅 1.0mm（z=38〜39。z=39 を測れば決まる）、窓の区間の
床の落とし込み 1/10、z=30 より後ろの空洞の幅（ボア半径まで直線）。どれも 3mf の写し
ではなく、こちらの構成物である。

**どこまで手が届くか（2026-11-08 に測った）。** 記入用紙は
`cad/inspection/rebase_sheet.py`。

| 層 | 手持ちのノギス（デプスバーを含む）で |
|---|---|
| 外形（全長・最大径・シャンク径・ボア径・ビーク高さ・窓の後縁） | **届く** |
| 窓の開口の幅・リード面の外幅・テーブルの実幅 | **届く** |
| 内部空洞の天井 `_CAVITY_C` と `baffle_height` | **届く**（窓から深さバー。`docs/print-inspection.md` §5.4） |
| 空洞の床 `_CAVITY_D` | 直接は測れない量だが、**窓幅から逆に解ける**（元々そう起こしてある） |
| **ティップ開き・フェイシング長・フェイシングカーブ** | **届かない。隙間ゲージが要る** |
| 窓の終端〜ボア（テナーで 8.1mm）の天井 | 中が閉じていて届かない。**両端を実測して、あいだは自前の PCHIP で繋ぐ**（表が 3mf の写しではなくこちらの構成物になる） |

→ **残りの門は隙間ゲージ 1 本。** `docs/print-inspection.md` §5 が
「どう鳴るかを決めている 3 つ」と呼んでいるのがちょうどそこなので、
**ここが 3mf 由来のまま残るあいだは、ほかを全部 Jody で取り直しても
NC は切れない**（設計カーブの逆引き表は用紙の節 R5b に刷ってある）。

関連: `../../NOTICE` / `../../THIRD-PARTY.md` / `README.md` / `../../docs/reed-seat.md`
