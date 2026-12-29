"""Account-level RFM groups and forward-looking inactivity evaluation."""
from common import np,pd,run,table,save
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.metrics import brier_score_loss,roc_auc_score
from threadpoolctl import threadpool_limits

FIELDS=['days_since','purchase_days','gross_sales']
DAY=pd.Timedelta(days=1)

def snapshot(d,at):
    prior=d[(d.date<=at)&(d.date>at-365*DAY)]
    f=prior.groupby('customer').agg(last=('date','max'),purchase_days=('date','nunique'),gross_sales=('amount','sum'))
    f['days_since']=(at-f.pop('last')).dt.days
    return f[FIELDS]

def history(d,cut):
    frames=[]
    at=cut-90*DAY
    while at-364*DAY>=d.date.min():
        x=snapshot(d,at)
        future=d[(d.date>at)&(d.date<=at+90*DAY)]
        x['inactive']=(~x.index.isin(future.customer)).astype(int)
        x['as_of']=at
        if len(x): frames.append(x.reset_index())
        at-=90*DAY
    return pd.concat(frames,ignore_index=True) if frames else pd.DataFrame()

def classify(x):
    if len(x)<12 or len(x.drop_duplicates())<3: return ['Unclustered']*len(x)
    z=StandardScaler().fit_transform(np.log1p(x))
    with threadpool_limits(limits=1):
        labels=KMeans(n_clusters=3,n_init=15,random_state=41).fit_predict(z)
    order=np.argsort([x.gross_sales[labels==i].median() for i in range(3)])
    return [f'Group {list(order).index(i)+1}' for i in labels]

def fit(x):
    return make_pipeline(StandardScaler(),LogisticRegression(max_iter=500)).fit(np.log1p(x[FIELDS]),x.inactive)

def evaluate(h,current):
    if h.empty or h.as_of.nunique()<4: return 'Too few completed historical windows.',None,None
    split=sorted(h.as_of.unique())[-2]
    train=h[h.as_of<split]
    test=h[h.as_of>=split]
    if train.customer.nunique()<30 or len(train)<80 or train.inactive.nunique()<2 or train.inactive.value_counts().min()<12 or len(test)<30 or test.inactive.nunique()<2:
        return 'Insufficient historical accounts or outcomes. Use the review rules only.',None,None
    p=fit(train).predict_proba(np.log1p(test[FIELDS]))[:,1]
    base=np.repeat(train.inactive.mean(),len(test))
    scores=pd.DataFrame([[name,brier_score_loss(test.inactive,v),roc_auc_score(test.inactive,v),len(train),len(test)]
                         for name,v in [('Logistic regression',p),('Historical rate',base)]],
                        columns=['Model','Brier','ROC AUC','Train rows','Test rows'])
    if scores.Brier.iloc[0]>=scores.Brier.iloc[1]:
        return 'Model did not beat the historical rate. Scores withheld.',scores,None
    fitted=fit(h)
    return 'Exploratory model passed the Brier comparison. Validate on future orders.',scores,fitted.predict_proba(np.log1p(current[FIELDS]))[:,1]

def analyse(df,cut,folder,grams):
    if grams is not None: raise ValueError('--grams is only for demand')
    x=snapshot(df,cut)
    if x.empty: raise ValueError('No sales in the last 365 days')
    groups=classify(x)
    h=history(df,cut)
    note,scores,prob=evaluate(h,x)
    x['group']=groups
    x['review']=np.select([x.days_since>=180,x.days_since>=90,x.purchase_days==1],
                          ['Check account status','Review reorder cycle','Check first delivery'],default='Routine review')
    if prob is not None: x['inactivity_pct']=100*prob
    x=x.sort_values(['days_since','gross_sales'],ascending=False).reset_index()
    summary=x.groupby('group',as_index=False).agg(accounts=('customer','size'),median_days=('days_since','median'),median_frequency=('purchase_days','median'),gross=('gross_sales','sum'))
    for name,frame in [('accounts',x),('segments',summary),('history',h),('evaluation',scores)]:
        path=folder/(name+'.csv')
        path.unlink(missing_ok=True)
        if frame is not None and not frame.empty: save(frame,path)
    cards=[('Active in past year',len(x)),('90+ days since sale',int((x.days_since>=90).sum())),('Single purchase day',int((x.purchase_days==1).sum())),('ML scores','Pilot' if prob is not None else 'Withheld')]
    body='<aside>'+note+' No purchase in the next 90 days is the outcome. A long buying cycle can look like inactivity.</aside>'
    body+='<h2>Customer groups</h2>Groups are numbered by increasing median spend. Bars show the share of accounts.'
    for row in summary.itertuples():
        body+=f'<p>{row.group} · {row.accounts} accounts</p><div style="padding:0"><div style="margin:0;padding:0;background:#167969;height:12px;width:{100*row.accounts/len(x)}%"></div></div>'
    body+=table(summary)+'<h2>Account review</h2><p>Past 365 days · longest gaps first. Check order history and contact preferences before following up.</p>'+table(x)
    body+='<h2>Evidence check</h2><p>'+str(len(h))+' completed account snapshots. Accounts may repeat over time. At least 30 distinct training accounts are required, alongside volume and outcome checks.</p>'
    if scores is not None:
        body+='<p>Final two 90-day windows. Lower Brier is better. ROC AUC measures ranking.</p>'+table(scores)
    return 'Customer retention',cards,body

if __name__=='__main__': run(analyse)
