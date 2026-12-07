"""Render the alternative comparison section in the cumulative demo."""
from pathlib import Path
import json
from render_h2 import table
ROOT=Path(__file__).resolve().parent
def main():
    d=json.loads((ROOT/'results/alternative_demo_data.json').read_text(encoding='utf8'))
    rows=d['same_2x']; selected=d['selection']; fmt=lambda x:f'{x:.2f}%'
    t=table(['운용','구성','전략 수','CAGR','MDD','평균 실질 배수','Calmar'],[[x['mode'],x['configuration'],x['n'],fmt(x['CAGR(%)']),fmt(x['MDD(%)']),f"{x['평균Leff']:.2f}배",f"{x['Calmar']:.2f}"] for x in rows])
    s=table(['MDD 한도','운용','선택 VIX 규칙','정기 복원','최초 목표 배수','CAGR','MDD','QQQ/QLD/TQQQ'],[[f"-{x['tolerance']}% 이내",x['mode'],x['rule'],x['rebalance'],f"{x['initial_leverage']:.2f}배",fmt(x['CAGR(%)']),fmt(x['MDD(%)']),'/'.join(f"{x[k]*100:.0f}%" for k in ['QQQ비중','QLD비중','TQQQ비중'])] for x in selected])
    bars=''.join(f'<text x="5" y="{i*38+21}" fill="currentColor" font-size="11">{x["configuration"]}</text><rect x="235" y="{i*38+3}" width="{x["CAGR(%)"]*3.8:.2f}" height="12" rx="2" fill="var(--accent)"/><rect x="235" y="{i*38+17}" width="{abs(x["MDD(%)"])*3.8:.2f}" height="12" rx="2" fill="var(--q)"/><text x="{240+x["CAGR(%)"]*3.8:.2f}" y="{i*38+13}" fill="currentColor" font-size="10">{x["CAGR(%)"]:.1f}%</text><text x="{240+abs(x["MDD(%)"])*3.8:.2f}" y="{i*38+27}" fill="currentColor" font-size="10">{x["MDD(%)"]:.1f}%</text>' for i,x in enumerate(rows))
    section=f"""<section class="card" id="alternativeComparison"><h2>패시브 상품의 타당성 ① 대안 비교: TQQQ+현금 / QLD / 현금 전환 <small>동일 초기 배수 및 동일 MDD 한도</small></h2>
<p class="research-lead">동일 최초 목표 2배에서 구성별 성과 차이는 제한적이다. 혼합 자체의 고유한 낙폭 감소를 보장하지 않으며, 중간 배수 선택과 목표 배수 유지가 상품화의 핵심이다. 현금 혼합도 중간 배수를 구현할 수 있다.</p>
{t}
<div class="chart"><div class="cap"><span><i style="border-color:var(--accent)"></i>CAGR</span><span><i style="border-color:var(--q)"></i>MDD 절대값</span></div><svg viewBox="0 0 600 232" role="img" aria-label="대표 대안별 수익률 및 최대낙폭">{bars}</svg></div>
<p class="foot">{d['start']}~{d['end']}, {d['n_days']:,}거래일. 최초 2배, 달력 기준 12개월 정기 복원. 실제 혼합 평균은 QLD 단일을 제외한 동일 2배 10개 조합의 지표별 산술평균(가상의 단일 펀드 성과 아님). 현금은 3개월 국채 일수익률. VIX Q2 확장창(1990년부터 해당일까지 중앙값), 전일 종가 신호로 다음 거래일 종가 거래, 기준의 90% 미만에서 복귀. 방어 시 혼합은 TQQQ→QLD, QLD→QQQ; 현금 대안은 전액 현금. 비용·세금·환율 추가 반영 없음. 기존 가입 데모의 사후 고정 VIX 기준 및 거래일 주기와 다름.</p>
<p class="hint">전액 현금 전환은 CAGR {rows[5]['CAGR(%)']:.1f}%, MDD {rows[5]['MDD(%)']:.1f}%로 혼합 한 단계 하향의 {rows[3]['CAGR(%)']:.1f}%, {rows[3]['MDD(%)']:.1f}%와 비교할 때 낙폭은 비슷하지만 수익은 낮았다. QLD↔QQQ 전환의 Calmar {rows[4]['Calmar']:.2f}는 혼합 평균 {rows[3]['Calmar']:.2f}보다 높다. 표본 내 결과이며 미래 우위를 보장하지 않는다.</p>
<h3 style="margin:0;font-size:15px">동일 MDD 한도 내 최대 CAGR (표본 내)</h3>{s}
<p class="foot">선택표는 ETF 비중 231개 × 정기 복원 4종을 대상으로 하며, VIX 전체는 Q1~Q4 디레버리징 후보를 모두 포함한다. Q2 단독도 별도 표시. 현금 벤치마크는 선택 후보에서 제외. 후보별 최초 배수와 정기 복원 주기가 다를 수 있으므로 위의 동일 최초 2배 비교와 별개의 분석이다. MDD는 미래 손실 한도가 아니다.</p>
<p class="research-goal">결론: 패시브는 투자자별 중간 배수와 복원 규칙 제공. VIX 시장 대응은 별도의 액티브 확장 전략으로 구분.</p></section>"""
    src=(ROOT/'demo_v0.9.html').read_text(encoding='utf8')
    anchor='  <div class="grid">\n    <form class="card" id="f"'
    assert src.count(anchor)==1
    (ROOT/'demo_v0.10.html').write_text(src.replace(anchor,section+'\n\n'+anchor),encoding='utf8')
if __name__=='__main__':main()
