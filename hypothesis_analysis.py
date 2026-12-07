"""v0.6: slide-aligned passive hypotheses, actual adjusted prices, trading-day rebalancing."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import backtest_engine as be
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'results'
FREQ=[('없음',0),('3개월',63),('6개월',126),('12개월',252)]
LEV=np.round(np.linspace(1,3,41),2)
W=np.column_stack((1-(LEV-1)/2,np.zeros(len(LEV)),(LEV-1)/2))
HORIZON=756

def rolling_minima(p, steps):
    # Restart target weights for every purchase date; minimum relative to original principal.
    starts=np.arange(len(p)-HORIZON)
    q=W[:,0][None,:]/p[starts,0,None]; t=W[:,2][None,:]/p[starts,2,None]
    low=np.ones((len(starts),len(W)))
    for k in range(1,HORIZON+1):
        ix=starts+k; aq=p[ix,0,None]; bt=p[ix,2,None]; v=q*aq+t*bt
        np.minimum(low,v,out=low)
        if steps and k%steps==0 and k<HORIZON:
            q=v*W[:,0]/aq; t=v*W[:,2]/bt
    return low

def frontier(df,risk):
    # Retain equally nondominated strategies, rounding only for floating point ties.
    x=df.copy(); x['_risk']=x[risk].abs().round(8); x['_ret']=x.cagr.round(8)
    best=-np.inf; keep=[]
    for _,g in x.groupby('_risk',sort=True):
        top=g['_ret'].max()
        if top>best:
            keep.extend(g.loc[g['_ret']==top,'strategy'].tolist()); best=top
    return set(keep)

def main():
    OUT.mkdir(exist_ok=True)
    data=be.load_prices(); p=data[be.ASSETS].to_numpy(); n=len(p)
    assert np.isfinite(p).all() and (p>0).all() and n>HORIZON
    ret=np.zeros_like(p); ret[1:]=p[1:]/p[:-1]-1; rf=be.load_riskfree(data.Date)
    starts=np.arange(n-HORIZON); qld_min=np.ones(len(starts))
    for k in range(1,HORIZON+1): np.minimum(qld_min,p[starts+k,1]/p[starts,1],out=qld_min)
    qld=p[:,1]/p[0,1]; qld_metrics=be.compute_metrics(qld,np.full(n,2.),rf)
    rows=[]; h1=[]; paired=[]
    for label,step in FREQ:
        flags=np.zeros(n,dtype=bool)
        if step: flags[step::step]=True
        v,l=be.simulate(ret,W,flags); minima=rolling_minima(p,step)
        for i,L in enumerate(LEV):
            m=be.compute_metrics(v[:,i],l[:,i],rf)
            rows.append(dict(strategy=f'{L:.2f}x_{label}',leverage=L,rebalance=label,rebalance_days=step,qqq=W[i,0],tqqq=W[i,2],cagr=m['CAGR(%)'],mdd=m['MDD(%)'],volatility=m['연변동성(%)'],duration=m['낙폭지속기간(거래일)'],mdd_recovered=m['MDD회복여부'],leverage_min=l[:,i].min(),leverage_max=l[:,i].max(),leverage_range=np.ptp(l[:,i]),principal_loss_full=(v[:,i].min()-1)*100,principal_loss_3y_worst=(minima[:,i].min()-1)*100,principal_loss_3y_p5=(np.percentile(minima[:,i],5)-1)*100))
        i=20; mix=minima[:,i]; delta=(mix-qld_min)*100; eps=1e-8
        h1.append(dict(rebalance=label,n_buy_dates=len(starts),mix_full_min=v[:,i].min()*100,qld_full_min=qld.min()*100,mix_mdd=rows[-len(LEV)+i]['mdd'],qld_mdd=qld_metrics['MDD(%)'],mix_worst_min=mix.min()*100,qld_worst_min=qld_min.min()*100,mix_median_min=np.median(mix)*100,qld_median_min=np.median(qld_min)*100,higher_pct=(delta>eps).mean()*100,equal_pct=(abs(delta)<=eps).mean()*100,lower_pct=(delta< -eps).mean()*100,mean_delta_pp=delta.mean()))
        paired.extend(dict(rebalance=label,buy_date=str(data.Date.iloc[s].date()),end_date=str(data.Date.iloc[s+HORIZON].date()),mix_min=mix[j]*100,qld_min=qld_min[j]*100,delta_pp=delta[j]) for j,s in enumerate(starts))
    df=pd.DataFrame(rows); h1=pd.DataFrame(h1)
    # Single-ETF endpoints are identical across schedules: collapse duplicates.
    canon=df[(df.leverage.between(1.05,2.95)) | (df.rebalance=='없음')].copy()
    h2=df[np.isclose(df.leverage,2)].copy(); trends=[]
    for short,long in [('3개월','6개월'),('6개월','12개월'),('12개월','없음')]:
        a=canon[(canon.rebalance==short)&canon.leverage.between(1.05,2.95)].set_index('leverage')
        b=canon[(canon.rebalance==long)&canon.leverage.between(1.05,2.95)].set_index('leverage')
        d=b[['leverage_range','cagr','mdd']]-a[['leverage_range','cagr','mdd']]
        trends.append(dict(shorter=short,longer=long,n=len(d),range_increase_pct=(d.leverage_range>1e-8).mean()*100,cagr_increase_pct=(d.cagr>1e-8).mean()*100,mdd_improve_pct=(d.mdd>1e-8).mean()*100,mdd_worsen_pct=(d.mdd< -1e-8).mean()*100,mdd_tie_pct=(abs(d.mdd)<=1e-8).mean()*100))
    risks=['volatility','mdd','duration']; sets={k:frontier(canon,k) for k in risks}; overlaps=[]
    for i,a in enumerate(risks):
        for b in risks[i+1:]:
            sa,sb=sets[a],sets[b]; overlaps.append(dict(risk_a=a,risk_b=b,n_a=len(sa),n_b=len(sb),intersection=len(sa&sb),union=len(sa|sb),jaccard=len(sa&sb)/len(sa|sb)))
    members=canon.copy()
    for k in risks: members['frontier_'+k]=members.strategy.isin(sets[k])
    selections=[]
    for risk in ['mdd','principal_loss_3y_worst']:
        for limit in range(30,81,5):
            feasible=canon[canon[risk]>=-limit-1e-9].sort_values(['cagr',risk,'strategy'],ascending=[False,False,True])
            row=dict(risk=risk,limit=limit,feasible_count=len(feasible),strategy=None,leverage=None,rebalance=None,cagr=None,observed_loss=None)
            if len(feasible):
                s=feasible.iloc[0]; row.update(strategy=s.strategy,leverage=s.leverage,rebalance=s.rebalance,cagr=s.cagr,observed_loss=s[risk])
            selections.append(row)
    frames={'hypothesis_strategy_metrics':df,'hypothesis_H1_summary':h1,'hypothesis_H1_paired_3y':pd.DataFrame(paired),'hypothesis_H2_leverage2':h2,'hypothesis_H2_trends':pd.DataFrame(trends),'hypothesis_H3_frontier_members':members,'hypothesis_H3_overlap':pd.DataFrame(overlaps),'hypothesis_loss_constrained_selection':pd.DataFrame(selections)}
    for name,frame in frames.items(): frame.to_csv(OUT/(name+'.csv'),index=False,encoding='utf-8-sig')
    payload=dict(start=str(data.Date.iloc[0].date()),end=str(data.Date.iloc[-1].date()),n_buy_dates=len(starts),n_strategies=len(canon),h1=h1.to_dict('records'),h2=h2.to_dict('records'),trends=trends,overlaps=overlaps,selections=selections)
    (OUT/'hypothesis_demo_data.json').write_text(json.dumps(payload,ensure_ascii=False,allow_nan=False),encoding='utf-8')
    assert len(df)==164 and len(canon)==158 and all(np.isclose(h1.higher_pct+h1.equal_pct+h1.lower_pct,100))
    assert all((df.mdd<=1e-8)&(df.principal_loss_3y_worst<=1e-8))
    for s in selections:
        if s['strategy'] is not None: assert s['observed_loss']>=-s['limit']-1e-8
    print(h1.to_string(index=False)); print(h2[['rebalance','cagr','mdd','leverage_range']].to_string(index=False)); print(pd.DataFrame(overlaps).to_string(index=False))
    return payload

if __name__=='__main__': main()
