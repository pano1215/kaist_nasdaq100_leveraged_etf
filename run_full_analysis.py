"""
가설 검증 파일 
- H1: 초기 Leff=2.0 그룹 - QLD 단일 보유 vs 혼합전략 비교
- H2: 리밸런싱 주기 효과 (동일 가중치조합, 주기만 변화)
- H3: 변동성, MDD, 낙폭 지속기간을 기준으로 한 조합은 서로 다름 
"""

import os
import numpy as np
import pandas as pd

# 백 테스트 엔진 가져오기 
import backtest_engine as be

# ----------------------------------------------------------------------
# 0. 공통 설정 
# ----------------------------------------------------------------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__)) # 현재 경로 
OUT_DIR = os.path.join(BASE_DIR, "results") # 결과를 저장 할 경로 
os.makedirs(OUT_DIR, exist_ok=True)

# ----------------------------------------------------------------------
# 1. 비지배 전략 반환 
# ----------------------------------------------------------------------

def pareto_frontier(df: pd.DataFrame, risk_col: str, return_col: str = "CAGR(%)"):
    d = df[[ "전략ID", risk_col, return_col]].copy()
    d["risk_abs"] = d[risk_col].abs() # 위험을 절대값으로 변환 
    # 위험이 같은 전략끼리는 수익률이 높은 것이 먼저 오도록 정렬
    # (그렇지 않으면 낙폭지속기간처럼 동률이 많은 축에서 지배당하는 전략이 프론티어에 섞임)
    d = d.sort_values(["risk_abs", return_col], ascending=[True, False])

    # risk_col 기준으로 오름차순 정렬 후, return_col 기준으로 최대값을 가지는 전략만 선택
    # 위험이 낮은 쪽부터 훑으며 최고 수익을 갱신하는 전략만 남기기
    best_return = -np.inf
    keep_idx = []
    for idx, row in d.iterrows():
        if row[return_col] > best_return:
            keep_idx.append(idx)
            best_return = row[return_col]
    return df.loc[keep_idx].sort_values("risk_abs" if False else risk_col)

# ----------------------------------------------------------------------
# 2. 메인 
# ----------------------------------------------------------------------

def main():
    # ----------------------------------------------------------------------
    # 2-0. 공통 설정  
    # ----------------------------------------------------------------------

    prices = be.load_prices() # 가격 가져오기 
    dates = prices["Date"] # 거래일 세팅
    rf_daily = be.load_riskfree(dates) # 무위험 일수익률 가져오기
    price_mat = prices[be.ASSETS].values # 가격 배열 (n,3) [QQQ, QLD, TQQQ]
    returns = np.zeros_like(price_mat) # (n,3) 크기의 0으로 찬 배열 생성
    returns[1:, :] = price_mat[1:, :] / price_mat[:-1, :] - 1.0 # 1일차부터 오늘 가격 ÷ 어제 가격 − 1로 일별 수익률 배열

    W = be.build_weight_grid(0.05) # (231,3) 크기의 가중치 조합 생성
    date_index = pd.DatetimeIndex(dates) # 날짜 타입 변환 
    rebal_freqs = {"없음": None, "3개월": 3, "6개월": 6, "12개월": 12} # 리밸런싱 주기 세팅 

    # ----------------------------------------------------------------------
    # 2-1. 리밸런싱 적용  
    # ----------------------------------------------------------------------

    all_rows = [] # 전략별 성과지표 담기 
    V_store = {} # (freq_label) -> V matrix (n, 231), 규칙별 가치 경로 표 
    Leff_store = {} # 레버리지

    for freq_label, freq_months in rebal_freqs.items(): # 리밸런싱 규칙 적용
        flags = be.rebalance_flags(date_index, freq_months) # 리밸런싱할 날짜 플래그 생성
        V, Leff = be.simulate(returns, W, flags) # 시뮬레이션 수행
        V_store[freq_label] = V # 규칙별로 가치가 어떻게 달라지는지 저장
        Leff_store[freq_label] = Leff # 날짜에 따라 레버리지가 어떻게 달라지는지 저장 
        for s in range(len(W)): # s번째 전략의 목표 비중
            w1, w2, w3 = W[s]
            metrics = be.compute_metrics(V[:, s], Leff[:, s], rf_daily)
            row = {
                "전략ID": f"{w1:.2f}_{w2:.2f}_{w3:.2f}_{freq_label}",
                "QQQ비중": w1, "QLD비중": w2, "TQQQ비중": w3,
                "리밸런싱주기": freq_label,
                "초기Leff": round(w1 * 1 + w2 * 2 + w3 * 3, 4),
            }
            row.update(metrics)
            all_rows.append(row)

    # 924개 전략 결과표 저장
    results_df = pd.DataFrame(all_rows)
    results_df.to_csv(os.path.join(OUT_DIR, "all_strategies_metrics.csv"), index=False, encoding="utf-8-sig")
    print(f"[1/7] 924개 전략 백테스트 완료")

    # ----------------------------------------------------------------------
    # 2-2. 가설검증 
    # ----------------------------------------------------------------------

    # 다른 전략에 지배당하지 않는 전략 저장 
    frontier_vol = pareto_frontier(results_df, "연변동성(%)")
    frontier_mdd = pareto_frontier(results_df, "MDD(%)")
    frontier_dur = pareto_frontier(results_df, "낙폭지속기간(거래일)")

    frontier_vol.to_csv(os.path.join(OUT_DIR, "frontier_변동성기준.csv"), index=False, encoding="utf-8-sig")
    frontier_mdd.to_csv(os.path.join(OUT_DIR, "frontier_MDD기준.csv"), index=False, encoding="utf-8-sig")
    frontier_dur.to_csv(os.path.join(OUT_DIR, "frontier_낙폭지속기간기준.csv"), index=False, encoding="utf-8-sig")
    print(f"[2/7] 효율적 프론티어: 변동성축 {len(frontier_vol)}개 / MDD축 {len(frontier_mdd)}개 / 낙폭지속기간축 {len(frontier_dur)}개 전략")

    # H1: 레버리지 2.0 그룹
    g2 = results_df[np.isclose(results_df["초기Leff"], 2.0)].copy()
    g2["유형"] = np.where((g2["QLD비중"] == 1.0), "QLD단일보유", "혼합전략")
    g2.to_csv(os.path.join(OUT_DIR, "H1_leverage2_group.csv"), index=False, encoding="utf-8-sig")

    h1_summary = g2.groupby(["유형", "리밸런싱주기"]).agg(
        전략수=("전략ID", "count"),
        평균CAGR=("CAGR(%)", "mean"),
        평균MDD=("MDD(%)", "mean"),
        평균낙폭지속기간=("낙폭지속기간(거래일)", "mean"),
        평균Calmar=("Calmar", "mean"),
    ).reset_index()
    h1_summary.to_csv(os.path.join(OUT_DIR, "H1_summary.csv"), index=False, encoding="utf-8-sig")
    print(f"[3/7] H1(레버리지 2.0 그룹) 비교 완료: {len(g2)}개 전략")

    # 1.5배, 2.5배 그룹 저장 
    for lev in [1.5, 2.5]:
        gl = results_df[np.isclose(results_df["초기Leff"], lev)].copy()
        gl.to_csv(os.path.join(OUT_DIR, f"leverage{str(lev).replace('.','_')}_group.csv"), index=False, encoding="utf-8-sig")
    
    # H2: 리밸런싱 주기 효과 (동일 가중치조합, 주기만 변화)
    pivot_cagr = results_df.pivot_table(index=["QQQ비중", "QLD비중", "TQQQ비중"], columns="리밸런싱주기", values="CAGR(%)")
    pivot_mdd = results_df.pivot_table(index=["QQQ비중", "QLD비중", "TQQQ비중"], columns="리밸런싱주기", values="MDD(%)")
    pivot_cagr.columns = [f"CAGR_{c}" for c in pivot_cagr.columns]
    pivot_mdd.columns = [f"MDD_{c}" for c in pivot_mdd.columns]
    h2 = pd.concat([pivot_cagr, pivot_mdd], axis=1).reset_index()
    h2["초기Leff"] = h2["QQQ비중"] * 1 + h2["QLD비중"] * 2 + h2["TQQQ비중"] * 3
    h2["CAGR_범위(12개월-없음)"] = h2.get("CAGR_12개월", np.nan) - h2.get("CAGR_없음", np.nan)
    h2["MDD_범위(12개월-없음)"] = h2.get("MDD_12개월", np.nan) - h2.get("MDD_없음", np.nan)
    h2.to_csv(os.path.join(OUT_DIR, "H2_rebalancing_effect.csv"), index=False, encoding="utf-8-sig")
    print(f"[4/7] H2(리밸런싱 주기 효과) 분석 완료: {len(h2)}개 가중치조합")

    # H3: 변동성, MDD, 낙폭 지속기간을 기준으로 한 조합은 서로 다름 
    set_vol = set(frontier_vol["전략ID"]) 
    set_mdd = set(frontier_mdd["전략ID"])
    set_dur = set(frontier_dur["전략ID"])

    # H3: 위험척도에 따라 효율적 전략이 달라지는가
    # 자카드 유사도 함수 = 교집합 크기 ÷ 합집합 크기
    def jaccard(a, b):
        return len(a & b) / len(a | b) if len(a | b) > 0 else np.nan

    # H3 결과표 생성
    h3 = pd.DataFrame([
        {"비교": "변동성 vs MDD", "자카드유사도": jaccard(set_vol, set_mdd), "교집합수": len(set_vol & set_mdd)},
        {"비교": "변동성 vs 낙폭지속기간", "자카드유사도": jaccard(set_vol, set_dur), "교집합수": len(set_vol & set_dur)},
        {"비교": "MDD vs 낙폭지속기간", "자카드유사도": jaccard(set_mdd, set_dur), "교집합수": len(set_mdd & set_dur)},
    ])
    h3.to_csv(os.path.join(OUT_DIR, "H3_frontier_overlap.csv"), index=False, encoding="utf-8-sig")
    print(f"[5/7] H3(위험척도 의존성) 분석 완료")

    # ----------------------------------------------------------------------
    # 2-3. 위기구간 적용 
    # ----------------------------------------------------------------------

    # 위기구간 성과 분석 
    crisis_periods = [
        {"name": "2018_4분기_급락", "start": "2018-10", "end": "2018-12"},
        {"name": "코로나_급락", "start": "2020-02", "end": "2020-03"},
        {"name": "2022_금리인상_하락장", "start": "2021-11", "end": "2022-12"},
        {"name": "2025_관세_충격", "start": "2025-02", "end": "2025-04"},
    ]

    crisis_rows = []
    for period in crisis_periods: # 위기구간별로 성과 분석
        start_date = pd.Period(period["start"], freq="M").start_time # 월단위 시작일자
        end_date = pd.Period(period["end"], freq="M").end_time # 월단위 종료일자
        mask = (date_index >= start_date) & (date_index <= end_date) # 위기구간에 해당하는 날짜 생성
        idxs = np.where(mask)[0] # 위기구간에 해당하는 인덱스 추출
        if len(idxs) == 0: # 위기구간에 해당하는 날짜가 없으면 패스 
            continue
        i0, i1 = idxs[0], idxs[-1] # 위기구간 시작/종료 인덱스

        for freq_label in rebal_freqs: # 리밸런싱 주기별로 위기구간 성과 분석
            V = V_store[freq_label] # 위기구간에 해당하는 가치 경로 추출
            for s in range(len(W)): # 전략별로 위기구간 성과 분석
                w1, w2, w3 = W[s] # 전략별 목표 비중
                v_seg = V[i0:i1 + 1, s] # 위기구간에 해당하는 가치 경로 추출
                period_return = (v_seg[-1] / v_seg[0] - 1) * 100 # 위기구간 수익률 계산
                mdd_seg, _, _ = be.max_drawdown_and_duration(v_seg) # 위기구간 MDD 계산
                crisis_rows.append({ # 결과 붙이기 
                    "위기구간": period["name"],
                    "QQQ비중": w1, "QLD비중": w2, "TQQQ비중": w3,
                    "리밸런싱주기": freq_label,
                    "구간수익률(%)": period_return,
                    "구간내MDD(%)": mdd_seg,
                })
    crisis_df = pd.DataFrame(crisis_rows)
    crisis_df.to_csv(os.path.join(OUT_DIR, "crisis_all_strategies.csv"), index=False, encoding="utf-8-sig")
    print(f"[6/7] 위기구간 성과(전체 전략) 분석 완료: {len(crisis_df)}행")
    
    # ----------------------------------------------------------------------
    # 2-4. H2의 간겅성 분석 
    # ----------------------------------------------------------------------

    sub_periods = [
        ("2010-2015", "2010-02-01", "2015-12-31"),
        ("2016-2020", "2016-01-01", "2020-12-31"),
        ("2021-2026", "2021-01-01", "2026-08-31"),
    ]
    sub_rows = [] # 결과 담기 
    for label, s, e in sub_periods: # 하위기간별로 성과 분석
        mask = (date_index >= s) & (date_index <= e) # 하위기간에 해당하는 날짜 생성
        idxs = np.where(mask)[0] # 하위기간에 해당하는 인덱스 추출

        if len(idxs) < 2: # 하위기간에 해당하는 날짜가 2개 미만이면 패스
            continue # 날짜가 2개 미만이면, 값이 없다는 의미니까 
        i0, i1 = idxs[0], idxs[-1] # 하위기간 시작/종료 인덱스
        years = (i1 - i0) / be.TRADING_DAYS # 하위기간 길이(년) 계산

        for freq_label in rebal_freqs: # 리밸런싱 주기별로 하위기간 성과 분석
            V = V_store[freq_label] # 하위기간에 해당하는 가치 경로 추출

            for s_idx in range(len(W)): # 전략별로 하위기간 성과 분석
                w1, w2, w3 = W[s_idx] # 전략별 목표 비중
                v_seg = V[i0:i1 + 1, s_idx] # 하위기간에 해당하는 가치 경로 추출
                cagr = (v_seg[-1] / v_seg[0]) ** (1 / years) - 1 if years > 0 else np.nan # 하위기간 수익률 계산
                mdd_seg, _, _ = be.max_drawdown_and_duration(v_seg) # 하위기간 MDD 계산
                sub_rows.append({ # 결과 붙이기 
                    "하위기간": label,
                    "QQQ비중": w1, "QLD비중": w2, "TQQQ비중": w3,
                    "리밸런싱주기": freq_label,
                    "CAGR(%)": cagr * 100,
                    "MDD(%)": mdd_seg,
                })
    sub_df = pd.DataFrame(sub_rows)
    sub_df.to_csv(os.path.join(OUT_DIR, "subperiod_robustness.csv"), index=False, encoding="utf-8-sig")
    print(f"[7/7] 하위기간 강건성 분석 완료: {len(sub_df)}행")

    # 결과 반환 
    return results_df, frontier_vol, frontier_mdd, frontier_dur, V_store, dates, W


if __name__ == "__main__":
    main()
