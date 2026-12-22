"""Report only aggregate hospital results. Run with the authorized V1 workbook locally."""
import json,sys,hashlib
from pathlib import Path
import numpy as np
from scipy.special import logit,expit
from scipy.optimize import brentq
from verify_audit import read_source,coefs,FEATURES

def fit(y,p):
    a,b=coefs(y,p)
    x=logit(p)
    off=brentq(lambda value:expit(value+x).mean()-y.mean(),-30,30)
    return np.array([a,b,off,y.sum()/p.sum()])
def estimate(f,code,seed):
    dat=f.loc[f.site_code==code].copy().sort_values("case_token")
    y=dat.hospital_death.to_numpy(dtype=float)
    p=dat.model_risk_pct.to_numpy(dtype=float)/100
    n=len(y)
    q={v:np.percentile(dat[v].values,[25,50,75]).tolist() for v in FEATURES if v!='sex_female'}
    ag=360-dat[[s+'_observed_min' for s in FEATURES[2:]]].to_numpy(float)
    q['oldest']=np.percentile(ag.max(1),[25,50,75]).tolist()
    obs=fit(y,p)
    rng=np.random.default_rng(seed)
    B=5000
    boot=np.empty((B,4))
    for i in range(B):
        ix=rng.integers(0,n,size=n)
        boot[i]=fit(y[ix],p[ix])
    if not np.all(np.isfinite(boot)):raise ValueError('Non-finite bootstrap estimates')
    ci=np.percentile(boot,[2.5,97.5],axis=0)
    estimates={key:[float(obs[j]),*ci[:,j].tolist()] for j,key in enumerate(('joint_intercept','slope','offset_intercept','observed_expected'))}
    groups=[]
    for idx in np.array_split(np.argsort(p,kind='stable'),5):
        groups.append(dict(n=len(idx),events=int(y[idx].sum()),mean=float(p[idx].mean())))
    return dict(code=code,n=n,deaths=int(y.sum()),female=int(dat.sex_female.sum()),expected=float(p.sum()),mean=float(p.mean()),gap=float((y-p).mean()),quartiles=q,estimates=estimates,seed=seed,draws=B,groups=groups)
if __name__=='__main__':
    f=Path(sys.argv[1])
    if hashlib.sha256(f.read_bytes()).hexdigest()!='08a7ee27c0dd8373a146d3b5b547602ff6045d3a65c807affb7f9014260beecd':
        raise ValueError('Use the final study export specified in Table S4')
    b=read_source(f)
    D=[estimate(b,s,6101+i) for i,s in enumerate(sorted(b.site_code.unique()))]
    assert [x['n'] for x in D]==[310,569]
    Path('hospital_analysis.json').write_text(json.dumps(D,indent=2,allow_nan=False)+'\n')
