나스닥100 레버리지 ETF 혼합전략 - 프로젝트 코드 (중간발표 피드백 반영판)

[실행]
  1. python collect_data.py     데이터 수집 (Yahoo Finance + FRED). data/ 가 이미 있으면 생략
  2. python run_all.py          아래 분석 단계를 순서대로 실행 (실행시간 환경에 따라 다름)

[run_all.py 가 실행하는 단계]
  run_full_analysis.py   924개 전략 백테스트, 효율적 프론티어 3종, H1/H2/H3, 위기구간, 하위기간
  extended_analysis.py   NDX 지수 기반 1985~2026 합성 확장, 낙폭 허용도별 참고표
  vix_analysis.py        [피드백 반영] 정기 주기(없음·3·6·12개월) x VIX 규칙 12종 결합 (기준 = 분석기간 VIX 사분위수 Q1~Q4),
                         TQQQ+현금 벤치마크 비교 (236개 비중 x 52개 규칙 = 12,272개 전략)
  make_charts.py         차트 PNG 13장 생성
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
  vix_analysis.py 상단의 THRESHOLD_METHOD, CAL_PERIODS, VIX_QUANTILES, VIX_LOW_KEY, EXIT_BAND, COST_BPS 값을 고치면 된다.

[검토 의견 반영 (2026-11-22)]
  1. 미래 정보 제거: VIX 기준을 '확장창'(1990년부터 그날까지의 VIX로 매일 다시 계산)으로 정한다.
     vix_analysis.py 의 THRESHOLD_METHOD 로 "확장창" / "사전고정" / "사후" 를 고를 수 있고,
     세 방식의 결과는 results/vix_기준방식_비교.csv 와 vix_기준방식_비교.png 에서 비교한다.
  2. 공정 비교: VIX 전략을 '평균 레버리지가 같은 패시브'와 비교한 타이밍효과를 계산한다.
     results/vix_동일평균레버리지_비교.csv, vix_타이밍효과.png, 전체 결과표의 '타이밍효과_*' 컬럼.

[서론 및 이론 장표 반영]
  연구 목적: 감내 손실 → 기준 배수 → 운용 방식. 상품·규제·성향 진단 공백은 발표 장표의 연구 배경이며 외부 검증하지 않음.
  theory_analysis.py: +10%, -9.0909% 일별 재조정 예제, 연환산 실측 변동성 및 0.5σ², Avellaneda & Zhang (2010) 연속시간 모형의 추가 변동성 항을 구분 산출.
  python theory_analysis.py 단독 실행 가능. 결과: theory_path_dependency.csv/.png, theory_volatility_drag.csv.
  장표의 2.1/8.5/18.7%p는 각 ETF 실측 연환산 변동성의 절반 제곱(로그성장률 근사 차감항), 기초자산 복리 대비 추가 차감항과 다름. 혼합 포트폴리오에 고정배수 모형을 그대로 적용하지 않음.
  기존 전략·VIX 백테스트 및 데이터는 변경하지 않음.

[v0.4] 이론 ②: leverage_drift_analysis.py (독립 실행 가능). 기존 simulate 및 달력 기준 3/6/12개월 rebalance_flags 사용. 결과: theory_leverage_drift_example.csv/.png, theory_leverage_drift_path.csv/.png, theory_leverage_drift_summary.csv. HTML 데모의 기존 63/126/252 거래일 규칙과 달력 기준은 다를 수 있음. QLD 2배는 일일 목표 배수.

[v0.5] 이론 3: python optimal_leverage_analysis.py. demo_v0.5.html 내장 sim 데이터(기존 비용 반영 합성, 252거래일 복원, 0.05배 간격)를 재계산. extended_analysis.py의 비용 없는 합성 결과와 다름. 이론식은 일정 레버리지 연속시간 모델이며 위험회피 최적화와 CAGR 최대화는 구분.

[v0.6] 연구 가설 장표 반영
  python hypothesis_analysis.py : H1~H3 및 손실 한도별 최대 CAGR 전략 산출.
  python render_hypotheses.py : 위 결과 JSON으로 demo_v0.6.html 재생성.
  실제 가격: prices_merged.csv, QQQ+TQQQ 1~3배 0.05 간격 × 4주기 = 164개, 단일 ETF 중복 제거 후 158개.
  H1: 각 매수일 50:50으로 다시 시작하여 756거래일 동안 원금 대비 최저값을 QLD와 비교. MDD 별도 산출.
  H2: 전체기간 배수 범위, CAGR, MDD 및 동일 목표 배수 39개 짝별 주기 변화 비교.
  H3: 변동성, MDD 절대값, MDD 발생 낙폭 지속기간별 비지배 전략과 자카드 유사도.
  손실 한도: 전체기간 MDD 또는 3년 매수일별 최악 원금손실을 제약으로 전체기간 CAGR 최대화.
  63/126/252 거래일 복원, 리밸런싱 종가 직후 배수 기준. 별도 거래비용·세금·환율 미반영.
  기존 924개 전략 분석(QLD도 혼합, 달력 기준), VIX 분석, 기존 데모 추천 로직은 그대로 유지. 새 영역은 독립 검증 및 참고표이며 기존 추천 로직을 대체하지 않음.
  결과: results/hypothesis_*.csv 및 hypothesis_demo_data.json. 가설이 모든 매수일이나 주기에서 성립한다고 단정하지 않음.

[v0.7] 분석 설계 및 검증
  python design_validation.py : 231개 5% 비중 x 4개 달력 리밸런싱 = 924 설정(단일 ETF 주기 중복 제외 915).
  2010-02-11~2026-08-28 실제 USD 수정종가 4,162 공통 거래일. WRDS CRSP 원자료 미포함, 0.01%p 교차검증 미수행.
  동일 2배는 최초 목표 레버리지 2배, QLD 단일과 QQQ50/TQQQ50 및 기타 동일 배수 조합. 총 44개(고유 41개).
  매 거래일 독립 매수 후 1/3/5/10년(252거래일/년), 달력 기준 목표 비중 복원; 924 x 4 = 3,696행.
  달력 기준 매수일의 월 위상과 일자가 같은 시작점은 공통 리밸런싱 경로를 공유. 시작점의 목표 비중 복원을 확인해 계산.
  평가: CAGR, MDD, Sharpe, Sortino(무위험수익률 미달 RMS 하방편차, 기존 엔진과 정의 차이), Calmar, 일별 CVaR95, MDD 고점~회복 기간.
  부트스트랩: 공통 ETF 일별 수익률 21거래일 블록, 500회, seed=20261207; 대표 동일 2배 QLD와 12개월 혼합 전략, 표본 내 재표본화 구간.
  기준월: 동일 2배 전체 조합, 같은 매수일에서 첫 복원 시점 1~주기 개월로 변경.
  위기: NDX 공통 표본 내 고점→저점 −20% 이하의 독립 낙폭, 전체 924개 전략.
  비용: 동일 2배 조합, 단방향 회전율 0/10/25bps, 종료시 양의 누적 이익에 0/22% 가상 과세. 실제 세법/중간 실현과세/환율 미반영.
  손실 제약: 공격투자형 연구 대상, 보유기간별 최악 원금손실 한도 이내 915개 전략 중 전체 CAGR 최대. 표본 내 참고값.
  python render_design.py : demo_v0.6.html에 결과 삽입하여 demo_v0.7.html 생성. 기존 가입 데모의 상품 배수/복원 로직 유지, 대상 등급만 공격투자형으로 제한.
  기존 분석(거래일 주기 기반 H1~H3 및 가입 데모)과 달력 주기 924 분석의 수치 차이 명시. 기존 VIX 데이터 및 계산은 유지.
  결과: results/design_*.csv 및 design_demo_data.json.

[v0.8] H2 보유기간별 리밸런싱 효과
  python h2_horizon_analysis.py : 실제 50:50 혼합과 QLD, 달력 기준 복원, 1/3/5/10년 독립 매수일 비교.
  3년 원금 최대손실 동일 80.86%; 고점 대비 MDD 동일 비율과 구분. 동일 판정 절대차 1e-8%p 이하.
  16년 MDD 차이 17.13%p, 미실시 CAGR 우위 4.51%p. 효과의 보유기간 정비례는 주장하지 않음.
  합성: 기존 비용 미반영 NDX 전체 228개 혼합은 평균 +1.93%p, 198개 우위/30개 열위. 기존 비용 반영 HTML QQQ/TQQQ 19개 혼합은 평균 +4.50%p, 19개 우위. QLD 비용 반영 합성 일별 자료 없음. 장표 +2.8%p/228개 전체 우위 미재현.
  results/h2_*.csv, h2_demo_data.json 생성. python render_h2.py : demo_v0.7.html에 H2 영역 추가, demo_v0.8.html 생성.
  기존 924개 및 거래일 기준 데모 분석은 유지. 기존 전체 파이프라인 및 실제 브라우저 검증은 이번 수정에서 수행하지 않음.


[v0.9 H3 위험척도 의존성]
python h3_risk_analysis.py 및 python render_h3.py (v0.7 design_validation.py 결과 필요)
924개 설정/915개 고유 전략의 위험척도별 CAGR 비지배 프론티어와 자카드 유사도를 재계산. 대표 5개 전략의 3년 원금손실, 하위 5% 분위수와 실제 꼬리 평균, 위험조정 지표, 회복기간, 일별 CVaR, 최대 실질 배수와 감내 손실별 선택표 생성.
3년은 756거래일 수익률, 757개 종가(매수일 포함): 3406개 매수일. 달력 리밸런싱, 추가 비용/세금 미반영. Sortino는 v0.7 design_validation.metrics의 무위험수익률 대비 하방편차(전체 거래일)를 사용하며 초기 backtest_engine의 음수 수익률 표준편차와 다름. 회복기간은 최대낙폭 고점부터 회복(미회복 시 종료)까지.
결과: results/h3_*.csv, h3_demo_data.json, demo_v0.9.html. 기존 분석 및 가입 데모 유지.

[v0.10] 패시브 상품 타당성 / 대안 비교
python alternative_analysis.py : 기존 확장창 vix_all_strategies_metrics.csv 필요. 동일 초기 2배, 달력 12개월, 혼합 10개(QLD 단일 제외), QLD 단일, TQQQ 2/3+국채 1/3, VIX Q2 대응 3종을 원자료 및 기존 엔진으로 재검산. 평균은 지표별 산술평균. 추가 비용/세금/환율 미반영. VIX 전일 신호 다음 거래일 종가, 해제 완충 10%. Q2 혼합은 한 단계 하향, 현금 대안은 전액 현금.
MDD 한도 40/50/60/70% 내 전체기간 CAGR 최대: 기존 12272개 결과 중 ETF 혼합 그룹에서 패시브, Q2 단독, Q1~Q4 디레버리징 전체를 구분. 정기주기 4종 모두 후보. 70% 한도 38.41%는 Q3/12개월이며 Q2 단독 36.13%. 현금 대안은 한도별 선택 후보 제외. 표본 내 최적화이며 미래 보장 없음.
python render_alternative.py : demo_v0.9.html 기반 demo_v0.10.html 생성. 기존 가입 데모 및 이전 분석 유지. 가입 데모의 사후 고정 VIX 및 거래일 주기와 별도.
결과: results/alternative_same_2x.csv, alternative_same_2x_members.csv, alternative_mdd_selection.csv, alternative_demo_data.json.

[v0.11] 패시브 상품의 타당성 ② 비교 대상별 차별성
python passive_product_analysis.py : 기존 v0.7 924개 전략/롤링 결과, v0.8 H2, v0.10 대안 비교 결과를 이용. 231개 비중(5% 단위)의 달력 기준 12개월 복원 전략으로 한정해 1/3/5/10년 원금손실 제약 내 전체 CAGR 최대 전략을 선택. 단일 ETF 포함. 3년 기준 감내 손실 40~80%에서 선택 배수 1.15~2.90. 30/35%는 충족 없음. 동일 2배 QLD와 50:50 혼합의 보유기간별 최악 원금손실 및 매수일별 CAGR 중앙값 비교. 각각의 최악값 비교이며 모든 매수일에서의 우위를 의미하지 않음. 목표 배수는 정기 복원 시점에만 맞춤. VIX 비교는 별도 액티브 상품으로 구분. 장표 VIX 비용/세후 MDD -62.7→-54.4%, CAGR 29.8→22.8%는 원 모형 및 결과 미확인으로 미검증. 기존 별개 패시브 비용/가상 세금 시나리오 표시.
python render_passive_product.py : demo_v0.10.html에 신규 영역을 추가해 demo_v0.11.html 생성. 기존 JavaScript, 내장 데이터, 분석 및 추천 로직 유지.
결과: results/passive_product_selection.csv, passive_product_qld_comparison.csv, passive_product_passive_cost_scenarios.csv, passive_product_demo_data.json. 전체 파이프라인 및 실제 브라우저 검증은 별도.


[v0.12] 패시브 EMP 및 별도 VIX 액티브 EMP 확장
- product_strategy_analysis.py: 기존 엔진을 재사용하여 동일 최초 2배 QQQ/TQQQ 50:50의 고정 목표(패시브)와 VIX Q2/Q3 하향(액티브)을 재계산. 국면별 목표비중, 일별 실질배수, 성과를 results/product_strategy_*.csv 및 JSON으로 저장.
- render_product_strategy.py: demo_v0.11.html을 기반으로 비교표와 상품 유형 구분을 반영한 demo_v0.12.html 생성. 가입 화면은 연구용 별도 상품 선택 시안이며 단일 펀드의 개인별 옵션을 뜻하지 않음.
- 분석: 확장창 VIX, 전일 종가 신호→다음 거래일 종가 매매, 달력 12개월 복원, 고변동성에서 TQQQ→QLD 및 QLD→QQQ. 가입 데모: 고정 기준 16.7/20.95, QQQ/TQQQ 두 종목의 TQQQ 비중 절반 하향, 거래일 기준 복원. 별개 모형으로 수치 차이 발생.
- 보수·벤치마크·공시 및 법적 상품 분류는 별도 검토 사항. 추가 비용·세금 미반영, 과거 성과는 미래 보장 아님.
- 실행: python product_strategy_analysis.py && python render_product_strategy.py (또는 python run_all.py).

[v0.12 가입 화면 수정] 상품 유형 안내 클릭 시 표시, 선택 상품별 안내 연동 유지. 중간발표 질문에 대한 답 영역과 표시용 JS 제거. 분석 코드 및 데이터 유지.
