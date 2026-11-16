"""
전체 분석을 순서대로 한 번에 실행한다.

  python run_all.py

사전 준비: data/ 폴더에 QQQ, QLD, TQQQ, prices_merged, DGS3MO, NDX, VIX CSV가 있어야 한다.
           (없으면 먼저 python collect_data.py)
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

    steps = [
        ("1/4 기본 분석 (924개 전략, 프론티어, H1·H2·H3, 위기구간, 하위기간)", run_full_analysis.main),
        ("2/4 확장 분석 (1985~ 지수 기반 합성, 낙폭 허용도별 참고표)", extended_analysis.main),
        ("3/4 피드백 반영 분석 (VIX 연동 규칙, TQQQ+현금 벤치마크)", vix_analysis.main),
        ("4/4 차트 생성", make_charts.main),
    ]
    for title, func in steps:
        print("\n" + "=" * 70 + f"\n{title}\n" + "=" * 70)
        t0 = time.time()
        func()
        print(f"-> 완료 ({time.time() - t0:.1f}초)")

    print("\n모든 분석이 끝났습니다. 결과는 results/ 폴더에 있습니다.")


if __name__ == "__main__":
    main()
