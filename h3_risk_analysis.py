"""H3: 924 settings, 915 unique strategies. Uses design_validation.py outputs."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import backtest_engine as be
from design_validation import fast_paths, metrics
ROOT=Path(__file__).resolve().parent; OUT=ROOT/'results'
RISK={'vol_pct':'연환산 변동성','mdd_pct':'최대낙폭(MDD)','recovery_days':'최대낙폭 회복기간'}
REPS=[('QQQ(1배)',[1,0,0],'없음',None),('QLD(2배)',[0,1,0],'없음',None),('TQQQ(3배)',[0,0,1],'없음',None),('혼합(미실시)',[.5,0,.5],'없음',None),('혼합(12개월)',[.5,0,.5],'12개월',12)]
def frontier(d,k):
    z=d.assign(risk=d[k].abs()).sort_values(['risk','cagr_pct','strategy'],ascending=[True,False,True]); best=-np.inf; keep=[]
    for row in z.itertuples():
        if row.cagr_pct>best+1e-9:
            keep.append(row.strategy); best=row.cagr_pct
    return set(keep)
def main():
    a=pd.read_csv(OUT/'design_924_metrics.csv'); roll=pd.read_csv(OUT/'design_rolling_buy_dates.csv'); d=a[a.canonical].copy(); assert len(a)==924 and len(d)==915
    sets={k:frontier(d,k) for k in RISK}; members=d.copy()
    for k,s in sets.items():members[k+'_frontier']=members.strategy.isin(s)
    pairs=[]
    for x,y in [('vol_pct','mdd_pct'),('vol_pct','recovery_days'),('mdd_pct','recovery_days')]:
        A,B=sets[x],sets[y]; pairs.append(dict(risk_a=RISK[x],risk_b=RISK[y],n_a=len(A),n_b=len(B),intersection=len(A&B),union=len(A|B),jaccard_pct=100*len(A&B)/len(A|B)))
    p=be.load_prices(); dates=pd.DatetimeIndex(p.Date); price=p[be.ASSETS].to_numpy(); rf=be.load_riskfree(p.Date); ret=np.zeros_like(price); ret[1:]=price[1:]/price[:-1]-1; reps=[]; paths=[]; horizon=3*252
    for label,w,rule,months in REPS:
        W=np.array([w]); ident='_'.join(f'{v:.2f}' for v in w)+'_'+rule
        v,l=be.simulate(ret,W,be.rebalance_flags(dates,months)); v=v[:,0]; l=l[:,0]; m=metrics(v,rf); r=roll[(roll.strategy==ident)&(roll.years==3)].iloc[0]
        loss=[]
        for i in range(len(price)-horizon):
            ps=price[i:i+horizon+1]; ds=dates[i:i+horizon+1]; pp=fast_paths(ps,W,be.rebalance_flags(ds,months))[:,0]; loss.append((pp.min()-1)*100)
        loss=np.array(loss); q=float(np.percentile(loss,5)); tail=loss[loss<=q]; assert len(loss)==r.n_buy_dates and np.isclose(loss.min(),r.worst_principal_loss_pct) and np.isclose(q,r.p5_principal_loss_pct)
        for i,x in enumerate(loss):paths.append(dict(strategy=ident,buy_date=str(dates[i].date()),principal_loss_pct=x))
        reps.append(dict(label=label,strategy=ident,n_buy_dates=len(loss),worst_principal_loss_pct=float(loss.min()),p5_principal_loss_pct=q,tail5_mean_principal_loss_pct=float(tail.mean()),tail5_count=len(tail),max_effective_leverage=float(l.max()),**m))
    rr=roll[(roll.years==3)&roll.canonical][['strategy','worst_principal_loss_pct','p5_principal_loss_pct']].merge(d,on='strategy'); selection=[]
    for tol in range(30,81,5):
        f=rr[rr.worst_principal_loss_pct>=-tol-1e-9].sort_values(['cagr_pct','worst_principal_loss_pct','strategy'],ascending=[False,False,True]); row=dict(tolerance_pct=tol,eligible_count=len(f))
        if len(f): row.update(f.iloc[0][['strategy','qqq','qld','tqqq','rebalance','initial_leverage','cagr_pct','mdd_pct','worst_principal_loss_pct','sharpe','sortino','calmar','recovery_days','cvar95_pct']].to_dict())
        selection.append(row)
    for name,df in [('frontier_members',members),('frontier_overlap',pd.DataFrame(pairs)),('representative_metrics',pd.DataFrame(reps)),('rolling_principal_losses',pd.DataFrame(paths)),('selection',pd.DataFrame(selection))]:df.to_csv(OUT/f'h3_{name}.csv',index=False,encoding='utf-8-sig')
    payload=dict(start=str(dates[0].date()),end=str(dates[-1].date()),n_days=len(dates),strategies=len(a),unique=len(d),frontier_counts={RISK[k]:len(s) for k,s in sets.items()},overlap=pairs,representatives=reps,selection=selection)
    def safe(x):
        if isinstance(x,dict):return {k:safe(v) for k,v in x.items()}
        if isinstance(x,list):return [safe(v) for v in x]
        if isinstance(x,np.generic):return safe(x.item())
        if isinstance(x,float) and not np.isfinite(x):return None
        return x
    (OUT/'h3_demo_data.json').write_text(json.dumps(safe(payload),ensure_ascii=False,allow_nan=False),encoding='utf8')
    print(pd.DataFrame(pairs).to_string(index=False)); print(pd.DataFrame(reps).to_string(index=False))
if __name__=='__main__':main()
