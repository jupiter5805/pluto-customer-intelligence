"""Local ledger import, synthetic examples and self-contained report layout."""
import argparse, html, re
from pathlib import Path
import numpy as np
import pandas as pd
from openpyxl import load_workbook

COLS = ['date','customer','units','amount']

def example():
    rng=np.random.default_rng(41)
    rows=[]
    for i in range(100):
        rate=rng.uniform(.06,.65)
        start=int(rng.integers(0,20))
        stop=int(rng.integers(24,60))
        for j,m in enumerate(pd.date_range('2022-01-01',periods=48,freq='MS')):
            if start<=j<stop and rng.random()<rate*(1.45 if m.month in (3,10,11) else 1):
                n=int(rng.integers(1,14))*100
                rows.append([m+pd.Timedelta(days=int(rng.integers(0,28))),f'Account {i+1:03}',n,n*(20+i%12)])
    return pd.DataFrame(rows,columns=COLS).sort_values('date')

def read(path,cut):
    rejected=[]
    records=[]
    def reject(s,i,reason):
        rejected.append([s,i,reason])
    if path.suffix.lower()=='.csv':
        data=pd.read_csv(path,dtype=str,keep_default_na=False)
        if not set(COLS)<=set(data): raise ValueError('Expected '+','.join(COLS))
        records=[('CSV',i,*r) for i,r in enumerate(data[COLS].itertuples(index=False,name=None),2)]
    else:
        book=load_workbook(path,read_only=True,data_only=True)
        for sheet in book:
            s=sheet.title
            if s.strip().lower() in ('sales','p n l','uk orders','cheque details'):
                reject(s,0,'summary or other ledger'); continue
            rows=sheet.values
            for i,r in enumerate(rows,1):
                h=[str(x).strip().lower() for x in r]
                if 'qty' in h and 'description' in h and ('due' in h or 'amount due' in h) and ('category' in h or 'cat' in h):
                    break
                if i>=6: break
            else:
                reject(s,0,'unsupported layout');continue
            try:
                q=h.index('qty')
                a=h.index('due') if 'due' in h else h.index('amount due')
                c=h.index('cat') if 'cat' in h else h.index('category')
                t=h.index('date') if 'date' in h else h.index('description')-2
                if t<0: raise ValueError
            except ValueError:
                reject(s,0,'unsupported layout'); continue
            for j,r in enumerate(rows,i+1):
                if not any(r): continue
                label=re.sub('[^a-z]','',str(r[c]).lower())
                if label not in ('sale','sales','csale','csales','creditsale','creditsales'):
                    reject(s,j,'not labelled sale');continue
                records.append((s,j,r[t],s,r[q],r[a]))
        book.close()
    out=[]
    for s,i,d,c,u,a in records:
        try:
            if isinstance(d,(float,int)) or (isinstance(d,str) and not re.fullmatch(r'\d{4}-\d{2}-\d{2}',d)): raise ValueError
            d=pd.Timestamp(d).normalize()
            if pd.isna(d) or d.year<2020 or d>cut: raise ValueError
            u,a=float(u),float(a)
            if not np.isfinite([u,a]).all() or min(u,a)<=0 or not str(c).strip(): raise ValueError
        except (TypeError,ValueError,AttributeError,OverflowError):
            reject(s,i,'missing, invalid or outside window');continue
        out.append([d,str(c).strip(),u,a])
    return pd.DataFrame(out,columns=COLS).sort_values('date'),pd.DataFrame(rejected,columns=['source','row','reason'])

def save(df,path):
    df=df.copy()
    for col in df.select_dtypes(include=['object','string']):
        df[col]=df[col].map(lambda x: "'"+x if isinstance(x,str) and re.match(r'^\s*[=+@-]',x) else x)
    df.to_csv(path,index=False)

def run(analyse):
    p=argparse.ArgumentParser()
    p.add_argument('--input',type=Path)
    p.add_argument('--as-of')
    p.add_argument('--grams',type=float,help='Gross grams per unit, including waste')
    opt=p.parse_args()
    if opt.input and not opt.as_of: p.error('Supply --as-of YYYY-MM-DD, last verified complete date')
    if opt.grams is not None and not 0<opt.grams<1e6: p.error('Invalid gross weight')
    cut=pd.Timestamp(opt.as_of or '2025-12-31').normalize()
    if not opt.input and cut!=pd.Timestamp('2025-12-31'): p.error('Demo has a fixed cutoff')
    if pd.isna(cut) or cut>pd.Timestamp.today().normalize(): p.error('Use a completed historical date')
    folder=Path('private-results' if opt.input else 'demo-results')
    folder.mkdir(exist_ok=True)
    (folder/'index.html').unlink(missing_ok=True)
    if opt.input:
        df,audit=read(opt.input,cut)
        save(audit,folder/'excluded.csv')
    else:
        df=example()
        save(df,folder/'example.csv')
    if df.empty: p.error('No accepted sales. Check input or excluded.csv')
    print(len(df),'rows,',df.customer.nunique(),'accounts',df.date.min(),df.date.max())
    title,cards,body=analyse(df,cut,folder,opt.grams)
    mode='PRIVATE  /  HISTORICAL PILOT' if opt.input else 'DEMO  /  SYNTHETIC DATA'
    tiles=''.join(f'<article>{k}<strong>{v}</strong></article>' for k,v in cards)
    page=f'''<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Pluto · {title}</title><style>
body{{background:#f4f5ef;color:#142e34;margin:0;font:16px/1.5 system-ui}}main{{max-width:1080px;margin:auto;padding:4vw}}
header{{display:flex;justify-content:space-between;flex-wrap:wrap;gap:10px;border-bottom:1px solid #ccd7d3;padding-bottom:18px;font:bold 13px monospace;letter-spacing:1px}}b{{color:#08665d}}
h1{{font:normal clamp(36px,5vw,62px) Georgia;margin:36px 0 8px}}h2{{font-size:21px;margin-top:34px}}
section{{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:10px;margin:26px 0}}article{{background:#123b40;color:#c1e9cf;border-radius:12px;padding:20px;font-size:14px}}strong{{display:block;color:white;font-size:26px}}
div{{overflow:auto;background:white;border-radius:12px;padding:14px;margin:16px 0;max-height:480px}}
table{{font-size:14px;width:100%;border-collapse:collapse;text-align:left;white-space:nowrap}}th,td{{padding:10px;border-bottom:1px solid #edf0ed}}th{{position:sticky;top:0;background:#dceae3;text-align:left}}svg{{width:100%;min-width:580px}}small{{color:#47636a}}aside{{background:#ffe9be;padding:14px;border-radius:10px}}
</style><main><header>PLUTO / PACKAGING <b>{mode}</b></header><h1>{title}</h1>
<small>Through {cut.date()} · {len(df):,} accepted lines · {df.customer.nunique()} accounts · Gross sales only</small>
<section>{tiles}</section>{body}<hr><small>Local analysis · Check source coverage, duplicate entries and units before acting. No business impact is claimed.</small></main></html>'''
    (folder/'index.html').write_text(page,encoding='utf8')
    print(cards,folder/'index.html')

def table(frame):
    return '<div>'+frame.to_html(index=False,border=0,escape=True,float_format=lambda x:f'{x:,.2f}')+'</div>'
