"""v0.12: explicitly separate fixed-target passive EMP from VIX-responsive active EMP.
Reuse the existing engine and data. Classification here is research design, not a legal determination.
"""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import backtest_engine as be
import vix_analysis as vx
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'results'

def main():
    p=be.load_prices(); dates=p.Date; di=pd.DatetimeIndex(dates)
    rf=be.load_riskfree(dates); full=vx.load_vix_full(); vix=vx.load_vix(dates,full)
    th=vx.vix_threshold_paths(dates,vix,full,'확장창'); px=p[be.ASSETS].to_numpy()
    ret=np.zeros((len(p),4)); ret[1:,:3]=px[1:]/px[:-1]-1; ret[1:,3]=rf[1:]
    W=np.array([[.5,0,.5,0]]); group=np.array(['혼합']); flags=be.rebalance_flags(di,12)
    targets=[]; metrics=[]; paths=pd.DataFrame({'Date':dates,'VIX':vix,'Q2_expanding':th['Q2'],'Q3_expanding':th['Q3']})
    for name,kind,key in [('패시브 EMP','패시브',None),('액티브 EMP Q2','액티브','Q2'),('액티브 EMP Q3','액티브','Q3')]:
        mode=None if key is None else 'delever'; reg=np.ones(len(p),dtype=int) if key is None else vx.vix_regime(vix,th[key],None)
        wr=vx.regime_weights(W,group,mode); normal=wr[1,0]@vx.LEV4; defense=wr[2,0]@vx.LEV4
        assert np.isclose(normal,2) and np.isclose(defense,2 if key is None else 1.5)
        assert np.allclose(wr.sum(axis=2),1)
        for state,i in [('정상',1),('고변동성',2)]:
            w=wr[i,0]; targets.append(dict(product=name,category=kind,state=state,qqq=w[0],qld=w[1],tqqq=w[2],cash=w[3],target_leverage=float(w@vx.LEV4)))
        V,L,ntr,turn=vx.simulate_regime(ret,wr,reg,flags,mode,0); m=be.compute_metrics(V[:,0],L[:,0],rf)
        peak=np.maximum.accumulate(V[:,0]); dd=V[:,0]/peak-1; i=int(np.argmin(dd)); j=int(np.argmax(V[:i+1,0]))
        row=dict(product=name,category=kind,rule=key or '고정 목표',normal_target=float(normal),defensive_target=float(defense),cagr_pct=float(m['CAGR(%)']),mdd_pct=float(m['MDD(%)']),mean_leverage=float(m['평균Leff']),peak_leverage=float(L.max()),mdd_peak_date=str(di[j].date()),mdd_trough_date=str(di[i].date()),defense_days_pct=float(np.mean(reg==2)*100),trade_count=int(ntr[0]))
        metrics.append(row); suffix=key or 'P'; paths[f'value_{suffix}']=V[:,0]; paths[f'effective_{suffix}']=L[:,0]; paths[f'target_{suffix}']=(wr[reg,0]@vx.LEV4); paths[f'regime_{suffix}']=reg
        assert np.allclose(paths[f'target_{suffix}'],2 if key is None else np.where(reg==2,1.5,2))
    alt=pd.read_csv(OUT/'alternative_same_2x.csv'); assert len(alt)==6
    h2=pd.read_csv(OUT/'h2_full.csv'); annual=h2[h2.rule.eq('12개월')].iloc[0]; assert np.isclose(metrics[0]['mdd_pct'],annual.mdd_pct) and np.isclose(metrics[0]['cagr_pct'],annual.cagr_pct)
    pd.DataFrame(metrics).to_csv(OUT/'product_strategy_comparison.csv',index=False,encoding='utf-8-sig')
    pd.DataFrame(targets).to_csv(OUT/'product_strategy_targets.csv',index=False,encoding='utf-8-sig')
    paths.to_csv(OUT/'product_strategy_paths.csv',index=False,encoding='utf-8-sig')
    payload=dict(start=str(di[0].date()),end=str(di[-1].date()),n_days=len(p),metrics=metrics,targets=targets,model='달력 12개월 복원 · 확장창 VIX · 전일 신호 다음 거래일 종가 · 10% 해제 완충 · 추가 비용/세금 미반영',mix_average_passive={'cagr_pct':float(alt.iloc[0]['CAGR(%)']),'mdd_pct':float(alt.iloc[0]['MDD(%)'])},mix_average_active_q2={'cagr_pct':float(alt.iloc[3]['CAGR(%)']),'mdd_pct':float(alt.iloc[3]['MDD(%)'])})
    (OUT/'product_strategy_demo_data.json').write_text(json.dumps(payload,ensure_ascii=False,allow_nan=False),encoding='utf8')
    print(pd.DataFrame(metrics).to_string(index=False))
if __name__=='__main__':main()
