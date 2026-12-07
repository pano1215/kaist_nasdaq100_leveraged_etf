"""대안 비교: 동일 최초 2배와 동일 MDD 한도. 기존 vix_analysis 결과를 사용하고 대표 전략은 원자료로 재검산."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import backtest_engine as be
import vix_analysis as vx

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'results'
COLS=['CAGR(%)','MDD(%)','평균Leff','Calmar']
def main():
    a=pd.read_csv(OUT/'vix_all_strategies_metrics.csv')
    assert len(a)==12272
    assert set(a['기준방식'])=={'-','확장창'}, '확장창 VIX 결과가 필요합니다.'
    p=be.load_prices(); dates=p.Date; di=pd.DatetimeIndex(dates)
    rf=be.load_riskfree(dates); full=vx.load_vix_full(); vix=vx.load_vix(dates,full)
    th=vx.vix_threshold_paths(dates,vix,full,'확장창')
    px=p[be.ASSETS].to_numpy(); ret=np.zeros((len(p),4))
    ret[1:,:3]=px[1:]/px[:-1]-1; ret[1:,3]=rf[1:]
    wcols=['QQQ비중','QLD비중','TQQQ비중','현금비중']
    base=a[(a['정기주기']=='12개월')&np.isclose(a['초기Leff'],2)]
    summaries=[]; detail=[]
    for rule,label in [('패시브','패시브'),('VIX디레버리징_Q2','VIX Q2')]:
        b=base[base['VIX규칙']==rule]
        specs=[
            ('실제 혼합 10개 평균' if rule=='패시브' else '혼합: 한 단계 낮춤 (10개 평균)',b[(b['그룹']=='혼합')&~np.isclose(b['QLD비중'],1)]),
            ('QLD 단일' if rule=='패시브' else 'QLD ↔ QQQ 전환',b[(b['그룹']=='혼합')&np.isclose(b['QLD비중'],1)]),
            ('TQQQ 2/3 + 현금 1/3' if rule=='패시브' else 'TQQQ+현금 ↔ 전액 현금',b[b['그룹']=='TQQQ+현금'])]
        for name,df in specs:
            assert len(df)==(10 if '평균' in name else 1)
            W=df[wcols].to_numpy()
            mode=None if rule=='패시브' else 'delever'
            regime=np.ones(len(p),dtype=int) if mode is None else vx.vix_regime(vix,th['Q2'],None)
            wr=vx.regime_weights(W,df['그룹'].to_numpy(),mode)
            V,L,_,_=vx.simulate_regime(ret,wr,regime,be.rebalance_flags(di,12),mode,0)
            vals=[]
            for j,(_,row) in enumerate(df.iterrows()):
                met=be.compute_metrics(V[:,j],L[:,j],rf)
                assert np.allclose([met[k] for k in COLS],row[COLS].astype(float).to_numpy(),atol=1e-8)
                vals.append([met[k] for k in COLS])
                detail.append(dict(mode=label,configuration=name,strategy=row['전략ID'],**{k:float(row[k]) for k in wcols+COLS}))
            avg=np.mean(vals,axis=0)
            summaries.append(dict(mode=label,configuration=name,n=len(df),**dict(zip(COLS,map(float,avg)))))
    selected=[]
    for tol in [40,50,60,70]:
        for label,mask in [('패시브',a['규칙유형']=='패시브'),('VIX Q2만',a['VIX규칙']=='VIX디레버리징_Q2'),('VIX 디레버리징 전체',a['규칙유형']=='VIX디레버리징')]:
            f=a[mask&(a['그룹']=='혼합')&(a['MDD(%)']>=-tol-1e-10)].sort_values(['CAGR(%)','MDD(%)','전략ID'],ascending=[False,False,True])
            r=f.iloc[0]
            selected.append(dict(tolerance=tol,mode=label,n_eligible=len(f),strategy=r['전략ID'],rule=r['VIX규칙'],rebalance=r['정기주기'],initial_leverage=float(r['초기Leff']),**{k:float(r[k]) for k in wcols+COLS}))
    for name,rows in [('same_2x',summaries),('same_2x_members',detail),('mdd_selection',selected)]:
        pd.DataFrame(rows).to_csv(OUT/f'alternative_{name}.csv',index=False,encoding='utf-8-sig')
    payload=dict(start=str(dates.iloc[0].date()),end=str(dates.iloc[-1].date()),n_days=len(dates),same_2x=summaries,selection=selected)
    (OUT/'alternative_demo_data.json').write_text(json.dumps(payload,ensure_ascii=False,allow_nan=False),encoding='utf8')
    print(pd.DataFrame(summaries).to_string(index=False)); print(pd.DataFrame(selected)[['tolerance','mode','rule','rebalance','initial_leverage','CAGR(%)','MDD(%)']].to_string(index=False))
if __name__=='__main__':main()
