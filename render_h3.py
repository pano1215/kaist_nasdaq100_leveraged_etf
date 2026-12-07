"""Render H3 results in the cumulative research demo without changing earlier simulation code."""
from pathlib import Path
import json
from render_h2 import table
ROOT=Path(__file__).resolve().parent

def main():
    d=json.loads((ROOT/'results/h3_demo_data.json').read_text(encoding='utf8')); r=d['representatives']; pairs=d['overlap']; fmt=lambda x:f'{x:.1f}%'
    spec=[('필터링','최악 원금손실(3년)','worst_principal_loss_pct',fmt),('필터링','원금손실 하위 5% 분위수(3년)','p5_principal_loss_pct',fmt),('보충','원금손실 하위 5% 평균(3년)','tail5_mean_principal_loss_pct',fmt),('선별','CAGR','cagr_pct',fmt),('검증','Sharpe','sharpe',lambda x:f'{x:.2f}'),('검증','Sortino','sortino',lambda x:f'{x:.2f}'),('검증','Calmar','calmar',lambda x:f'{x:.2f}'),('검증','MDD(전체기간)','mdd_pct',fmt),('고지','최대낙폭 회복기간(거래일)','recovery_days',str),('고지','일별 CVaR 95%','cvar95_pct',fmt),('배수 경로','최대 실질 레버리지','max_effective_leverage',lambda x:f'{x:.2f}배'),('참고','연환산 변동성','vol_pct',fmt)]
    mt=table(['용도','지표']+[x['label'] for x in r],[[u,n]+[f(x[k]) for x in r] for u,n,k,f in spec]); pt=table(['위험척도 A','위험척도 B','A 전략 수','B 전략 수','공통','합집합','자카드 유사도'],[[x['risk_a'],x['risk_b'],x['n_a'],x['n_b'],x['intersection'],x['union'],f"{x['jaccard_pct']:.2f}%"] for x in pairs]); st=table(['감내 원금손실','충족 전략 수','선택 배수','QQQ/QLD/TQQQ','리밸런싱','CAGR','최악 원금손실'],[[f"-{x['tolerance_pct']}%",x['eligible_count'],f"{x['initial_leverage']:.2f}배" if 'strategy' in x else '없음', '/'.join(f"{x[k]*100:.0f}%" for k in ['qqq','qld','tqqq']) if 'strategy' in x else '—',x.get('rebalance','—'),fmt(x['cagr_pct']) if 'strategy' in x else '—',fmt(x['worst_principal_loss_pct']) if 'strategy' in x else '—'] for x in d['selection']])
    bars=''.join(f'<text x="8" y="{27+i*42}" font-size="13" fill="currentColor">{label}</text><rect x="220" y="{10+i*42}" width="330" height="24" rx="4" fill="var(--chip)"/><rect x="220" y="{10+i*42}" width="{x["jaccard_pct"]*3.3:.2f}" height="24" rx="4" fill="var(--accent)"/><text x="565" y="{27+i*42}" font-size="13" fill="currentColor">{x["jaccard_pct"]:.2f}%</text>' for i,(label,x) in enumerate(zip(['변동성 vs MDD','변동성 vs 회복기간','MDD vs 회복기간'],pairs)))
    section=f'''<section class="card" id="h3Risk"><h2>분석 결과 ③ H3 위험 측정 기준에 따라 효율적 전략이 달라진다 <small>03. 결과: 패시브 · 전체 비중 조합</small></h2>
<p class="research-lead">가격 등락의 크기(변동성), 고점 대비 하락의 깊이(MDD), 최대낙폭 고점 회복까지의 시간은 서로 다른 위험을 측정한다. 수익이 높고 위험이 낮은 전략을 선택하더라도 어떤 위험척도를 사용하는지에 따라 효율적 프론티어의 구성이 달라진다.</p>
<div class="stats"><div class="stat"><span class="k">변동성 / MDD 프론티어</span><span class="v">{pairs[0]['jaccard_pct']:.2f}%</span><span class="s">자카드 유사도</span></div><div class="stat"><span class="k">회복기간 기준 유사도</span><span class="v">{pairs[1]['jaccard_pct']:.2f}~{pairs[2]['jaccard_pct']:.2f}%</span><span class="s">다른 두 위험척도와 비교</span></div></div>
<div class="chart"><div class="cap">효율적 프론티어의 공통 전략 비율 (교집합 ÷ 합집합)</div><svg viewBox="0 0 660 140" role="img" aria-label="위험척도별 자카드 유사도">{bars}</svg></div>{pt}
<p class="foot">{d['strategies']}개 설정 중 중복 단일 ETF 전략 9개 제외, {d['unique']}개 고유 전략. 위험은 최소화하고 CAGR은 최대화하는 비지배 전략을 선정. 동률은 위험이 낮고 수익이 높은 순서 및 ID 기준으로 처리. 회복기간은 최대낙폭 발생 전 고점부터 회복까지이며, 미회복 시 표본 종료일까지 측정. 장표의 12~13%는 제공 자료로 그대로 재현되지 않음.</p>
<h3 style="margin:0;font-size:15px">대표 전략별 평가 지표와 활용 목적</h3>{mt}
<p class="foot">원금손실은 독립 매수 후 756거래일 보유({r[0]['n_buy_dates']:,}개 매수일), 그 외 지표는 {d['start']}~{d['end']} 전체기간. 혼합은 QQQ/TQQQ 50:50, 달력 12개월 복원. 하위 5% 분위수는 경계값, 하위 5% 평균은 해당 경계 이하 손실의 평균으로 별도 표시. Sharpe=연환산 초과수익/연변동성, Sortino=연환산 초과수익/연환산 하방편차(무위험수익률 기준, 전체 거래일), Calmar=CAGR/|MDD|. CVaR 95%는 일별 수익률 하위 5% 평균. 무위험수익률은 3개월 국채, 추가 거래비용·세금 제외. 이전 기본 엔진의 Sortino 정의와 다름.</p>
<p class="hint">대표 단일 ETF의 Sharpe는 약 0.86~0.89로 유사하지만 MDD와 CVaR은 크게 다르다. 효율 지표는 유용하되 절대 손실 감내 수준을 단독으로 판별할 수 없다.</p>
<h3 style="margin:0;font-size:15px">선택 규칙: 감내 손실 필터 → CAGR 선별 → 효율 검증 → 위험 고지</h3>{st}<p class="foot">3년 보유 원금 대비 최악 손실 기준으로 필터링한 뒤 전체기간 CAGR 최대 전략 선택. 위험조정 지표는 확인용이며 회복기간·CVaR·최대 실질 배수는 위험 고지용. 과거 표본 내 분석이며 미래 손실 한도를 보장하지 않음.</p>
<p class="research-goal">결론: H3 지지(표본 내) — 위험척도마다 효율적 전략의 구성이 다르다. 단일 효율 지표보다 감내 손실을 우선 적용하고 여러 위험 지표를 함께 확인한다.</p></section>'''
    src=(ROOT/'demo_v0.8.html').read_text(encoding='utf8'); anchor='  <div class="grid">\n    <form class="card" id="f"'; assert src.count(anchor)==1
    (ROOT/'demo_v0.9.html').write_text(src.replace(anchor,section+'\n\n'+anchor),encoding='utf8')
if __name__=='__main__':main()
