"""
[종목별 데이터 수집]

1. QQQ   수정종가   (Yahoo Finance)  2010-02-01 ~ 2026-08-31
2. QLD   수정종가   (Yahoo Finance)  2010-02-01 ~ 2026-08-31
3. TQQQ  수정종가   (Yahoo Finance)  2010-02-01 ~ 2026-08-31
4. DGS3MO 3개월 무위험금리 (FRED)     2010-02-01 ~ 2026-08-31
5. ^NDX  나스닥100 지수 종가 (Yahoo Finance) 1985-10-01 ~ 2026-08-31
6. ^VIX  변동성지수 종가   (Yahoo Finance) 1990-01-02 ~ 2026-08-31  -> data/VIX.csv

# TQQQ는 2010-02-11부터 거래 시작
# 장이 열린 일자만 값이 있음 
"""

# pip install yfinance pandas pandas-datareader requests
# << 설치필요 

import os
import sys
import time
import pandas as pd

# ----------------------------------------------------------------------
# 0. 공통 설정
# ----------------------------------------------------------------------

## 상대경로를 절대경로로 바꿈 
# 현재 실행 중인 위치를 기준으로 상대경로를 절대경로로 바꿔서 OUTPUT_DIR에 저장
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")

# 폴더 생성 
os.makedirs(OUTPUT_DIR, exist_ok=True)

# 티커 설정 : 수집지표명, 티커/시리즈, 시작일, 종료일, 출처
TARGETS = [
    {"name": "QQQ 수정종가",      "ticker": "QQQ",    "start": "2010-02-01", "end": "2026-08-31", "source": "yahoo"},
    {"name": "QLD 수정종가",      "ticker": "QLD",    "start": "2010-02-01", "end": "2026-08-31", "source": "yahoo"},
    {"name": "TQQQ 수정종가",     "ticker": "TQQQ",   "start": "2010-02-01", "end": "2026-08-31", "source": "yahoo"},
    {"name": "3개월 무위험금리",   "ticker": "DGS3MO", "start": "2010-02-01", "end": "2026-08-31", "source": "fred"},
    {"name": "나스닥100 지수 종가", "ticker": "^NDX",   "start": "1985-10-01", "end": "2026-08-31", "source": "yahoo"},
    # VIX: 시장상황(변동성) 연동 리밸런싱 분석(vix_analysis.py)에 사용. 지수라서 수정종가 = 종가
    {"name": "VIX 변동성지수 종가", "ticker": "^VIX",   "start": "1990-01-02", "end": "2026-08-31", "source": "yahoo"},
]


# ----------------------------------------------------------------------
# 1. Yahoo Finance 데이터 수집 (QQQ, QLD, TQQQ, ^NDX, ^VIX)
# ----------------------------------------------------------------------

# yfinance로 일별 수정종가(Adjusted Close) 가져옴 
def fetch_yahoo_adjclose(ticker: str, start: str, end: str) -> pd.DataFrame:

    import yfinance as yf

    df = yf.download(
        ticker, # 티커 입력 
        start=start,
        end=end,
        auto_adjust=True, # Close = 수정종가
        progress=False, # 진행상황 안 봄
    )

    if df.empty: # DF 에 담아준 값이 없는 경우 
        raise ValueError(f"[{ticker}] 데이터를 받아오지 못했습니다. 티커/기간을 확인하세요.")

    # 멀티인덱스 컬럼 방지 (yfinance 버전에 따라 발생)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    out = df[["Close"]].rename(columns={"Close": f"{ticker}_AdjClose"}) # 종가 컬럼
    out.index.name = "Date" # 일자 인덱스 
    out = out.reset_index() # 인덱스로 되어 있는 날짜를 일반 컬럼으로 변환 
    # 야후에서 날짜를 인덱스로 주기 때문에 인덱스만 따로 빼와서 일반컬럼으로 변환함 
    out["Date"] = pd.to_datetime(out["Date"]).dt.strftime("%Y-%m-%d") # 일자 형식 통일
    return out


# ----------------------------------------------------------------------
# 2. FRED 데이터 수집 (DGS3MO - 3개월 무위험금리)
# ----------------------------------------------------------------------

# FRED에서 일별 시계열을 가져옴 
def fetch_fred_series(series_id: str, start: str, end: str) -> pd.DataFrame:
    # 1차 시도: pandas_datareader에서 가져옴 
    try:
        import pandas_datareader.data as web

        df = web.DataReader(series_id, "fred", start=start, end=end) # 라이브러리로 데이터 읽어옴 
        df = df.reset_index().rename(columns={"DATE": "Date", series_id: series_id}) # 기간 세팅
        df["Date"] = pd.to_datetime(df["Date"]).dt.strftime("%Y-%m-%d") # 일자 형식 통일
        return df
    except Exception as e: # 가져오다가 에러난 경우 
        print(f"  [안내] pandas_datareader 경로 실패 ({e}), requests로 재시도합니다.")

    # 2차 시도 : 직접 CSV 다운로드 
    import requests

    # fred url 세팅 
    url = ( 
        "https://fred.stlouisfed.org/graph/fredgraph.csv"
        f"?id={series_id}&cosd={start}&coed={end}"
    )
    resp = requests.get(url, timeout=30) # 타임아웃 설정, 응답받아옴 
    resp.raise_for_status() # 오류 메시지 패스 

    # 문자열을 pandas DataFrame으로 변환하기 위해 import 
    from io import StringIO 

    # resp에 받은 답을 읽어서 df에 넣기 
    df = pd.read_csv(StringIO(resp.text))
    df.columns = ["Date", series_id] # 컬럼 세팅 
    df["Date"] = pd.to_datetime(df["Date"]).dt.strftime("%Y-%m-%d") # 일자 형식 통일
    return df


# ----------------------------------------------------------------------
# 3. 메인 실행
# ----------------------------------------------------------------------

def main():
    print(f"데이터 저장 경로: {OUTPUT_DIR}\n") # 0. 공통 설정에서 세팅한 값 

    results = {} # 성공한 데이터 담는 배열 
    failures = [] # 실패한 데이터 담는 배열

    for t in TARGETS: # 티커 
        name, ticker, start, end, source = (
            t["name"], t["ticker"], t["start"], t["end"], t["source"],
        )

        try:
            if source == "yahoo": # 야후 데이터 수집 
                df = fetch_yahoo_adjclose(ticker, start, end)
            elif source == "fred": # fred 데이터 수집 
                df = fetch_fred_series(ticker, start, end)
            else:
                raise ValueError(f"알 수 없는 source: {source}")

            safe_name = ticker.replace("^", "").replace("/", "_")
            out_path = os.path.join(OUTPUT_DIR, f"{safe_name}.csv") # csv 저장 경로 설정 
            df.to_csv(out_path, index=False, encoding="utf-8-sig") # csv 저장

            results[ticker] = df # 데이터 담기 
            time.sleep(1)  # 과도한 연속 요청 방지

        except Exception as e:
            print(f"  -> 실패: {e}")
            failures.append((name, ticker, str(e)))

        print()

    # ------------------------------------------------------------------
    # 4. QQQ/QLD/TQQQ 가격 데이터 병합본 생성 
    # ------------------------------------------------------------------
    # 공통으로 겹치는 일자로 합침

    price_tickers = ["QQQ", "QLD", "TQQQ"] # 티커 설정 
    if all(tk in results for tk in price_tickers): # 모든 티커가 results에 있는 경우
                                                   # 에만 병합실행 
        merged = results["QQQ"] # QQQ 먼저 병합 시작 
        for tk in price_tickers[1:]: # 나머지 병합 
            merged = merged.merge(results[tk], on="Date", how="inner") # 일자가 겹치는 것만 병합 
        merged_path = os.path.join(OUTPUT_DIR, "prices_merged.csv") # csv 저장 경로 설정
        merged.to_csv(merged_path, index=False, encoding="utf-8-sig") # csv 저장 세팅 

if __name__ == "__main__":
    main()
