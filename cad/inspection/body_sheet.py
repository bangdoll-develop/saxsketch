# -*- coding: utf-8 -*-
"""採寸シート第 7 便 —— 基準個体の**胴の外径とテーブル平面**を z ごとに。

**なぜ要るか。** 第 6 便（2026-12-26）でテナーの外形の後ろ側を Jody に合わせたら、
リードの適合カードが warn に戻った（帯の後端 z=79.5 で +0.37 はみ出す）。原因は
既知の外れ `JODY_KNOWN_MISMATCH["table_width"]` —— モデルのテーブル実幅は後ろで
Jody より 0.5 速く細る。テーブル実幅は 2 つの形から決まる:

  胴の外半径 r(z)（`_BODY_PROFILE`、配布 3mf の表）
  テーブル平面の高さ y(z)（`table_angle` 4.18°、配布 3mf）

  実幅 w = 2·√(r² − y²)

どちらが外れているかは実幅だけでは分けられない。**同じ z で外径（左右）と
テーブル面→背を読めば、r と y が別々に出る**（胴は軸まわりの真円という前提。
テーブル面→背 ＝ r + |y|）。z はテーブル実幅を測った点（`TABLE_WIDTH_AT_Z`）に
揃えるので、**2 つの読みから計算した実幅と、すでに測った実幅の突き合わせが
そのまま照合になる**（前提の「真円」も一緒に確かめる）。

  T1 胴の外径（左右）とテーブル面→背、z ごと
  T2 肩の外径（シャンク端から）—— 第 6 便で解いた肩の張りの照合
  T3 テーブル実幅（帯の後端と、その後ろ）—— warn が出ている所そのもの

**数字は手で写さない。** 予想は `profiles`、テーブル実幅の z と既測は
`inspection_values.TABLE_WIDTH_AT_Z`、当て方は `survey_sheet.TABLE_HOWTO`。

実行（OCCT が要るので WSL2）。リポジトリ直下から:

  wsl bash -lc "PYTHONPATH=. ~/mp_design/.venv/bin/python cad/inspection/body_sheet.py"
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE.parent.parent))
sys.path.insert(0, str(_HERE))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import inspection_values as iv                                   # noqa: E402
import survey_sheet as ss                                        # noqa: E402
from saxsketch.core.registry import get_registry                 # noqa: E402
from saxsketch.instruments.saxophone.components import profiles   # noqa: E402

FOOT_MEASURE = ss.FOOT_MEASURE.replace("survey_sheet.py", "body_sheet.py")

READS = 2

#: テーブル実幅を測った点より前の z [mm]（ティップから）。胴の表の前半を拾う。
#: ティップ直後（z<10）は面取りとノーズで胴が急に変わり、外幅（`FACE_WIDTH_AT_Z`）が
#: もう拾っているので入れない。
FRONT_Z = (10.0, 20.0, 30.0)

#: 肩の外径を読む位置 [mm]（シャンク端から）。15 は第 6 便で読んだ（角）。最大径
#: （22.5）とのあいだを 2 点。**肩は急なので位置に敏感**（1mm で 1.2〜1.4mm 太る）。
SHOULDER_FROM_SHANK = (17.0, 19.0)

#: テーブル実幅を足す点の、踵（＝帯の後端）からの距離 [mm]。0 が warn の出ている所。
TABLE_EXTRA_FROM_HEEL = (0.0, 1.5)


def table_to_back(m: dict, z: float) -> float:
    """テーブル面→背 [mm] ＝ r + |y|（テーブル平面が生きている z だけ）。"""
    return profiles.outer_radius(m, z) - profiles.table_plane_y(m, z)


def width_from_reads(dia: float, thick: float) -> float | None:
    """外径（左右）とテーブル面→背から計算したテーブル実幅。胴は真円という前提。"""
    r = dia / 2.0
    y = thick - r
    return 2.0 * math.sqrt(r * r - y * y) if y < r else None


def body_rows(m: dict, size: str, ref: str) -> list[dict]:
    """T1 の行。`thick` は平らなテーブルの上（フェイシングより後ろ）だけ。"""
    known = iv.TABLE_WIDTH_AT_Z.get(size, {}).get(ref, {})
    rows = []
    for z in sorted(set(FRONT_Z) | set(known)):
        flat = z >= m["facing_length"]
        rows.append({
            "z": z,
            "dia": 2.0 * profiles.outer_radius(m, z),
            "thick": table_to_back(m, z) if flat else None,
            "width_model": profiles.table_flat_width(m, z),
            "width_real": known.get(z),
            "on_rail": flat and z < profiles.window_end_z(m),
        })
    return rows


def shoulder_rows(m: dict) -> list[tuple[float, float]]:
    length = m["overall_length"]
    return [(d, 2.0 * profiles.outer_radius(m, length - d)) for d in SHOULDER_FROM_SHANK]


def table_extra_rows(m: dict) -> list[tuple[float, float]]:
    heel = round(profiles.heel_z(m) * 2.0) / 2.0
    return [(heel + d, profiles.table_flat_width(m, heel + d)) for d in TABLE_EXTRA_FROM_HEEL]


def page(size: str, label: str, m: dict, src: str, rev: str) -> str:
    ref = iv.MP_TEMPLATE_REF.get(size)
    if ref is None:
        raise SystemExit(f"{size} には基準個体が無い（MP_TEMPLATE_REF）。この紙は基準個体用")
    name = iv.MP_SURVEY[size][ref]
    rows = body_rows(m, size, ref)
    devs = [(r["z"], r["width_model"] - r["width_real"]) for r in rows
            if r["width_real"] is not None]
    z_bad, d_bad = min(devs, key=lambda t: t[1])
    o = [ss.head(label, src, rev, "第 7 便　胴の外径とテーブル平面（z ごと）")]
    o.append(
        '<p class="claim"><b>なぜ測るか</b>　'
        f'基準 <b>{ss.esc(name)}</b> のテーブル実幅を、モデルは後ろへ行くほど細く言う'
        f'（いちばん外れる z={z_bad:.0f} で モデル − 実物 ＝ {d_bad:+.2f}）。そのせいで'
        'リードの適合カードが帯の後端で warn を出すが、実幅で読むと害は無い。実幅は<b>胴の外径</b>と<b>テーブル平面の高さ</b>の 2 つで'
        '決まり、どちらが外れているかは実幅だけでは分からない。<b>同じ z で外径（左右）と'
        'テーブル面→背を読めば 2 つが別々に出て</b>、すでに測った実幅がそのまま照合になる。'
        '</p>')

    o.append(f'<h2>T1　胴の外径とテーブル面→背（z はティップ端から）　<span>各欄 '
             f'<b>{READS} 回ずつ</b>（ジョウを一度離してから当て直す）</span></h2>')
    o.append('<table class="tall"><colgroup><col style="width:13mm">'
             '<col style="width:16mm">' + '<col style="width:15mm">' * READS
             + '<col style="width:16mm">' + '<col style="width:15mm">' * READS
             + '<col style="width:18mm"><col></colgroup>')
    o.append('<tr><th class="num">z</th><th class="num">外径<br>モデル</th>'
             + "".join(f'<th class="num">外径<br>{i} 回目</th>' for i in range(1, READS + 1))
             + '<th class="num">面→背<br>モデル</th>'
             + "".join(f'<th class="num">面→背<br>{i} 回目</th>' for i in range(1, READS + 1))
             + '<th class="num">実幅<br>既測</th><th>備考</th></tr>')
    for r in rows:
        if r["thick"] is None:
            thick = '<td class="num">—</td>' + '<td class="num">—</td>' * READS
            note = 'フェイシングの上なので面→背は読まない（面が曲がっている）'
        else:
            thick = f'<td class="num">{r["thick"]:.2f}</td>' + ss.cells(READS)
            note = ('窓の区間: <b>ジョウの先をサイドレールに</b>（窓へ落とさない）'
                    if r["on_rail"] else "")
        real = "" if r["width_real"] is None else f'{r["width_real"]:.2f}'
        o.append(f'<tr><th class="num fill">{r["z"]:.1f}</th>'
                 f'<td class="num">{r["dia"]:.2f}</td>' + ss.cells(READS)
                 + thick + f'<td class="num">{real}</td>'
                 f'<td class="note">{note}</td></tr>')
    o.append('</table>')
    o.append('<p class="note"><b>外径は左右から、テーブル面と平行に</b>（第 6 便の S1a と同じ）。'
             '<b>面→背は片方のジョウをテーブル面に</b>、もう片方を背へ（S1b と同じ）。'
             'z の印は、ノギスをその値でロックして片方のジョウをティップ端に当て、'
             'もう片方の位置に胴へマスキングテープの縁を合わせる。'
             '「実幅 既測」は 12-19 の紙で測った値で、<b>今回の 2 つの読みから計算した実幅と'
             '突き合わせる</b>（胴が真円でなければここで食い違う）。</p>')

    o.append('<h2>T2　肩の外径（シャンク端から）　<span>第 6 便で肩の張りを '
             '15mm の外径とテーブル終端から解いた。<b>その肩の形に照合が無い</b>ので'
             'ここが照合になる</span></h2>')
    o.append('<table><colgroup><col style="width:30mm"><col style="width:18mm">'
             + '<col style="width:18mm">' * READS + '<col></colgroup>'
             '<tr><th>シャンク端から</th><th class="num">モデル</th>'
             + "".join(f'<th class="num">{i} 回目</th>' for i in range(1, READS + 1))
             + '<th>備考</th></tr>')
    for d, dia in shoulder_rows(m):
        o.append(f'<tr><th class="num fill">{d:.1f}</th><td class="num">{dia:.2f}</td>'
                 + ss.cells(READS) + '<td class="fill"></td></tr>')
    o.append('</table>')
    o.append('<p class="note">第 6 便の 15mm と同じ当て方（ノギスをロックして片方のジョウを'
             '<b>シャンク端面</b>に、テープの縁で位置を決め、左右から外径）。<b>肩は急なので'
             '位置がずれると径が大きく動く</b>（モデルで 1mm あたり 1.2〜1.4mm）。</p>')

    o.append('<h2>T3　テーブル実幅（帯の後端とその後ろ）　<span>warn が出ている所そのもの。'
             'テーブルが丸みへ変わっていく区間なので縁が見えにくい</span></h2>')
    o.append('<table><colgroup><col style="width:30mm"><col style="width:18mm">'
             + '<col style="width:18mm">' * READS + '<col></colgroup>'
             '<tr><th>z（ティップから）</th><th class="num">モデル</th>'
             + "".join(f'<th class="num">{i} 回目</th>' for i in range(1, READS + 1))
             + '<th>備考</th></tr>')
    for z, w in table_extra_rows(m):
        o.append(f'<tr><th class="num fill">{z:.1f}</th><td class="num">{w:.2f}</td>'
                 + ss.cells(READS) + '<td class="fill"></td></tr>')
    o.append('</table>')
    o.append('<p class="note"><b>' + ss.TABLE_HOWTO + '</b>　'
             '縁が丸く落ちていて読めなければ「読めない」と書く（空欄にしない）。</p>')
    o.append(FOOT_MEASURE)
    o.append('</section>')
    return "\n".join(o)


def build(size: str, rev: str) -> str:
    inst = get_registry().get("saxophone")
    m, _reed, src = ss.load_params(None, size)
    label = inst.templates[size].get("label", size)
    with profiles.params_scope(m):
        body = page(size, label, m, src, rev)
    return ('<!doctype html>\n<html lang="ja"><head><meta charset="utf-8">\n'
            "<title>SaxSketch 採寸シート（第 7 便 胴の外径とテーブル平面）</title>\n"
            f"<style>{ss.CSS}</style></head><body>\n" + body + "\n</body></html>\n")


def main() -> None:
    ap = argparse.ArgumentParser(description="採寸シート第 7 便（胴の外径とテーブル平面）を HTML で出す")
    ap.add_argument("--size", choices=ss.SIZES, default="tenor")
    ap.add_argument("--out", default=str(_HERE / "body_sheet.html"))
    a = ap.parse_args()
    doc = build(a.size, ss.git_rev(a.out))
    Path(a.out).write_text(doc, encoding="utf-8")
    print(f"✓ {a.out}（{len(doc):,} bytes / {doc.count(ss.PAGE_OPEN)} ページ）")


if __name__ == "__main__":
    main()
