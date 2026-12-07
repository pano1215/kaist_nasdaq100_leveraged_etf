"""Theory 3: log-growth and risk-aversion; reproduce demo's 252-trading-day strategy."""
from pathlib import Path
import json, re
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parent

def growth(L, mu, r, sigma):
    return r+L*(mu-r)-.5*L**2*sigma**2

def optimal(mu,r,sigma,gamma=1):
    if sigma<=0 or gamma<=0: raise ValueError('sigma and gamma must be positive')
    return (mu-r)/(gamma*sigma**2)

def curve():
    source=ROOT/'demo_v0.5.html'
    if not source.exists(): source=ROOT/'demo_v0.4.html'
    raw=json.loads(re.search(r'<script type="application/json" id="sim">(.*?)</script>',source.read_text(encoding='utf-8'),re.S).group(1))
    rows=[]
    for key,o in raw.items():
        q=np.r_[1,np.cumprod(1+np.array(o['q'])/1e6)]; t=np.r_[1,np.cumprod(1+np.array(o['t'])/1e6)]
        dates=pd.Timestamp(o['d0'])+pd.to_timedelta(np.r_[0,np.cumsum(o['dd'])],unit='D')
        for L in np.linspace(1,3,41):
            w=(L-1)/2; v=1.; uq=1-w; ut=w
            for k in range(1,len(q)):
                v=uq*q[k]+ut*t[k]
                if k%252==0 and k<len(q)-1: uq=v*(1-w)/q[k];ut=v*w/t[k]
            rows.append(dict(sample=key,leverage=L,cagr= v**(252/(len(q)-1))-1,start=str(dates[0].date()),end=str(dates[-1].date()),rebalance_trading_days=252))
    return pd.DataFrame(rows)

def main():
    out=ROOT/'results';out.mkdir(exist_ok=True)
    df=curve();df.to_csv(out/'theory_optimal_leverage_curve.csv',index=False)
    summary=df.loc[df.groupby('sample').cagr.idxmax()];summary.to_csv(out/'theory_optimal_leverage_summary.csv',index=False)
    pd.DataFrame([dict(mu=.12,r=.03,sigma=.2,gamma=g,optimal_leverage=optimal(.12,.03,.2,g),growth_at_optimum=growth(optimal(.12,.03,.2,g),.12,.03,.2)) for g in [1,2,3,4,5]]).to_csv(out/'theory_optimal_risk_aversion.csv',index=False)
    assert np.isclose(optimal(.12,.03,.2),2.25)
    import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
    fig,ax=plt.subplots(figsize=(8,4.5))
    for key,grp in df.groupby('sample'):
        ax.plot(grp.leverage,grp.cagr*100,label='2010–2026 real' if key=='a' else '1985–2026 synthetic (demo)')
        peak=grp.loc[grp.cagr.idxmax()];ax.scatter(peak.leverage,peak.cagr*100)
    ax.set(xlabel='Target leverage',ylabel='CAGR (%)',title='QQQ + TQQQ, rebalanced every 252 trading days');ax.legend();fig.tight_layout();fig.savefig(out/'theory_optimal_leverage_curve.png',dpi=150);plt.close(fig)
    print(summary.to_string(index=False));print(df[df.leverage==3].to_string(index=False))
if __name__=='__main__':main()
