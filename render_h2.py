"""Insert computed H2 results into the prior generated HTML; preserve existing JS/data."""
from pathlib import Path
import json,html
ROOT=Path(__file__).resolve().parent

def table(headers,rows):
    e=lambda x:html.escape(str(x))
    return '<div class="tablebox"><table><thead><tr>'+''.join('<th>'+e(x)+'</th>' for x in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+e(x)+'</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table></div>'

def main():
    d=json.loads((ROOT/'results/h2_demo_data.json').read_text(encoding='utf8')); f=d['full']; h=d['horizon']; s=d['synthetic']; n=f[0]; a=f[3]; delta=a['mdd_pct']-n['mdd_pct']; cg=n['cagr_pct']-a['cagr_pct']; fmt=lambda x:f'{x:.2f}%'; pp=lambda x:f'{x:+.2f}%p'
    ft=table(['운용','CAGR','MDD','최대 실질 배수','복원 횟수'],[[r['rule'],fmt(r['cagr_pct']),fmt(r['mdd_pct']),f"{r['peak_leverage']:.3f}배",r['rebalance_count']] for r in f])
    ht=table(['보유기간','매수일 수','원금 최대손실 동일','평균 MDD 개선','MDD 개선 매수일'],[[str(r['years'])+'년',f"{r['n_buy_dates']:,}",fmt(r['principal_loss_pct_same_pct']),pp(r['mdd_pct_mean_delta_pp']),fmt(r['mdd_pct_improved_pct'])] for r in h])
    st=table(['합성 모형','혼합 수','평균 CAGR 차이','12개월 우위','미실시 우위'],[[r['model'],r['n'],pp(r['mean_delta_pp']),r['improved_count'],r['worsened_count']] for r in s])
    section=f'''<section class="card" id="h2Horizon"><h2>분석 결과 ② H2 리밸런싱 주기: 장기 보유 시 중요성 확대 <small>03. 결과: 패시브 · 달력 기준</small></h2>
<p class="research-lead">리밸런싱은 목표 배수 이탈을 줄이는 장치. 장기 상승장에서는 미실시 전략의 수익률이 더 높을 수 있으나 높은 배수로 급락에 노출될 수 있다.</p>
<div class="stats"><div class="stat stress"><span class="k">미실시 MDD</span><span class="v">{fmt(n['mdd_pct'])}</span><span class="s">최대 실질 배수 {n['peak_leverage']:.2f}배 · CAGR {fmt(n['cagr_pct'])}</span></div><div class="stat"><span class="k">12개월 리밸런싱 MDD</span><span class="v">{fmt(a['mdd_pct'])}</span><span class="s">MDD {delta:.2f}%p 개선 · CAGR {cg:.2f}%p 감소</span></div></div>
{ft}<p class="foot">{d['start']} ~ {d['end']}, QQQ/TQQQ 50:50 최초 2배. QLD 단일은 일일 목표 배수 2배. 실질 배수는 종가 복원 직후 기준. 달력 기준 3·6·12개월, 추가 비용·세금 제외. 3·6·12개월의 성과 차이는 상대적으로 작으며 CAGR은 주기에 따라 단조 증가하지 않음.</p>
<h3 style="margin:0;font-size:15px">보유기간별 리밸런싱 효과 (동일 매수일 비교)</h3>{ht}
<div class="chart"><div class="cap">12개월 복원 − 미실시: 매수일별 MDD 차이 평균(%p, 양수 = 개선)</div><svg viewBox="0 0 680 180" role="img" aria-label="보유기간별 평균 MDD 개선">{''.join(f'<text x="8" y="{30+i*39}" fill="currentColor" font-size="13">{r["years"]}년</text><rect x="75" y="{13+i*39}" width="{max(0,r["mdd_pct_mean_delta_pp"])*35:.2f}" height="23" rx="4" fill="var(--accent)"/><text x="{85+max(0,r["mdd_pct_mean_delta_pp"])*35:.2f}" y="{30+i*39}" fill="currentColor" font-size="13">{r["mdd_pct_mean_delta_pp"]:+.2f}%p</text>' for i,r in enumerate(h))}</svg></div>
<p class="hint">3년 보유의 {h[1]['principal_loss_pct_same_pct']:.2f}%는 최초 원금 대비 최저 자산가치가 동일하다는 의미이며, 고점 대비 MDD가 동일하다는 뜻은 아니다. 16년 전체 경로 MDD 차이와 롤링 원금손실 동일 비율은 서로 다른 지표다. 기간별 비교는 매수일 표본도 달라지므로 엄밀한 비례 관계를 주장하지 않는다.</p>
<h3 style="margin:0;font-size:15px">하락장 포함 장기 합성 데이터 검증</h3>{st}<p class="foot">비용 미반영 NDX 모형: {d['synthetic_periods'][0]}. 비용 반영 기존 데모 모형: {d['synthetic_periods'][1]}, QQQ/TQQQ만 내장되어 있어 5% 비중의 19개 혼합만 검증. 모든 비교는 달력 12개월 복원. 장표의 ‘평균 +2.8%p, 228개 모두 상회’는 제공된 자료로 재현되지 않음. 추가 비용·세금 제외.</p>
<p class="research-goal">결론: H2 부분 지지 — 장기 표본에서 리밸런싱은 배수 이탈과 낙폭 관리에 기여했으나 모든 기간·전략에서 우위를 보장하거나 보유기간에 정비례하지는 않는다.</p></section>'''
    src=(ROOT/'demo_v0.7.html').read_text(encoding='utf8'); anchor='  <div class="grid">\n    <form class="card" id="f"'; assert src.count(anchor)==1
    (ROOT/'demo_v0.8.html').write_text(src.replace(anchor,section+'\n\n'+anchor),encoding='utf8')
if __name__=='__main__':main()
