# -*- coding: utf-8 -*-
"""テナーの空洞の表を Jody Jazz GIANT 6☆ の実測から起こす（便 3b、2026-12-20）。

**入力は `inspection_values.py` だけ。** 窓幅・天井の深さ・外形の実測を読み、
`profiles.CavityProfile` の表（W・C・D）と、その表と組で決まるテンプレート値を
解いて書き出す。数字は手で写さない（`cad/inspection/README.md` の規則）。
2026-12-26 に**外形の後ろ側**（シャンク長・肩の比・肩の張り）も第 6 便の実測
（`REAR_READS`）から解くようにした（`solve_rear`）。

    出力 1: saxsketch/instruments/saxophone/cavity_profiles/jody.json
    出力 2: saxsketch/instruments/saxophone/templates/tenor.json の mouthpiece の一部

**解き方は「モデルの関数そのものを逆に解く」。** 窓幅は `window_open_half_width`、
天井は `cavity_roof_y` を二分法で合わせる（`measure._baffle_from_ceiling` と同じ型）。
近似式を別に書くと、法則が 2 か所に置かれる。

**測れていない所は自前で決めた。** 実測が拘束しない量は下の `DESIGN` に集め、
1 つずつ理由を書く。配布 3mf の表（`profiles._CAVITY_W/_C/_D`）は**読まない**。
ただし断面の族（`_SECTION_NX/NY`・`_TOP_ARCH`）と外形の表はまだ 3mf 由来で、
窓幅を W に読み替えるときにその族を通る（`cad/windycity/ATTRIBUTION.md` の棚卸し）。

実行（OCCT は要らないが、他の紙と同じく WSL2 の venv で）:

  wsl bash -lc "PYTHONPATH=. ~/mp_design/.venv/bin/python cad/inspection/jody_profile.py"
  wsl bash -lc "PYTHONPATH=. ~/mp_design/.venv/bin/python cad/inspection/jody_profile.py --write"

`--write` なしは解いて残差を出すだけ。
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_ROOT = _HERE.parent.parent
sys.path.insert(0, str(_ROOT))
sys.path.insert(0, str(_HERE))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import inspection_values as iv                                   # noqa: E402
from saxsketch.core.registry import get_registry                 # noqa: E402
from saxsketch.instruments.saxophone.components import profiles as pf  # noqa: E402

SIZE, MP, KEY = "tenor", "jody", "jody"
OUT_JSON = _ROOT / "saxsketch/instruments/saxophone/cavity_profiles" / f"{KEY}.json"
OUT_TEMPLATE = _ROOT / f"saxsketch/instruments/saxophone/templates/{SIZE}.json"

#: 実測が拘束しないので自前で決めた量。**値を変えたら `--write` で引き直す。**
DESIGN = {
    # 窓の後縁（床側）からボアまでの閉じた区間 [mm]。Jody はボア長をビーク側の壁で
    # 測った（2026-12-19 ユーザー回答）ので、床側のボアがどこから始まるかは測れて
    # いない。窓の後縁 z=40 でテーブル平面はボアの下端より 2.4mm 低く、その分は
    # どこかで上がるしかない。天井の段（z=38→40 の 2mm）と同じ長さにした。
    "transition_mm": 2.0,
    # 天井の段の幅 [mm]。z=38 は「なめらかな面の端」（読み 14.0）、z=40 はボアの壁
    # （読み 19.2）で、その間は測っていない。ボア長 64.2 は段の位置を 37.8 と言う
    # （38 と 0.2mm 差 ＝ z の位置決めの精度の内）。段を 38 から 1mm で立てる。
    # z=39 を測れば決まる（`docs/print-inspection.md` §5.4）。
    "step_mm": 1.0,
    # 窓の区間の床の落とし込み D（ボア半径比）。窓の区間では断面のリード面より
    # 下はフェイシングカットで消えるので、D が効くのは**窓幅と、断面の上半分の
    # 丸み**だけ。窓幅は W が吸収するので、D は断面の族の取り方の約束になる。
    # 1/10 にした（ティップのくさびを保つ下限の目安。窓の終端の手前だけ z=38 の
    # 窓幅に合わせて解く）。
    "d_window": 0.10,
    # 窓幅を W に読み替える最後の実測点。ここから後ろ（z=38・窓の後縁・ボア）の W は
    # 測れていないので、ここの W からボアの半径まで z について直線で開く。
    "w_last_measured_z": 30.0,
}

#: ステップ型の棚の長さは型の下限（`profiles._PLATEAU_RANGE["step"]` の下端）に置く。
#: Jody の天井は z=3 から上がっていて、棚が無い。棚の区間はティップの天井が
#: バッフルの天井へ移る区間（`_TIP_ROOF_SPAN`）に重なるので、そこで z=3 を合わせる。
FLAT = pf._PLATEAU_RANGE["step"][0]

LABEL = "基準 B（2026-12 実測）"
SOURCE = ("手元の 1 本（Stealth Metal、2026-12-19 受領）をノギス SK-M100 で実測。"
          "窓幅 9 点・天井の深さ 10 点・外形 7 点・外形の後ろ側 4 点から "
          "cad/inspection/jody_profile.py "
          "が解いた。測れない区間は同ファイルの DESIGN")


# ------------------------------------------------------------------ 入力

def measured() -> dict:
    """実測の 1 本分（`inspection_values.py` から。写さない）。"""
    return {
        "bulk": iv.MP_BULK[SIZE][MP],
        "ceiling": iv.CEILING_DEPTH_AT_Z[SIZE][MP],
        "window": iv.WINDOW_WIDTH_REBASE[SIZE][MP],
        "face": iv.FACE_WIDTH_AT_Z[SIZE][MP],
        "pad": iv.CALIPER_PAD_MM,
        "resolution": iv.CALIPER_RESOLUTION_MM,
        "rear": {k: iv.rear_mean(SIZE, MP, k) for k in iv.REAR_READS[SIZE][MP]},
        "probe": iv.SHOULDER_PROBE_FROM_SHANK_MM,
    }


def window_rear_z(m: dict) -> float:
    """窓の後縁（クラウン）。ティップ端からの実測そのもの。"""
    return m["bulk"]["tip_to_window_rear"]


def base_params(m: dict) -> dict:
    """テンプレートに実測の外形を当てた設計値。表と組で決まる値は後で解く。

    **ボア長はテンプレートに実測値を入れない。** 実測 64.2 はビーク側の壁にある
    段までの長さで、モデルの `bore_length` は床側のボアの始まりまで（窓の後縁＋
    閉じた区間）。2 つは別の量で、差がそのまま天井の段の位置になる。
    """
    inst = get_registry().get("saxophone")
    p = dict(inst.templates[SIZE]["mouthpiece"])
    b = m["bulk"]
    for k in ("overall_length", "body_dia", "shank_dia", "bore_dia", "beak_height"):
        p[k] = b[k]
    z_we = window_rear_z(m)
    p["chamber_to_bore_mm"] = DESIGN["transition_mm"]
    p["bore_length"] = p["overall_length"] - (z_we + DESIGN["transition_mm"])
    p["window_length"] = z_we - pf.window_front_z(p)
    p["side_rail_width"] = rail_width(m)
    p["cavity_profile"] = KEY
    p["baffle_type"] = "step"
    p["baffle_plateau"] = FLAT
    p["baffle_step_rise"] = 0.0
    return solve_rear(p, m)


def solve_rear(p: dict, m: dict) -> dict:
    """外形の後ろ側（シャンク長・肩の比・肩の張り）を第 6 便の実測から解く。

    最大径の位置（シャンク端から）が踵 `heel_z` を決め、シャンク長と肩の比は
    踵を保って連動する（外形ハンドルと同じ縛り）。残る 2 つ ——シャンク長と
    肩の張り—— を「シャンク端から probe の外径」と「テーブル終端」の 2 つの読みで
    解く。**肩の形には照合が残らない**（未知数 2 つを数字 2 つで解く）。照合として
    残るのは最大径のテーブル面→背（踵の位置とテーブル平面を見る量）だけ。

    丸めは主キーだけ: シャンク長をスライダの刻みに丸め、肩の張りをテーブル終端で
    解き直してから丸める。肩の比は従属なので丸めない（丸めると踵が動く）。
    テーブル平面はティップで決まり踵に依らない（`table_plane_y`）ので、ここを
    空洞の表より先に解いてよい。
    """
    r = m["rear"]
    length = p["overall_length"]
    heel = length - r["max_dia_from_shank"]
    z_probe = length - m["probe"]
    specs = {s.key: s for s in get_registry().get("saxophone")
             .make_component("mouthpiece", SIZE).param_specs()}
    k_lo, k_hi = pf.shoulder_fullness_limits()

    def shape(sl: float, k: float) -> dict:
        return dict(p, shank_length=sl, shoulder_ratio=(length - sl) / heel - 1.0,
                    shoulder_fullness=k)

    def k_for(sl: float) -> float:
        k = bisect(lambda k: pf.table_cut_end_z(shape(sl, k)), k_lo, k_hi,
                   r["table_end"], n=60)
        if k is None:
            raise SystemExit(f"肩の張りの可動域でテーブル終端 {r['table_end']} に届かない"
                             f"（シャンク長 {sl:.3f}）")
        return k

    def sl_for(k: float) -> float:
        sl = bisect(lambda sl: 2.0 * pf.outer_radius(shape(sl, k), z_probe),
                    0.0, m["probe"], r["dia_at_15_from_shank"], n=60)
        if sl is None:
            raise SystemExit(f"シャンク端から {m['probe']} の外径 "
                             f"{r['dia_at_15_from_shank']} に届くシャンク長が無い")
        return sl

    sl = m["probe"]
    for _ in range(50):
        sl_new = sl_for(k_for(sl))
        if abs(sl_new - sl) < 1e-9:
            break
        sl = sl_new
    step_sl = specs["shank_length"].step
    step_k = specs["shoulder_fullness"].step
    sl = round(round(sl / step_sl) * step_sl, 6)
    k = round(round(k_for(sl) / step_k) * step_k, 6)
    q = shape(sl, k)
    q["shoulder_ratio"] = round(q["shoulder_ratio"], 6)
    return q


def rail_width(m: dict) -> float:
    """サイドレールの実幅 ＝ (外幅 − 窓幅)/2 を、両方を測った z で平均した値。

    z=3/5/10/20 で 1.05/1.05/1.075/1.05 —— 分解能の内で一定。平均は 1.056 だが、
    分解能より細かい桁は持っていないので分解能の格子へ丸める。
    """
    both = sorted(set(m["face"]) & set(m["window"]))
    vals = [(m["face"][z] - m["window"][z]) / 2.0 for z in both]
    res = m["resolution"]
    return round(round(sum(vals) / len(vals) / res) * res, 6)


# ------------------------------------------------------------------ 評価

def install(prof: pf.CavityProfile) -> None:
    pf.PROFILES[KEY] = prof


def make_profile(p: dict, w: list, c: list, d: list) -> pf.CavityProfile:
    zb = pf.bore_start_z(p)
    d_zero = pf.window_end_z(p) / zb
    return pf.CavityProfile(
        label=LABEL, source=SOURCE, w=w, c=c, d=d, d_zero=d_zero, flat=FLAT,
        rail_ref=p["side_rail_width"],
        # レール幅の差は窓の区間で丸ごと W に効き、閉じた区間でボアへ向けて消える。
        rail_weight=[(0.0, 1.0), (d_zero, 1.0), (1.0, 0.0)])


def roof_at(p: dict, z: float) -> float:
    q = dict(p)
    with pf.params_scope(q):
        return pf.cavity_roof_y(q, z)


def window_half_at(p: dict, z: float) -> float:
    q = dict(p)
    with pf.params_scope(q):
        return pf.window_open_half_width(q, z)


def bisect(f, lo: float, hi: float, target: float, n: int = 36) -> float | None:
    """f が [lo, hi] で単調増加として f(x) = target を解く。届かなければ None。"""
    flo, fhi = f(lo), f(hi)
    if not (min(flo, fhi) <= target <= max(flo, fhi)):
        return None
    inc = fhi >= flo
    for _ in range(n):
        mid = 0.5 * (lo + hi)
        if (f(mid) < target) == inc:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


# ------------------------------------------------------------------ 天井

def roof_targets(p: dict, m: dict) -> dict[float, float]:
    """デプスバーの読みを天井の絶対高さ（ボア軸基準）へ直す。

    `measure.baffle_from_caliper_depth` と同じ換算 —— パッドはティップ側の縁で
    当たるので、読みは `z − pad/2` のリード面からの深さ。窓の後縁（z=40）の読みは
    ボアの壁なので天井には使わず、`check()` でボアの上端と突き合わせる。
    """
    pad = m["pad"]
    z_we = window_rear_z(m)
    return {z: r + pf.cut_top_y(p, max(z - 0.5 * pad, 0.0))
            for z, r in m["ceiling"].items() if z < z_we}


def solve_roof(p: dict, m: dict, w: list, d: list) -> tuple[dict, list]:
    """`baffle_height` と C の表を解く。

    棚の区間（σ ≤ FLAT）では v=0 で、天井はティップの高さからバッフルの高さへ
    移る途中にある。最初の測点（z=3）がこの区間に入るので、そこで `baffle_height`
    を解き、残りの測点で v を 1 点ずつ解く（PCHIP は節点を必ず通るので、節点の
    値はその z の天井だけで決まる）。
    """
    zb = pf.bore_start_z(p)
    tg = roof_targets(p, m)
    zs = sorted(tg)
    z_step = max(zs) + DESIGN["step_mm"]
    flat_c = [(0.0, 0.0), (FLAT, 0.0), (z_step / zb, 1.0), (1.0, 1.0)]
    in_flat = [z for z in zs if z / zb <= FLAT]
    assert in_flat, "棚の区間に測点が無い（baffle_height を決められない）"
    z0 = in_flat[-1]

    def roof_with_hb(hb: float) -> float:
        q = dict(p, baffle_height=hb)
        install(make_profile(q, w, flat_c, d))
        return roof_at(q, z0)

    # baffle_height を上げると天井は下がる（単調減少）→ 符号を反転して解く
    hb = bisect(lambda h: -roof_with_hb(h), 0.0, 5.0, -tg[z0])
    if hb is None:
        raise SystemExit(f"z={z0}: baffle_height 0〜5 で天井が届かない")
    p = dict(p, baffle_height=hb)
    nodes = [(0.0, 0.0), (FLAT, 0.0)]
    for z in zs:
        if z / zb <= FLAT:
            continue

        def roof_with_v(v: float, z=z) -> float:
            c = nodes + [(z / zb, v), (z_step / zb, 1.0), (1.0, 1.0)]
            install(make_profile(p, w, c, d))
            return roof_at(p, z)

        v = bisect(roof_with_v, nodes[-1][1], 1.0, tg[z])
        if v is None:
            raise SystemExit(f"z={z}: 天井 {tg[z]:.3f} に届かない"
                             f"（殻の上限 {pf.shell_limit(p, z)['top']:.3f}）")
        nodes.append((z / zb, v))
    return p, nodes + [(z_step / zb, 1.0), (1.0, 1.0)]


# ------------------------------------------------------------------ 窓幅

def window_targets(p: dict, m: dict) -> dict[float, float]:
    """窓の実開口の半幅の目標。実測の 9 点 ＋ ティップ側の延長（届く所だけ）。

    z=1/2 は窓幅を測っていない。外幅は測ってあり、レール実幅は z=3〜20 で一定
    なので、その一定値で窓の半幅に読み替えられる（`tip_reference`。**延長であって
    実測ではない**）。延長を入れないと W の表は z=3 の値のまま先端へ伸び、z=2 で
    レールが 0.47mm に痩せる（外形の z=2 は実測と 0.03mm で合っているので、
    痩せは外形ではなく W のせい）。

    ただし窓の前縁（`tip_rail_width` の後ろ）から `TIP_MIN_GAP_MM` 以内は入れない。
    そこでは断面の高さが 1mm 足らずで、開口を決めているのは W ではなく天井が
    リード面を突き抜ける線になり、W では届かない（z=1 で試して確かめた）。
    """
    tg = {z: w / 2.0 for z, w in m["window"].items()}
    front = pf.window_front_z(p)
    for z, wd in tip_reference(m).items():
        if z - front >= TIP_MIN_GAP_MM:
            tg[z] = wd / 2.0
    return dict(sorted(tg.items()))


#: 窓の前縁からこれより近い z は、窓幅を W で合わせない [mm]（`window_targets`）。
TIP_MIN_GAP_MM = 1.0


def tip_reference(m: dict) -> dict[float, float]:
    """窓幅を測っていない z での「外幅 − 2×レール」（**延長であって実測ではない**）。"""
    rail = rail_width(m)
    return {z: f - 2.0 * rail for z, f in sorted(m["face"].items())
            if z < min(m["window"])}


def w_trend(p: dict, m: dict, w_last: float, z: float) -> float:
    """最後の実測点からボアまで、W を z について直線で開く（W/rb で返す）。"""
    zb = pf.bore_start_z(p)
    z1 = DESIGN["w_last_measured_z"]
    return w_last + (1.0 - w_last) * (z - z1) / (zb - z1)


def solve_window(p: dict, m: dict, c: list, d: list, w: list | None,
                 sweeps: int = 4) -> list:
    """W の表を窓幅から解く（節点ごとの二分法を数回なめる）。

    窓幅はステーション間の線形補間で読むので、節点の値は隣の節点にも少し
    効く。だから 1 回では止めず、変化が無くなるまで繰り返す。
    """
    zb = pf.bore_start_z(p)
    z_we = pf.window_end_z(p)
    tg = window_targets(p, m)
    z_fit = [z for z in tg if z <= DESIGN["w_last_measured_z"]]
    z_tail = [z for z in tg if z > DESIGN["w_last_measured_z"]]
    if w is None:
        vals = {z: tg[z] / pf.bore_radius(p) for z in z_fit}
    else:
        vals = {z: pf._pchip(w, z / zb) for z in z_fit}

    def table(v: dict) -> list:
        last = v[DESIGN["w_last_measured_z"]]
        tail = sorted(set(z_tail) | {z_we})
        return ([(z / zb, v[z]) for z in z_fit]
                + [(z / zb, w_trend(p, m, last, z)) for z in tail]
                + [(1.0, 1.0)])

    for _ in range(sweeps):
        worst = 0.0
        for z in z_fit:

            def half_with(x: float, z=z) -> float:
                install(make_profile(p, table({**vals, z: x}), c, d))
                return window_half_at(p, z)

            x = bisect(half_with, 0.2, 1.4, tg[z])
            if x is None:
                raise SystemExit(f"z={z}: 窓の半幅 {tg[z]:.3f} に W が届かない")
            worst = max(worst, abs(x - vals[z]))
            vals[z] = x
        if worst < 1e-6:
            break
    return table(vals)


# ------------------------------------------------------------------ 床

def d_table(p: dict, m: dict, d_last: float) -> list:
    """D の表。窓の区間は一定、最後の実測点で `d_last`、窓の後縁で 0、ボアで端条件。"""
    zb = pf.bore_start_z(p)
    z_we = pf.window_end_z(p)
    zs = sorted(m["window"])
    z_prev, z_last = zs[-2], zs[-1]
    target = (pf.cut_top_y(p, zb) + pf.bore_radius(p)) / pf.bore_radius(p)
    return [(0.0, DESIGN["d_window"]), (z_prev / zb, DESIGN["d_window"]),
            (z_last / zb, d_last), (z_we / zb, 0.0), (1.0, target)]


def solve_floor(p: dict, m: dict, w: list, c: list) -> list:
    """窓の後縁の手前（実測の最終点）の窓幅に合わせて D をそこだけ解く。"""
    z_last = max(m["window"])
    tg = m["window"][z_last] / 2.0

    def half_with(dl: float) -> float:
        install(make_profile(p, w, c, d_table(p, m, dl)))
        return window_half_at(p, z_last)

    dl = bisect(half_with, 0.0005, DESIGN["d_window"], tg)
    if dl is None:
        raise SystemExit(f"z={z_last}: 窓の半幅 {tg:.3f} に D が届かない")
    return d_table(p, m, dl)


# ------------------------------------------------------------------ 組み立て

def solve(m: dict) -> tuple[dict, pf.CavityProfile]:
    p = base_params(m)
    d = d_table(p, m, 0.5 * DESIGN["d_window"])
    c = [(0.0, 0.0), (FLAT, 0.0), (1.0, 1.0)]
    w = None
    for _ in range(6):
        w = solve_window(p, m, c, d, w)
        p, c = solve_roof(p, m, w, d)
        d_new = solve_floor(p, m, w, c)
        moved = max(abs(a[1] - b[1]) for a, b in zip(d, d_new))
        d = d_new
        if moved < 1e-7:
            break
    w = solve_window(p, m, c, d, w)
    prof = rounded(make_profile(p, w, c, d))
    install(prof)
    p["baffle_height"] = round(p["baffle_height"], 3)
    return p, prof


def rounded(prof: pf.CavityProfile) -> pf.CavityProfile:
    def r(tab):
        return [(round(x, 6), round(y, 6)) for x, y in tab]
    return pf.CavityProfile(
        label=prof.label, source=prof.source, w=r(prof.w), c=r(prof.c), d=r(prof.d),
        d_zero=round(prof.d_zero, 6), flat=prof.flat, rail_ref=prof.rail_ref,
        rail_weight=r(prof.rail_weight))


#: テンプレートへ書くキー。**表と組で決まる値だけ**（他はテンプレートのまま）。
#: `cork_depth` は寸法ではなく「この形で第 1 共鳴が合う挿し込み量」の導出値なので、
#: 形を変えたら必ず引き直す（`docs/print-inspection.md` §11.11 の教訓）。
TEMPLATE_KEYS = ("overall_length", "body_dia", "shank_dia", "bore_dia", "beak_height",
                 "shank_length", "shoulder_ratio", "shoulder_fullness",
                 "bore_length", "window_length", "chamber_to_bore_mm", "side_rail_width",
                 "cavity_profile", "baffle_type", "baffle_height", "baffle_plateau",
                 "baffle_step_rise", "cork_depth")


def tune(p: dict) -> dict:
    """`cork_depth` を引き直す（テストと同じ `exact=True`。小数 2 桁はアルトと同じ）。"""
    from saxsketch.acoustics import openwind_bridge as ob
    inst = get_registry().get("saxophone")
    si = inst.make_component("mouthpiece", SIZE).size_info
    t = ob.tuning_position(p, si, exact=True)
    if t["in_tune_mm"] is None or not t["reachable"]:
        raise SystemExit(f"合う挿し込み量が実用域に無い: {t}")
    return dict(p, cork_depth=round(t["in_tune_mm"], 2))


def check(p: dict, m: dict) -> list[tuple]:
    """残差の表 [(区分, z, 実測, モデル, 差)]。`--write` の前に必ず見る。"""
    rows = []
    q = dict(p)
    with pf.params_scope(q):
        tg = window_targets(q, m)
        for z, wd in tip_reference(m).items():
            mod = 2.0 * pf.window_open_half_width(q, z)
            kind = "窓幅（延長・合わせた）" if z in tg else "窓幅（延長・参考）"
            rows.append((kind, z, wd, mod, mod - wd))
        for z, half in tg.items():
            if z not in m["window"]:
                continue
            mod = 2.0 * pf.window_open_half_width(q, z)
            rows.append(("窓幅", z, 2.0 * half, mod, mod - 2.0 * half))
        pad = m["pad"]
        for z, r in m["ceiling"].items():
            mod = pf.cavity_roof_y(q, z) - pf.cut_top_y(q, max(z - 0.5 * pad, 0.0))
            kind = "天井の深さ" if z < window_rear_z(m) else "天井の深さ（ボアの壁）"
            rows.append((kind, z, r, mod, mod - r))
        for z, f in m["face"].items():
            mod = pf.reed_chord(q, z)
            rows.append(("外幅（外形の表は 3mf）", z, f, mod, mod - f))
        rear = window_rear_z(m)
        rows.append(("窓の後縁", None, rear, pf.window_end_z(q),
                     pf.window_end_z(q) - rear))
        rr, length, heel = m["rear"], q["overall_length"], pf.heel_z(q)
        for kind, ms, mod in (
                ("最大径（左右）", rr["body_dia"], 2.0 * pf.outer_radius(q, heel)),
                ("最大径の位置（シャンク端から）", rr["max_dia_from_shank"], length - heel),
                ("最大径（テーブル面→背）・照合", rr["table_to_back"],
                 pf.outer_radius(q, heel) - pf.table_plane_y(q, heel)),
                ("テーブル終端（合わせた）", rr["table_end"], pf.table_cut_end_z(q)),
                (f"外径 シャンク端から {m['probe']:g}（合わせた）",
                 rr["dia_at_15_from_shank"],
                 2.0 * pf.outer_radius(q, length - m["probe"]))):
            rows.append((kind, None, ms, mod, mod - ms))
    return rows


def git_rev() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"],
                                       cwd=_ROOT, text=True).strip()
    except Exception:
        return "unknown"


def write(p: dict, prof: pf.CavityProfile) -> None:
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    doc = {
        "key": KEY,
        "label": prof.label,
        "source": prof.source,
        "generated_by": "cad/inspection/jody_profile.py",
        "generated_at_rev": git_rev(),
        "design": DESIGN,
        "template": {k: p[k] for k in TEMPLATE_KEYS},
        "d_zero": prof.d_zero, "flat": prof.flat, "rail_ref": prof.rail_ref,
        "w": prof.w, "c": prof.c, "d": prof.d, "rail_weight": prof.rail_weight,
    }
    text = json.dumps(doc, ensure_ascii=False, indent=1)
    # 表の (σ, 値) は 1 行に 1 組（indent だと 1 組が 4 行になって読めない）
    text = re.sub(r"\[\s+(-?[0-9.e+-]+),\s+(-?[0-9.e+-]+)\s+\]", r"[\1, \2]", text)
    OUT_JSON.write_text(text + "\n", encoding="utf-8", newline="\n")
    t = json.loads(OUT_TEMPLATE.read_text(encoding="utf-8"))
    for k in TEMPLATE_KEYS:
        t["mouthpiece"][k] = p[k]
    OUT_TEMPLATE.write_text(json.dumps(t, ensure_ascii=False, indent=1) + "\n",
                            encoding="utf-8", newline="\n")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true", help="表とテンプレートを書き出す")
    a = ap.parse_args()
    m = measured()
    p, prof = solve(m)
    p = tune(p)
    print("テンプレートへ書く値:")
    for k in TEMPLATE_KEYS:
        print(f"  {k:20s} {p[k]}")
    print(f"  （zb={pf.bore_start_z(p):.2f}・窓の後縁={pf.window_end_z(p):.2f}・"
          f"d_zero={prof.d_zero}）")
    print("\n残差（モデル − 実測、mm）:")
    for kind, z, ms, mod, diff in check(p, m):
        zs = "" if z is None else f"z={z:5.1f}"
        ds = "" if diff is None else f"{diff:+7.3f}"
        print(f"  {kind:24s} {zs:8s} 実測 {ms:7.2f}  モデル {mod:7.3f}  {ds}")
    if a.write:
        write(p, prof)
        print(f"\n✓ {OUT_JSON.relative_to(_ROOT)}")
        print(f"✓ {OUT_TEMPLATE.relative_to(_ROOT)}（{len(TEMPLATE_KEYS)} キー）")


if __name__ == "__main__":
    main()
