"""Render the hypothesis section from the generated JSON; leave existing demo logic intact."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parent

def main():
    d=json.loads((ROOT/'results/hypothesis_demo_data.json').read_text(encoding='utf-8'))
    def table(headers,rows):
        return '<div class="tablebox"><table><thead><tr>'+''.join(f'<th>{x}</th>' for x in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join(f'<td>{x}</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table></div>'
    p=lambda x:f'{x:.2f}%'
    a=table(['복원 주기','혼합 최악 최저가치','QLD 최악 최저가치','혼합 우위 매수일','혼합 열위 매수일','동률'],[[r['rebalance'],f"{r['mix_worst_min']:.2f}",f"{r['qld_worst_min']:.2f}",p(r['higher_pct']),p(r['lower_pct']),p(r['equal_pct'])] for r in d['h1']])
    b=table(['복원 주기','CAGR','MDD','최소 배수','최대 배수','배수 변동폭'],[[r['rebalance'],p(r['cagr']),p(r['mdd']),f"{r['leverage_min']:.3f}",f"{r['leverage_max']:.3f}",f"{r['leverage_range']:.3f}"] for r in d['h2']])
    c=table(['주기 변화','배수 변동폭 증가 비율','CAGR 증가 비율','MDD 개선 비율','MDD 악화 비율'],[[r['shorter']+' → '+r['longer'],p(r['range_increase_pct']),p(r['cagr_increase_pct']),p(r['mdd_improve_pct']),p(r['mdd_worsen_pct'])] for r in d['trends']])
    names={'volatility':'변동성','mdd':'MDD','duration':'낙폭 지속기간'}
    e=table(['위험척도 비교','전략 수 A / B','교집합','자카드 유사도'],[[names[r['risk_a']]+' vs '+names[r['risk_b']],f"{r['n_a']} / {r['n_b']}",r['intersection'],p(r['jaccard']*100)] for r in d['overlaps']])
    section=f'''<section class="card" aria-labelledby="hypTitle" id="hypotheses">
<h2 id="hypTitle">연구 가설: H1 / H2 / H3 <small>02. 이론/가설/방법</small></h2>
<p class="research-lead">연구질문: 감내 손실별 적정 배수·운용 방식과 상품화 방안</p>
<div class="notice info"><b>전략 선택 기준: 감내 손실(MDD / 원금 기준) 이내 CAGR 최대 전략</b><span>낙폭은 고점 대비 최대 손실(MDD)과 최초 원금 대비 보유 중 최저 자산가치로 구분한다. 변동성은 등락의 크기, MDD는 깊이, 낙폭 지속기간은 회복까지의 길이를 측정한다.</span></div>
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:10px">
<div class="notice" style="background:var(--brand-soft)"><b>H1 · 낙폭 개선</b><span><b>질문</b> 동일 시점 2배 출발 시 QQQ+TQQQ 혼합 손실이 QLD보다 작은가?</span><span><b>가설</b> 보유 중 최저 자산가치가 QLD보다 높다.</span><span><b>근거</b> 하락 시 TQQQ 비중 감소 → 실효 레버리지 하락(자동 디레버리징).</span></div>
<div class="notice info"><b>H2 · 리밸런싱 주기</b><span><b>질문</b> 없음·3·6·12개월별 CAGR/MDD 차이는?</span><span><b>가설</b> 주기가 길수록 배수 변동폭 및 CAGR 증가. MDD 방향은 실증으로 확인.</span><span><b>근거</b> 상승 구간에서 TQQQ 비중 확대(비중 이탈).</span></div>
<div class="notice" style="background:var(--chip)"><b>H3 · 위험척도 의존성</b><span><b>질문</b> 변동성·MDD·낙폭 지속기간별 상위 전략은 달라지는가?</span><span><b>가설</b> 위험척도마다 상위 전략의 구성이 다르다.</span><span><b>근거</b> 측정 대상이 서로 다름.</span></div></div>
<p class="research-goal">H1~H3 검증 → 성향별 참고표 → 패시브 EMP 상품안</p>
<p class="foot">실증 범위: {d['start']}~{d['end']} 실제 수정종가. QQQ+TQQQ 목표 1~3배(0.05배 간격), 4개 복원 주기, 중복 제외 {d['n_strategies']}개 전략. 3·6·12개월은 63·126·252거래일. 별도 거래비용·세금·환율 미반영. 기존 924개 전략(QLD 혼합 포함, 달력 주기) 분석은 유지하며 결과가 다를 수 있음.</p>
<h3 style="margin:0;font-size:15px">H1 검증 · 2배 혼합 vs QLD</h3>
<p class="hint">매수일마다 50:50으로 다시 시작, 756거래일(약 3년) 동안 최저 평가액(원금=100)을 비교. 동일 {d['n_buy_dates']:,}개 매수일의 짝지은 비교. 최악 최저가치는 전체 매수일 중 최저값.</p>{a}
<p class="hint">혼합의 최악 최저가치가 모든 주기에서 QLD보다 높았지만, 개별 매수일에서는 열위 사례도 존재한다. 전체기간 미복원 MDD는 {p(d['h1'][0]['mix_mdd'])}로 QLD({p(d['h1'][0]['qld_mdd'])})보다 깊다. 원금 기준 손실과 MDD를 혼동하지 않는다.</p>
<h3 style="margin:0;font-size:15px">H2 검증 · 동일 2배 목표, 복원 주기 비교</h3>{b}
<p class="hint">전체기간 평가액과 리밸런싱 직후 실질 배수를 이용해 산출. 아래는 양 끝 단일 ETF를 제외한 39개 동일 배수의 짝별 비교.</p>{c}
<p class="hint">CAGR은 3→6개월에서 감소했으므로 주기가 길수록 항상 증가한다는 가설은 성립하지 않는다. MDD의 방향 역시 주기별로 다르다.</p>
<h3 style="margin:0;font-size:15px">H3 검증 · 위험척도별 효율적 프론티어</h3>{e}
<p class="hint">CAGR 최대화·위험 최소화 기준 비지배 전략. 자카드 유사도 = 교집합 / 합집합. 100% 미만이면 구성 차이가 존재한다. 낙폭 지속기간은 MDD 발생 고점부터 회복(미회복 시 표본 종료)까지 거래일 수.</p>
<h3 style="margin:0;font-size:15px">감내 손실 한도별 전략 참고표</h3>
<div class="sim-ctl"><label for="hypRisk">위험 기준</label><select id="hypRisk"><option value="mdd">전체기간 MDD</option><option value="principal_loss_3y_worst">3년 보유 최악 원금손실</option></select><label for="hypLimit">감내 손실 한도</label><select id="hypLimit">{''.join(f'<option value="{x}"'+(' selected' if x==60 else '')+f'>−{x}%</option>' for x in range(30,81,5))}</select></div>
<div class="notice info" id="hypResult" aria-live="polite"></div>
<p class="foot">선택 기준: 해당 손실 한도 이내의 전략 중 전체기간 CAGR이 가장 높은 전략. 원금 기준은 3년 매수일별 최악의 보유 중 손실을 사용한다. 모두 과거 표본 내 결과이며 손실 한도나 미래 성과를 보장하지 않는다.</p>
<script type="application/json" id="hypData">{json.dumps(d['selections'],ensure_ascii=False)}</script>
<script>(function(){{const data=JSON.parse(document.getElementById('hypData').textContent);const risk=document.getElementById('hypRisk'),limit=document.getElementById('hypLimit'),out=document.getElementById('hypResult');function draw(){{const s=data.find(x=>x.risk===risk.value&&x.limit===Number(limit.value));out.textContent=s&&s.strategy!==null?`목표 ${{s.leverage.toFixed(2)}}배 · 복원 ${{s.rebalance}} | 전체 CAGR ${{s.cagr.toFixed(2)}}% · 관측 손실 ${{s.observed_loss.toFixed(2)}}% | 후보 ${{s.feasible_count}}개`:'해당 손실 한도를 충족하는 과거 전략 없음';}}risk.addEventListener('change',draw);limit.addEventListener('change',draw);draw();}})();</script>
</section>'''
    src=(ROOT/'demo_v0.5.html').read_text(encoding='utf-8'); anchor='  <div class="grid">\n    <form class="card" id="f"'
    assert src.count(anchor)==1
    (ROOT/'demo_v0.6.html').write_text(src.replace(anchor,section+'\n\n'+anchor),encoding='utf-8')
if __name__=='__main__':main()
