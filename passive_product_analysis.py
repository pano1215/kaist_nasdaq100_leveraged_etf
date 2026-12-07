"""Passive EMP product suitability: existing 924-strategy / rolling / VIX outputs.
Restrict the product reference selection to a 12-calendar-month rebalance.
This is an in-sample reference, not an investment recommendation or loss guarantee.
"""
from pathlib import Path
import json
import pandas as pd
import numpy as np
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'results'
def main():
    a=pd.read_csv(OUT/'design_924_metrics.csv'); r=pd.read_csv(OUT/'design_rolling_buy_dates.csv')
    assert len(a)==924 and len(r)==3696
    p=r[r.rebalance.eq('12개월')].merge(a[['strategy','cagr_pct','mdd_pct','sharpe','sortino','calmar','recovery_days','cvar95_pct']],on='strategy',validate='many_to_one')
    rows=[]
    for y in (1,3,5,10):
        for tol in range(30,81,5):
            q=p[(p.years==y)&(p.worst_principal_loss_pct>=-tol-1e-9)].sort_values(['cagr_pct','worst_principal_loss_pct','strategy'],ascending=[False,False,True])
            row=dict(years=y,tolerance_pct=tol,eligible_count=len(q))
            if len(q): row.update(q.iloc[0][['strategy','qqq','qld','tqqq','initial_leverage','rebalance','n_buy_dates','cagr_pct','mdd_pct','worst_principal_loss_pct','p5_principal_loss_pct','median_cagr_pct','sharpe','sortino','calmar','recovery_days','cvar95_pct']].to_dict())
            rows.append(row)
    sel=pd.DataFrame(rows)
    c=[]
    for y in (1,3,5,10):
        q=p[p.years.eq(y)].set_index('strategy'); b=q.loc['0.00_1.00_0.00_12개월']; m=q.loc['0.50_0.00_0.50_12개월']
        c.append(dict(years=y,n_buy_dates=int(b.n_buy_dates),qld_worst=b.worst_principal_loss_pct,mix_worst=m.worst_principal_loss_pct,loss_improvement_pp=m.worst_principal_loss_pct-b.worst_principal_loss_pct,qld_median_cagr=b.median_cagr_pct,mix_median_cagr=m.median_cagr_pct,median_cagr_delta_pp=m.median_cagr_pct-b.median_cagr_pct))
    cmp=pd.DataFrame(c)
    h=pd.read_csv(OUT/'h2_full.csv').set_index('rule'); alt=pd.read_csv(OUT/'alternative_same_2x.csv')
    assert len(alt)==6
    costs=pd.read_csv(OUT/'design_cost_tax.csv'); costs=costs[(costs.strategy=='0.50_0.00_0.50_12개월')].copy()
    assert len(costs)==6
    for n,df in [('selection',sel),('qld_comparison',cmp),('passive_cost_scenarios',costs)]: df.to_csv(OUT/f'passive_product_{n}.csv',index=False,encoding='utf-8-sig')
    s=sel[(sel.years==3)&(sel.eligible_count>0)]
    assert np.isclose(s.initial_leverage.min(),1.15) and np.isclose(s.initial_leverage.max(),2.9)
    def records(df):return json.loads(df.to_json(orient='records',force_ascii=False,double_precision=12))
    payload=dict(start='2010-02-11',end='2026-08-28',selection=records(sel),qld_comparison=records(cmp),range_3y=[float(s.initial_leverage.min()),float(s.initial_leverage.max())],no_rebalance=records(h.loc[['없음']].reset_index())[0],annual=records(h.loc[['12개월']].reset_index())[0],alternatives=records(alt),passive_cost=records(costs),active_after_cost_slide={'cagr_before':29.8,'cagr_after':22.8,'mdd_before':-62.7,'mdd_after':-54.4,'status':'미검증: 해당 VIX 방어형 전략의 비용/세후 모형 및 원결과 없음'})
    (OUT/'passive_product_demo_data.json').write_text(json.dumps(payload,ensure_ascii=False,allow_nan=False),encoding='utf8')
    print(s[['tolerance_pct','initial_leverage','cagr_pct','worst_principal_loss_pct']].to_string(index=False));print(cmp.to_string(index=False))
if __name__=='__main__':main()
