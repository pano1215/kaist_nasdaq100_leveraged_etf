나스닥100 레버리지 ETF 혼합전략 - 프로젝트 코드 (중간발표 피드백 반영판)

[실행]
  1. python collect_data.py     데이터 수집 (Yahoo Finance + FRED). data/ 가 이미 있으면 생략
  2. python run_all.py          아래 4단계를 순서대로 실행 (전체 약 10초)

[run_all.py 가 실행하는 단계]
  run_full_analysis.py   924개 전략 백테스트, 효율적 프론티어 3종, H1/H2/H3, 위기구간, 하위기간
  extended_analysis.py   NDX 지수 기반 1985~2026 합성 확장, 낙폭 허용도별 참고표
  vix_analysis.py        [피드백 반영] 정기 주기(없음·3·6·12개월) x VIX 규칙 12종 결합 (기준 = 분석기간 VIX 사분위수 Q1~Q4),
                         TQQQ+현금 벤치마크 비교 (236개 비중 x 52개 규칙 = 12,272개 전략)
  make_charts.py         차트 PNG 11장 생성
  vix_boxplot.py         (선택) VIX 박스플롯과 사분위수 표

[파일]
  backtest_engine.py          백테스트 엔진 (변경 없음)
  extract_crisis_periods.py   위기구간 원자료 추출 (선택, 변경 없음)
  data/                       입력 데이터
  results/                    결과 CSV, 차트 (vix_ 로 시작하는 파일이 피드백 반영 결과)

[기존 코드에서 바뀐 점]
  collect_data.py       ^VIX 수집 추가
  run_full_analysis.py  프론티어 계산 시 위험값이 같은 전략은 수익률 높은 것만 남도록 수정
  make_charts.py        윈도우/맥 한글 폰트 자동 선택, VIX 차트 5장 추가

[VIX 규칙 설정 변경]
  vix_analysis.py 상단의 CAL_PERIODS, VIX_QUANTILES, VIX_LOW_KEY, EXIT_BAND, COST_BPS 값을 고치면 된다.
