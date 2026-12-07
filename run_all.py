"""
전체 분석을 순서대로 한 번에 실행한다.

  python run_all.py

사전 준비: data/ 폴더에 QQQ, QLD, TQQQ, prices_merged, DGS3MO, NDX, VIX CSV가 있어야 한다.
           (없으면 먼저 python collect_data.py 실행)
"""
import os
import time

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REQUIRED = ["prices_merged.csv", "DGS3MO.csv", "NDX.csv", "VIX.csv"]


def main():
    missing = [f for f in REQUIRED if not os.path.exists(os.path.join(BASE_DIR, "data", f))]
    if missing:
        raise SystemExit(f"data/ 폴더에 파일이 없습니다: {missing}\n먼저 python collect_data.py 를 실행하세요.")

    import run_full_analysis
    import extended_analysis
    import vix_analysis
    import make_charts
    import theory_analysis
    import leverage_drift_analysis
    import optimal_leverage_analysis
    import hypothesis_analysis
    import render_hypotheses
    import design_validation
    import render_design
    import h2_horizon_analysis
    import render_h2
    import h3_risk_analysis
    import render_h3
    import alternative_analysis
    import render_alternative
    import passive_product_analysis
    import render_passive_product
    import product_strategy_analysis
    import render_product_strategy

    steps = [
        ("1/14 기본 분석 (924개 전략, 프론티어, H1·H2·H3, 위기구간, 하위기간)", run_full_analysis.main),
        ("2/14 확장 분석 (1985~ 지수 기반 합성, 낙폭 허용도별 참고표)", extended_analysis.main),
        ("3/14 피드백 반영 분석 (VIX 연동 규칙, TQQQ+현금 벤치마크)", vix_analysis.main),
        ("4/14 차트 생성", make_charts.main),
        ("5/14 경로의존성 및 변동성 끌림", theory_analysis.main),
        ("6/14 혼합 비중 이탈 및 리밸런싱", leverage_drift_analysis.main),
        ("7/14 최적 레버리지 이론 및 장기 CAGR", optimal_leverage_analysis.main),
        ("8/14 연구 가설 H1~H3 및 HTML 참고표", lambda: (hypothesis_analysis.main(), render_hypotheses.main())),
        ("9/14 분석 설계 924개 전략 검증 및 HTML", lambda: (design_validation.main(), render_design.main())),
        ("10/14 H2 보유기간별 리밸런싱 효과 및 HTML", lambda: (h2_horizon_analysis.main(), render_h2.main())),
        ("11/14 H3 위험척도 의존성 및 HTML", lambda: (h3_risk_analysis.main(), render_h3.main())),
        ("12/14 동일 배수 대안 비교 및 HTML", lambda: (alternative_analysis.main(), render_alternative.main())),
        ("13/14 패시브 상품 적합성 및 비교 대상별 차별성", lambda: (passive_product_analysis.main(), render_passive_product.main())),
        ("14/14 패시브와 별도 액티브 상품의 구분", lambda: (product_strategy_analysis.main(), render_product_strategy.main())),
    ]
    for title, func in steps:
        print("\n" + "=" * 70 + f"\n{title}\n" + "=" * 70)
        t0 = time.time()
        func()
        print(f"-> 완료 ({time.time() - t0:.1f}초)")

    print("\n모든 분석이 끝났습니다. 결과는 results/ 폴더에 있습니다.")


if __name__ == "__main__":
    main()
