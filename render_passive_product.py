"""Add cumulative product positioning and a computed loss-tolerance reference table."""
from pathlib import Path
import json
from render_h2 import table
ROOT=Path(__file__).resolve().parent

def main():
    d=json.loads((ROOT/'results/passive_product_demo_data.json').read_text(encoding='utf8'))
    a=d['alternatives']; n=d['no_rebalance']; y=d['annual']; cmp=d['qld_comparison']; lo,hi=d['range_3y']
    fmt=lambda x:f'{x:.2f}%'; pp=lambda x:f'{x:+.2f}%p'
    u=[['기존 1/2/3배 단일 ETF','감내 손실에 맞는 중간 배수 선택',f'3년 원금손실 한도 40~80%에서 {lo:.2f}~{hi:.2f}배 (아래 참고표)'],['QLD 단일 (동일 최초 2배)','연복리수익률은 유사, 최악 매수일 원금손실은 더 작았음',f'1/3/5/10년 최악 원금손실 개선 {min(x["loss_improvement_pp"] for x in cmp):.2f}~{max(x["loss_improvement_pp"] for x in cmp):.2f}%p; 중앙 CAGR 차이 최대 {max(abs(x["median_cagr_delta_pp"]) for x in cmp):.2f}%p'],['리밸런싱 없는 혼합 보유','정기 복원으로 목표 배수 이탈 관리',f'최대 실질 배수 {n["peak_leverage"]:.2f}→{y["peak_leverage"]:.2f}배; MDD {fmt(n["mdd_pct"])}→{fmt(y["mdd_pct"])}'],['위기 시 전액 현금 전환 (액티브 비교)','한 단계 하향 시 시장 반등에도 참여 가능',f'VIX Q2 혼합 CAGR {fmt(a[3]["CAGR(%)"])} vs 현금 {fmt(a[5]["CAGR(%)"])}; MDD {fmt(a[3]["MDD(%)"])} vs {fmt(a[5]["MDD(%)"])}'],['낙폭을 더 줄이려는 투자자 (확장)','별도 VIX 방어형 액티브 상품으로 검토','기존 표본 내 MDD 한도별 분석 참고; 장표 비용·세후 수치는 미검증']]
    st=table(['비교 대상','패시브 EMP의 차별성 / 별도 액티브 확장','검증 근거'],u)
    ct=table(['보유기간','매수일 수','QLD 최악 원금손실','혼합 최악 원금손실','최악 손실 개선','QLD 중앙 CAGR','혼합 중앙 CAGR','중앙 CAGR 차이'],[[str(x['years'])+'년',x['n_buy_dates'],fmt(x['qld_worst']),fmt(x['mix_worst']),pp(x['loss_improvement_pp']),fmt(x['qld_median_cagr']),fmt(x['mix_median_cagr']),pp(x['median_cagr_delta_pp'])] for x in cmp])
    def selection_rows(horizon):
        return [[f"-{x['tolerance_pct']}% 이내",x['eligible_count'],f"{x['initial_leverage']:.2f}배" if x['eligible_count'] else '해당 없음', '/'.join(f"{x[k]*100:.0f}%" for k in ['qqq','qld','tqqq']) if x['eligible_count'] else '—',fmt(x['cagr_pct']) if x['eligible_count'] else '—',fmt(x['worst_principal_loss_pct']) if x['eligible_count'] else '—',fmt(x['mdd_pct']) if x['eligible_count'] else '—',f"{x['sharpe']:.2f}" if x['eligible_count'] else '—',f"{x['recovery_days']:.0f}일" if x['eligible_count'] else '—'] for x in d['selection'] if x['years']==horizon]
    headers=['감내 원금손실','충족 전략 수','최초 목표 배수','QQQ/QLD/TQQQ','전체 CAGR','보유 중 최악 원금손실','전체 MDD','Sharpe','회복기간']
    ht=table(headers,selection_rows(3)); extra=''.join(f'<details><summary>{h}년 보유 참고표</summary>{table(headers,selection_rows(h))}</details>' for h in (1,5,10))
    costs=table(['단방향 비용(bp)','종료 이익 가상 과세','CAGR','MDD'],[[x['cost_bps_one_way'],f"{x['illustrative_terminal_gain_tax']*100:.0f}%",fmt(x['cagr_pct']),fmt(x['mdd_pct_including_terminal_tax'])] for x in d['passive_cost']])
    section=f'''<section class="card" id="passiveProductSuitability"><h2>패시브 상품의 타당성 ② 비교 대상별 차별성: 투자자의 레버리지 선택권 <small>혼합 + 12개월 복원 · 연구용</small></h2>
<p class="research-lead">수익률 우위가 아닌, 정수 배수 단일 ETF로 제공하기 어려운 중간 배수의 구현과 정기 복원이 핵심이다. 목표 배수는 복원일에 맞추며 일별 고정이나 손실 한도를 보장하지 않는다.</p>{st}
<p class="hint">TQQQ+현금도 중간 배수를 구현할 수 있으며 CAGR {fmt(a[2]['CAGR(%)'])}로 유사하다. QLD↔QQQ 전환의 Calmar {a[4]['Calmar']:.2f}는 VIX 혼합 평균 {a[3]['Calmar']:.2f}보다 높다. 혼합만의 수익 우위를 주장하지 않는다. VIX 비교는 별도 액티브 확장으로 구분한다.</p>
<h3 style="margin:0;font-size:15px">동일 최초 2배: QLD vs QQQ50% + TQQQ50% (12개월 복원)</h3>{ct}<p class="foot">{d['start']}~{d['end']} 공통 실제 수정종가. 매 거래일 독립 매수, 252거래일/년 보유, 달력 기준 복원. 최악 원금손실은 각 전략의 전체 매수일 중 최저 평가액 기준이며 모든 매수일에서 우위를 뜻하지 않는다. 중앙 CAGR은 매수일별 연복리수익률 중앙값.</p>
<h3 style="margin:0;font-size:15px">투자자 관점: 감내 손실 → 기준 배수 → 정기 복원 → 과거 최악 손실 고지</h3><p class="hint">공격투자형 연구 대상의 3년 보유 참고표. 231개 5% 비중의 12개월 복원 후보 중 원금손실 한도를 충족하고 전체기간 CAGR이 최대인 전략을 선택한다. 단일 ETF도 후보에 포함. 조건을 만족하지 못하면 해당 없음으로 표시한다.</p>{ht}{extra}
<p class="foot">원금 기준 손실 제약과 전체 경로 고점 대비 MDD는 다른 지표다. 표본 내 최대 CAGR 기준이며, 과거 손실 수치는 미래를 보장하지 않는다. 이 참고표는 기존 가입 데모의 거래일 기준 추천 로직을 대체하지 않는다.</p>
<details><summary>비용·세후 수치 확인 범위</summary><p class="hint">장표의 별도 VIX 방어형 비용·세후 수치(MDD −62.7% → −54.4%, CAGR 29.8% → 22.8%)는 해당 전략의 비용 및 세금 모형과 원결과가 제공되지 않아 미검증이다. 아래는 기존 코드의 별개 패시브 50:50/12개월 비용 시나리오이며 이를 대체 검증으로 보지 않는다.</p>{costs}<p class="foot">종료 시 양의 이익에 대한 가상 과세이며 실제 세법이나 환율, 중간 실현과세는 반영하지 않는다.</p></details>
<p class="research-goal">결론: 더 높은 수익률을 보장하는 상품이 아니라, 투자자가 감내 손실에 맞는 배수를 선택하고 정기적으로 목표 배수를 복원하도록 설계한 적합성 중심 패시브 상품. 시장 대응은 별도 액티브 확장.</p></section>'''
    src=(ROOT/'demo_v0.10.html').read_text(encoding='utf8'); anchor='  <div class="grid">\n    <form class="card" id="f"'; assert src.count(anchor)==1
    (ROOT/'demo_v0.11.html').write_text(src.replace(anchor,section+'\n\n'+anchor),encoding='utf8')
if __name__=='__main__':main()
