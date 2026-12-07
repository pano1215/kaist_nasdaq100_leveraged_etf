"""H2: paired rolling periods, calendar resets, 252 trading days/year."""
from pathlib import Path
import json,re
import numpy as np
import pandas as pd
import backtest_engine as be
from design_validation import fast_paths
from extended_analysis import build_synthetic_prices
ROOT=Path(__file__).resolve().parent; OUT=ROOT/'results'; MIX=np.array([[.5,0,.5]])

def compare(p,dates,W,model):
    a=fast_paths(p,W,be.rebalance_flags(dates,None))[-1]; b=fast_paths(p,W,be.rebalance_flags(dates,12))[-1]; c0=100*(a**(252/(len(p)-1))-1); c1=100*(b**(252/(len(p)-1))-1)
    return pd.DataFrame(dict(model=model,qqq=W[:,0],qld=W[:,1],tqqq=W[:,2],none_cagr_pct=c0,annual_cagr_pct=c1,delta_cagr_pp=c1-c0))

def main():
    d=be.load_prices(); p=d[be.ASSETS].to_numpy(); dates=pd.DatetimeIndex(d.Date); ret=np.zeros_like(p); ret[1:]=p[1:]/p[:-1]-1
    full=[]; rows=[]
    for name,months,w in [('없음',None,MIX),('3개월',3,MIX),('6개월',6,MIX),('12개월',12,MIX),('QLD',None,np.array([[0.,1.,0.]]))]:
        flags=be.rebalance_flags(dates,months); v,l=be.simulate(ret,w,flags); v=v[:,0]; l=l[:,0]; i=l.argmax()
        full.append(dict(rule=name,cagr_pct=100*(v[-1]**(252/(len(v)-1))-1),mdd_pct=100*(v/np.maximum.accumulate(v)-1).min(),peak_leverage=l[i],peak_leverage_date=str(dates[i].date()),min_leverage=l.min(),rebalance_count=int(flags.sum())))
    for a in range(len(p)-252):
        end=min(len(p),a+2521); ps=p[a:end]; ds=dates[a:end]
        none=((ps/ps[0])@MIX.T)[:,0]; annual=fast_paths(ps,MIX,be.rebalance_flags(ds,12))[:,0]
        for h in (1,3,5,10):
            k=252*h
            if k>=len(ps):continue
            row=dict(years=h,buy_date=str(ds[0].date()),end_date=str(ds[k].date()))
            for label,v in [('none',none[:k+1]),('annual',annual[:k+1])]:
                row[label+'_principal_loss_pct']=100*(v.min()-1); row[label+'_mdd_pct']=100*(v/np.maximum.accumulate(v)-1).min(); row[label+'_cagr_pct']=100*(v[-1]**(1/h)-1)
            for metric in ['principal_loss_pct','mdd_pct','cagr_pct']:row['delta_'+metric]=row['annual_'+metric]-row['none_'+metric]
            rows.append(row)
    roll=pd.DataFrame(rows); summaries=[]
    for h,g in roll.groupby('years'):
        row=dict(years=int(h),n_buy_dates=len(g))
        for metric in ['principal_loss_pct','mdd_pct','cagr_pct']:
            v=g['delta_'+metric].to_numpy(); eps=1e-8
            row.update({metric+'_mean_delta_pp':v.mean(),metric+'_median_delta_pp':np.median(v),metric+'_same_pct':100*np.mean(abs(v)<=eps),metric+'_improved_pct':100*np.mean(v>eps),metric+'_worsened_pct':100*np.mean(v< -eps),metric+'_within_1pp_pct':100*np.mean(abs(v)<=1)})
        summaries.append(row)
    syn=build_synthetic_prices(); W=be.build_weight_grid(); W=W[(W>1e-9).sum(axis=1)>1]
    c=compare(syn[be.ASSETS].to_numpy(),pd.DatetimeIndex(syn.Date),W,'비용 미반영 NDX 합성 (228개 혼합)')
    raw=json.loads(re.search(r'<script type="application/json" id="sim">(.*?)</script>',(ROOT/'demo_v0.7.html').read_text(encoding='utf8'),re.S).group(1))['s']
    q=np.r_[1,np.cumprod(1+np.array(raw['q'])/1e6)]; t=np.r_[1,np.cumprod(1+np.array(raw['t'])/1e6)]; dt=pd.DatetimeIndex(pd.Timestamp(raw['d0'])+pd.to_timedelta(np.r_[0,np.cumsum(raw['dd'])],unit='D'))
    w=np.arange(1,20)/20; ww=np.column_stack([1-w,np.zeros_like(w),w]); c2=compare(np.column_stack([q,np.ones_like(q),t]),dt,ww,'비용 반영 데모 합성 (QQQ+TQQQ 19개)')
    synth=pd.concat([c,c2],ignore_index=True); ss=[]
    for model,g in synth.groupby('model',sort=False):
        x=g.delta_cagr_pp; ss.append(dict(model=model,n=len(g),mean_delta_pp=x.mean(),improved_count=int((x>1e-8).sum()),equal_count=int((abs(x)<=1e-8).sum()),worsened_count=int((x< -1e-8).sum()),min_delta_pp=x.min(),max_delta_pp=x.max()))
    for name,df in [('full',pd.DataFrame(full)),('rolling_paired',roll),('horizon_summary',pd.DataFrame(summaries)),('synthetic_comparison',synth),('synthetic_summary',pd.DataFrame(ss))]:df.to_csv(OUT/f'h2_{name}.csv',index=False,encoding='utf-8-sig')
    payload=dict(start=str(dates[0].date()),end=str(dates[-1].date()),full=full,horizon=summaries,synthetic=ss,synthetic_periods=[f'{syn.Date.iloc[0].date()} ~ {syn.Date.iloc[-1].date()}',f'{dt[0].date()} ~ {dt[-1].date()}'])
    (OUT/'h2_demo_data.json').write_text(json.dumps(payload,ensure_ascii=False,allow_nan=False),encoding='utf8')
    print(pd.DataFrame(full).to_string(index=False)); print(pd.DataFrame(summaries).to_string(index=False)); print(pd.DataFrame(ss).to_string(index=False))
if __name__=='__main__':main()
