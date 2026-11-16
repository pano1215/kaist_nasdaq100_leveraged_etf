"""
제안서 6번(기대결과물)/7번(연구의 한계)에서 언급된 추가 구현:

A. 지수 기반 가설적 과거 확장
   - 실제 QLD/TQQQ는 각각 2006/2010년 상장이라 2000년 닷컴버블, 2008년 금융위기(나스닥100 -50%대 하락)를
     포함하지 못한다는 한계가 있음(제안서 7번).
   - 나스닥100 지수(NDX, 1985-10~)의 일별 수익률에 레버리지(2배/3배)를 적용한 "이상적(비용·추적오차 無)
     일별 리셋 레버리지 지수"를 합성하여, QQQ/QLD/TQQQ를 1985년까지 역사적으로 확장한 가상 시계열을 만든다.
   - 이 합성 데이터로 동일한 924개 전략을 재백테스트하여 대규모 하락장(-50% 이상)에서의 결과를 검증한다.
   - 주의: 합성 레버리지 시계열은 운용보수·차입비용·추적오차를 반영하지 않은 이상화된 근사치이므로,
     실제 QLD/TQQQ 성과보다 낙관적일 수 있음(연구의 한계로 명시).

B. 투자자 낙폭 허용도별 전략 참고표 (제안서 6번 기대결과물)
   - 실제 데이터(2010~2026) 기준, 낙폭 허용도(MDD 한도)별로 CAGR을 최대화하는 전략을 추출.
"""

import os
import numpy as np
import pandas as pd

import backtest_engine as be

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
OUT_DIR = os.path.join(BASE_DIR, "results")
os.makedirs(OUT_DIR, exist_ok=True)


# ----------------------------------------------------------------------
# A. 지수 기반 합성 레버리지 시계열 생성
# ----------------------------------------------------------------------

def build_synthetic_prices():
    ndx = pd.read_csv(os.path.join(DATA_DIR, "NDX.csv"))
    ndx.columns = ["Date", "NDX"]
    ndx["Date"] = pd.to_datetime(ndx["Date"])
    ndx = ndx.sort_values("Date").reset_index(drop=True)

    r = ndx["NDX"].pct_change().fillna(0.0).values

    qqq_synth = np.cumprod(1 + r)                 # 1배(QQQ 근사)
    qld_synth = np.cumprod(1 + 2 * r)              # 2배(QLD 근사, 비용 無)
    tqqq_synth = np.cumprod(1 + 3 * r)             # 3배(TQQQ 근사, 비용 無)

    df = pd.DataFrame({
        "Date": ndx["Date"],
        "QQQ": qqq_synth,
        "QLD": qld_synth,
        "TQQQ": tqqq_synth,
    })
    return df


def validate_synthetic_vs_real():
    """2010-2026 구간에서 합성 시계열과 실제 QQQ/QLD/TQQQ 수익률이 방향/크기 면에서
    합리적으로 유사한지 간단 검증(완전히 같을 수는 없음 - 실제는 비용/추적오차 포함)."""
    synth = build_synthetic_prices()
    real = be.load_prices()

    synth_sub = synth[synth["Date"] >= "2010-02-11"].reset_index(drop=True)
    real_sub = real.reset_index(drop=True)

    merged = pd.merge(synth_sub, real_sub, on="Date", suffixes=("_synth", "_real"))
    out = {}
    for asset in ["QQQ", "QLD", "TQQQ"]:
        s_ret = merged[f"{asset}_synth"].iloc[-1] / merged[f"{asset}_synth"].iloc[0] - 1
        r_ret = merged[f"{asset}_real"].iloc[-1] / merged[f"{asset}_real"].iloc[0] - 1
        out[asset] = {"합성_총수익률(%)": s_ret * 100, "실제_총수익률(%)": r_ret * 100}
    return pd.DataFrame(out).T


def run_extended_backtest():
    synth = build_synthetic_prices()
    dates = synth["Date"]
    price_mat = synth[be.ASSETS].values
    returns = np.zeros_like(price_mat)
    returns[1:, :] = price_mat[1:, :] / price_mat[:-1, :] - 1.0

    # 무위험금리: 1985년 이전 FRED 데이터 없음 -> 2010년 이전 구간은 DGS3MO 최초값으로 backfill
    rf_raw = pd.read_csv(os.path.join(DATA_DIR, "DGS3MO.csv"))
    rf_raw["Date"] = pd.to_datetime(rf_raw["Date"])
    rf_raw = rf_raw.sort_values("Date")
    rf_aligned = pd.merge_asof(pd.DataFrame({"Date": dates}), rf_raw, on="Date", direction="backward")
    rf_aligned["DGS3MO"] = rf_aligned["DGS3MO"].bfill().ffill()
    rf_daily = (1 + rf_aligned["DGS3MO"].values / 100) ** (1 / be.TRADING_DAYS) - 1

    W = be.build_weight_grid(0.05)
    date_index = pd.DatetimeIndex(dates)
    rebal_freqs = {"없음": None, "3개월": 3, "6개월": 6, "12개월": 12}

    rows = []
    V_store = {}
    for freq_label, freq_months in rebal_freqs.items():
        flags = be.rebalance_flags(date_index, freq_months)
        V, Leff = be.simulate(returns, W, flags)
        V_store[freq_label] = V
        for s in range(len(W)):
            w1, w2, w3 = W[s]
            metrics = be.compute_metrics(V[:, s], Leff[:, s], rf_daily)
            row = {
                "전략ID": f"{w1:.2f}_{w2:.2f}_{w3:.2f}_{freq_label}",
                "QQQ비중": w1, "QLD비중": w2, "TQQQ비중": w3,
                "리밸런싱주기": freq_label,
                "초기Leff": round(w1 * 1 + w2 * 2 + w3 * 3, 4),
            }
            row.update(metrics)
            rows.append(row)

    ext_df = pd.DataFrame(rows)
    ext_df.to_csv(os.path.join(OUT_DIR, "extended_1985_strategies_metrics.csv"), index=False, encoding="utf-8-sig")

    return ext_df, V_store, dates, W, date_index


def extended_crisis_analysis(V_store, date_index, W):
    """1985년 확장 데이터 기준, 닷컴버블/금융위기 포함 6개 위기구간 성과."""
    crisis_periods = [
        {"name": "1987_블랙먼데이", "start": "1987-09", "end": "1987-12"},
        {"name": "닷컴버블_붕괴", "start": "2000-03", "end": "2002-10"},
        {"name": "글로벌금융위기", "start": "2007-10", "end": "2009-03"},
        {"name": "2018_4분기_급락", "start": "2018-10", "end": "2018-12"},
        {"name": "코로나_급락", "start": "2020-02", "end": "2020-03"},
        {"name": "2022_금리인상_하락장", "start": "2021-11", "end": "2022-12"},
        {"name": "2025_관세_충격", "start": "2025-02", "end": "2025-04"},
    ]
    rows = []
    for period in crisis_periods:
        start_date = pd.Period(period["start"], freq="M").start_time
        end_date = pd.Period(period["end"], freq="M").end_time
        mask = (date_index >= start_date) & (date_index <= end_date)
        idxs = np.where(mask)[0]
        if len(idxs) == 0:
            continue
        i0, i1 = idxs[0], idxs[-1]
        for freq_label, V in V_store.items():
            for s in range(len(W)):
                w1, w2, w3 = W[s]
                v_seg = V[i0:i1 + 1, s]
                period_return = (v_seg[-1] / v_seg[0] - 1) * 100
                mdd_seg, _, _ = be.max_drawdown_and_duration(v_seg)
                rows.append({
                    "위기구간": period["name"], "QQQ비중": w1, "QLD비중": w2, "TQQQ비중": w3,
                    "리밸런싱주기": freq_label, "구간수익률(%)": period_return, "구간내MDD(%)": mdd_seg,
                })
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------
# B. 투자자 낙폭 허용도별 전략 참고표
# ----------------------------------------------------------------------

def drawdown_tolerance_table(df_all: pd.DataFrame, tolerances=(20, 30, 40, 50, 60, 70, 80)):
    rows = []
    for tol in tolerances:
        feasible = df_all[df_all["MDD(%)"].abs() <= tol]
        if feasible.empty:
            continue
        best = feasible.loc[feasible["CAGR(%)"].idxmax()]
        rows.append({
            "낙폭허용도(MDD 한도, %)": tol,
            "추천전략": best["전략ID"],
            "QQQ비중": best["QQQ비중"], "QLD비중": best["QLD비중"], "TQQQ비중": best["TQQQ비중"],
            "리밸런싱주기": best["리밸런싱주기"],
            "초기Leff": best["초기Leff"],
            "CAGR(%)": best["CAGR(%)"],
            "실제MDD(%)": best["MDD(%)"],
            "Sharpe": best["Sharpe"],
            "Calmar": best["Calmar"],
        })
    return pd.DataFrame(rows)


def main():
    print("[A] 합성(가설적 확장) 데이터 검증 중...")
    validation = validate_synthetic_vs_real()
    validation.to_csv(os.path.join(OUT_DIR, "synthetic_validation.csv"), encoding="utf-8-sig")
    print(validation)

    print("\n[A] 1985~2026 확장 백테스트 실행 중 (924개 전략)...")
    ext_df, V_store, dates, W, date_index = run_extended_backtest()
    print(f"  -> 완료. 분석기간: {dates.iloc[0].date()} ~ {dates.iloc[-1].date()} ({len(dates)}거래일)")

    print("[A] 확장 위기구간(닷컴버블/금융위기 포함) 분석 중...")
    ext_crisis = extended_crisis_analysis(V_store, pd.DatetimeIndex(dates), W)
    ext_crisis.to_csv(os.path.join(OUT_DIR, "extended_crisis_all_strategies.csv"), index=False, encoding="utf-8-sig")

    # 단일자산 기준 위기구간 요약 (닷컴/금융위기 임팩트 체크)
    single = ext_crisis[((ext_crisis["QQQ비중"] == 1.0) | (ext_crisis["QLD비중"] == 1.0) | (ext_crisis["TQQQ비중"] == 1.0))
                          & (ext_crisis["리밸런싱주기"] == "없음")]
    single_summary = single.pivot_table(index="위기구간", columns=["QQQ비중", "QLD비중", "TQQQ비중"],
                                          values=["구간수익률(%)", "구간내MDD(%)"])
    print("\n[단일자산 위기구간 요약]")
    print(single[["위기구간", "QQQ비중", "QLD비중", "TQQQ비중", "구간수익률(%)", "구간내MDD(%)"]].to_string(index=False))

    print("\n[B] 투자자 낙폭 허용도별 전략 참고표 생성 중 (실데이터 2010~2026 기준)...")
    real_df = pd.read_csv(os.path.join(OUT_DIR, "all_strategies_metrics.csv"))
    tol_table = drawdown_tolerance_table(real_df)
    tol_table.to_csv(os.path.join(OUT_DIR, "투자자_낙폭허용도별_전략참고표.csv"), index=False, encoding="utf-8-sig")
    print(tol_table.to_string(index=False))

    # 확장데이터 기준 참고표도 추가 (닷컴버블/금융위기 포함한 강건성 체크용)
    # 확장 데이터는 닷컴버블 포함으로 모든 전략의 MDD가 매우 커서(최소 -82.9%) 허용도 구간을 넓게 설정
    tol_table_ext = drawdown_tolerance_table(ext_df, tolerances=(50, 60, 70, 80, 85, 90, 95, 99))
    tol_table_ext.to_csv(os.path.join(OUT_DIR, "투자자_낙폭허용도별_전략참고표_확장데이터기준.csv"), index=False, encoding="utf-8-sig")

    print("\n모든 추가 분석 완료.")
    return ext_df, ext_crisis, tol_table, tol_table_ext, validation


if __name__ == "__main__":
    main()
