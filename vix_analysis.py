"""
중간발표 피드백 반영: 시장상황(VIX) 연동 전략 비교 분석

[피드백 -> 구현 대응]
 Q1. "시장상황에 맞는 레버리지를 추천해주는 방식이 낫지 않나"
     -> VIX 수준에 따라 리밸런싱/목표 레버리지를 바꾸는 규칙을 추가한다.
 Q2. "레버리지를 낮춘 게 아니라 낮아진 것 아니냐, 더 낮춰야 하지 않나"
     -> [VIX디레버리징] VIX가 상단을 넘으면 목표 비중 자체를 한 단계 낮춘다
        (TQQQ->QLD, QLD->QQQ). 단순히 원래 비중으로 되돌리는 [VIX이벤트]와 구분한다.
 Q3. "TQQQ+무위험자산 혼합과 뭐가 다른가 / 위기 때 안전자산으로 옮기면 되지 않나"
     -> 벤치마크 [TQQQ+현금]: 초기 레버리지를 맞춘 TQQQ+단기국채(현금) 포트폴리오.
        VIX 상단 돌파 시 전액 현금으로 대피하는 전술적 전환 전략도 같은 엔진으로 비교한다.
 제안1. "VIX가 너무 오르거나 내리면 리밸런싱 -> 경우의 수 늘리기"
     -> 정기 주기 4종(없음/3/6/12개월) 각각에 VIX 규칙 12종을 결합해 리밸런싱 규칙을 52개로 확장.

[VIX 기준값] 분석기간(2010-02 ~ 2026-08) VIX 종가의 사분위수를 데이터에서 직접 계산해서 쓴다.
    Q1 = 하위 25% 값, Q2 = 중앙값, Q3 = 상위 25% 값, Q4 = 최댓값
    (계산된 값은 results/vix_기준값.csv 에 저장된다)

[리밸런싱 규칙 52개 = 정기 주기 4종 x (패시브 1 + VIX 규칙 12)]
  정기 주기   : 없음 / 3개월 / 6개월 / 12개월
  VIX 규칙    : (Qk = Q1, Q2, Q3, Q4)
    패시브           VIX를 보지 않음 (기존 연구)
    VIX이벤트_Qk     VIX가 Qk 이상 구간(또는 Q1 이하 구간)에 '진입'하면 원래 목표비중으로 리밸런싱
    VIX디레버리징_Qk  VIX가 Qk 이상인 동안 한 단계 낮은 비중 보유, 진정되면 원래 비중 복귀
    VIX양방향_Qk     Qk 이상에서는 한 단계 낮추고, Q1 이하(저변동성)에서는 한 단계 높임
  규칙 이름 예: "3개월+VIX디레버리징_Q3" = 3개월 정기 리밸런싱 + VIX Q3 기준 디레버리징
               "VIX디레버리징_Q3"       = 정기 리밸런싱 없이 VIX 규칙만 적용
  - 저변동성 기준은 Q1 로 고정한다. 단, 상단 기준이 Q1 인 규칙은 저변동성 구간을 두지 않는다.
  - 해제 기준: 고변동성은 VIX가 기준의 90% 아래로 내려오면, 저변동성은 기준의 110% 위로 올라가면 해제
    (경계에서 매매가 반복되는 것을 막기 위한 완충 구간)
  - Q4 는 최댓값이라 기간 중 하루만 해당한다. 그래서 VIX디레버리징_Q4 는 사실상 패시브와 같고,
    VIX양방향_Q4 는 "저변동성일 때 레버리지를 올리기만 하는" 규칙이 된다. 비교용으로 포함한다.

[선행편향 방지] VIX 신호는 전일 종가 기준으로 판단하고 당일 종가에 매매한다(1거래일 지연).

[실행] python vix_analysis.py
  - data/VIX.csv 가 없으면 FRED(VIXCLS)에서 자동으로 내려받는다.
  - 결과는 results/ 에 vix_ 로 시작하는 파일로 저장된다.
"""

import os
import numpy as np
import pandas as pd

import backtest_engine as be

# ----------------------------------------------------------------------
# 0. 공통 설정 (여기 숫자만 바꾸면 경우의 수를 조정할 수 있음)
# ----------------------------------------------------------------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
OUT_DIR = os.path.join(BASE_DIR, "results")
os.makedirs(OUT_DIR, exist_ok=True)

CAL_PERIODS = {"없음": None, "3개월": 3, "6개월": 6, "12개월": 12}   # 정기 리밸런싱 주기
VIX_QUANTILES = {"Q1": 0.25, "Q2": 0.50, "Q3": 0.75, "Q4": 1.00}   # 고변동성 진입 기준으로 쓸 사분위수
VIX_LOW_KEY = "Q1"          # 저변동성 진입 기준으로 쓸 사분위수
EXIT_BAND = 0.10            # 해제 완충: 고변동성은 기준x0.9 미만, 저변동성은 기준x1.1 초과에서 해제
COST_BPS = 0.0              # 리밸런싱 거래비용(거래금액 대비 bp). 기존 결과와 맞추려고 기본값 0

BENCH_LEVERAGES = [1.0, 1.5, 2.0, 2.5, 3.0]   # TQQQ+현금 벤치마크의 초기 레버리지
COMPARE_LEVERAGES = [1.5, 2.0, 2.5]           # 동일 초기 레버리지 비교표를 만들 그룹

ASSETS4 = ["QQQ", "QLD", "TQQQ", "현금"]
LEV4 = np.array([1.0, 2.0, 3.0, 0.0])

CRISIS_PERIODS = [
    ("2018_4분기_급락", "2018-10", "2018-12"),
    ("코로나_급락", "2020-02", "2020-03"),
    ("2022_금리인상_하락장", "2021-11", "2022-12"),
    ("2025_관세_충격", "2025-02", "2025-04"),
]


# ----------------------------------------------------------------------
# 1. VIX 데이터
# ----------------------------------------------------------------------

def load_vix(dates: pd.Series) -> np.ndarray:
    """VIX 종가를 ETF 거래일에 맞춰 반환. 파일이 없으면 FRED에서 내려받는다."""
    path = os.path.join(DATA_DIR, "VIX.csv")
    if not os.path.exists(path):
        import requests
        from io import StringIO

        print("data/VIX.csv 없음 -> FRED(VIXCLS)에서 내려받습니다.")
        url = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=VIXCLS&cosd=1990-01-02"
        resp = requests.get(url, timeout=30)
        resp.raise_for_status()
        raw = pd.read_csv(StringIO(resp.text))
        raw.columns = ["Date", "VIX"]
        raw.to_csv(path, index=False, encoding="utf-8-sig")

    vix = pd.read_csv(path)
    vix.columns = ["Date", "VIX"]
    vix["Date"] = pd.to_datetime(vix["Date"])
    vix["VIX"] = pd.to_numeric(vix["VIX"], errors="coerce")  # FRED 결측치('.') 처리
    vix = vix.dropna().sort_values("Date")

    aligned = pd.merge_asof(pd.DataFrame({"Date": dates}), vix, on="Date", direction="backward")
    return aligned["VIX"].ffill().bfill().values


def vix_thresholds(vix: np.ndarray) -> dict:
    """분석기간 VIX 종가의 사분위수: {"Q1":.., "Q2":.., "Q3":.., "Q4":..}"""
    return {name: float(np.quantile(vix, q)) for name, q in VIX_QUANTILES.items()}


def vix_regime(vix: np.ndarray, upper: float, lower) -> np.ndarray:
    """
    거래일별 시장 국면: 0=저변동성, 1=보통, 2=고변동성
    - 고변동성: VIX >= upper 에서 진입, VIX < upper x (1-EXIT_BAND) 에서 해제
    - 저변동성: VIX <= lower 에서 진입, VIX > lower x (1+EXIT_BAND) 에서 해제 (lower=None 이면 사용 안 함)
    반환값은 1거래일 지연시킨 것(전일 종가로 판단 -> 당일 종가에 매매).
    """
    n = len(vix)
    state = np.ones(n, dtype=int)
    cur = 1
    for t in range(n):
        v = vix[t]
        if cur == 2 and v < upper * (1 - EXIT_BAND):
            cur = 1
        elif cur == 0 and v > lower * (1 + EXIT_BAND):
            cur = 1
        if cur == 1:
            if v >= upper:
                cur = 2
            elif lower is not None and v <= lower:
                cur = 0
        state[t] = cur
    lagged = np.ones(n, dtype=int)
    lagged[1:] = state[:-1]
    return lagged


# ----------------------------------------------------------------------
# 2. 전략(목표비중) 정의
# ----------------------------------------------------------------------

def notch_down(W: np.ndarray) -> np.ndarray:
    """한 단계 낮춤: TQQQ->QLD, QLD->QQQ (QQQ는 그대로). 현금 비중은 유지."""
    out = np.zeros_like(W)
    out[:, 0] = W[:, 0] + W[:, 1]
    out[:, 1] = W[:, 2]
    out[:, 3] = W[:, 3]
    return out


def notch_up(W: np.ndarray) -> np.ndarray:
    """한 단계 높임: QQQ->QLD, QLD->TQQQ (TQQQ는 그대로). 현금 비중은 유지."""
    out = np.zeros_like(W)
    out[:, 1] = W[:, 0]
    out[:, 2] = W[:, 1] + W[:, 2]
    out[:, 3] = W[:, 3]
    return out


def build_universe():
    """
    반환: W (S,4) 기본 목표비중, group (S,) 전략 그룹명
      - '혼합'      : QQQ/QLD/TQQQ 5% 단위 231개 (기존 연구 대상)
      - 'TQQQ+현금' : 초기 레버리지 L 에 맞춰 TQQQ L/3, 나머지 현금 (교수님 질문의 대안)
    """
    w3 = be.build_weight_grid(0.05)
    mix = np.hstack([w3, np.zeros((len(w3), 1))])

    bench = []
    for L in BENCH_LEVERAGES:
        wt = L / 3.0
        bench.append([0.0, 0.0, wt, 1.0 - wt])
    bench = np.array(bench)

    W = np.vstack([mix, bench])
    group = np.array(["혼합"] * len(mix) + ["TQQQ+현금"] * len(bench))
    return W, group


def regime_weights(W: np.ndarray, group: np.ndarray, mode):
    """
    국면별 목표비중 (3,S,4): [0]=저변동성, [1]=보통, [2]=고변동성
      mode None / 'event' : 국면과 무관하게 항상 기본 비중
      mode 'delever'      : 고변동성에서만 방어 비중
      mode 'twoway'       : 고변동성에서 방어, 저변동성에서 공격 비중
    방어 비중: 혼합 그룹은 한 단계 낮춤 / TQQQ+현금 그룹은 전액 현금(안전자산 대피)
    공격 비중: 혼합 그룹은 한 단계 높임 / TQQQ+현금 그룹은 기본 비중 유지
    """
    is_bench = group == "TQQQ+현금"

    defensive = notch_down(W)
    defensive[is_bench] = np.array([0.0, 0.0, 0.0, 1.0])

    aggressive = notch_up(W)
    aggressive[is_bench] = W[is_bench]

    low = aggressive if mode == "twoway" else W
    high = defensive if mode in ("delever", "twoway") else W
    return np.stack([low, W, high])


def build_rules(thresholds: dict):
    """정기 주기 4종 x (패시브 + VIX 규칙 12종) = 52개 규칙."""
    low_value = thresholds[VIX_LOW_KEY]
    vix_rules = [{"vixrule": "패시브", "family": "패시브", "mode": None, "upper": None, "lower": None}]
    for qname, value in thresholds.items():
        lower = None if qname == VIX_LOW_KEY else low_value   # 상단이 Q1이면 저변동성 구간 없음
        vix_rules += [
            {"vixrule": f"VIX이벤트_{qname}", "family": "VIX이벤트", "mode": "event", "upper": value, "lower": lower},
            # 디레버리징은 고변동성 구간만 본다 (저변동성 구간을 두면 불필요한 리밸런싱이 섞임)
            {"vixrule": f"VIX디레버리징_{qname}", "family": "VIX디레버리징", "mode": "delever", "upper": value, "lower": None},
            {"vixrule": f"VIX양방향_{qname}", "family": "VIX양방향", "mode": "twoway", "upper": value, "lower": lower},
        ]

    rules = []
    for period, months in CAL_PERIODS.items():
        for vr in vix_rules:
            if vr["mode"] is None:
                name = period                               # 없음 / 3개월 / 6개월 / 12개월 (기존과 동일한 이름)
            elif months is None:
                name = vr["vixrule"]                        # VIX 규칙만
            else:
                name = f"{period}+{vr['vixrule']}"          # 정기 + VIX
            rules.append({"name": name, "period": period, "months": months, **vr})
    return rules


# ----------------------------------------------------------------------
# 3. 시뮬레이션 (4자산 + 국면별 목표비중)
# ----------------------------------------------------------------------

def simulate_regime(returns, W_reg, regime, cal_flags, mode, cost_bps=0.0):
    """
    returns   : (n,4) 일별 수익률 [QQQ, QLD, TQQQ, 현금]
    W_reg     : (3,S,4) 국면별 목표비중
    regime    : (n,) 거래일별 국면(이미 1일 지연됨)
    cal_flags : (n,) 정기 리밸런싱 여부
    mode      : None / 'event' / 'delever' / 'twoway'

    리밸런싱 발생 조건
      - 정기 리밸런싱 날짜
      - event           : 국면이 보통 -> 고변동성/저변동성으로 '진입'한 날
      - delever / twoway: 국면이 바뀐 모든 날 (방어 진입과 복귀 모두)

    반환: V (n,S), Leff (n,S), 리밸런싱횟수 (S,), 누적회전율 (S,)
    """
    n, S = returns.shape[0], W_reg.shape[1]
    V = np.ones((n, S))
    Leff = np.zeros((n, S))

    w_cur = W_reg[regime[0]].copy()
    Leff[0] = w_cur @ LEV4
    v = np.ones(S)
    n_trades = np.zeros(S)
    turnover_sum = np.zeros(S)

    for t in range(1, n):
        r_t = returns[t]
        port_r = w_cur @ r_t
        v = v * (1 + port_r)
        w_cur = w_cur * (1 + r_t)[None, :] / (1 + port_r)[:, None]  # 가격 변동으로 틀어진 비중

        changed = regime[t] != regime[t - 1]
        if mode == "event":
            vix_trigger = changed and regime[t] != 1
        elif mode in ("delever", "twoway"):
            vix_trigger = changed
        else:
            vix_trigger = False

        if cal_flags[t] or vix_trigger:
            target = W_reg[regime[t]]
            turnover = 0.5 * np.abs(target - w_cur).sum(axis=1)  # 매매한 비중(편도)
            v = v * (1 - turnover * cost_bps / 10000.0)
            n_trades += turnover > 1e-12
            turnover_sum += turnover
            w_cur = target.copy()

        V[t] = v
        Leff[t] = w_cur @ LEV4

    return V, Leff, n_trades, turnover_sum


# ----------------------------------------------------------------------
# 4. 메인
# ----------------------------------------------------------------------

def main():
    prices = be.load_prices()
    dates = prices["Date"]
    date_index = pd.DatetimeIndex(dates)
    rf_daily = be.load_riskfree(dates)
    vix = load_vix(dates)

    price_mat = prices[be.ASSETS].values
    returns = np.zeros((len(dates), 4))
    returns[1:, :3] = price_mat[1:] / price_mat[:-1] - 1.0
    returns[1:, 3] = rf_daily[1:]  # 현금 = 3개월 국채 수익률

    W, group = build_universe()
    init_leff = np.round(W @ LEV4, 4)
    thresholds = vix_thresholds(vix)
    rules = build_rules(thresholds)
    th_df = pd.DataFrame({
        "기준": list(thresholds.keys()),
        "VIX값": list(thresholds.values()),
        "이_값_이상인_일수비율(%)": [(vix >= v).mean() * 100 for v in thresholds.values()],
    })
    th_df.to_csv(os.path.join(OUT_DIR, "vix_기준값.csv"), index=False, encoding="utf-8-sig")
    years = (len(dates) - 1) / be.TRADING_DAYS

    print(f"분석 기간: {dates.iloc[0].date()} ~ {dates.iloc[-1].date()} ({len(dates)}거래일)")
    print("VIX 기준값(분석기간 사분위수): " + ", ".join(f"{k}={v:.2f}" for k, v in thresholds.items()))
    print(f"전략: 비중조합 {len(W)}개 x 리밸런싱 규칙 {len(rules)}개 = {len(W) * len(rules)}개\n")

    rows, crisis_rows, regime_rows = [], [], []
    leff_paths = {}   # 대표 전략의 레버리지 경로 (차트/설명용)

    for rule in rules:
        mode, upper = rule["mode"], rule["upper"]
        regime = vix_regime(vix, upper, rule["lower"]) if mode else np.ones(len(dates), dtype=int)
        cal_flags = be.rebalance_flags(date_index, rule["months"])
        W_reg = regime_weights(W, group, mode)
        V, Leff, n_trades, turnover_sum = simulate_regime(returns, W_reg, regime, cal_flags, mode, COST_BPS)

        if mode:
            regime_rows.append({
                "규칙": rule["name"], "고변동성기준": upper, "저변동성기준": rule["lower"],
                "고변동성_일수비율(%)": (regime == 2).mean() * 100,
                "저변동성_일수비율(%)": (regime == 0).mean() * 100,
                "고변동성_진입횟수": int(((regime[1:] == 2) & (regime[:-1] != 2)).sum()),
                "저변동성_진입횟수": int(((regime[1:] == 0) & (regime[:-1] != 0)).sum()),
            })

        for s in range(len(W)):
            m = be.compute_metrics(V[:, s], Leff[:, s], rf_daily)
            row = {
                "전략ID": "_".join(f"{x:.2f}" for x in W[s]) + "_" + rule["name"],
                "그룹": group[s],
                "QQQ비중": W[s, 0], "QLD비중": W[s, 1], "TQQQ비중": W[s, 2], "현금비중": W[s, 3],
                "리밸런싱규칙": rule["name"], "정기주기": rule["period"], "VIX규칙": rule["vixrule"],
                "규칙유형": rule["family"],
                "초기Leff": init_leff[s],
            }
            row.update(m)
            row["리밸런싱횟수"] = n_trades[s]
            row["연평균회전율(%)"] = turnover_sum[s] / years * 100
            rows.append(row)

        # 위기구간 성과
        for name, start, end in CRISIS_PERIODS:
            s0 = pd.Period(start, freq="M").start_time
            e0 = pd.Period(end, freq="M").end_time
            idxs = np.where((date_index >= s0) & (date_index <= e0))[0]
            if len(idxs) == 0:
                continue
            i0, i1 = idxs[0], idxs[-1]
            for s in range(len(W)):
                seg = V[i0:i1 + 1, s]
                mdd_seg, _, _ = be.max_drawdown_and_duration(seg)
                crisis_rows.append({
                    "위기구간": name, "그룹": group[s],
                    "QQQ비중": W[s, 0], "QLD비중": W[s, 1], "TQQQ비중": W[s, 2], "현금비중": W[s, 3],
                    "초기Leff": init_leff[s], "리밸런싱규칙": rule["name"],
                    "정기주기": rule["period"], "VIX규칙": rule["vixrule"], "규칙유형": rule["family"],
                    "구간수익률(%)": (seg[-1] / seg[0] - 1) * 100,
                    "구간내MDD(%)": mdd_seg,
                    "구간시작Leff": Leff[i0, s], "구간최소Leff": Leff[i0:i1 + 1, s].min(),
                })

        # 대표 전략(QQQ50/TQQQ50, 초기 2배)의 레버리지 경로 저장
        rep = np.where((group == "혼합") & np.isclose(W[:, 0], 0.5) & np.isclose(W[:, 2], 0.5))[0][0]
        leff_paths[rule["name"]] = Leff[:, rep]

    all_df = pd.DataFrame(rows)
    crisis_df = pd.DataFrame(crisis_rows)
    all_df.to_csv(os.path.join(OUT_DIR, "vix_all_strategies_metrics.csv"), index=False, encoding="utf-8-sig")
    crisis_df.to_csv(os.path.join(OUT_DIR, "vix_crisis_all_strategies.csv"), index=False, encoding="utf-8-sig")
    pd.DataFrame(regime_rows).to_csv(os.path.join(OUT_DIR, "vix_regime_stats.csv"), index=False, encoding="utf-8-sig")

    paths = pd.DataFrame(leff_paths)
    paths.insert(0, "VIX", vix)
    paths.insert(0, "Date", dates.dt.strftime("%Y-%m-%d").values)
    paths.to_csv(os.path.join(OUT_DIR, "vix_leff_path_QQQ50_TQQQ50.csv"), index=False, encoding="utf-8-sig")
    print(f"[1/5] 전체 {len(all_df)}개 전략 백테스트 완료")

    # ------------------------------------------------------------------
    # 규칙별 요약 (혼합 그룹 231개 평균): 제안1 "경우의 수 늘리기"의 효과
    # ------------------------------------------------------------------
    mix = all_df[all_df["그룹"] == "혼합"]
    rule_order = [r["name"] for r in rules]
    rule_summary = mix.groupby("리밸런싱규칙").agg(
        정기주기=("정기주기", "first"),
        VIX규칙=("VIX규칙", "first"),
        규칙유형=("규칙유형", "first"),
        평균CAGR=("CAGR(%)", "mean"),
        평균MDD=("MDD(%)", "mean"),
        평균낙폭지속기간=("낙폭지속기간(거래일)", "mean"),
        평균Sharpe=("Sharpe", "mean"),
        평균Calmar=("Calmar", "mean"),
        평균Leff=("평균Leff", "mean"),
        평균리밸런싱횟수=("리밸런싱횟수", "mean"),
        평균연회전율=("연평균회전율(%)", "mean"),
    ).reindex(rule_order).reset_index()
    rule_summary.to_csv(os.path.join(OUT_DIR, "vix_rule_summary.csv"), index=False, encoding="utf-8-sig")
    print("[2/5] 리밸런싱 규칙별 요약 완료")

    # ------------------------------------------------------------------
    # 동일 초기 레버리지 비교: QLD 단일 vs 혼합 vs TQQQ+현금 (Q3 대응)
    # ------------------------------------------------------------------
    cols = ["CAGR(%)", "MDD(%)", "낙폭지속기간(거래일)", "Sharpe", "Calmar", "평균Leff", "최소Leff", "최대Leff", "리밸런싱횟수"]
    comp_rows = []
    for L in COMPARE_LEVERAGES:
        g = all_df[np.isclose(all_df["초기Leff"], L)]
        for rule_name in rule_order:
            gr = g[g["리밸런싱규칙"] == rule_name]
            parts = {
                "혼합전략(평균)": gr[(gr["그룹"] == "혼합") & (gr["QLD비중"] < 1.0)],
                "TQQQ+현금": gr[gr["그룹"] == "TQQQ+현금"],
            }
            if L == 2.0:
                parts["QLD단일"] = gr[(gr["그룹"] == "혼합") & (gr["QLD비중"] == 1.0)]
            for label, part in parts.items():
                if part.empty:
                    continue
                r = {"초기Leff": L, "리밸런싱규칙": rule_name,
                     "정기주기": part["정기주기"].iloc[0], "VIX규칙": part["VIX규칙"].iloc[0],
                     "유형": label, "전략수": len(part)}
                r.update(part[cols].mean().to_dict())
                comp_rows.append(r)
    comp_df = pd.DataFrame(comp_rows)
    comp_df.to_csv(os.path.join(OUT_DIR, "vix_same_leverage_comparison.csv"), index=False, encoding="utf-8-sig")
    print("[3/5] 동일 초기 레버리지 비교(혼합 vs TQQQ+현금) 완료")

    # ------------------------------------------------------------------
    # 정기주기 x VIX규칙 매트릭스: 3/6/12개월 각각에서 VIX 규칙의 효과를 한눈에 비교
    # (초기 레버리지별 혼합전략 평균. 행=정기주기, 열=VIX규칙)
    # ------------------------------------------------------------------
    period_order = list(CAL_PERIODS.keys())
    vix_order = list(dict.fromkeys(r["vixrule"] for r in rules))
    mat_rows = []
    for L in COMPARE_LEVERAGES:
        part = comp_df[(comp_df["초기Leff"] == L) & (comp_df["유형"] == "혼합전략(평균)")]
        for metric in ["CAGR(%)", "MDD(%)", "낙폭지속기간(거래일)", "Calmar", "리밸런싱횟수"]:
            piv = part.pivot(index="정기주기", columns="VIX규칙", values=metric).reindex(index=period_order, columns=vix_order)
            piv.insert(0, "지표", metric)
            piv.insert(0, "초기Leff", L)
            mat_rows.append(piv.reset_index())
    matrix_df = pd.concat(mat_rows, ignore_index=True)
    matrix_df = matrix_df[["초기Leff", "지표", "정기주기"] + vix_order]
    matrix_df.to_csv(os.path.join(OUT_DIR, "vix_정기주기x규칙_매트릭스.csv"), index=False, encoding="utf-8-sig")
    print("[4/5] 정기주기 x VIX규칙 매트릭스 완료")

    # ------------------------------------------------------------------
    # 낙폭 허용도별 참고표: 규칙유형별로 따로 뽑아 "시장상황 반영"의 이득을 확인 (Q4 대응)
    # ------------------------------------------------------------------
    tol_rows = []
    for tol in (20, 30, 40, 50, 60, 70, 80):
        feasible = all_df[all_df["MDD(%)"].abs() <= tol]
        for fam, sub in feasible.groupby("규칙유형"):
            for grp, sub2 in sub.groupby("그룹"):
                best = sub2.loc[sub2["CAGR(%)"].idxmax()]
                tol_rows.append({
                    "낙폭허용도(%)": tol, "규칙유형": fam, "그룹": grp, "추천전략": best["전략ID"],
                    "초기Leff": best["초기Leff"], "CAGR(%)": best["CAGR(%)"], "MDD(%)": best["MDD(%)"],
                    "낙폭지속기간(거래일)": best["낙폭지속기간(거래일)"], "Calmar": best["Calmar"],
                    "리밸런싱횟수": best["리밸런싱횟수"],
                })
    tol_df = pd.DataFrame(tol_rows)
    tol_df.to_csv(os.path.join(OUT_DIR, "vix_낙폭허용도별_전략참고표.csv"), index=False, encoding="utf-8-sig")
    print("[5/5] 낙폭 허용도별 참고표 완료\n")

    # 화면 요약
    pd.set_option("display.width", 220)
    pd.set_option("display.float_format", "{:.2f}".format)
    for metric in ["CAGR(%)", "MDD(%)"]:
        print(f"[초기 레버리지 2.0 혼합전략 평균 - {metric}]  행=정기주기, 열=VIX규칙")
        m = matrix_df[(matrix_df["초기Leff"] == 2.0) & (matrix_df["지표"] == metric)]
        print(m.drop(columns=["초기Leff", "지표"]).to_string(index=False))
        print()

    return all_df, rule_summary, comp_df, crisis_df, tol_df, matrix_df


if __name__ == "__main__":
    main()
