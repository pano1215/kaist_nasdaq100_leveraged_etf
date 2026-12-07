"""Slide 05: path dependence and volatility drag. Independent of strategy backtests."""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent

def terminal_ratio(s_ratio, leverage, sigma, years, rate=0., fee=0.):
    """Constant-leverage continuous-time model; sigma annualized, rate/fee decimals."""
    return s_ratio**leverage * np.exp(-.5*(leverage**2-leverage)*sigma**2*years + (1-leverage)*rate*years-fee*years)

def daily_path(returns, leverage):
    factors = 1 + leverage*np.asarray(returns, dtype=float)
    if np.any(factors <= 0):
        raise ValueError('Nonpositive daily leveraged factor; example model not applicable')
    return np.r_[100., 100*np.cumprod(factors)]

def main():
    out = ROOT/'results'; out.mkdir(exist_ok=True)
    returns = [.10, 1/1.10-1]
    paths = pd.DataFrame({'step':['initial','day1','day2'], 'index_return':[0,*returns]})
    for l in (1,2,3): paths[f'L{l}_value'] = daily_path(returns,l)
    paths.to_csv(out/'theory_path_dependency.csv',index=False,encoding='utf-8-sig')
    p = pd.read_csv(ROOT/'data'/'prices_merged.csv').sort_values('Date')
    rows=[]; sigma=p.QQQ_AdjClose.pct_change().std()*np.sqrt(252)
    for l,ticker in enumerate(['QQQ','QLD','TQQQ'],1):
        actual=p[f'{ticker}_AdjClose'].pct_change().std()*np.sqrt(252)
        rows.append(dict(leverage=l,ticker=ticker,start=p.Date.iloc[0],end=p.Date.iloc[-1],actual_annual_vol=actual,actual_half_variance=.5*actual**2,ideal_half_variance=.5*l*l*sigma**2,incremental_drag=.5*(l*l-l)*sigma**2,flat_index_model_return=terminal_ratio(1,l,sigma,1)-1))
    pd.DataFrame(rows).to_csv(out/'theory_volatility_drag.csv',index=False,encoding='utf-8-sig')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,ax=plt.subplots(figsize=(7,4))
    for l,ticker in enumerate(['QQQ','QLD','TQQQ'],1):
        ax.plot(range(3),paths[f'L{l}_value'],marker='o',label=f'{l}x ({ticker})')
        ax.annotate(f'{paths[f"L{l}_value"].iloc[-1]:.2f}',(2,paths[f'L{l}_value'].iloc[-1]),xytext=(7,0),textcoords='offset points')
    ax.set(xticks=range(3),xticklabels=['Initial','Index +10%','Index -9.09%'],ylabel='Value (initial = 100)',title='Path dependence: index returns to initial value',xlim=(-.1,2.35)); ax.grid(alpha=.25); ax.legend(); fig.tight_layout(); fig.savefig(out/'theory_path_dependency.png',dpi=160); plt.close(fig)
    assert np.allclose(paths.iloc[-1,2:].astype(float),[100,98.1818181818,94.5454545455])
    print(paths.to_string(index=False)); print(pd.DataFrame(rows).to_string(index=False))

if __name__=='__main__': main()
