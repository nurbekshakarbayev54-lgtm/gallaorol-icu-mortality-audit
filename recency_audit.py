"""Run with the authorized final workbook path. Only aggregate data leave memory."""
import json,sys,hashlib
from pathlib import Path
import numpy as np
from verify_audit import read_source,FEATURES
def audit(file):
    digest=hashlib.sha256(Path(file).read_bytes()).hexdigest()
    if digest!='08a7ee27c0dd8373a146d3b5b547602ff6045d3a65c807affb7f9014260beecd':
        raise ValueError('This release expects the designated final study workbook')
    b=read_source(file).sort_values('case_token')
    age=360-b[[s+'_observed_min' for s in FEATURES[2:]]].to_numpy(float)
    r=b.model_risk_pct.to_numpy(float)
    y=b.hospital_death.to_numpy(float)
    residual=100*(y-r/100)
    d=dict(n=len(b),deaths=int(y.sum()),mean_pct=r.mean(),gap_pp=residual.mean(),windows=[])
    for lo,hi in [(0,5),(0,4),(1,5)]:
        inside=(age>=lo)&(age<=hi)
        d['windows'].append(dict(low=lo,high=hi,any=int(inside.any(1).sum()),all=int(inside.all(1).sum())))
    mask=(age[:,:4]<=5).all(1)&(age[:,4]>5)
    a=age[mask,4]
    d['bp']=dict(n=len(a),quartiles=np.percentile(a,[25,50,75]).tolist(),over30=int((a>30).sum()),over60=int((a>60).sum()),bins=np.histogram(a,bins=[6,11,16,31,61,361])[0].tolist(),gap_pp=residual[mask].mean())
    recent=age.max(1)<=5
    x,z=residual[recent],residual[~recent]
    rng=np.random.default_rng(5110)
    boot=rng.choice(x,(5000,len(x))).mean(1)-rng.choice(z,(5000,len(z))).mean(1)
    d['contrast5']=dict(gap_all=x.mean(),gap_other=z.mean(),difference=x.mean()-z.mean(),ci=np.percentile(boot,[2.5,97.5]).tolist(),seed=5110,replicates=5000)
    d['sites']=[]
    for site in sorted(b.site_code.unique()):
        idx=(b.site_code==site).to_numpy()
        d['sites'].append(dict(n=int(idx.sum()),deaths=int(y[idx].sum()),any=int((age[idx].min(1)<=5).sum()),all=int(recent[idx].sum()),bp_only=int(mask[idx].sum())))
    assert [e['n'] for e in d['sites']]==[310,569]
    return d
if __name__=='__main__':
    Path('recency_audit.json').write_text(json.dumps(audit(sys.argv[1]),indent=2,allow_nan=False))
