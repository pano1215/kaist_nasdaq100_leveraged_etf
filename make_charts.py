"""결과 CSV를 이용해 효율적 프론티어 등 핵심 차트를 생성."""
import os
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(BASE_DIR, "results")

# 한글 폰트 설정 (.ttc는 matplotlib 기본 스캔에서 누락되는 경우가 있어 명시적으로 등록)
# 윈도우(맑은 고딕) / 맥(애플고딕) / 리눅스(Noto) 순서로 찾아서 처음 발견한 폰트를 사용
_KOREAN_FONT_PATHS = [
    r"C:\Windows\Fonts\malgun.ttf",
    "/System/Library/Fonts/Supplemental/AppleGothic.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
]
for _KOREAN_FONT_PATH in _KOREAN_FONT_PATHS:
    if os.path.exists(_KOREAN_FONT_PATH):
        fm.fontManager.addfont(_KOREAN_FONT_PATH)
        _prop = fm.FontProperties(fname=_KOREAN_FONT_PATH)
        plt.rcParams["font.family"] = _prop.get_name()
        break

plt.rcParams["axes.unicode_minus"] = False

# 브랜드 중립 팔레트
COLOR_FRONTIER = "#2E5EAA"
COLOR_BG = "#C9CED6"
COLOR_SINGLE = "#D64550"

def scatter_frontier(df_all, df_frontier, risk_col, out_name, title, risk_label):
    fig, ax = plt.subplots(figsize=(9, 6), dpi=150)
    ax.scatter(df_all[risk_col].abs(), df_all["CAGR(%)"], s=10, alpha=0.25, color=COLOR_BG, label="전체 924개 전략")
    fr = df_frontier.sort_values(risk_col, key=lambda s: s.abs())
    ax.plot(fr[risk_col].abs(), fr["CAGR(%)"], color=COLOR_FRONTIER, linewidth=1.8, marker="o", markersize=3.5, label="효율적 프론티어")

    # 순수 단일자산 강조
    pure = df_all[((df_all["QQQ비중"] == 1.0) | (df_all["QLD비중"] == 1.0) | (df_all["TQQQ비중"] == 1.0))]
    ax.scatter(pure[risk_col].abs(), pure["CAGR(%)"], s=45, color=COLOR_SINGLE, zorder=5, label="단일자산(QQQ/QLD/TQQQ)")

    ax.set_xlabel(risk_label)
    ax.set_ylabel("CAGR (%)")
    ax.set_title(title)
    ax.legend(frameon=False, loc="upper left")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, out_name))
    plt.close(fig)


# ----------------------------------------------------------------------
# 피드백 반영: VIX 연동 전략 차트 (vix_analysis.py 결과 사용)
# ----------------------------------------------------------------------
FAMILY_COLORS = {"패시브": "#2E5EAA", "VIX이벤트": "#E6A817", "VIX디레버리징": "#D64550", "VIX양방향": "#3A9D6E"}
TYPE_COLORS = {"QLD단일": "#D64550", "혼합전략(평균)": "#2E5EAA", "TQQQ+현금": "#8A8F98"}


PERIODS = ["3개월", "6개월", "12개월"]
PERIOD_MARKERS = {"없음": "X", "3개월": "o", "6개월": "s", "12개월": "^"}


def vix_charts():
    summary_path = os.path.join(OUT_DIR, "vix_rule_summary.csv")
    if not os.path.exists(summary_path):
        print("vix_rule_summary.csv 없음 -> VIX 차트는 건너뜁니다 (vix_analysis.py를 먼저 실행).")
        return
    from matplotlib.lines import Line2D

    # (1) 리밸런싱 규칙 40개의 위험-수익 위치 (혼합 231개 평균). 색=VIX 규칙 유형, 모양=정기 주기
    rs = pd.read_csv(summary_path)
    fig, ax = plt.subplots(figsize=(10, 6.5), dpi=150)
    for _, r in rs.iterrows():
        ax.scatter(abs(r["평균MDD"]), r["평균CAGR"], s=70, color=FAMILY_COLORS.get(r["규칙유형"], "#888888"),
                   marker=PERIOD_MARKERS[r["정기주기"]], alpha=0.85, zorder=3)
    handles = [Line2D([], [], marker="o", linestyle="", color=c, label=f, markersize=8) for f, c in FAMILY_COLORS.items()]
    handles += [Line2D([], [], marker=m, linestyle="", color="#444444", label=f"정기 {p}", markersize=8) for p, m in PERIOD_MARKERS.items()]
    ax.legend(handles=handles, frameon=False, ncol=2, loc="upper left")
    ax.set_xlabel("평균 |MDD| (%)")
    ax.set_ylabel("평균 CAGR (%)")
    ax.set_title("리밸런싱 규칙 52개의 위험-수익 (혼합전략 231개 평균, 2010~2026)")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, "vix_규칙별_위험수익.png"))
    plt.close(fig)

    # (2) 정기주기 x VIX규칙 히트맵 (초기 2배 혼합전략 평균)
    mat = pd.read_csv(os.path.join(OUT_DIR, "vix_정기주기x규칙_매트릭스.csv"))
    mat = mat[mat["초기Leff"] == 2.0]
    fig, axes = plt.subplots(2, 1, figsize=(16, 7.5), dpi=150)
    for ax, metric, cmap, title in [(axes[0], "CAGR(%)", "Blues", "CAGR (%)"), (axes[1], "MDD(%)", "Reds_r", "MDD (%)")]:
        m = mat[mat["지표"] == metric].set_index("정기주기").drop(columns=["초기Leff", "지표"])
        im = ax.imshow(m.values, cmap=cmap, aspect="auto")
        mid = (m.values.max() + m.values.min()) / 2
        for a in range(m.shape[0]):
            for b in range(m.shape[1]):
                v = m.values[a, b]
                dark = v > mid if metric == "CAGR(%)" else v < mid
                ax.text(b, a, f"{v:.1f}", ha="center", va="center", fontsize=9, color="white" if dark else "black")
        ax.set_xticks(range(m.shape[1])); ax.set_xticklabels(m.columns, rotation=20, ha="right", fontsize=9)
        ax.set_yticks(range(m.shape[0])); ax.set_yticklabels([f"정기 {x}" for x in m.index])
        ax.set_title(f"초기 레버리지 2배 혼합전략 평균: {title}  (행=정기 리밸런싱 주기, 열=VIX 규칙)")
        fig.colorbar(im, ax=ax, fraction=0.02, pad=0.01)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, "vix_정기주기x규칙_히트맵.png"))
    plt.close(fig)

    # (3) 초기 레버리지 2.0: QLD 단일 vs 혼합 vs TQQQ+현금 (3/6/12개월 각각)
    comp = pd.read_csv(os.path.join(OUT_DIR, "vix_same_leverage_comparison.csv"))
    comp = comp[comp["초기Leff"] == 2.0]
    show_vix = ["패시브", "VIX이벤트_Q3", "VIX디레버리징_Q2", "VIX디레버리징_Q3", "VIX양방향_Q3"]
    types = ["QLD단일", "혼합전략(평균)", "TQQQ+현금"]
    fig, axes = plt.subplots(len(PERIODS), 2, figsize=(14, 4.2 * len(PERIODS)), dpi=150)
    width = 0.26
    for row, period in enumerate(PERIODS):
        cp = comp[comp["정기주기"] == period]
        for col_i, (col, ylabel) in enumerate([("CAGR(%)", "CAGR (%)"), ("MDD(%)", "MDD (%)")]):
            ax = axes[row, col_i]
            for i, typ in enumerate(types):
                vals = [cp[(cp["VIX규칙"] == v) & (cp["유형"] == typ)][col].mean() for v in show_vix]
                ax.bar([x + (i - 1) * width for x in range(len(show_vix))], vals, width=width, label=typ, color=TYPE_COLORS[typ])
            ax.set_xticks(range(len(show_vix)))
            ax.set_xticklabels(show_vix, fontsize=9)
            ax.set_ylabel(ylabel)
            ax.set_title(f"정기 {period} 리밸런싱 + VIX 규칙: {ylabel}")
            ax.spines[["top", "right"]].set_visible(False)
    axes[0, 0].legend(frameon=False)
    fig.suptitle("초기 레버리지 2배: QLD 단일 vs 혼합전략 vs TQQQ+현금", fontsize=13)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, "vix_레버리지2배_유형비교.png"))
    plt.close(fig)

    # (4) 대표 전략(QQQ 50% + TQQQ 50%)의 유효 레버리지 경로와 VIX (3/6/12개월 각각)
    lp = pd.read_csv(os.path.join(OUT_DIR, "vix_leff_path_QQQ50_TQQQ50.csv"))
    lp["Date"] = pd.to_datetime(lp["Date"])
    fig, axes = plt.subplots(len(PERIODS) + 1, 1, figsize=(12, 3 * (len(PERIODS) + 1)), dpi=150, sharex=True)
    for ax, period in zip(axes, PERIODS):
        ax.plot(lp["Date"], lp["없음"], label="리밸런싱 없음", color="#B5BAC2", linewidth=0.9)
        ax.plot(lp["Date"], lp[period], label=f"{period} (패시브)", color="#2E5EAA", linewidth=1.1)
        ax.plot(lp["Date"], lp[f"{period}+VIX디레버리징_Q3"], label=f"{period}+VIX디레버리징_Q3", color="#D64550", linewidth=1.0)
        ax.axhline(2.0, color="#444444", linewidth=0.8, linestyle=":")
        ax.set_ylabel("유효 레버리지")
        ax.legend(frameon=False, ncol=3, loc="upper left", fontsize=8.5)
    axes[0].set_title("QQQ 50% + TQQQ 50% (초기 2배): 리밸런싱 규칙별 레버리지 경로")
    axes[-1].plot(lp["Date"], lp["VIX"], color="#444444", linewidth=0.8)
    # 기준선은 거래일별 값(확장창이면 매일 조금씩 바뀜)
    axes[-1].plot(lp["Date"], lp["기준_Q3"], color="#D64550", linewidth=0.9, linestyle="--", label="Q3 기준")
    axes[-1].plot(lp["Date"], lp["기준_Q1"], color="#3A9D6E", linewidth=0.9, linestyle="--", label="Q1 기준")
    axes[-1].legend(frameon=False, ncol=2, loc="upper left", fontsize=8.5)
    axes[-1].set_ylabel("VIX")
    for ax in axes:
        ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, "vix_레버리지경로.png"))
    plt.close(fig)

    # (5) 위기구간별 MDD: 초기 2배 혼합전략 평균, 패시브 vs VIX 디레버리징 (3/6/12개월 각각)
    cr = pd.read_csv(os.path.join(OUT_DIR, "vix_crisis_all_strategies.csv"))
    cr = cr[(cr["초기Leff"].round(2) == 2.0) & (cr["그룹"] == "혼합") & (cr["QLD비중"] < 1.0)]
    c_vix = ["패시브", "VIX디레버리징_Q1", "VIX디레버리징_Q2", "VIX디레버리징_Q3", "VIX디레버리징_Q4"]
    c_colors = ["#2E5EAA", "#7A1F2B", "#D64550", "#E6A817", "#8A8F98"]
    order = ["2018_4분기_급락", "코로나_급락", "2022_금리인상_하락장", "2025_관세_충격"]
    short = ["2018 4분기", "코로나", "2022 금리인상", "2025 관세"]
    fig, axes = plt.subplots(1, len(PERIODS), figsize=(6 * len(PERIODS), 5.2), dpi=150, sharey=True)
    width = 0.16
    for ax, period in zip(axes, PERIODS):
        piv = cr[(cr["정기주기"] == period) & cr["VIX규칙"].isin(c_vix)].pivot_table(
            index="위기구간", columns="VIX규칙", values="구간내MDD(%)").reindex(order)
        for i, (v, color) in enumerate(zip(c_vix, c_colors)):
            ax.bar([x + (i - 2) * width for x in range(len(order))], piv[v].values, width=width, label=v, color=color)
        ax.set_xticks(range(len(order)))
        ax.set_xticklabels(short, fontsize=9)
        ax.set_title(f"정기 {period} 리밸런싱")
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_ylabel("구간 내 MDD (%)")
    axes[0].legend(frameon=False, fontsize=8.5)
    fig.suptitle("위기구간별 MDD: 패시브 vs VIX 디레버리징 (초기 2배 혼합전략 평균)", fontsize=13)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, "vix_위기구간_MDD.png"))
    plt.close(fig)

    # (6) 지적 2: 겉보기 개선 vs 타이밍효과 (초기 2배 혼합전략 평균, 3/6/12개월 각각)
    lev_path = os.path.join(OUT_DIR, "vix_동일평균레버리지_비교.csv")
    if os.path.exists(lev_path):
        lev = pd.read_csv(lev_path)
        lev = lev[(lev["초기Leff"] == 2.0) & (lev["규칙유형"] == "VIX디레버리징")]
        d_vix = ["VIX디레버리징_Q1", "VIX디레버리징_Q2", "VIX디레버리징_Q3"]
        fig, axes = plt.subplots(1, len(PERIODS), figsize=(6 * len(PERIODS), 5.6), dpi=150, sharey=True)
        width = 0.36
        for ax, period in zip(axes, PERIODS):
            sub = lev[lev["정기주기"] == period].set_index("VIX규칙").reindex(d_vix)
            xs = list(range(len(d_vix)))
            ax.bar([x - width / 2 for x in xs], sub["겉보기개선_MDD(%p)"].values, width=width, color="#B5BAC2", label="겉보기 개선 (같은 초기 배수 패시브 대비)")
            ax.bar([x + width / 2 for x in xs], sub["타이밍효과_MDD(%p)"].values, width=width, color="#2E5EAA", label="타이밍효과 (같은 평균 배수 패시브 대비)")
            labels = []
            for x, v in zip(xs, d_vix):
                r = sub.loc[v]
                ax.text(x - width / 2, r["겉보기개선_MDD(%p)"] + 0.3, f"{r['겉보기개선_MDD(%p)']:.1f}", ha="center", va="bottom", fontsize=8.5)
                ax.text(x + width / 2, r["타이밍효과_MDD(%p)"] + 0.3, f"{r['타이밍효과_MDD(%p)']:.1f}", ha="center", va="bottom", fontsize=8.5)
                labels.append(f"{v.split('_')[1]}\n평균 {r['평균Leff']:.2f}배 · CAGR {r['타이밍효과_CAGR(%p)']:+.1f}%p")
            ax.set_xticks(xs)
            ax.set_xticklabels(labels, fontsize=8.5)
            ax.set_title(f"정기 {period} 리밸런싱")
            ax.axhline(0, color="#444444", linewidth=0.8)
            ax.spines[["top", "right"]].set_visible(False)
        axes[0].set_ylabel("MDD 개선 폭 (%p)")
        axes[-1].legend(frameon=False, fontsize=8.5, loc="upper right")
        fig.suptitle("VIX 디레버리징의 낙폭 개선: 겉보기 vs 타이밍효과 (초기 2배 혼합전략 평균)\n축 아래 CAGR은 같은 평균 배수 패시브 대비 수익 차이", fontsize=12)
        fig.tight_layout()
        fig.savefig(os.path.join(OUT_DIR, "vix_타이밍효과.png"))
        plt.close(fig)

    # (7) 지적 1: VIX 기준을 정하는 방식별 타이밍효과 (초기 2배, 12개월)
    cmp_path = os.path.join(OUT_DIR, "vix_기준방식_비교.csv")
    if os.path.exists(cmp_path):
        mc = pd.read_csv(cmp_path)
        mc = mc[(mc["초기Leff"] == 2.0) & (mc["정기주기"] == "12개월") & (mc["규칙유형"] == "VIX디레버리징")]
        d_vix = ["VIX디레버리징_Q1", "VIX디레버리징_Q2", "VIX디레버리징_Q3"]
        methods = [("확장창", "#2E5EAA"), ("사전고정", "#3A9D6E"), ("사후", "#D64550")]
        fig, axes = plt.subplots(1, 2, figsize=(13, 5.2), dpi=150)
        width = 0.26
        for ax, col, title in [(axes[0], "타이밍효과_MDD(%p)", "타이밍효과: MDD (%p, 클수록 낙폭이 얕음)"),
                               (axes[1], "타이밍효과_CAGR(%p)", "타이밍효과: CAGR (%p)")]:
            for i, (m, color) in enumerate(methods):
                sub = mc[mc["기준방식"] == m].set_index("VIX규칙").reindex(d_vix)
                label = m + (" (미래 정보 사용)" if m == "사후" else " (미래 정보 없음)")
                bars = ax.bar([x + (i - 1) * width for x in range(len(d_vix))], sub[col].values, width=width, color=color, label=label)
                for b, v in zip(bars, sub[col].values):
                    ax.text(b.get_x() + b.get_width() / 2, v + (0.15 if v >= 0 else -0.15), f"{v:.1f}", ha="center",
                            va="bottom" if v >= 0 else "top", fontsize=8.5)
            ax.set_xticks(range(len(d_vix)))
            ax.set_xticklabels([v.split("_")[1] for v in d_vix])
            ax.axhline(0, color="#444444", linewidth=0.8)
            ax.margins(y=0.15)
            ax.set_title(title)
            ax.spines[["top", "right"]].set_visible(False)
        axes[0].legend(frameon=False, fontsize=9)
        fig.suptitle("VIX 기준을 정하는 방식에 따른 차이 (초기 2배 혼합전략 평균, 12개월 정기, 디레버리징)", fontsize=12)
        fig.tight_layout()
        fig.savefig(os.path.join(OUT_DIR, "vix_기준방식_비교.png"))
        plt.close(fig)


def main():
    df = pd.read_csv(os.path.join(OUT_DIR, "all_strategies_metrics.csv"))
    fv = pd.read_csv(os.path.join(OUT_DIR, "frontier_변동성기준.csv"))
    fm_ = pd.read_csv(os.path.join(OUT_DIR, "frontier_MDD기준.csv"))
    fd = pd.read_csv(os.path.join(OUT_DIR, "frontier_낙폭지속기간기준.csv"))

    scatter_frontier(df, fv, "연변동성(%)", "frontier_변동성.png",
                      "효율적 프론티어 - 연변동성 기준 (924개 전략)", "연변동성 (%)")
    scatter_frontier(df, fm_, "MDD(%)", "frontier_MDD.png",
                      "효율적 프론티어 - 최대낙폭(MDD) 기준 (924개 전략)", "|MDD| (%)")
    scatter_frontier(df, fd, "낙폭지속기간(거래일)", "frontier_낙폭지속기간.png",
                      "효율적 프론티어 - 낙폭 지속기간 기준 (924개 전략)", "낙폭 지속기간 (거래일)")

    # H1: 레버리지 2.0 그룹 - QLD 단일 vs 혼합전략, 리밸런싱별 MDD/CAGR
    h1 = pd.read_csv(os.path.join(OUT_DIR, "H1_leverage2_group.csv"))
    fig, axes = plt.subplots(1, 2, figsize=(11, 5), dpi=150)
    for typ, color in [("QLD단일보유", COLOR_SINGLE), ("혼합전략", COLOR_FRONTIER)]:
        sub = h1[h1["유형"] == typ]
        axes[0].scatter(sub["리밸런싱주기"], sub["MDD(%)"], label=typ, color=color, s=40)
        axes[1].scatter(sub["리밸런싱주기"], sub["낙폭지속기간(거래일)"], label=typ, color=color, s=40)
    axes[0].set_title("초기 Leff=2.0: MDD 비교"); axes[0].set_ylabel("MDD (%)")
    axes[1].set_title("초기 Leff=2.0: 낙폭지속기간 비교"); axes[1].set_ylabel("거래일")
    for ax in axes:
        ax.legend(frameon=False); ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, "H1_leverage2_comparison.png"))
    plt.close(fig)

    # H2: 리밸런싱 주기 효과 - CAGR/MDD 분포
    h2 = pd.read_csv(os.path.join(OUT_DIR, "H2_rebalancing_effect.csv"))
    fig, ax = plt.subplots(figsize=(8, 5.5), dpi=150)
    ax.scatter(h2["초기Leff"], h2["CAGR_범위(12개월-없음)"], s=14, color=COLOR_FRONTIER, alpha=0.6)
    ax.axhline(0, color="#888888", linewidth=1)
    ax.set_xlabel("초기 유효 레버리지(Leff)")
    ax.set_ylabel("CAGR 차이 (12개월 리밸런싱 - 리밸런싱 없음, %p)")
    ax.set_title("리밸런싱 주기 효과: 초기 Leff별 CAGR 차이")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, "H2_rebalancing_effect.png"))
    plt.close(fig)

    # 확장 위기구간 비교 (단일자산, 닷컴버블/금융위기 포함)
    ext_crisis_path = os.path.join(OUT_DIR, "extended_crisis_all_strategies.csv")
    if os.path.exists(ext_crisis_path):
        ec = pd.read_csv(ext_crisis_path)
        single = ec[((ec["QQQ비중"] == 1.0) | (ec["QLD비중"] == 1.0) | (ec["TQQQ비중"] == 1.0)) & (ec["리밸런싱주기"] == "없음")].copy()
        single["자산"] = single.apply(lambda r: "QQQ" if r["QQQ비중"] == 1.0 else ("QLD" if r["QLD비중"] == 1.0 else "TQQQ"), axis=1)
        order = ["1987_블랙먼데이", "닷컴버블_붕괴", "글로벌금융위기", "2018_4분기_급락", "코로나_급락", "2022_금리인상_하락장", "2025_관세_충격"]
        single["위기구간"] = pd.Categorical(single["위기구간"], categories=order, ordered=True)
        single = single.sort_values("위기구간")

        fig, ax = plt.subplots(figsize=(11, 6), dpi=150)
        width = 0.25
        xs = range(len(order))
        colors = {"QQQ": "#2E5EAA", "QLD": "#E6A817", "TQQQ": COLOR_SINGLE}
        for i, asset in enumerate(["QQQ", "QLD", "TQQQ"]):
            vals = single[single["자산"] == asset].set_index("위기구간")["구간내MDD(%)"].reindex(order).values
            ax.bar([x + (i - 1) * width for x in xs], vals, width=width, label=asset, color=colors[asset])
        ax.set_xticks(list(xs))
        ax.set_xticklabels(order, rotation=30, ha="right")
        ax.set_ylabel("구간 내 MDD (%)")
        ax.set_title("지수 기반 확장(1985~2026): 위기구간별 단일자산 MDD 비교\n(닷컴버블·금융위기는 가설적 합성 레버리지 데이터, 비용 미반영)")
        ax.legend(frameon=False)
        ax.spines[["top", "right"]].set_visible(False)
        fig.tight_layout()
        fig.savefig(os.path.join(OUT_DIR, "extended_crisis_MDD_comparison.png"))
        plt.close(fig)

    vix_charts()

    print("차트 생성 완료:", sorted(f for f in os.listdir(OUT_DIR) if f.endswith(".png")))


if __name__ == "__main__":
    main()
