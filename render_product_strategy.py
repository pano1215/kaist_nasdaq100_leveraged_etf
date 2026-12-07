"""Render separate passive / active product descriptions without changing the backtest engine."""
from pathlib import Path
import json
from render_h2 import table
ROOT=Path(__file__).resolve().parent

def main():
    d=json.loads((ROOT/'results/product_strategy_demo_data.json').read_text(encoding='utf8'))
    comparison=table(['구분','패시브 상품 (본 연구)','액티브 전략 (별도 확장)'],[
        ['연구 방향','기존 연구의 핵심 상품','기존 상품 구조를 활용한 별도 상품'],
        ['운용 목적','투자자의 레버리지 선택권 확대','시장 위험에 따라 목표 배수 조정'],
        ['레버리지 결정 주체','투자자 (감내 손실 → 기준 배수)','운용사 (사전에 정한 시장지표 규칙)'],
        ['운용 방식','고정 목표 배수로 정기 복원','시장 상황에 따라 목표 배수 변경 (전술적 자산배분, TAA)'],
        ['VIX 활용','미적용','위험 판단 및 운용 기준 (규칙 기반)'],
        ['상품 분류 (연구상)','패시브 EMP','액티브 EMP; 보수·벤치마크·공시 등 별도 검토 필요']])
    targets=table(['상품','시장 국면','QQQ','QLD','TQQQ','현금','목표 배수'],[[x['product'],x['state'],*[f'{x[k]*100:.0f}%' for k in ('qqq','qld','tqqq','cash')],f"{x['target_leverage']:.2f}배"] for x in d['targets']])
    results=table(['상품','CAGR','MDD','평균 실질 배수','고변동성 국면 비율','매매 횟수'],[[x['product'],f"{x['cagr_pct']:.2f}%",f"{x['mdd_pct']:.2f}%",f"{x['mean_leverage']:.2f}배",f"{x['defense_days_pct']:.2f}%",x['trade_count']] for x in d['metrics']])
    p=d['metrics'][0]; a=d['mix_average_passive']; b=d['mix_average_active_q2']
    section=f'''<section class="card" id="productStrategySeparation"><h2>확장: 패시브 상품과 액티브 전략의 구분 <small>04. 확장: 액티브 · 별도 상품 검토</small></h2>
<p class="research-lead">본 연구는 투자자가 배수를 정하는 패시브 상품이 핵심이며, 시장 위험 신호(VIX)로 목표 배수를 낮추는 액티브 전략은 별도 상품으로 검토한다.</p>
<p class="say">패시브 EMP는 목표 배수를 정기적으로 복원하지만 위기 상황에 맞춰 목표 배수 자체를 낮추지는 않는다. 최초 2배인 QQQ/TQQQ 50:50 혼합의 전체기간 MDD는 {p['mdd_pct']:.2f}% ({p['mdd_peak_date']}~{p['mdd_trough_date']})였다. 위기 시 배수를 낮춰 위험을 줄일 수 있는지 별도 검토한다.</p>
{comparison}<p class="hint">분류 근거: 사전에 정한 규칙에 따라 기계적으로 조정하더라도, 시장 위험을 감지하여 목표 배수 자체를 변경하는 것은 이 연구에서 액티브 운용으로 분류한다. 법적 상품 분류 및 공시 의무는 별도 확인이 필요하다.</p>
<h3 style="margin:0;font-size:15px">대표 상품의 목표 비중 (최초 2배, QQQ/TQQQ 50:50)</h3>{targets}
<h3 style="margin:0;font-size:15px">원자료 기반 성과 비교: 동일 초기 구성</h3>{results}<p class="foot">{d['start']}~{d['end']}, {d['n_days']:,} 거래일. {d['model']}. 목표 배수는 복원/전환 직후 설정값이며 일중·일별 실질 배수는 가격 변동으로 달라질 수 있다. 위 표는 단일 50:50 구성으로, 이전 동일 2배 혼합 평균 (패시브 CAGR {a['cagr_pct']:.2f}% / MDD {a['mdd_pct']:.2f}%, Q2 액티브 CAGR {b['cagr_pct']:.2f}% / MDD {b['mdd_pct']:.2f}%)과 구분한다.</p>
<p class="hint">모형 구분: 아래 가입 데모는 고정 VIX 기준 16.7/20.95에서 TQQQ 비중을 절반으로 줄이고 QQQ로 이동하는 2종목 모형이다. 위 분석은 확장창 VIX 기준으로 TQQQ→QLD, QLD→QQQ 한 단계 하향하는 3종목 모형이다. 두 모형의 결과는 직접 일치하지 않는다.</p>
<p class="research-goal">VIX 전략은 기존 패시브 상품의 개선이 아닌, 별도 액티브 상품으로의 확장 가능성을 검토한다.</p></section>'''
    src=(ROOT/'demo_v0.11.html').read_text(encoding='utf8')
    anchor='  <div class="grid">\n    <form class="card" id="f"'; assert src.count(anchor)==1
    src=src.replace(anchor,section+'\n\n'+anchor)
    replacements={
        '감내 손실에 맞춘 기준 배수, 선택할 수 있는 시장 대응과 복원 주기':'감내 손실에 맞춘 패시브 EMP · 별도 VIX 액티브 EMP 확장 시안',
        '투자성향(감내 손실)으로 기준 배수를 정합니다. 시장 대응은 패시브와 VIX 디레버리징 중에서, 기준 배수 복원은 3·6·12개월 중에서 고릅니다.':'투자성향(감내 손실)으로 기준 배수를 정합니다. 패시브 EMP 또는 별도 액티브 EMP의 연구용 가입 시안을 선택하고, 기준 배수 복원은 3·6·12개월 중에서 고릅니다. 동일 펀드 내 운용 옵션이 아닙니다.',
        '<b>시장 대응</b>패시브 또는 VIX가 높을 때 TQQQ 비중 절반':'<b>상품 구분</b>패시브 EMP / 별도 VIX 액티브 EMP',
        '<legend>시장 대응</legend>':'<legend>상품 유형 (별개 상품 시안)</legend><p class="hint">패시브는 고정 목표 배수 복원, 액티브는 VIX 기준으로 목표 배수를 변경합니다. 실제 상품에서는 별도 운용 구조를 검토해야 합니다.</p>',
        'for="mdP">패시브</label>':'for="mdP">패시브 EMP</label>',
        'for="mdQ2">VIX 디레버리징':'for="mdQ2">액티브 EMP · VIX 디레버리징',
        'for="mdQ3">VIX 디레버리징':'for="mdQ3">액티브 EMP · VIX 디레버리징',
        "'ALF <span>' + pn(tier)":"(md === 'P' ? '패시브 EMP <span>' : '액티브 EMP <span>') + pn(tier)",
        '예측 없이 보유만 합니다. 배수는 가격 변동에 따라 저절로 움직입니다.':'시장 예측 없이 고정 목표 배수를 정기 복원합니다. 복원 사이 실질 배수는 가격에 따라 움직입니다.',
        '시장 대응을 옵션으로 넣었습니다.':'시장 대응은 별도 액티브 상품으로 검토했습니다.',
        'VIX 옵션':'VIX 액티브 전략',
        '선택한 시장 대응과 복원 주기마다':'선택한 상품 유형과 복원 주기마다',
        "short + ' 옵션은":"short + ' 액티브 전략은",
    }
    for old,new in replacements.items():
        assert old in src,old
        src=src.replace(old,new)
    # Final display copy requested by the user.
    for old,new in {'    <div class="eyebrow">가입 화면 시안 · 연구용 예시 (투자권유 아님)</div>\n': '', '투자성향(감내 손실)으로 기준 배수를 정합니다. 패시브 EMP 또는 별도 액티브 EMP의 연구용 가입 시안을 선택하고, 기준 배수 복원은 3·6·12개월 중에서 고릅니다. 동일 펀드 내 운용 옵션이 아닙니다. 수치는 2010~2026 실제 ETF와 1985~2026 나스닥100 합성 자료 백테스트.': '투자성향(감내 손실)으로 기준 배수를 정합니다.<br>\n      패시브 EMP 또는 별도 액티브 EMP의 연구용 가입 시안을 선택하고,<br>\n      기준 배수 복원은 3·6·12개월 중에서 선택합니다.<br>\n      동일 펀드 내 운용 옵션이 아닙니다.<br>\n      수치는 2010~2026 실제 ETF와 1985~2026 나스닥100 합성 자료 백테스트 데이터입니다.', '연구 필요성: 진입 후 운용 기준의 부재': '연구 필요성: 시장 진입 후 레버리지 상품의 운용 기준의 부재'}.items():
        assert src.count(old)==1, old
        src=src.replace(old,new)
    # Keep the final demo focused on the interactive subscription screen.
    research_start = '  <section class="card research-intro"'
    form_start = '  <div class="grid">\n    <form class="card" id="f"'
    assert src.count(research_start)==1 and src.count(form_start)==1
    a,b=src.index(research_start),src.index(form_start)
    assert a<b and '원자료 기반 성과 비교: 동일 초기 구성' in src[a:b]
    src=src[:a]+src[b:]
    # Final subscription UI: collapsible product guidance; remove Q&A and its DOM references.
    for old,new in [('<legend>상품 유형 (별개 상품 시안)</legend><p class="hint">패시브는 고정 목표 배수 복원, 액티브는 VIX 기준으로 목표 배수를 변경합니다. 실제 상품에서는 별도 운용 구조를 검토해야 합니다.</p>', '<legend><button type="button" aria-expanded="false" aria-controls="product-help" style="font:inherit;color:inherit;background:transparent;border:0;padding:0;cursor:pointer;text-align:left" onclick="const p=document.getElementById(this.getAttribute(&quot;aria-controls&quot;));p.hidden=!p.hidden;this.setAttribute(&quot;aria-expanded&quot;,String(!p.hidden))">상품 유형 <span aria-hidden="true" style="color:var(--accent);font-size:14px">ⓘ</span></button></legend><div id="product-help" hidden style="background:var(--brand-soft);border-radius:8px;padding:10px 12px;display:grid;gap:6px"><p class="hint">패시브는 고정 목표 배수 복원, 액티브는 VIX 기준으로 목표 배수를 변경합니다. 실제 상품에서는 별도 운용 구조를 검토해야 합니다.</p><p class="hint" id="mdHint"></p></div>'), ('        <p class="hint" id="mdHint"></p>\n', ''), ('  <section class="card" id="whyCard">\n    <h2>5. 중간발표 질문에 대한 답 <small>지금 선택한 조건의 수치</small></h2>\n    <dl class="qa" id="why"></dl>\n    <p class="foot">VIX 기준값(16.7, 20.95)은 2010~2026 VIX 분포의 중앙값과 상위 25% 값으로, 같은 기간에 검증한 사후 기준입니다. VIX 액티브 전략은 매매가 잦아지며 거래비용·세금은 반영하지 않았습니다.</p>\n  </section>\n\n', ''), ("const card = $('cmpCard'), why = $('whyCard');\n    card.hidden = why.hidden = !current;", "const card = $('cmpCard');\n    card.hidden = !current;"), ("\n    // 중간발표 질문에 대한 답 (같은 조건의 수치로 채움)\n    const p = alf('P'), v = alf(vmd), cp = cash('P'), cv = cash(vmd);\n    const Lp = maxL(tierTol, 3, 0, DV.P[rp]), Lv = maxL(tierTol, 3, 0, DV[vmd][rp]);\n    const ap = Lp == null ? null : get(0, 3, Lp, DV.P[rp]), av = Lv == null ? null : get(0, 3, Lv, DV[vmd][rp]);\n    $('why').innerHTML =\n      '<div><dt>시장 상황에 맞춰 배수를 정해 주는 방식이 낫지 않나</dt>' +\n      '<dd>시장 대응은 별도 액티브 상품으로 검토했습니다. VIX가 ' + U + ' 이상이면 TQQQ 비중을 절반으로 낮춥니다. ALF ' + xL(L) + ' 기준 전체기간 최대낙폭은 ' +\n      pctPlain(p[4]) + '에서 <b>' + pctPlain(v[4]) + '</b>로 줄고, 연평균 수익률은 ' + pct(p[3]) + '에서 ' + pct(v[3]) + '로 낮아집니다.</dd></div>' +\n      '<div><dt>배수를 낮춘 것이 아니라 낮아진 것 아닌가</dt>' +\n      '<dd>맞습니다. 패시브에서는 비중이 저절로 변할 뿐이고, 상승이 길면 배수가 기준보다 높아진 채 하락을 맞습니다. VIX 액티브 전략은 목표 비중 자체를 낮춥니다. ' +\n      '위 시뮬레이션의 실질 배수 차트에서 색칠된 구간이 실제로 낮춘 기간입니다.</dd></div>' +\n      '<div><dt>TQQQ와 무위험자산을 섞는 것과 무엇이 다른가, 위기 때 안전자산으로 옮기면 되지 않나</dt>' +\n      '<dd>같은 ' + fmtL(L) + '의 TQQQ+현금은 패시브에서 최악 시점 손실 ' + pctPlain(cp[0]) + ', 연수익 중앙값 ' + pct(cp[2]) + '로 ALF(' + pctPlain(p[0]) + ', ' + pct(p[2]) + ')와 비슷합니다. ' +\n      '반면 VIX가 높을 때 전액 현금으로 옮기면 손실은 ' + pctPlain(cv[0]) + '로 줄지만 연수익 중앙값이 <b>' + pct(cv[2]) + '</b>로 떨어집니다. ' +\n      '절반만 낮추는 ALF는 ' + pct(v[2]) + '입니다.</dd></div>' +\n      '<div><dt>왜 더 좋은 상품일 수 있나</dt>' +\n      '<dd>' + (ap && av\n        ? '감내 손실이 같아도 더 높은 기준 배수를 쓸 수 있습니다. 감내 −' + tierTol + '%·3년 보유 기준으로 패시브는 ' + xL(Lp) + '(연수익 중앙값 ' + pct(ap[6]) + '), ' +\n          MODES[vmd].short + ' 액티브 전략은 <b>' + xL(Lv) + '</b>(' + pct(av[6]) + ')까지 가능합니다.'\n        : '감내 손실 한도 안에서 가능한 가장 높은 기준 배수를 제시합니다.') +\n      ' 투자자는 감내할 손실만 정하면 됩니다.</dd></div>';", ''), ('const { L, h, rp, md, tierTol } = current;', 'const { L, h, rp, md } = current;'), ('대안 비교와 피드백 답변: 같은 기준 배수', '대안 비교: 같은 기준 배수')]:
        assert src.count(old)==1, old[:100]
        src=src.replace(old,new)
    (ROOT/'demo_v0.12.html').write_text(src,encoding='utf8')
if __name__=='__main__':main()
