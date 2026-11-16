"""VIX 분포 확인: 박스플롯과 사분위수(Q1~Q4)를 뽑아 VIX 기준값 설정의 근거로 쓴다.

  python vix_boxplot.py
  -> results/vix_박스플롯.png, results/vix_사분위수.csv
"""
import os
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
OUT_DIR = os.path.join(BASE_DIR, "results")
os.makedirs(OUT_DIR, exist_ok=True)

for _path in [r"C:\Windows\Fonts\malgun.ttf", "/System/Library/Fonts/Supplemental/AppleGothic.ttf",
              "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"]:
    if os.path.exists(_path):
        fm.fontManager.addfont(_path)
        plt.rcParams["font.family"] = fm.FontProperties(fname=_path).get_name()
        break
plt.rcParams["axes.unicode_minus"] = False

ANALYSIS_START = "2010-02-11"   # 본 분석 시작일 (TQQQ 상장일)


def quartiles(s: pd.Series) -> dict:
    q1, q2, q3 = s.quantile([0.25, 0.5, 0.75])
    iqr = q3 - q1
    upper_fence = q3 + 1.5 * iqr          # 박스플롯 위쪽 수염의 한계. 이보다 크면 이상치
    return {
        "관측일수": len(s),
        "최솟값": s.min(),
        "Q1(25%)": q1, "Q2(중앙값)": q2, "Q3(75%)": q3, "Q4(최댓값)": s.max(),
        "평균": s.mean(),
        "IQR(Q3-Q1)": iqr,
        "이상치경계(Q3+1.5*IQR)": upper_fence,
        "이상치비율(%)": (s > upper_fence).mean() * 100,
    }


def main():
    vix = pd.read_csv(os.path.join(DATA_DIR, "VIX.csv"))
    vix.columns = ["Date", "VIX"]
    vix["Date"] = pd.to_datetime(vix["Date"])
    vix = vix.dropna().sort_values("Date")

    full = vix["VIX"]
    sub = vix.loc[vix["Date"] >= ANALYSIS_START, "VIX"]
    label_full = f"전체 ({vix['Date'].iloc[0].year}~{vix['Date'].iloc[-1].year})"
    label_sub = f"분석기간 ({ANALYSIS_START[:4]}~{vix['Date'].iloc[-1].year})"

    table = pd.DataFrame({label_full: quartiles(full), label_sub: quartiles(sub)}).T
    table.to_csv(os.path.join(OUT_DIR, "vix_사분위수.csv"), encoding="utf-8-sig")
    pd.set_option("display.width", 220)
    pd.set_option("display.float_format", "{:.2f}".format)
    print(table.T.to_string())

    fig, ax = plt.subplots(figsize=(11, 4.8), dpi=150)
    bp = ax.boxplot([sub, full], vert=False, widths=0.55, patch_artist=True,
                    flierprops={"marker": "o", "markersize": 2.5, "markerfacecolor": "#8A8F98", "markeredgecolor": "none", "alpha": 0.5},
                    medianprops={"color": "#D64550", "linewidth": 2})
    for box in bp["boxes"]:
        box.set(facecolor="#C9D7EE", edgecolor="#2E5EAA")
    ax.set_yticks([1, 2])
    ax.set_yticklabels([label_sub, label_full])
    for y, s in [(1, sub), (2, full)]:
        q = quartiles(s)
        for key, name in [("Q1(25%)", "Q1"), ("Q2(중앙값)", "Q2"), ("Q3(75%)", "Q3")]:
            ax.annotate(f"{name}\n{q[key]:.1f}", (q[key], y + 0.3), ha="center", va="bottom", fontsize=8.5)
        ax.annotate(f"이상치 경계 {q['이상치경계(Q3+1.5*IQR)']:.1f}", (q["이상치경계(Q3+1.5*IQR)"], y - 0.3),
                    ha="left", va="top", fontsize=8.5, color="#444444")
        ax.annotate(f"Q4(최대) {q['Q4(최댓값)']:.1f}", (q["Q4(최댓값)"], y + 0.3), ha="right", va="bottom", fontsize=8.5)
    ax.set_xlabel("VIX 종가")
    ax.set_title("VIX 분포 (박스플롯)")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, "vix_박스플롯.png"))
    plt.close(fig)
    print("\n저장: results/vix_박스플롯.png, results/vix_사분위수.csv")


if __name__ == "__main__":
    main()
