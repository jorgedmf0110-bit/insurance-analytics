"""Reproducible, synthetic quote-to-policy analysis. Run from repository root."""
from pathlib import Path
import sqlite3
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, brier_score_loss
from reporting import export

out = Path('reports')
work = Path('data')


def generate():
    rng = np.random.default_rng(42)
    n = 60_000
    phone = rng.random(n) < .42
    premium = rng.integers(160, 800, n)
    day = pd.Timestamp('2025-01-01') + pd.to_timedelta(rng.integers(0,365,n),unit='D')
    quotes = pd.DataFrame(dict(id=np.arange(n), day=day,
        channel=np.where(phone,'Phone','Web'), eur=premium,
        province=rng.choice(['Madrid','Sevilla',' madrid ','Valencia','SEVILLA',None],n)))
    # Sales are simulated after checking the price is usable.
    quotes.loc[:115,'eur'] = -1
    won = (rng.random(n) < .18+.14*phone-.00015*(premium-480)) & (quotes.eur>0)
    policies = quotes.loc[won,['id']].copy()
    policies['policy'] = 'P'+policies.id.astype(str)
    draw = rng.random(len(policies))
    policies['event'] = np.select([draw<.055,draw<.12+.11*(premium[won]>550)+.06*(~phone[won])],
                                  ['change','exit'],default='active')
    pd.concat([quotes,quotes.tail(600)]).to_csv(work/'quotes.csv',index=False)
    policies.to_csv(work/'policies.csv',index=False)


def clean(raw):
    unique = raw.drop_duplicates().copy()
    if unique.id.isna().any() or unique.id.duplicated().any():
        raise ValueError('Missing or conflicting quote keys')
    unique['province'] = unique.province.str.strip().str.title().fillna('Unknown')
    ok = unique.eur.gt(0) & unique.eur.notna()
    return unique[ok], unique[~ok]


def model(gold):
    # Predict exit within 30 days using fields known at sale. Allow label maturity.
    sales = gold[gold.won==1]
    train = sales.day < '2025-09-01'
    test = sales.day >= '2025-10-01'
    X = pd.DataFrame({'price100':sales.eur/100,'phone':(sales.channel=='Phone').astype(int)})
    y = sales.lost
    clf = LogisticRegression().fit(X[train],y[train])
    pred = clf.predict_proba(X[test])[:,1]
    baseline = np.full(len(pred),y[train].mean())
    return pd.DataFrame([dict(model=k,n=len(pred),auc=roc_auc_score(y[test],p),
        brier=brier_score_loss(y[test],p)) for k,p in [('Train mean',baseline),('Logistic',pred)]])


def run():
    work.mkdir(exist_ok=True)
    out.mkdir(exist_ok=True)
    generate()
    raw = pd.read_csv(work/'quotes.csv')
    policies = pd.read_csv(work/'policies.csv')
    silver, bad = clean(raw)
    assert policies.id.is_unique and policies.policy.is_unique and policies.id.isin(silver.id).all()
    quality = dict(rows=len(raw), duplicates=raw.duplicated().sum(), rejected=len(bad),
                   accepted=len(silver), missing_province=(silver.province=='Unknown').sum())
    with sqlite3.connect(':memory:') as db:
        for name,frame in [('bronze',raw),('silver',silver),('rejects',bad),('policies',policies)]:
            frame.to_sql(name,db,index=False)
        db.executescript(Path('analytics.sql').read_text())
        gold = pd.read_sql('SELECT * FROM gold',db)
        monthly = pd.read_sql('SELECT * FROM monthly ORDER BY month,channel',db)
        with sqlite3.connect(work/'insurance.db') as disk:
            db.backup(disk)
    assert gold.id.is_unique and len(gold)==len(silver)
    assert monthly.sales.sum()==len(policies) and monthly.exits.sum()==(policies.event=='exit').sum()
    assert len(raw)==len(gold)+len(bad)+quality['duplicates']
    results = model(gold)
    for name,frame in [('quality',pd.DataFrame([quality])),('monthly',monthly),('model',results)]:
        frame.to_csv(out/(name+'.csv'),index=False)
    gold.to_csv(work/'gold.csv',index=False)
    export(monthly,quality,results)
    print(quality,results,monthly.groupby('channel')[['quotes','sales','exits','written']].sum(),sep='\n')


if __name__=='__main__':
    run()
