"""Slide 06: leverage drift and periodic rebalancing, using existing engine."""
from pathlib import Path
import numpy as np
import pandas as pd
from backtest_engine import simulate, rebalance_flags
ROOT=Path(__file__).resolve().parent

def drift(index_return, target=2.):
    w=(target-1)/2
    q=(1-w)*(1+index_return); t=w*(1+3*index_return)
    if q<0 or t<0 or q+t<=0: raise ValueError('Invalid daily return')
    return q/(q+t), t/(q+t), (q+3*t)/(q+t)

def main():
    out=ROOT/'results'; out.mkdir(exist_ok=True)
    rows=[]
    for r in [-.1,0,.1]:
        q,t,l=drift(r); rows.append(dict(index_return=r,qqq_weight=q,tqqq_weight=t,effective_leverage=l,restored_leverage=2.))
    example=pd.DataFrame(rows); example.to_csv(out/'theory_leverage_drift_example.csv',index=False)
    p=pd.read_csv(ROOT/'data/prices_merged.csv').sort_values('Date'); dates=pd.DatetimeIndex(pd.to_datetime(p.Date)); prices=p[['QQQ_AdjClose','QLD_AdjClose','TQQQ_AdjClose']]; returns=prices.pct_change().fillna(0).to_numpy(); W=np.array([[.5,0,.5]])
    paths=pd.DataFrame({'Date':dates}); summary=[]
    for months in [None,3,6,12]:
        label='none' if months is None else str(months)+'m'; flags=rebalance_flags(dates,months); v,l=simulate(returns,W,flags); l=l[:,0]; paths[label+'_leverage']=l; paths[label+'_value']=v[:,0]; i=int(np.argmax(l)); summary.append(dict(rule=label,peak_leverage=l[i],peak_date=str(dates[i].date()),peak_tqqq_weight=(l[i]-1)/2,min_leverage=l.min(),rebalance_count=int(flags.sum())))
        assert np.allclose(l[flags],2.)
    paths['QLD_target_leverage']=2.; paths.to_csv(out/'theory_leverage_drift_path.csv',index=False); pd.DataFrame(summary).to_csv(out/'theory_leverage_drift_summary.csv',index=False)
    assert np.allclose(example.effective_leverage,[1.875,2,2.083333333333333])
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig,ax=plt.subplots(figsize=(7,4)); x=np.arange(3); ax.bar(x,example.qqq_weight*100,label='QQQ'); ax.bar(x,example.tqqq_weight*100,bottom=example.qqq_weight*100,label='TQQQ'); ax.set(xticks=x,xticklabels=[f'{r:+.0%} / {l:.2f}x' for r,l in zip(example.index_return,example.effective_leverage)],ylabel='Weight (%)',title='Weight drift after one trading day'); ax.legend(); fig.tight_layout(); fig.savefig(out/'theory_leverage_drift_example.png',dpi=150); plt.close(fig)
    fig,ax=plt.subplots(figsize=(10,4));
    for row in summary: ax.plot(dates,paths[row['rule']+'_leverage'],label=row['rule'],linewidth=1)
    ax.axhline(2,linestyle='--',label='QLD target'); ax.set(ylabel='Effective leverage',title='50/50 QQQ + TQQQ: leverage drift'); ax.legend(ncol=3); fig.tight_layout(); fig.savefig(out/'theory_leverage_drift_path.png',dpi=150); plt.close(fig)
    print(example.to_string(index=False)); print(pd.DataFrame(summary).to_string(index=False))
if __name__=='__main__': main()
