"""Build v0.7 demo from v0.6 and the reproducible analysis design results."""
from pathlib import Path
import json, html
ROOT=Path(__file__).resolve().parent

def main():
    d=json.loads((ROOT/'results/design_demo_data.json').read_text(encoding='utf8'))
    def table(headers,rows):
        esc=lambda x:html.escape(str(x))
        return '<div class="tablebox"><table><thead><tr>'+''.join('<th>'+esc(x)+'</th>' for x in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+esc(x)+'</td>' for x in r)+'</tr>' for r in rows)+'</tbody></table></div>'
    p=lambda x:f'{x:.2f}%'
    pair=[r for r in d['pairs'] if r['canonical']]
    names={r['strategy']:r['composition']+' · '+r['rebalance'] for r in pair}
    a=table(['구성','주기','최초 배수','CAGR','MDD','Sharpe','Sortino','Calmar','CVaR 95%','회복기간(거래일)'],[[r['composition'],r['rebalance'],f"{r['initial_leverage']:.2f}배",p(r['cagr_pct']),p(r['mdd_pct']),f"{r['sharpe']:.2f}",f"{r['sortino']:.2f}",f"{r['calmar']:.2f}",p(r['cvar95_pct']),str(r['recovery_days'])+('' if r['recovered'] else ' (미회복)')] for r in pair])
    boot=table(['지표','비교 대상','2.5%','중앙값','97.5%'],[[r['metric'].replace('(%p)',''),r['comparison'],*[f"{r[k]:.2f}"+('%p' if r['comparison']=='혼합-QLD' else '%') for k in ['lower95','median','upper95']]] for r in d['bootstrap']])
    phase=table(['리밸런싱 주기','CAGR 최소','CAGR 최대','MDD 최소','MDD 최대'],[[r['rebalance'],p(r['cagr_min']),p(r['cagr_max']),p(r['mdd_min']),p(r['mdd_max'])] for r in d['phase']])
    cr=table(['고점 → 저점','NDX 낙폭','구성','구간 수익률','구간 MDD'],[[r['peak_date']+' → '+r['trough_date'],p(r['ndx_drawdown_pct']),'QLD' if r['qld']==1 else 'QQQ50+TQQQ50',p(r['peak_to_trough_return_pct']),p(r['interval_mdd_pct'])] for r in d['crisis']])
    cost=table(['구성','거래비용(bps)','종료시 이익 과세','CAGR','MDD(종료 과세 포함)'],[['QLD' if r['qld']==1 else 'QQQ50+TQQQ50',r['cost_bps_one_way'],f"{r['illustrative_terminal_gain_tax']*100:.0f}%",p(r['cagr_pct']),p(r['mdd_pct_including_terminal_tax'])] for r in d['cost']])
    section=f'''<section class="card" id="analysisDesign" aria-labelledby="designTitle">
<h2 id="designTitle">분석 설계: 924개 전략 16년 백테스트 <small>02. 이론/가설/방법</small></h2>
<p class="research-lead">231개 비중 × 4개 리밸런싱 = 924개 전략 · 동일 최초 목표 배수 간 비교</p>
<div class="stats" style="grid-template-columns:repeat(auto-fit,minmax(140px,1fr))">
<div class="stat"><span class="k">혼합 비중(5% 단위)</span><span class="v">{d['weights']}</span><span class="s">QQQ / QLD / TQQQ</span></div><div class="stat"><span class="k">리밸런싱</span><span class="v">4</span><span class="s">없음 / 3 / 6 / 12개월</span></div><div class="stat" style="background:var(--accent-soft)"><span class="k">전체 전략</span><span class="v">{d['strategies']}</span><span class="s">중복 제외 {d['unique']}개</span></div><div class="stat"><span class="k">공통 거래일</span><span class="v">{d['n_days']:,}</span><span class="s">{d['start']} ~ {d['end']}</span></div></div>
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:10px">
<div class="notice" style="background:var(--brand-soft)"><b>데이터</b><span>Yahoo Finance 수정종가(배당·분할 반영), USD 기준. FRED 3개월 국채금리(DGS3MO).</span><span>WRDS CRSP 총수익률 교차검증: 원자료 미포함으로 미수행. 발표자료의 0.01%p 이내 차이는 별도 근거 확인 필요.</span></div>
<div class="notice info"><b>평가 지표 및 용도</b><span>필터링: 보유 중 최악 원금손실 ≤ 감내 손실</span><span>선별: 필터 통과 전략의 전체기간 CAGR 최대</span><span>검증: Sharpe / Sortino / Calmar / MDD</span><span>고지: MDD 회복기간 / 일별 CVaR 95%</span></div>
<div class="notice" style="background:var(--chip)"><b>검증 방법 및 목적</b><span>진입 시점 및 보유기간별 성과 검증(1·3·5·10년)</span><span>블록 부트스트랩을 통한 성과 불확실성 평가</span><span>리밸런싱 기준월에 따른 성과 차이 검증</span><span>시장 급락기(NDX 고점 대비 −20% 이상) 손실 방어 효과 검증</span><span>거래비용 및 세금 가정 반영 후 실질 투자성과 검증</span></div></div>
<p class="research-goal">비교 원칙: 동일한 최초 목표 레버리지 배수에서 혼합 구성 및 리밸런싱 방식에 따른 성과 차이 비교</p>
<p class="hint">QLD 100%의 목표 배수 = 2배, QQQ 50% + TQQQ 50%의 최초 배수 = 1×0.5+3×0.5=2배. QLD는 일일 목표 배수를 추종하며 혼합은 실질 배수가 달라진다. 동일 2배 설정 {d['same2']}개(고유 {d['same2_unique']}개).</p>
<details open><summary>동일 2배 대표 전략 · 전체기간 평가 지표</summary>{a}<p class="foot">달력 기준 매수일로부터 3·6·12개월, 다음 거래일 종가에서 복원. Sortino는 일별 무위험수익률 미달분의 RMS를 연환산한 하방편차로 산출(기존 엔진의 음수 수익률 표준편차 방식과 다름). 회복기간은 MDD 고점부터 회복일까지, 미회복은 표본 종료일까지. 원금 손실과 MDD는 다름.</p></details>
<details open><summary>롤링 매수일 · 투자 진입 시점 및 보유기간별 손실 검증</summary><div class="sim-ctl"><label for="designYears">보유기간</label><select id="designYears">{''.join(f'<option value="{y}"'+(' selected' if y==3 else '')+f'>{y}년</option>' for y in [1,3,5,10])}</select></div><div class="tablebox"><table><thead><tr><th>전략</th><th>매수일 수</th><th>최악 원금손실</th><th>하위5% 원금손실</th><th>연수익 중앙값</th></tr></thead><tbody id="designRolling"></tbody></table></div><p class="foot">매 거래일 목표 비중으로 독립 시작하고 252·756·1260·2520거래일 보유. 매수일 기준 달력 리밸런싱. 전체 924개 설정 × 4개 기간 결과는 CSV에 수록.</p></details>
<details><summary>블록 부트스트랩 · 95% 재표본화 구간</summary>{boot}<p class="foot">동일 2배 대표 두 전략, 혼합은 12개월 복원. ETF 일별 수익률을 공통 21거래일 블록으로 500회 재표본화(시드 20261207), 달력 복원 일정을 고정해 재계산. 혼합−QLD 차이는 %p. 표본 내 경험적 불확실성 구간이며 미래 성과의 보장이나 엄밀한 모수 신뢰구간이 아님. 차이 구간에 0이 포함되면 일관된 우위를 단정할 수 없음.</p></details>
<details><summary>리밸런싱 기준월 · 첫 복원 시점 민감도</summary>{phase}<p class="foot">동일 매수일, 첫 리밸런싱을 1~주기 개월 뒤로 변경하고 이후 정해진 주기 유지. 대표 QQQ50+TQQQ50. 전체 동일 2배 조합은 CSV에 수록.</p></details>
<details><summary>위기구간 · 나스닥100 고점 대비 20% 이상 하락</summary>{cr}<p class="foot">공통 표본 시작 이후 NDX의 직전 고점부터 저점까지 하락률이 −20% 이하인 독립 낙폭 구간. 전체기간 운용 경로의 해당 구간 수익률과 구간 내 MDD. 혼합 12개월 복원, QLD 단일. 전체 924개 결과는 CSV에 수록.</p></details>
<details><summary>거래비용 및 세금 시나리오</summary>{cost}<p class="foot">단방향 회전율 = 비중 변동 절대값 합의 1/2. 0·10·25bp 비용 및 종료시 양의 누적이익에 0% 또는 22% 가상 과세. 실제 세법·중간 실현손익 과세·환율은 반영하지 않음. 기존 수정종가에 포함된 ETF 비용과 별도의 추가 비용 가정. 전체 동일 2배 조합은 CSV 수록.</p></details>
<h3 style="margin:0;font-size:15px">공격투자형 내 감내 손실별 최대 CAGR 전략 · 전체 915개 고유 전략</h3>
<div class="sim-ctl"><label for="designTol">원금 감내 손실</label><select id="designTol">{''.join(f'<option value="{x}"'+(' selected' if x==60 else '')+f'>−{x}%</option>' for x in range(30,81,5))}</select></div><div class="notice info" id="designSelection" aria-live="polite"></div><p class="foot">연구 대상은 공격투자형으로 제한. 위 보유기간과 손실 한도를 만족하는 전략 중 전체기간 CAGR 최대값을 참고용으로 산출. 동일 배수 비교와 별개의 상품 설계 단계이며, 아래 기존 가입 데모(거래일 주기 및 QQQ+TQQQ 라인업)와 분석 범위가 다름.</p>
<script type="application/json" id="designData">{json.dumps({'rolling':[r for r in d['rolling'] if r['strategy'] in names],'names':names,'selection':d['selection']},ensure_ascii=False,allow_nan=False)}</script>
<script>(function(){{const d=JSON.parse(document.getElementById('designData').textContent),y=document.getElementById('designYears'),tol=document.getElementById('designTol'),body=document.getElementById('designRolling'),out=document.getElementById('designSelection');function draw(){{body.replaceChildren();for(const r of d.rolling.filter(r=>r.years===Number(y.value))){{const tr=document.createElement('tr');for(const x of [d.names[r.strategy],r.n_buy_dates.toLocaleString('ko-KR'),r.worst_principal_loss_pct.toFixed(2)+'%',r.p5_principal_loss_pct.toFixed(2)+'%',r.median_cagr_pct.toFixed(2)+'%']){{const td=document.createElement('td');td.textContent=x;tr.append(td);}}body.append(tr);}}const s=d.selection.find(r=>r.years===Number(y.value)&&r.tolerance_pct===Number(tol.value));out.textContent=s&&s.eligible_count?`최초 ${{s.initial_leverage.toFixed(2)}}배 · QQQ ${{Math.round(s.qqq*100)}}% / QLD ${{Math.round(s.qld*100)}}% / TQQQ ${{Math.round(s.tqqq*100)}}% · ${{s.rebalance}} | CAGR ${{s.cagr_pct.toFixed(2)}}% · 최악 원금손실 ${{s.worst_principal_loss_pct.toFixed(2)}}% · 후보 ${{s.eligible_count}}개`:'조건을 충족하는 과거 전략 없음';}}y.addEventListener('change',draw);tol.addEventListener('change',draw);draw();}})();</script>
</section>'''
    src=(ROOT/'demo_v0.6.html').read_text(encoding='utf8'); anchor='  <div class="grid">\n    <form class="card" id="f"'; assert src.count(anchor)==1
    src=src.replace(anchor,section+'\n\n'+anchor)
    src=src.replace('레버리지 투자자 = ‘공격투자형’ 단일 등급','본 연구 대상 = ‘공격투자형’ 투자자')
    src=src.replace('<legend>투자성향 (투자자정보확인서)</legend>','<legend><button type="button" aria-expanded="false" aria-controls="prof-help" style="font:inherit;color:inherit;background:transparent;border:0;padding:0;cursor:pointer;text-align:left" onclick="const p=document.getElementById(this.getAttribute(&quot;aria-controls&quot;));p.hidden=!p.hidden;this.setAttribute(&quot;aria-expanded&quot;,String(!p.hidden))">투자성향 (투자자정보확인서) <span aria-hidden="true" style="color:var(--accent);font-size:14px">ⓘ</span></button></legend><p class="hint" id="prof-help" hidden style="background:var(--brand-soft);border-radius:8px;padding:10px 12px">5등급은 일반적 분류 예시. 본 연구의 대상은 공격투자형으로 한정하며 원금 감내 손실에 따라 세분화합니다. 실제 가입 규정의 단일 등급 의무를 의미하지 않습니다.</p>')
    src=src.replace("{ tol: 40, grade: '적극투자형' }","{ tol: 40, grade: '공격투자형 · 손실 감내 40%' }")
    src=src.replace('if (prof <= 3)', 'if (prof < 5)').replace('적극투자형 이상만 가입 (예시 규칙)','공격투자형만 연구 대상 (예시 규칙)')
    src=src.replace('<label for="p4">적극투자형</label>','<label for="p4" class="dim">적극투자형</label>')
    # remove now-unreachable prior cap rule; keep all other simulation logic unchanged
    a0=src.index('    // 적극투자형은 가장 낮은 상품까지'); b0=src.index('    const Lstar =',a0)
    src=src[:a0]+'    const effTol = tol;\n'+src[b0:]
    src=src.replace("const grade = prof === 4 ? '적극투자형' : tierTol.grade;","const grade = tierTol.grade;")
    (ROOT/'demo_v0.7.html').write_text(src,encoding='utf8')
if __name__=='__main__':main()
