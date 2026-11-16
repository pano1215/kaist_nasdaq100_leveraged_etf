"""
Nasdaq100 레버리지 ETF 혼합전략 백테스트 엔진

QQQ(1배)/QLD(2배)/TQQQ(3배)를 5% 단위로 혼합(231개 조합) x 리밸런싱 4종(없음/3개월/6개월/12개월)
= 924개 전략을 2010-02 ~ 2026-08 일별 데이터로 백테스트.
"""

import os
import itertools
import numpy as np
import pandas as pd

# ----------------------------------------------------------------------
# 0. 공통 설정 
# ----------------------------------------------------------------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__)) # 현재 경로 
DATA_DIR = os.path.join(BASE_DIR, "data") # 읽어올 data 경로
OUT_DIR = os.path.join(BASE_DIR, "results") # 결과를 저장 할 경로 
os.makedirs(OUT_DIR, exist_ok=True)

ASSETS = ["QQQ", "QLD", "TQQQ"] 
LEVERAGE = np.array([1.0, 2.0, 3.0]) # 레버리지 1 2 3배 
TRADING_DAYS = 252 # 연간 거래일수(미국 주식 기준)

# ----------------------------------------------------------------------
# 1. 데이터 로드
# ----------------------------------------------------------------------
# csv 파일에서 데이터 가져옴 
def load_prices():
    df = pd.read_csv(os.path.join(DATA_DIR, "prices_merged.csv"))
    df["Date"] = pd.to_datetime(df["Date"])
    df = df.sort_values("Date").reset_index(drop=True)
    df = df.rename(columns={
        "QQQ_AdjClose": "QQQ", "QLD_AdjClose": "QLD", "TQQQ_AdjClose": "TQQQ"
    })
    return df[["Date", "QQQ", "QLD", "TQQQ"]]

# 무위험금리(DGS3MO)를 ETF 거래일에 맞춰 정리
# 연 금리를 하루치 수익률로 변환 
def load_riskfree(dates: pd.Series) -> pd.Series:
    rf = pd.read_csv(os.path.join(DATA_DIR, "DGS3MO.csv"))
    rf["Date"] = pd.to_datetime(rf["Date"])
    rf = rf.sort_values("Date")
    rf_aligned = pd.merge_asof(
        pd.DataFrame({"Date": dates}), rf, on="Date", direction="backward"
    )
    rf_aligned["DGS3MO"] = rf_aligned["DGS3MO"].ffill().bfill()
    # 연율(%) -> 일별 복리 환산
    rf_daily = (1 + rf_aligned["DGS3MO"].values / 100) ** (1 / TRADING_DAYS) - 1
    return rf_daily


# ----------------------------------------------------------------------
# 2. 전략(가중치) 그리드: 5% 단위, 합계 100% => 231개
# ----------------------------------------------------------------------
# QQQ, QLD, TQQQ의 비중을 5% 단위로 나눠 합이 100%가 되는 모든 조합 생성 
def build_weight_grid(step: float = 0.05):
    n_steps = round(1 / step)  # 20
    combos = []
    for i in range(n_steps + 1):
        for j in range(n_steps + 1 - i):
            k = n_steps - i - j
            combos.append((i * step, j * step, k * step))
    return np.array(combos)  # shape (231, 3)


# ----------------------------------------------------------------------
# 3. 리밸런싱 일정 생성
# ----------------------------------------------------------------------
# 시간이 지남에 따라 비중이 달라지기 때문에
# 리밸런싱 주기를 설정하여 일정에 따라 비중을 조정하는 불리언 배열 생성
def rebalance_flags(dates: pd.DatetimeIndex, freq_months):
    """freq_months: None(없음) / 3 / 6 / 12. 각 리밸런싱 시점에 True인 불리언 배열 반환."""
    n = len(dates)
    flags = np.zeros(n, dtype=bool)
    if freq_months is None:
        return flags

    start = dates[0]
    k = 1
    while True:
        target = start + pd.DateOffset(months=freq_months * k)
        if target > dates[-1]:
            break
        idx = dates.searchsorted(target)
        if idx >= n:
            break
        flags[idx] = True
        k += 1
    return flags


# ----------------------------------------------------------------------
# 4. 포트폴리오 시뮬레이션 (일별 드리프트 + 주기적 리밸런싱)
# ----------------------------------------------------------------------

def simulate(returns: np.ndarray, W: np.ndarray, flags: np.ndarray):
    """
    returns : (n,3) 일별 단순수익률 (t=0행은 미사용, 1부터 유효)
    W       : (S,3) 전략별 목표비중
    flags   : (n,) 리밸런싱 여부

    반환: V (n,S) 포트폴리오 가치(시작=1.0), Leff (n,S) 시점별 유효 레버리지
    """
    n = returns.shape[0] # 거래일 수
    S = W.shape[0] # 전략 수

    V = np.ones((n, S)) # 전략별 포트폴리오 가치 경로. 시작은 1.0
    Leff = np.ones((n, S)) * (W @ LEVERAGE)[None, :] # 전략별 유효 레버리지 경로

    w_cur = W.copy() # 현재 보유 비중. 처음에는 목표 비중(W)과 같고, 매일 수익률에 따라 바뀜
    v = np.ones(S) # 전략별 현재 가치. 처음에는 전부 1.0

    for t in range(1, n): # 날짜
        r_t = returns[t, :] # (3,), 오늘 세 ETF의 수익률
        port_r = w_cur @ r_t # (S,), 오늘 전략별 포트폴리오 수익률
        v = v * (1 + port_r)
        #        자산별 가치 증가             / 전체 가치
        w_drift = w_cur * (1 + r_t)[None, :] / (1 + port_r)[:, None] # 오늘 자산별로 가치가 얼마나 불었는지 반영한 새 비중
        if flags[t]:
            w_cur = W.copy() # 목표 비중으로 되돌림
        else:
            w_cur = w_drift # 틀어진 채로 둠
        V[t, :] = v
        Leff[t, :] = w_cur @ LEVERAGE

    return V, Leff


# ----------------------------------------------------------------------
# 5. 성과지표 계산
# ----------------------------------------------------------------------
# 최대낙폭(MDD)
# 그 낙폭이 시작해서 회복될 때까지 걸린 기간
# 회복했는지 여부
# 를 산출하는 함수 
def max_drawdown_and_duration(V: np.ndarray):
    """
    V : 한 전략의 포트폴리오 가치(자산 가치)를 날짜 순서대로 나열한 시계열
    """
    cummax = np.maximum.accumulate(V) # 시점마다 그때까지의 역대 최고값
    dd = V / cummax - 1.0 # 각 시점이 직전 고점보다 몇 % 아래에 있는지 계산 
    trough_idx = int(np.argmin(dd)) # 낙폭이 가장 큰 날짜
    mdd = dd[trough_idx] # 최대낙폭

    # 트로프 이전의 최근 peak 지점
    peak_val = cummax[trough_idx] # 저점 시점에서의 직전 고점 값
    peak_idx = int(np.where(V[:trough_idx + 1] == peak_val)[0][-1]) # 저점 이전에 peak_val과 같은 값이 여러개 있을 수 있으므로 마지막 인덱스를 선택

    # 회복 시점 탐색 (peak 이후 V가 다시 peak_val 이상이 되는 첫 시점)
    recovery_idx = None
    after = V[trough_idx:] # 저점 이후의 가치 구간
    rec = np.where(after >= peak_val)[0] # 이전 고점 값 이상으로 회복한 날
    if len(rec) > 0:
        recovery_idx = trough_idx + int(rec[0]) # 그 중 처음으로 돌아온 날, 회복한 일자가 복수일 수 있기 때문

    if recovery_idx is not None: # 회복했다면
        duration = recovery_idx - peak_idx # 고점 ~ 회복일까지의 거래일 수
        recovered = True
    else: # 회복 못 함
        duration = (len(V) - 1) - peak_idx # 고점 ~ 데이터 마지막 날까지의 거래일 수
        recovered = False

    return mdd * 100, duration, recovered

# 어느 날 투자를 시작하든, 정해진 기간(window)만큼 보유했을 때 나온 수익률 중 가장 나빴던 값 구하기 
def rolling_worst_return(V: np.ndarray, window_days: int):
    """
    V : 전략의 가치 경로 (시작 1.0)
    window_days : 몇 거래일 동안 보유했을 때의 수익률을 계산할지
    """
    if len(V) <= window_days: # 데이터가 부족한 경우
        return np.nan # nan 으로 처리 
    rel = V[window_days:] / V[:-window_days] - 1.0 # 모든 시작일의 기간 수익률 계산
    return np.min(rel) * 100


def compute_metrics(V: np.ndarray, Leff: np.ndarray, rf_daily: np.ndarray, n_days_year=TRADING_DAYS):
    """
    V : 전략의 가치 경로 (시작 1.0)
    Leff : 날짜별 유효 레버리지 경로
    rf_daily : 날짜별 무위험 일수익률 (load_riskfree의 결과)
    n_days_year : 1년 거래일 수 (기본 252)
    """
    n = len(V)
    daily_ret = V[1:] / V[:-1] - 1.0 # 오늘 가치 ÷ 어제 가치 − 1

    years = (n - 1) / n_days_year # 전체 투자 기간(년)
    cagr = (V[-1] / V[0]) ** (1 / years) - 1 if years > 0 else np.nan # 연평균수익률
    arith_mean_annual = np.mean(daily_ret) * n_days_year
    vol_annual = np.std(daily_ret, ddof=1) * np.sqrt(n_days_year) # 일별 수익률의 표준편차에 √252를 곱해 연 변동성으로 변환 

    # MDD, 낙폭 지속기간, 회복 여부
    mdd, dd_duration, recovered = max_drawdown_and_duration(V)

    # 하루 손실 위험
    var95 = np.percentile(daily_ret, 5) * 100
    cvar95 = np.mean(daily_ret[daily_ret <= np.percentile(daily_ret, 5)]) * 100

    # 위험조정수익 지표
    excess = daily_ret - rf_daily[1:]
    sharpe = (np.mean(excess) * n_days_year) / vol_annual if vol_annual > 0 else np.nan

    downside = daily_ret[daily_ret < 0]
    downside_vol = np.std(downside, ddof=1) * np.sqrt(n_days_year) if len(downside) > 1 else np.nan
    sortino = (np.mean(excess) * n_days_year) / downside_vol if downside_vol and downside_vol > 0 else np.nan

    calmar = cagr / abs(mdd / 100) if mdd != 0 else np.nan

    # 최악의 보유 수익률
    worst_1y = rolling_worst_return(V, n_days_year) # 252일
    worst_3y = rolling_worst_return(V, n_days_year * 3) # 756일
    worst_5y = rolling_worst_return(V, n_days_year * 5) # 1,260일

    return {
        "CAGR(%)": cagr * 100,
        "산술평균수익률(%)": arith_mean_annual * 100,
        "변동성끌림(%)": arith_mean_annual * 100 - cagr * 100,
        "연변동성(%)": vol_annual * 100,
        "MDD(%)": mdd,
        "낙폭지속기간(거래일)": dd_duration,
        "MDD회복여부": recovered,
        "VaR95(%)": var95,
        "CVaR95(%)": cvar95,
        "Sharpe": sharpe,
        "Sortino": sortino,
        "Calmar": calmar,
        "최악1년수익률(%)": worst_1y,
        "최악3년수익률(%)": worst_3y,
        "최악5년수익률(%)": worst_5y,
        "평균Leff": np.mean(Leff),
        "최대Leff": np.max(Leff),
        "최소Leff": np.min(Leff),
    }


# ----------------------------------------------------------------------
# 6. 메인 
# ----------------------------------------------------------------------

def main():
    # 데이터 준비
    prices = load_prices() # QQQ, QLD, TQQQ
    dates = prices["Date"] # 거래일 목록
    rf_daily = load_riskfree(dates) # 거래일에 맞춘 무위험 일수익률

    price_mat = prices[ASSETS].values  # (n,3), QQQ,QLD,TQQQ의 일별 종가 배열
    returns = np.zeros_like(price_mat) # 가격 배열과 같은 크기의 0으로 찬 배열
    returns[1:, :] = price_mat[1:, :] / price_mat[:-1, :] - 1.0 # 1일차부터 오늘 가격 ÷ 어제 가격 − 1로 일별 수익률 배열

    W = build_weight_grid(0.05)  # (231,3)
    print(f"전략(가중치 조합) 수: {len(W)}")
    print(f"분석 기간: {dates.iloc[0].date()} ~ {dates.iloc[-1].date()} ({len(dates)}거래일)")

    rebal_freqs = {"없음": None, "3개월": 3, "6개월": 6, "12개월": 12} # 리밸런싱 규칙

    all_rows = [] # 전략별 성과지표 리스트
    all_value_series = {}   # key: (w1,w2,w3,freq_label) -> V array
    all_leff_series = {}

    date_index = pd.DatetimeIndex(dates) # 날짜 타임 변경 

    for freq_label, freq_months in rebal_freqs.items(): # 리밸런싱 규칙 적용 
        print(f"시뮬레이션 중: 리밸런싱={freq_label} ...")
        flags = rebalance_flags(date_index, freq_months) # 리밸런싱할 날짜
        V, Leff = simulate(returns, W, flags) # 시뮬레이션 결과

        for s in range(len(W)):
            w1, w2, w3 = W[s] # 전략 비중 (QQQ, QLD, TQQQ)
            metrics = compute_metrics(V[:, s], Leff[:, s], rf_daily) 
            row = {
                "전략ID": f"{w1:.2f}_{w2:.2f}_{w3:.2f}_{freq_label}",
                "QQQ비중": w1, "QLD비중": w2, "TQQQ비중": w3,
                "리밸런싱주기": freq_label,
                "초기Leff": w1 * 1 + w2 * 2 + w3 * 3,
            }
            row.update(metrics)
            all_rows.append(row) 

            key = (round(w1, 2), round(w2, 2), round(w3, 2), freq_label)
            all_value_series[key] = V[:, s]
            all_leff_series[key] = Leff[:, s]

    results_df = pd.DataFrame(all_rows)
    results_df.to_csv(os.path.join(OUT_DIR, "all_strategies_metrics.csv"), index=False, encoding="utf-8-sig")
    print(f"\n총 {len(results_df)}개 전략 결과 저장 완료 -> all_strategies_metrics.csv")

    np.save(os.path.join(OUT_DIR, "dates.npy"), dates.values)

    return results_df, all_value_series, all_leff_series, dates, rf_daily, W


if __name__ == "__main__":
    main()
