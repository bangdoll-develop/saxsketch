# -*- coding: utf-8 -*-
"""基準を取り直すための採寸シート（記入用紙）を印刷用 HTML で出す。

**`survey_sheet.py` とは狙いが別。** あちらは「リードが載るか」を実物で決める紙で、
マウスピース側は最大径と窓の後縁の 2 行しか無い。こちらは**マウスピースそのものを
新しい基準に据えられるかを決める紙**で、測る相手はテナーの Jody Jazz GIANT 6☆。

**なぜ要るか。** テナーのテンプレートは配布 3mf（CC BY-NC-SA）をボア軸基準で実測して
起こしてあり、**物としてのマウスピースは手元に無い**（2026-09-23 に確認）。だから
`inspection_values.MP_TEMPLATE_REF["tenor"]` が `None` なのは未着手ではなく
**確認不能**という状態で、ノギスを当て直す道は永久に無い。NC 条項が生きているので
有償化もできない。決着させる道は 1 つ、**手元の個体を新しい基準に据えること**。

節の並びは作業台の順番でもある:

  R1 外形を 1 点ずつ（ノギス）                      → 1 枚目
  R2 窓から天井の深さ（デプスバー）                 → 2 枚目 ★新規
  R3 窓幅とリード面の外幅（同じ z）                 → 3 枚目
  R4 テーブルの実幅 / R5 届かなかった物 / R6 自由記述 → 4 枚目

**R2 がこの紙の新しいところ。** 窓は貫通した開口なので、テーブル面にデプスバーの
基準パッドを渡して窓へ差し込めば、リードが触る面から天井（バッフル〜チェンバー）
までの深さが読める。`_CAVITY_C` と `baffle_height` に外部の相手が付くのはこれが初めて
（`docs/print-inspection.md` §3 の「バッフル高さ ✕ 内部。届かない」は外れていた）。

**数字は手で写さない**（`cad/inspection/README.md` の規則）。設計値は registry と
`profiles`、判定帯は `inspection_values.bands()`、デプスバーが読む量は
`measure.caliper_ceiling_depth`、z の格子は `survey_sheet` の法則をそのまま import
している。しきい値も法則も 2 か所に置かない。

実行（OCCT が要るので WSL2）。`wsl` は Windows 側の作業ディレクトリを引き継ぐので、
**リポジトリ直下から呼べば出力はそのままここへ落ちる**:

  wsl bash -lc "PYTHONPATH=. ~/mp_design/.venv/bin/python cad/inspection/rebase_sheet.py"
"""
from __future__ import annotations

import argparse
import html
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
from saxsketch.instruments.saxophone.components import measure    # noqa: E402
from saxsketch.instruments.saxophone.components import profiles   # noqa: E402
from saxsketch.instruments.saxophone.components import reed_seat  # noqa: E402

#: 脚注。**規則そのものは `survey_sheet` と同じ**（測る前に読む規則を 2 つ作らない）。
#: 生成元の名前だけ差し替える —— どの紙を刷り直せばよいかが分からなくなるので。
FOOT_MEASURE = ss.FOOT_MEASURE.replace("survey_sheet.py", "rebase_sheet.py")

#: 窓の終端から手前へこれだけ離した所を天井の最奥の測点にする [mm]。
#: 縁に乗るとパッドが座らない（節 B の `Z_MARGIN_REAR` と同じ理由、同じ値）。
CEILING_Z_REAR_MARGIN = ss.Z_MARGIN_REAR

#: デプスバーのパッド長が未記入のときに「揺れ」の列を刷る仮定 [mm]。
#: 記入されたら `inspection_values.CALIPER_PAD_MM` が勝つ（SK-M100 は 1.0）。
ASSUMED_PAD_MM = 4.0

#: 外形を 1 点ずつ測る欄。`(表示名, パラメータ, 帯を引くパラメータ, どこを測るか)`。
#: **帯を引く相手が別のものが 1 つある** —— 「ティップ端→窓の後縁」は測れる量で、
#: `window_length` は窓の開口長（前縁が `tip_rail_width` の面なのでノギスが
#: 当たらない）。`survey_sheet` が先端カーブで `tip_full_width_z` と
#: `tip_curve_depth` を分けているのと同じ立て方。
BULK_ROWS = [
    ("全長", "overall_length", "overall_length",
     "ティップ端面〜シャンク端面"),
    ("最大径", "body_dia", "body_dia",
     "<b>テーブルと平行に挟む。</b>テーブル面から反対側へ当てると小さく出る"
     "（アルトでは 1.98mm の誤報になった。<span class=\"k\">"
     "docs/print-inspection.md</span> §4①）"),
    ("シャンク端面径", "shank_dia", "shank_dia",
     "シャンク端面。ここは真円"),
    ("ボア径", "bore_dia", "bore_dia",
     "内側ジョウ。<b>一致帯がノギス 1 目盛りと同じ</b>なので判定を出さない"),
    ("ビーク高さ", "beak_height", "beak_height", None),          # 下で手順を埋める
    ("ティップ端→窓の後縁", None, "window_length",
     "ティップ端に深さバー。<b>硬いランドマークのある唯一の軸方向量</b> ——"
     "窓の前縁は幅 <span class=\"k\">tip_rail_width</span> の面でノギスが当たらない"),
    ("ボア長", "bore_length", "bore_length",
     "<b>導出値で、実測が 1 つも無い。</b>シャンク端から円筒が終わる段差までを"
     "デプスバーで探る（PHROX では終端が見えず測れなかった）"),
]


def ceiling_z_grid(m: dict) -> list[float]:
    """天井の深さを測る z。**節 R3 の窓の格子 ＋ 窓の終端寄りの 1 点。**

    終端寄りを足すのは、そこが**閉じた区間へ渡す端点**だから ——
    窓の終端より後ろ（テナーで 8.1mm）は中が閉じていてノギスが届かないので、
    「窓終端の天井」と「ボア円」の 2 端点を実測して、あいだは自前の PCHIP で繋ぐ
    （`inspection_values.UNREACHABLE`）。その手前側の端点がこの点。
    """
    zs = list(ss.z_grid(m))
    z_end = profiles.window_end_z(m) - CEILING_Z_REAR_MARGIN
    z_end = round(z_end * 2.0) / 2.0
    if z_end > zs[-1] + 0.5:
        zs.append(z_end)
    return zs


def feeler_rows(m: dict) -> list[tuple[float, float]]:
    """(隙間 [mm], ティップからの距離 [mm])。**`facing_rise` を反転して出す。**

    `inspection_values.FEELERS` の板厚をそのまま使う（しきい値ではなく道具の寸法）。
    ティップ開きより厚い板は入らないので落とす。
    """
    fl = m["facing_length"]
    out = []
    for g in iv.FEELERS:
        if g >= m["tip_opening"]:
            continue
        lo, hi = 0.0, fl
        for _ in range(80):
            mid = 0.5 * (lo + hi)
            if profiles.facing_rise(m, mid) > g:
                lo = mid
            else:
                hi = mid
        out.append((g, 0.5 * (lo + hi)))
    return out


def already(size: str, table: dict, key: str, z: float) -> str:
    """既測があればその値、無ければ空。**再現性も見えるように参照列で刷る。**"""
    v = table.get(size, {}).get(key, {}).get(z)
    return f"{v:.2f}" if v is not None else ""


# ---------------------------------------------------------------- 節

def page_bulk(size: str, label: str, m: dict, specs: dict, comp_targets: dict,
              src: str, mps: int, rev: str, ids: dict[str, str]) -> str:
    o = [ss.head(label, src, rev, "① 個体の同定 / 外形を 1 点ずつ")]

    ref = iv.MP_TEMPLATE_REF.get(size)
    if ref is None:
        why = ('<b>このサイズの基準は物として存在しない。</b>テンプレートは配布 3mf '
               '（CC BY-NC-SA）を実測して起こしたもので、ノギスを当て直す道は'
               '永久に無い ——「まだ測っていない」ではなく<b>測れない</b>。'
               'だから決着させる道は<b>手元の個体を新しい基準に据えること</b>1 つで、'
               'この紙はそれを決めるためのもの。NC 条項が生きているので、'
               'ここが済むまで有償化はできない。')
    else:
        why = (f'このサイズの基準は <b>{ss.esc(ids.get(ref, ref))}</b> で、'
               '物があるのでノギスを当て直せる（「モデル − 実物」を法則の誤差として'
               '読んでよいのは基準個体と比べたときだけ）。')
    o.append('<p class="claim"><b>なぜ測るか</b>　' + why + '</p>')

    # ---- 0 個体の同定
    o.append('<h2>0　個体の同定と道具　<span>先に埋める。'
             '<b>どのノギスで測ったかも記録に要る</b></span></h2>')
    o.append('<table><colgroup><col style="width:17mm"><col style="width:26%">'
             '<col><col><col style="width:20mm"><col style="width:24mm">'
             '</colgroup>'
             '<tr><th>マウスピース</th><th>銘柄</th><th>刻印/開き</th>'
             '<th>材質</th><th>基準にするか</th><th>入手/備考</th></tr>')
    keys = list(ids)
    for i in range(1, mps + 1):
        pre = ss.esc(ids[keys[i - 1]]) if i - 1 < len(keys) else ""
        o.append(f'<tr><th class="fill">#{i}</th>'
                 f'<td class="fill">{pre}</td>{ss.cells(4)}</tr>')
    o.append('</table>')
    o.append('<table style="margin-top:1mm"><colgroup><col style="width:17mm">'
             '<col><col style="width:36%"></colgroup>'
             '<tr><th>ノギス</th><th>型・分解能 [mm]</th>'
             '<th><b>デプスバーの基準パッドの軸方向長さ</b> [mm]</th></tr>'
             f'<tr><th class="fill">—</th>{ss.cells(2)}</tr>')
    o.append('</table>')
    o.append('<p class="note"><b>パッドの長さは「ノギスの寸法」で、個体の寸法ではない。</b>'
             '節 R2 の補正の入力がこれ 1 つなので、<b>ここが空だと天井から'
             'バッフル高さを決められない</b> —— フェイシングは凸なのでパッドは'
             'ティップ側の縁で当たって傾き、読みは <span class="k">z − パッド/2</span> '
             'の面からの深さになる。主尺の端の平らな部分を軸方向に測る。</p>')

    # ---- R1 外形
    o.append('<h2>R1　外形を 1 点ずつ　<span>欄名は採寸フォームと同じ'
             '（そのまま移せる）。<b>※ はフォームに無い欄</b>で台帳どまり。'
             '帯は刻み由来 ——'
             '<b>0.1mm 未満の差を「差がある」と言わない</b></span></h2>')
    o.append('<table class="tall"><colgroup><col style="width:33mm">'
             '<col><col style="width:14mm"><col style="width:22mm">'
             + '<col style="width:20mm">' * mps + '</colgroup>')
    o.append('<tr><th>欄</th><th>どこを測るか</th><th class="num">設計値</th>'
             '<th class="num">一致/軽微</th>'
             + "".join(f'<th class="num">#{i}</th>' for i in range(1, mps + 1))
             + '</tr>')

    form_keys = {p["key"] for p in comp_targets["params"]}
    z_bite = 0.25 * m["overall_length"]
    beak_how = (f'テーブル平面 → ビーク稜線を <b>z={z_bite:.1f}mm</b> で'
                f'（＝0.25×全長。<span class="k">facing_length</span> '
                f'{m["facing_length"]:.1f} との差 '
                f'{abs(z_bite - m["facing_length"]):.2f}mm なので'
                'テーブル平坦部の始まりが landmark に使える）。'
                'ノギスをその値でロックしてティップ端に突き当て、可動ジョウの内側面に'
                'マスキングテープの縁を合わせてから測り直す'
                '（<span class="k">docs/print-inspection.md</span> §5.1）')

    for name, key, band_key, how in BULK_ROWS:
        sp = specs.get(band_key)
        if sp is None:
            continue
        ok, minor = iv.bands(sp)
        if key is None:                       # ティップ端→窓の後縁（仮想欄）
            design = profiles.window_end_z(m)
            keyname = "（＝ tip_rail_width ＋ window_length）"
        else:
            design = m[key]
            # **採寸フォームに無い欄は印を付ける。** 見出しが「そのまま移せる」と
            # 言っているので、移せない欄が混ざっていると移し先を探して止まる。
            mark = "" if key in form_keys else " ※"
            keyname = f'<span class="k">{key}</span>{mark}'
        note = beak_how if how is None else how
        verdict = ("—" if band_key in iv.NO_VERDICT
                   else f"±{ok:.2f} / ±{minor:.2f}")
        o.append(f'<tr><th>{name}<br>{keyname}</th>'
                 f'<td class="note">{note}</td>'
                 f'<td class="num">{design:.2f}</td>'
                 f'<td class="num">{verdict}</td>'
                 + ss.cells(mps) + '</tr>')
    o.append('</table>')
    o.append('<p class="note"><b>軸方向の基準が 2 つある。</b>'
             '<span class="k">facing_length</span>・'
             '<span class="k">window_length</span> は<b>ティップから</b>、'
             '<span class="k">bore_length</span>・'
             '<span class="k">cork_depth</span> は<b>シャンク端から</b>'
             '（§4③）。ビーク稜線は凸なので x 方向は自己中心化する（最大を読む）。'
             '<br><b>※ の 2 行は採寸フォームに欄が無い</b> —— '
             '<span class="k">inspection_values.MP_BULK</span> に台帳として入れる。'
             '</p>')
    o.append(FOOT_MEASURE)
    o.append('</section>')
    return "\n".join(o)


def page_ceiling(label: str, m: dict, src: str, mps: int, rev: str) -> str:
    """2 枚目: 窓から天井の深さ。**この紙の新しいところ。**"""
    o = [ss.head(label, src, rev, "② 窓から天井の深さ（デプスバー）")]
    zs = ceiling_z_grid(m)
    fl = m["facing_length"]
    z_we = profiles.window_end_z(m)
    z_open = profiles.window_open_z(m)
    zb = profiles.bore_start_z(m)
    # パッドの長さは記入されたノギスの値。未記入なら仮定 ——
    # 紙の上でどちらかが分かるように見出しに出す。
    pad = iv.CALIPER_PAD_MM or ASSUMED_PAD_MM
    pad_note = f"{pad:g}mm" + ("" if iv.CALIPER_PAD_MM else " 仮定")
    # バッフルの感度域は**逆算器が実際に使う z**（`measure.BAFFLE_FIT_FRACS`）。
    # 紙のほうで目分量の帯を作らない。
    fr = measure.BAFFLE_FIT_FRACS
    z_lo = z_open + min(fr) * (z_we - z_open)
    z_hi = z_open + max(fr) * (z_we - z_open)

    # 表の出所はテンプレートが選んでいる表で決まる（テナーは 2026-12-20 から Jody）。
    prof = profiles.cavity_profile(m)
    if m.get("cavity_profile", profiles.LEGACY_PROFILE) == profiles.LEGACY_PROFILE:
        origin = ('配布 3mf のメッシュから起こしたもので、'
                  '<b>いままで外部の相手が 1 つも無かった</b>'
                  '（<span class="k">docs/print-inspection.md</span> §3 の'
                  '「バッフル高さ ✕ 内部。届かない」は外れ）。')
    else:
        origin = (f'<b>{html.escape(prof.label)}</b> の実測から解いたもの'
                  '（<span class="k">cad/inspection/jody_profile.py</span>）で、'
                  'ここを測り直すと<b>再現の確かめ</b>になる。')
    o.append('<p class="claim"><b>なぜ測るか</b>　'
             '窓は貫通した開口なので、<b>テーブル面にデプスバーの基準パッドを渡して'
             '窓へ差し込めば、リードが触る面から天井までの深さが読める</b>。'
             '内部空洞の天井の表（<span class="k">profiles.cavity_profile(p).c</span>）と'
             f'<span class="k">baffle_height</span> {m["baffle_height"]:.2f} は'
             + origin + '</p>')

    o.append(f'<h2>R2　天井の深さ　<span>z はティップ端から。'
             f'<b>フェイシングの上（z &lt; {fl:.1f}）はパッド補正が要る区間</b>、'
             f'z ≥ {fl:.1f} は平坦なのでパッドが素直に座る</span></h2>')
    o.append('<table class="tall"><colgroup><col style="width:11mm">'
             '<col style="width:18mm"><col style="width:17mm">'
             '<col style="width:24mm">' + '<col>' * mps + '</colgroup>')
    o.append('<tr><th rowspan="2" class="num">z<br>[mm]</th>'
             '<th colspan="3">モデルの予測</th>'
             f'<th colspan="{mps}">実測 天井の深さ（デプスバー）</th></tr>'
             '<tr><th class="num">深さ</th>'
             f'<th class="num">パッドの<br>揺れ（{pad_note}）</th>'
             '<th class="num">区間</th>'
             + "".join(f'<th class="num">MP#{i}</th>' for i in range(1, mps + 1))
             + '</tr>')
    with profiles.params_scope(m):
        for z in zs:
            depth = measure.caliper_ceiling_depth(m, z)
            # パッドの揺れ。**曲率だけ**を数える ——
            # テーブル平面は傾いているが平面なのでパッドは密着し、揺れない。
            # 揺らすのはフェイシングの曲がりで、z >= facing_length では 0 になる。
            lift = (profiles.facing_rise(m, max(z - 0.5 * pad, 0.0))
                    - profiles.facing_rise(m, z))
            if z >= fl:
                band = "平坦"
            elif z_lo <= z <= z_hi:
                band = "<b>バッフル感度域</b>"
            else:
                band = "フェイシング上"
            o.append(f'<tr><th class="num fill">{z:.1f}</th>'
                     f'<td class="num">{depth:.2f}</td>'
                     f'<td class="num">{lift:+.2f}</td>'
                     f'<td class="note">{band}</td>'
                     + ss.cells(mps) + '</tr>')
    o.append('</table>')
    o.append('<p class="note"><b>当て方</b>　リードを外し、パッドをテーブル面'
             '（窓の両側のサイドレール）に渡して、デプスバーを窓から入れて'
             '天井の最も高い所まで。<b>x は中央</b> —— 天井には横アーチ（サグ）が'
             'あるので、中央から外すと浅く出る。'
             '<br><b>「パッドの揺れ」はパッド長 4mm での目安で、曲率ぶんだけ</b>'
             ' —— テーブル平面は傾いているが平面なのでパッドは密着し、揺れない'
             '（だから平坦の行は 0）。補正は実測したパッド長で '
             '<span class="k">measure.baffle_from_caliper_depth</span> が入れる。'
             '<b>感度域の行で揺れが最も大きい</b> —— '
             f'z={z_lo:.0f}〜{z_hi:.0f} が <span class="k">baffle_height</span> が'
             '天井を動かす区間で、そこがちょうどフェイシングの上にある。'
             '<b>平坦の行は基準が素直なので、そこで読んだ天井が対照になる。</b></p>')

    o.append('<h2>R2b　閉じた区間へ渡す端点　<span>'
             f'窓の終端 {z_we:.1f} 〜 ボアの始まり {zb:.1f}'
             f'（<b>{zb - z_we:.1f}mm</b>）は中が閉じていてノギスが届かない'
             '</span></h2>')
    o.append('<table class="tall"><colgroup><col style="width:44mm"><col>'
             '<col style="width:17mm">' + '<col style="width:20mm">' * mps
             + '</colgroup>')
    o.append('<tr><th>端点</th><th>どこを測るか</th><th class="num">モデル</th>'
             + "".join(f'<th class="num">#{i}</th>' for i in range(1, mps + 1))
             + '</tr>')
    with profiles.params_scope(m):
        z_last = zs[-1]
        ends = [
            (f"窓終端寄りの天井（z={z_last:.1f}）",
             "上の表の最後の行と同じ。<b>ここが手前側の端点</b>",
             measure.caliper_ceiling_depth(m, z_last)),
            ("ボア径（奥側の端点）",
             "シャンク端から内側ジョウ。R1 と同じ量を<b>端点として</b>もう一度",
             m["bore_dia"]),
        ]
    for name, how, val in ends:
        o.append(f'<tr><th class="fill">{name}</th><td class="note">{how}</td>'
                 f'<td class="num">{val:.2f}</td>' + ss.cells(mps) + '</tr>')
    o.append('</table>')
    o.append('<p class="note"><b>この 2 端点が実測で埋まれば、あいだは SaxSketch 自身の'
             'PCHIP で繋げる</b> —— 表が配布 3mf の写しではなく、こちらの構成物になる。'
             f'音響に効くのは {zb - z_we:.1f}mm ぶんなので、繋いだあと掃引で'
             '動く量を測って記録する。</p>')
    o.append(FOOT_MEASURE)
    o.append('</section>')
    return "\n".join(o)


def page_widths(size: str, label: str, m: dict, src: str, mps: int,
                rev: str, ids: dict[str, str]) -> str:
    """3 枚目: 窓幅とリード面の外幅。**一様なずれか形かを分ける。**"""
    o = [ss.head(label, src, rev, "③ 窓幅とリード面の外幅（同じ z で）")]
    zs = ss.z_grid(m)
    keys = list(ids)

    o.append('<p class="claim"><b>なぜ測るか</b>　'
             'モデルと実物の窓幅の差が<b>一様なずれなら '
             '<span class="k">side_rail_width</span> 1 本で吸える</b>が、'
             '<b>形の誤りなら窓の形の表 <span class="k">_CAVITY_W</span></b> の話に'
             'なる。この表は σ で正規化した 1 つを 3 サイズが共有しているので、'
             '形だった場合は「表をサイズごとに分けるか」も同時に決まる。'
             '<b>そして窓幅だけでは「レールが太い」と「空洞が狭い」を分けられない</b>'
             ' —— リード面の外幅を同じ z で測れば、レールの実幅 ＝'
             '（外幅 − 窓幅）/ 2 が決まる。</p>')

    o.append('<h2>R3a　窓の実開口の幅（内側ジョウ）　<span>'
             '<b>4 点では符号が変わって決まらなかった</b>ので 9〜10 点。'
             '既測の列は 2026-09-23 のもので、<b>再現性の確かめにもなる</b>'
             '</span></h2>')
    o.append('<table class="tall"><colgroup><col style="width:11mm">'
             '<col style="width:17mm">'
             + ('<col style="width:16mm">' + '<col>') * mps + '</colgroup>')
    o.append('<tr><th rowspan="2" class="num">z<br>[mm]</th>'
             '<th rowspan="2" class="num">モデル</th>'
             + "".join(f'<th colspan="2">MP#{i}　'
                       f'{ss.esc(ids[keys[i - 1]]) if i - 1 < len(keys) else ""}</th>'
                       for i in range(1, mps + 1))
             + '</tr><tr>'
             + '<th class="num">既測 09-23</th><th class="num">実測</th>' * mps
             + '</tr>')
    with profiles.params_scope(m):
        for z in zs:
            ow = 2.0 * profiles.window_open_half_width(m, z)
            row = [f'<tr><th class="num fill">{z:.0f}</th>'
                   f'<td class="num">{ow:.2f}</td>']
            for i in range(1, mps + 1):
                k = keys[i - 1] if i - 1 < len(keys) else ""
                row.append('<td class="num">'
                           + already(size, iv.WINDOW_WIDTH_AT_Z, k, float(z))
                           + '</td>' + ss.cells(1))
            o.append("".join(row) + '</tr>')
    o.append('</table>')

    o.append('<h2>R3b　リード面の外幅（外側ジョウ）　<span>'
             '<b>外側ジョウをリードが載る面に沿わせて</b>、その z で面の端から端。'
             'z=1〜3 はティップの輪郭そのもの</span></h2>')
    o.append('<table class="tall"><colgroup><col style="width:11mm">'
             '<col style="width:17mm"><col style="width:17mm">'
             '<col style="width:19mm">' + '<col>' * mps + '</colgroup>')
    o.append('<tr><th rowspan="2" class="num">z<br>[mm]</th>'
             '<th colspan="3">モデルの予測</th>'
             f'<th colspan="{mps}">実測 外幅（外側ジョウ）</th></tr>'
             '<tr><th class="num">外幅</th><th class="num">窓幅</th>'
             '<th class="num">レール/片側</th>'
             + "".join(f'<th class="num">MP#{i}</th>' for i in range(1, mps + 1))
             + '</tr>')
    extra = set(ss.window_extra_z(m))
    rail = {}
    with profiles.params_scope(m):
        for z in ss.FACE_Z:
            face = profiles.reed_chord(m, z)
            ow = 2.0 * profiles.window_open_half_width(m, z)
            rail[z] = 0.5 * (face - ow)
            o.append(f'<tr><th class="num fill">{z:.0f}</th>'
                     f'<td class="num">{face:.2f}</td>'
                     f'<td class="num">{ow:.2f}</td>'
                     f'<td class="num">{rail[z]:.2f}</td>'
                     + ss.cells(mps) + '</tr>')
    o.append('</table>')
    o.append('<p class="note">窓幅の欄は R3a にある'
             + (f'（R3a に無い z は {", ".join(f"{z:.0f}" for z in sorted(extra))}'
                ' なので、その行だけ R3a の表に足して測る）' if extra else '')
             + '。<b>レールの実幅はモデルの '
             '<span class="k">side_rail_width</span> とは別の量</b> —— '
             'あちらは窓の形の表に効く「つまみ」で、実幅は z で変わる'
             f'（モデルは z=5 で {rail.get(5.0, float("nan")):.2f}、'
             f'z=20 で {rail.get(20.0, float("nan")):.2f}。'
             f'つまみは {m["side_rail_width"]:.2f}）。</p>')
    o.append(ss.FOOT_COMPARE)
    o.append('</section>')
    return "\n".join(o)


def page_table(size: str, label: str, m: dict, src: str, mps: int,
               rev: str) -> str:
    """4 枚目: テーブルの実幅 ＋ 届かなかった物の宣言。"""
    o = [ss.head(label, src, rev, "④ テーブルの実幅 / 届かなかった物")]

    # ---- R4 テーブルの実幅（survey_sheet の節 C と同じ法則・同じ区間）
    zs = ss.table_z_grid(m)
    seat_end = reed_seat.default_seat_end(m)
    # **見出しの主張は正本から引く**（刷った日に正しくても、測った日に嘘になる）。
    tw = iv.TABLE_WIDTH_AT_Z.get(size) or {}
    if not tw:
        claim = 'このサイズは実測が 1 つも無い区間。'
    elif iv.MP_TEMPLATE_REF.get(size) in tw:
        claim = '基準個体で実測済み。'
    else:
        names = "・".join(iv.MP_SURVEY[size].get(k, k).split("（")[0] for k in tw)
        claim = f'実測は {ss.esc(names)} だけで、基準個体ではない。'
    o.append('<h2>R4　テーブルの実幅（リガチャーが締める区間）　<span>'
             f'<b>{claim}</b>区間は窓の終端 '
             f'{profiles.window_end_z(m):.1f} 〜 座の後端 {seat_end:.1f}mm'
             '</span></h2>')
    o.append('<table class="tall"><colgroup><col style="width:11mm">'
             '<col style="width:17mm">' + '<col>' * mps + '</colgroup>')
    o.append('<tr><th class="num">z<br>[mm]</th><th class="num">モデル</th>'
             + "".join(f'<th class="num">MP#{i}</th>' for i in range(1, mps + 1))
             + '</tr>')
    with profiles.params_scope(m):
        for z in zs:
            o.append(f'<tr><th class="num fill">{z:.1f}</th>'
                     f'<td class="num">{profiles.reed_chord(m, z):.2f}</td>'
                     + ss.cells(mps) + '</tr>')
    o.append('</table>')
    o.append('<p class="note"><b>' + ss.TABLE_HOWTO + '</b>　'
             'ここが埋まるまで「リガチャーが締める区間で縁がテーブルの外へ出る」は'
             '<b>モデルの主張のまま</b>（実物のリード幅を測ったのは z≤30 まで、'
             '光にかざす試験が見ているのは窓の区間だけ）。</p>')

    # ---- R5 届かなかった物
    rows = feeler_rows(m)
    o.append('<h2>R5　届かなかった物　<span>'
             '<b>「未測」とは別の状態。</b>空欄と未測が違うのと同じ理由で、'
             '<b>何があれば測れるか</b>まで書く</span></h2>')
    o.append('<table><colgroup><col style="width:34mm"><col>'
             '<col style="width:14mm"><col style="width:18mm">'
             '<col style="width:18mm"></colgroup>')
    o.append('<tr><th>量</th><th>何があれば測れるか</th><th class="num">モデル</th>'
             '<th class="num">申告</th><th class="num">実測</th></tr>')
    unreach = [("ティップ開き", "tip_opening", m["tip_opening"]),
               ("フェイシング長", "facing_length", m["facing_length"]),
               ("フェイシングカーブ", "facing_curve", None),
               ("ボア長", "bore_length", m["bore_length"]),
               ("窓の終端より後ろの天井", "cavity_roof_beyond_window", None)]
    for name, key, val in unreach:
        o.append(f'<tr><th class="fill">{name}<br>'
                 f'<span class="k">{key}</span></th>'
                 f'<td class="note">{ss.esc(iv.UNREACHABLE[key])}</td>'
                 f'<td class="num">{"" if val is None else f"{val:.2f}"}</td>'
                 + ss.cells(2) + '</tr>')
    o.append('</table>')
    o.append('<p class="note"><b>「申告」と「実測」を別の列にしてある。</b>'
             'メーカーのフェイシングチャートや刻印は<b>測定ではない</b> ——'
             '過去に挿し込み量の目視の申告「3mm くらい」を測定として扱い、'
             '8 か所に見出しを立てたことがある（実測は 6.0mm ＝ 2 倍）。'
             '同じ表の実測列には入れない。</p>')

    o.append('<h2>R5b　フェイシングカーブ（隙間ゲージが入ったら）　<span>'
             'ガラス平面をテーブルに当て、ティップ側から板を差して'
             '<b>止まった位置をティップから測る</b>。'
             '<b>この紙のまま測れるように刷っておく</b></span></h2>')
    o.append('<table><colgroup><col style="width:18mm">'
             '<col style="width:24mm"><col></colgroup>')
    o.append('<tr><th class="num">隙間 [mm]</th>'
             '<th class="num">モデル: ティップから [mm]</th>'
             '<th class="num">実測</th></tr>')
    for g, d in rows:
        o.append(f'<tr><th class="num">{g:.2f}</th>'
                 f'<td class="num">{d:.2f}</td>{ss.cells(1)}</tr>')
    o.append(f'<tr><th class="num">{m["tip_opening"]:.2f}</th>'
             '<td class="num">0.00（＝ティップ開き）</td>'
             f'{ss.cells(1)}</tr>')
    o.append('</table>')

    o.append('<h2>R6　そのほか気づいたこと　<span>欄が無いものを書く</span></h2>')
    o.append('<div class="memo">' + '<div></div>' * 6 + '</div>')
    o.append(ss.FOOT_COMPARE)
    o.append('</section>')
    return "\n".join(o)


def build(sizes, project: str | None, mps: int, rev: str) -> str:
    inst = get_registry().get("saxophone")
    pages = []
    for size in sizes:
        m, _reed, src = ss.load_params(project, size)
        label = inst.templates[size].get("label", size)
        comp = inst.make_component("mouthpiece", size)
        specs = {s.key: s for s in comp.param_specs()}
        ids = dict(iv.MP_SURVEY.get(size, {}))
        pages.append(page_bulk(size, label, m, specs, comp.survey_targets(),
                               src, mps, rev, ids))
        pages.append(page_ceiling(label, m, src, mps, rev))
        pages.append(page_widths(size, label, m, src, mps, rev, ids))
        pages.append(page_table(size, label, m, src, mps, rev))
    return ('<!doctype html>\n<html lang="ja"><head><meta charset="utf-8">\n'
            "<title>SaxSketch 採寸シート（基準の取り直し）</title>\n"
            f"<style>{ss.CSS}</style></head><body>\n"
            + "\n".join(pages) + "\n</body></html>\n")


def main() -> None:
    ap = argparse.ArgumentParser(
        description="基準を取り直すための採寸シートを HTML で出す")
    ap.add_argument("--size", choices=ss.SIZES, action="append",
                    help="既定はテナーだけ（基準に物が無いのはこのサイズ）")
    ap.add_argument("--project", help=".wproj（既定はテンプレート素）")
    ap.add_argument("--mps", type=int, default=2, help="マウスピースの記入列数")
    ap.add_argument("--out", default=str(_HERE / "rebase_sheet.html"))
    a = ap.parse_args()

    sizes = a.size or ["tenor"]
    doc = build(sizes, a.project, a.mps, ss.git_rev(a.out))
    Path(a.out).write_text(doc, encoding="utf-8")
    print(f"✓ {a.out}（{len(doc):,} bytes / "
          f"{doc.count(ss.PAGE_OPEN)} ページ・{len(sizes)} サイズ"
          f"・MP {a.mps} 本）")


if __name__ == "__main__":
    main()
