"""v0.7: 924-strategy design validation. All prices USD adjusted close, calendar schedules."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
import backtest_engine as be
ROOT=Path(__file__).resolve().parent; OUT=ROOT/'results'
FREQ=[('없음',None),('3개월',3),('6개월',6),('12개월',12)]
HORIZONS=(1,3,5,10)

def save(name,df):
    df.to_csv(OUT/(name+'.csv'),index=False,encoding='utf-8-sig')

def fast_paths(p,W,flags):
    """Value path computed segmentwise; no transaction costs."""
    n=len(p); v=np.empty((n,len(W))); v[0]=1
    cuts=np.r_[0,np.flatnonzero(flags),n-1]; cuts=np.unique(cuts)
    for a,b in zip(cuts[:-1],cuts[1:]):
        v[a+1:b+1]=(p[a+1:b+1]/p[a])@W.T*v[a]
    return v

def rolling(p,dates,W,freq):
    """Group starting dates with identical calendar phase/day. Every start is a reset date.
    A grouped path divided by value at any reset exactly matches an independent new purchase."""
    n=len(p); count=len(W); starts=np.arange(n-252)
    minima={h:np.full((n-252*h,count),np.nan) for h in HORIZONS}
    ends={h:np.full_like(minima[h],np.nan) for h in HORIZONS}
    groups={}
    if freq is None:
        # No reset: independent purchase weights require individual start, not relative path.
        for a in starts:
            end=min(n,a+252*10+1); v=(p[a:end]/p[a])@W.T
            for h in HORIZONS:
                k=252*h
                if a+k<n:
                    minima[h][a]=np.minimum(v[:k+1].min(axis=0),1); ends[h][a]=v[k]
    else:
        for a in starts:
            date=dates[a]; groups.setdefault((date.month%freq,date.day),[]).append(a)
        for group in groups.values():
            first=group[0]; flags=be.rebalance_flags(dates[first:],freq)
            assert all(a==first or flags[a-first] for a in group)
            v=fast_paths(p[first:],W,flags)
            for a in group:
                i=a-first
                for h in HORIZONS:
                    k=252*h
                    if a+k<n:
                        minima[h][a]=np.minimum(v[i:i+k+1].min(axis=0)/v[i],1); ends[h][a]=v[i+k]/v[i]
    rows=[]
    for h in HORIZONS:
        m=minima[h]; e=ends[h]; assert np.isfinite(m).all() and np.isfinite(e).all()
        j=m.argmin(axis=0)
        for s in range(count):
            rows.append(dict(weight_index=s,years=h,n_buy_dates=len(m),worst_principal_loss_pct=(m[j[s],s]-1)*100,worst_buy_date=str(dates[j[s]].date()),p5_principal_loss_pct=(np.percentile(m[:,s],5)-1)*100,median_cagr_pct=np.median(e[:,s]**(1/h)-1)*100,worst_terminal_return_pct=(e[:,s].min()-1)*100))
    return rows

def metrics(v,rf):
    r=v[1:]/v[:-1]-1; years=len(r)/252; cagr=(v[-1]/v[0])**(1/years)-1; dd=v/np.maximum.accumulate(v)-1; mdd=dd.min(); ex=r-rf[1:]; vol=np.std(r,ddof=1)*np.sqrt(252); downside=np.sqrt(np.mean(np.minimum(ex,0)**2)*252)
    trough=int(dd.argmin()); peak=int(np.argmax(v[:trough+1][::-1])); peak=trough-peak; rec=np.flatnonzero(v[trough:]>=v[peak]); dur=trough+int(rec[0])-peak if len(rec) else len(v)-1-peak
    return dict(cagr_pct=cagr*100,mdd_pct=mdd*100,vol_pct=vol*100,sharpe=np.mean(ex)*252/vol if vol else np.nan,sortino=np.mean(ex)*252/downside if downside else np.nan,calmar=cagr/abs(mdd) if mdd else np.nan,cvar95_pct=np.mean(r[r<=np.quantile(r,.05)])*100,recovery_days=dur,recovered=bool(len(rec)))

def bootstrap(ret,flags,seed=20261207,B=500,block=21):
    """Paired moving-block bootstrap of underlying ETF returns; rerun fixed calendar flags."""
    rng=np.random.default_rng(seed); n=len(ret)-1; starts=rng.integers(0,n-block+1,size=(B,int(np.ceil(n/block)))); ix=(starts[:,:,None]+np.arange(block)).reshape(B,-1)[:,:n]+1
    W=np.array([[0.,1.,0.],[.5,0.,.5]]); w=np.broadcast_to(W,(B,2,3)).copy(); v=np.ones((B,2)); peak=v.copy(); mdd=np.zeros_like(v)
    for t in range(n):
        r=ret[ix[:,t],:]; gross=1+(w*r[:,None,:]).sum(axis=2); v*=gross; peak=np.maximum(peak,v); mdd=np.minimum(mdd,v/peak-1); w=w*(1+r[:,None,:])/gross[:,:,None]
        if flags[t+1]: w[:]=W
    cagr=(v**(252/n)-1)*100; mdd*=100; rows=[]
    for name,z in [('CAGR(%p)',cagr),('MDD(%p)',mdd)]:
        for col,x in [('QLD',z[:,0]),('QQQ50+TQQQ50',z[:,1]),('혼합-QLD',z[:,1]-z[:,0])]:
            lo,med,hi=np.quantile(x,[.025,.5,.975]); rows.append(dict(metric=name,comparison=col,lower95=lo,median=med,upper95=hi,replicates=B,block_days=block))
    return rows

def phase_flags(dates,freq,offset):
    f=np.zeros(len(dates),bool); start=dates[0]; k=offset
    while (target:=start+pd.DateOffset(months=k))<=dates[-1]:
        i=dates.searchsorted(target)
        if i<len(f):f[i]=True
        k+=freq
    return f

def crisis_episodes(ndx):
    peak=0; trough=0; rows=[]
    def add(end,recovered):
        if ndx[trough]/ndx[peak]-1<=-.2: rows.append((peak,trough,end,recovered))
    for i in range(1,len(ndx)):
        if ndx[i]>=ndx[peak]:
            add(i,True); peak=trough=i
        elif ndx[i]<ndx[trough]: trough=i
    if peak<len(ndx)-1:add(len(ndx)-1,False)
    return rows

def cost_scenario(ret,flags,W,bps,tax):
    """One-way turnover = half L1, bps on one-way turnover; terminal positive gains only."""
    v=np.ones(len(W)); w=W.copy(); peak=v.copy(); dd=np.zeros_like(v); total_turn=np.zeros_like(v)
    for t in range(1,len(ret)):
        gross=1+w@ret[t]; v*=gross; w=w*(1+ret[t])/gross[:,None]
        if flags[t]:
            turn=np.abs(w-W).sum(axis=1)/2; v*=1-turn*bps/10000; total_turn+=turn; w=W.copy()
        if t==len(ret)-1: v-=np.maximum(v-1,0)*tax
        peak=np.maximum(peak,v); dd=np.minimum(dd,v/peak-1)
    return (v**(252/(len(ret)-1))-1)*100,dd*100,total_turn

def main():
    OUT.mkdir(exist_ok=True); d=be.load_prices(); dates=pd.DatetimeIndex(d.Date); p=d[be.ASSETS].to_numpy(); rf=be.load_riskfree(d.Date); ret=np.zeros_like(p); ret[1:]=p[1:]/p[:-1]-1
    W=be.build_weight_grid(); lev=W@be.LEVERAGE; assert len(W)==231 and len(dates)==4162
    nd=pd.read_csv(ROOT/'data/NDX.csv'); nd.Date=pd.to_datetime(nd.Date); ndx=nd.set_index('Date').reindex(dates)['^NDX_AdjClose'].to_numpy(); assert np.isfinite(ndx).all()
    ep=crisis_episodes(ndx); allrows=[]; rollrows=[]; crisis=[]; cost=[]; phase=[]
    indices=np.flatnonzero(np.isclose(lev,2)); mix=np.flatnonzero(np.all(np.isclose(W,[.5,0,.5]),axis=1))[0]; qld=np.flatnonzero(np.all(np.isclose(W,[0,1,0]),axis=1))[0]
    def identity(i,label): return dict(strategy=f'{W[i,0]:.2f}_{W[i,1]:.2f}_{W[i,2]:.2f}_{label}',qqq=W[i,0],qld=W[i,1],tqqq=W[i,2],initial_leverage=round(lev[i],4),rebalance=label,canonical=bool(label=='없음' or np.count_nonzero(W[i])>1))
    for label,freq in FREQ:
        flags=be.rebalance_flags(dates,freq); v=fast_paths(p,W,flags)
        for i in range(len(W)): allrows.append({**identity(i,label),**metrics(v[:,i],rf)})
        for r in rolling(p,dates,W,freq): rollrows.append({**identity(r.pop('weight_index'),label),**r})
        for a,b,e,rec in ep:
            seg=v[a:b+1]/v[a]; dd=seg/np.maximum.accumulate(seg,axis=0)-1
            for i in range(len(W)): crisis.append({**identity(i,label),'peak_date':str(dates[a].date()),'trough_date':str(dates[b].date()),'episode_end':str(dates[e].date()),'ndx_recovered':rec,'ndx_drawdown_pct':(ndx[b]/ndx[a]-1)*100,'peak_to_trough_return_pct':(seg[-1,i]-1)*100,'interval_mdd_pct':dd[:,i].min()*100})
        for bps in [0,10,25]:
            for tax in [0,.22]:
                c,m,t=cost_scenario(ret,flags,W[indices],bps,tax)
                for j,i in enumerate(indices):cost.append({**identity(i,label),'cost_bps_one_way':bps,'illustrative_terminal_gain_tax':tax,'cagr_pct':c[j],'mdd_pct_including_terminal_tax':m[j],'cumulative_one_way_turnover':t[j]})
        if freq:
            for offset in range(1,freq+1):
                vv=fast_paths(p,W[indices],phase_flags(dates,freq,offset))
                for j,i in enumerate(indices):phase.append({**identity(i,label),'first_rebalance_offset_months':offset,**metrics(vv[:,j],rf)})
        print('완료',label,flush=True)
    a=pd.DataFrame(allrows); roll=pd.DataFrame(rollrows); cr=pd.DataFrame(crisis); co=pd.DataFrame(cost); ph=pd.DataFrame(phase); boot=pd.DataFrame(bootstrap(ret,be.rebalance_flags(dates,12)))
    assert len(a)==924 and a.canonical.sum()==915 and len(roll)==3696
    # Verify segment/group method against original daily engine and an independent purchase.
    sample=250; flags=be.rebalance_flags(dates,3); vv,_=be.simulate(ret,W[[mix,qld]],flags); assert np.allclose(vv,fast_paths(p,W[[mix,qld]],flags))
    s=dates[sample:sample+757]; vv=fast_paths(p[sample:sample+757],W[[mix]],be.rebalance_flags(s,3)); assert vv.min()<=1+1e-12
    pair=a[np.isclose(a.initial_leverage,2)].copy(); pair['composition']=np.where(pair.qld==1,'QLD',np.where((pair.qqq==.5)&(pair.tqqq==.5),'QQQ50+TQQQ50','기타 동일 2배 조합'))
    sel=[]
    for h in HORIZONS:
        r=roll[(roll.years==h)&roll.canonical].merge(a[['strategy','cagr_pct','mdd_pct']],on='strategy')
        for tol in range(30,81,5):
            f=r[r.worst_principal_loss_pct>=-tol-1e-9].sort_values(['cagr_pct','worst_principal_loss_pct','strategy'],ascending=[False,False,True]); row=dict(years=h,tolerance_pct=tol,eligible_count=len(f));
            if len(f):row.update(f.iloc[0][['strategy','qqq','qld','tqqq','initial_leverage','rebalance','cagr_pct','mdd_pct','worst_principal_loss_pct']].to_dict())
            sel.append(row)
    selection=pd.DataFrame(sel)
    for name,df in [('design_924_metrics',a),('design_rolling_buy_dates',roll),('design_same_2x',pair),('design_bootstrap',boot),('design_rebalance_phase',ph),('design_crisis_episodes',cr),('design_cost_tax',co),('design_loss_selection',selection)]:save(name,df)
    show=pair[pair.composition!='기타 동일 2배 조합']; pair_ids=show.strategy.tolist(); subroll=roll[roll.strategy.isin(pair_ids)]; subphase=ph[(ph.qqq==.5)&(ph.tqqq==.5)].groupby('rebalance').agg(cagr_min=('cagr_pct','min'),cagr_max=('cagr_pct','max'),mdd_min=('mdd_pct','min'),mdd_max=('mdd_pct','max')).reset_index(); subcr=cr[(cr.strategy.isin(pair_ids))&(cr.rebalance=='12개월')]; subco=co[(co.strategy.isin(pair_ids))&(co.rebalance=='12개월')]
    payload=dict(start=str(dates[0].date()),end=str(dates[-1].date()),n_days=len(dates),weights=len(W),strategies=len(a),unique=int(a.canonical.sum()),same2=len(pair),same2_unique=int(pair.canonical.sum()),pairs=show.to_dict('records'),rolling=subroll.to_dict('records'),bootstrap=boot.to_dict('records'),phase=subphase.to_dict('records'),crisis=subcr.to_dict('records'),cost=subco.to_dict('records'),selection=selection.astype(object).where(pd.notna(selection),None).to_dict('records'),crsp_status='원자료 미포함·교차검증 미수행')
    (OUT/'design_demo_data.json').write_text(json.dumps(payload,ensure_ascii=False,allow_nan=False),encoding='utf8')
    print('전략',len(a),'고유',a.canonical.sum(),'동일2배',len(pair),'롤링',len(roll),'위기',len(ep)); print(boot.to_string(index=False))
    return payload
if __name__=='__main__':main()
