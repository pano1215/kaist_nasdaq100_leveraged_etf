"""
[위기 데이터 수집]

# ./data/ 폴더가 사전에 있어야 함 

1. 2018 4분기 급락	2018-10	2018-12
2. 코로나 급락	2020-02	2020-03
3. 2022 금리인상 하락장	2021-11	2022-12
4. 2025 관세 충격	2025-02	2025-04

"""

import os
import pandas as pd

# ----------------------------------------------------------------------
# 0. 공통 설정
# ----------------------------------------------------------------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__)) # 현재 파일이 위치한 경로 
DATA_DIR = os.path.join(BASE_DIR, "data") # 읽어올 데이터가 있는 경로 
OUT_DIR = os.path.join(DATA_DIR, "crisis_periods") # 결과 저장 경로 
os.makedirs(OUT_DIR, exist_ok=True)

# 지표 설정 
CRISIS_PERIODS = [
    {"name": "2018_4분기_급락",        "start": "2018-10", "end": "2018-12"},
    {"name": "코로나_급락",            "start": "2020-02", "end": "2020-03"},
    {"name": "2022_금리인상_하락장",    "start": "2021-11", "end": "2022-12"},
    {"name": "2025_관세_충격",         "start": "2025-02", "end": "2025-04"},
]

# 분석에 사용할 지표(파일명, 티커) 정의
INDICATOR_FILES = [
    {"file": "QQQ.csv",    "ticker": "QQQ"},
    {"file": "QLD.csv",    "ticker": "QLD"},
    {"file": "TQQQ.csv",   "ticker": "TQQQ"},
    {"file": "DGS3MO.csv", "ticker": "DGS3MO"},
    {"file": "NDX.csv",    "ticker": "NDX"},
]

# ----------------------------------------------------------------------
# 1. 일자 세팅 
# ----------------------------------------------------------------------

# 'YYYY-MM' 형태의 시작/종료월을 yyyy-MM-dd 형태로 변환
def period_to_dates(start_ym: str, end_ym: str):
    start_date = pd.Period(start_ym, freq="M").start_time
    end_date = pd.Period(end_ym, freq="M").end_time
    return start_date, end_date

# ----------------------------------------------------------------------
# 2. 일자 세팅 
# ----------------------------------------------------------------------

# 최대낙폭(MDD) 구하기 : 직전 최고점 대비 가장 크게 떨어진 비율
def max_drawdown(series: pd.Series) -> float:
    # cummax : 리스트에서 가장 큰 값 갱신
    cum_max = series.cummax() # 해당 시점까지의 누적 최고가 계산
    drawdown = series / cum_max - 1.0 # 일자별로 고점대비 낙폭 계산
    return drawdown.min() * 100  # % 환산 

# ----------------------------------------------------------------------
# 3. 일자 세팅 
# ----------------------------------------------------------------------

def load_indicator(file_name: str):
    path = os.path.join(DATA_DIR, file_name) # 경로 만들기 
    if not os.path.exists(path):
        print(f"  [경고] {file_name} 파일이 없습니다. collect_data.py를 먼저 실행하세요.")
        return None, None
    df = pd.read_csv(path) # csv 읽기 
    df["Date"] = pd.to_datetime(df["Date"]) # 타입 변경  

    value_cols = [c for c in df.columns if c != "Date"]
    if not value_cols: # 빈 컬럼 처리 
        print(f"  [경고] {file_name}에 값 컬럼이 없습니다.")
        return None, None

    value_col = value_cols[0]
    return df, value_col

# ----------------------------------------------------------------------
# 4. 메인  
# ----------------------------------------------------------------------

def main():

    indicators = {} # {"QQQ": {...}, "QLD": {...}} 형태로 값 저장 dict
    for spec in INDICATOR_FILES: # 티커 반복 
        df, value_col = load_indicator(spec["file"])
        if df is not None: # 파일이 없는 경우, 건너뛰기 
            indicators[spec["ticker"]] = {"df": df, "value_col": value_col}

    if not indicators: # 지표 없음 
        print("로드된 지표가 없습니다. ./data/ 폴더를 확인하세요.")
        return

    summary_rows = [] # 구간별 지표를 넣을 배열 

    for period in CRISIS_PERIODS: # 0 단계에서 설정한 지표 반복 
        name, start_ym, end_ym = period["name"], period["start"], period["end"] # 시작일자, 종료일자 세팅 
        start_date, end_date = period_to_dates(start_ym, end_ym) # 일자 세팅 

        period_frames = [] # 지표별 데이터프레임을 모아둘 리스트

        for ticker, info in indicators.items():
            df, value_col = info["df"], info["value_col"] # 지표별 데이터프레임과 값 컬럼으로 분리 

            mask = (df["Date"] >= start_date) & (df["Date"] <= end_date) # 조건에 해당하는 경우만 true
            sub = df.loc[mask, ["Date", value_col]].copy() # true인 경우만 가져오기

            if sub.empty:
                print(f"  - {ticker}: 해당 구간 데이터 없음")
                continue

            # 구간 내 날짜순 정렬
            sub = sub.sort_values("Date").reset_index(drop=True)

            # 구간별 통계 계산 
            start_val = sub[value_col].iloc[0] # 시작일 값
            end_val = sub[value_col].iloc[-1] # 종료일 값
            period_return = (end_val / start_val - 1.0) * 100  # 구간 수익률(%)

            if ticker == "DGS3MO":
                # 금리는 수익률/낙폭 개념이 아님으로 따로 표기
                summary_rows.append({
                    "위기구간명": name,
                    "지표": ticker,
                    "시작일": sub["Date"].iloc[0].strftime("%Y-%m-%d"),
                    "종료일": sub["Date"].iloc[-1].strftime("%Y-%m-%d"),
                    "시작값": start_val,
                    "종료값": end_val,
                    "변화(%p)": end_val - start_val,
                    "최대낙폭(%)": None,
                })
            else:
                # 나머지 지표들의 최대 낙폭 처리
                mdd = max_drawdown(sub[value_col])
                summary_rows.append({
                    "위기구간명": name,
                    "지표": ticker,
                    "시작일": sub["Date"].iloc[0].strftime("%Y-%m-%d"),
                    "종료일": sub["Date"].iloc[-1].strftime("%Y-%m-%d"),
                    "시작값": start_val,
                    "종료값": end_val,
                    "구간수익률(%)": period_return,
                    "최대낙폭(%)": mdd,
                })

            sub = sub.rename(columns={value_col: ticker}) # 티커로 이름 재설정 
            period_frames.append(sub.set_index("Date"))

        # csv로 저장되도록 지표들을 하나로 병합함
        if period_frames:
            merged = pd.concat(period_frames, axis=1, join="outer").reset_index()
            merged["Date"] = pd.to_datetime(merged["Date"]).dt.strftime("%Y-%m-%d")
            out_path = os.path.join(OUT_DIR, f"{name}_raw.csv")
            merged.to_csv(out_path, index=False, encoding="utf-8-sig")
            print(f"  -> 저장 완료: {out_path} ({len(merged)}행)")
        print()

    # 요약 저장
    if summary_rows:
        summary_df = pd.DataFrame(summary_rows)
        summary_path = os.path.join(OUT_DIR, "crisis_summary.csv")
        summary_df.to_csv(summary_path, index=False, encoding="utf-8-sig")
        print(f"요약 파일 저장 완료: {summary_path}")

if __name__ == "__main__":
    main()