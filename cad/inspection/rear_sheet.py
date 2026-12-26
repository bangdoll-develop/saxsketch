# -*- coding: utf-8 -*-
"""採寸シート第 6 便 —— 基準個体の**外形の後ろ側**（最大径・最大径の位置・テーブル終端）。

**なぜ要るか。** テナーを Jody へ移したとき（2026-12-20、便 3b）、外形パラメータ 5 つは
Jody の実測にしたが、**最大径の位置を決めるシャンク長と肩の比は配布 3mf のまま**
残った。全長だけ 5.5mm 縮んだので最大径（＝リガチャー座の後端）とテーブル終端が
前へ来すぎ、テーブル終端が踵の所見（`inspection_values.heel_bracket`）から外れた
（`JODY_KNOWN_MISMATCH["table_end"]`）。同じ日に、同じ Jody の最大径が 08-16 は 30.0、
12-19 は 31.2 と食い違っていることも出た。どちらもノギス 1 本・3 点で決着する:

  S1 最大径を 2 方向で（左右 ＝ テーブルと平行 ／ テーブル面 → 背）
  S2 最大径の位置（シャンク端から）
  S3 テーブル終端（ティップ端から、中心線上）
  S4 普段のリガチャーが嵌まるか（上限の根拠）

S2 と S3 は**独立な 2 本が同じ形を指すか**の照合にもなる —— シャンク長は S2 から
（肩の比を固定して。アルトの第 2 便と同じ手順）、S3 は `table_angle` と
`tip_opening` にも依存するので、合わなければ疑いはそちらへ向く。

**数字は手で写さない**（`cad/inspection/README.md` の規則）。予想は `profiles`、
所見の区間は `inspection_values.heel_bracket`、08-16 の採寸は `inspection_values.BODY_DIA_0816` から引く。

実行（OCCT が要るので WSL2）。リポジトリ直下から:

  wsl bash -lc "PYTHONPATH=. ~/mp_design/.venv/bin/python cad/inspection/rear_sheet.py"
"""
from __future__ import annotations

import argparse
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

FOOT_MEASURE = ss.FOOT_MEASURE.replace("survey_sheet.py", "rear_sheet.py")

#: 同じ欄を何回読むか。**08-16 と 12-19 で 1.2mm 食い違った**ので、1 回の読みを
#: 信じない。2 回の差が分解能の 2 目盛りを超えたら 3 回目を備考へ。
READS = 2


def max_dia_scan(m: dict, step: float = 0.05) -> tuple[float, float]:
    """モデルの最大径とその z（ティップから）。胴の外径をそのまま走査する。"""
    n = int(m["overall_length"] / step)
    z = max((i * step for i in range(n + 1)), key=lambda z: profiles.outer_radius(m, z))
    return z, 2.0 * profiles.outer_radius(m, z)


def table_to_back(m: dict, z: float) -> float:
    """テーブル面から背までの厚み [mm]（z でテーブルの平面が生きているとき）。"""
    return profiles.outer_radius(m, z) - profiles.table_plane_y(m, z)


def shank_from_shank_end_for(m: dict, table_end: float) -> float:
    """テーブル終端がそこへ来るときの、最大径の位置（シャンク端から）[mm]。

    肩の比は固定してシャンク長を解く（アルトの第 2 便と同じ縮退の扱い ——
    最大径の位置 1 点では長さと比の組が一意にならない）。
    """
    lo, hi = 0.5, m["overall_length"] * 0.5
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if profiles.table_cut_end_z(dict(m, shank_length=mid)) > table_end:
            lo = mid
        else:
            hi = mid
    q = dict(m, shank_length=0.5 * (lo + hi))
    return m["overall_length"] - profiles.heel_z(q)


def page(size: str, label: str, m: dict, src: str, rev: str) -> str:
    ref = iv.MP_TEMPLATE_REF.get(size)
    if ref is None:
        raise SystemExit(f"{size} には基準個体が無い（MP_TEMPLATE_REF）。この紙は基準個体用")
    name = iv.MP_SURVEY[size][ref]
    lo, hi = iv.heel_bracket(size, ref)
    z_max, d_max = max_dia_scan(m)
    heel = profiles.heel_z(m)
    t_end = profiles.table_cut_end_z(m)
    from_shank = m["overall_length"] - heel
    early = iv.BODY_DIA_0816[size][ref]
    pred = sorted(shank_from_shank_end_for(m, t) for t in (lo, hi))

    o = [ss.head(label, src, rev, "第 6 便　外形の後ろ側（最大径・最大径の位置・テーブル終端）")]
    if iv.REAR_READS.get(size, {}).get(ref) is None:
        o.append(
            '<p class="claim"><b>なぜ測るか</b>　'
            f'基準 <b>{ss.esc(name)}</b> の外形 5 つは実測にしたが、<b>最大径の位置を決める'
            f'シャンク長 {m["shank_length"]:.1f} と肩の比 {m["shoulder_ratio"]:.3f} は配布 3mf '
            f'のまま</b>。そのためモデルのテーブル終端は <b>{t_end:.1f}</b> で、踵の所見が挟む '
            f'<b>{lo:.2f}〜{hi:.2f}</b> から外れている。もう 1 つ、同じ個体の最大径が '
            f'08-16 の採寸では {early:.1f}（当時の上限の根拠）、12-19 の採寸では '
            f'<b>{m["body_dia"]:.1f}</b> —— <b>2 回の採寸が食い違っている</b>。'
            '下の 3 点で両方とも決着する。</p>')
    else:
        # 測り終えた後に刷り直しても嘘を刷らない（「3mf のまま」は済んだ話になる）。
        o.append(
            '<p class="claim"><b>この便は済んでいる</b>　'
            f'基準 <b>{ss.esc(name)}</b> の読みは '
            '<span class="k">inspection_values.REAR_READS</span> にあり、外形の後ろ側は'
            'そこから解き直してある（<span class="k">jody_profile.solve_rear</span>）。'
            '下の「モデル」の列はその形で、テーブル終端は合わせに使った量なので照合にならない'
            '（照合として残るのは S1b）。08-16 の最大径 '
            f'{early:.1f} は、どちらの当て方でも説明できないまま。'
            '<b>刷り直すのは測り直すときだけ。</b></p>')

    o.append(f'<h2>S1〜S3　外形の後ろ側　<span>各欄 <b>{READS} 回ずつ</b>読む'
             '（ジョウを一度離してから当て直す）。<b>0.1mm 未満の差を「差がある」と'
             '言わない</b></span></h2>')
    o.append('<table class="tall"><colgroup><col style="width:34mm"><col>'
             '<col style="width:16mm"><col style="width:22mm">'
             + '<col style="width:17mm">' * READS + '</colgroup>')
    o.append('<tr><th>欄</th><th>どこを・どう測るか</th><th class="num">モデル</th>'
             '<th class="num">合えば</th>'
             + "".join(f'<th class="num">{i} 回目</th>' for i in range(1, READS + 1))
             + '</tr>')

    rows = [
        ("S1a 最大径（左右）",
         '外側ジョウを<b>テーブル面と平行に</b>左右から当て、軸方向に滑らせて'
         '<b>読みが最大になる所</b>で読む。12-19 の紙と同じ当て方',
         f"{d_max:.2f}", f"{m['body_dia']:.2f}（12-19）"),
        ("S1b 最大径（テーブル面→背）",
         '同じ位置で、片方のジョウを<b>テーブル面に</b>当てて背へ。テーブルが胴を'
         '削っているぶん<b>小さく出る</b>のが正しい —— <b>08-16 の値がこちらの'
         '当て方だった疑い</b>がある（アルトでは同じ取り違えで 1.98mm 小さく出た。'
         '<span class="k">docs/print-inspection.md</span> §4①）',
         f"{table_to_back(m, heel):.2f}", f"{early:.1f}（08-16）なら上の疑いどおり"),
        ("S2 最大径の位置<br><small>シャンク端から</small>",
         'S1a で読みが最大になる所にマスキングテープの縁を合わせる（最大が'
         '<b>区間として続く</b>なら真ん中に貼り、<b>前端と後端は備考へ</b>）。'
         '外側ジョウの片方を<b>シャンク端面</b>に当て、もう片方をテープの縁へ',
         f"{from_shank:.2f}",
         f"{pred[0]:.1f}〜{pred[1]:.1f}（所見と両立）"),
        ("S3 テーブル終端<br><small>ティップ端から・中心線上</small>",
         'テーブルの<b>平面が胴の丸みへ変わる境目</b>の中心線上にテープ。ノギスの'
         '背（主尺）をテーブル面へ軸方向に当てると、浮き始める所が境目。'
         '外側ジョウの片方を<b>ティップ端</b>に当て、もう片方をテープの縁へ',
         f"{t_end:.2f}", f"{lo:.2f}〜{hi:.2f}（踵の所見）"),
    ]
    for label_, how, model, ok in rows:
        o.append(f'<tr><th>{label_}</th><td class="note">{how}</td>'
                 f'<td class="num">{model}</td><td class="num">{ok}</td>'
                 + ss.cells(READS) + '</tr>')
    o.append('</table>')
    o.append('<p class="note"><b>軸方向の基準が 2 つある。</b>S2 は<b>シャンク端から</b>、'
             'S3 は<b>ティップ端から</b>（12-19 の紙の R1 と同じ）。'
             f'モデルの最大径はティップから z={z_max:.1f}（＝シャンク端から '
             f'{m["overall_length"] - z_max:.1f}）。'
             '「所見と両立」は、S3 が踵の所見の区間に入るときの S2 を、肩の比を固定して'
             'モデルから逆に解いた範囲。<b>S2 と S3 が両方この列に入れば</b>、'
             'シャンク長を S2 から決めて S3 で確かめられる。</p>')

    o.append('<h2>S4　普段のリガチャー　<span>上限の根拠にする。'
             'アルトは「29.1 の PHROX が市販リガチャーに嵌まる」で上限を置いた</span></h2>')
    o.append('<table><colgroup><col style="width:34mm"><col><col style="width:24mm">'
             '<col style="width:34mm"></colgroup>'
             '<tr><th>銘柄・型番</th><th>サイズ表記（テナー用・メタル用 など）</th>'
             '<th>嵌まるか ○/×</th><th>締め切ったときのネジの残り</th></tr>'
             f'<tr>{ss.cells(4)}</tr></table>')
    o.append('<p class="note"><b>ネジの残り</b>は「まだ締められる余り」をおおよそで'
             '（例: 半分くらい）。上限ぎりぎりかどうかが分かる。</p>')

    o.append('<h2>備考　<span>2 回の読みが分解能の 2 目盛り以上違ったら 3 回目を。'
             'S2 の区間の前端・後端もここへ</span></h2>')
    o.append('<table><tr><td class="fill" style="height:28mm"></td></tr></table>')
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
            "<title>SaxSketch 採寸シート（第 6 便 外形の後ろ側）</title>\n"
            f"<style>{ss.CSS}</style></head><body>\n" + body + "\n</body></html>\n")


def main() -> None:
    ap = argparse.ArgumentParser(description="採寸シート第 6 便（外形の後ろ側）を HTML で出す")
    ap.add_argument("--size", choices=ss.SIZES, default="tenor")
    ap.add_argument("--out", default=str(_HERE / "rear_sheet.html"))
    a = ap.parse_args()
    doc = build(a.size, ss.git_rev(a.out))
    Path(a.out).write_text(doc, encoding="utf-8")
    print(f"✓ {a.out}（{len(doc):,} bytes / {doc.count(ss.PAGE_OPEN)} ページ）")


if __name__ == "__main__":
    main()
