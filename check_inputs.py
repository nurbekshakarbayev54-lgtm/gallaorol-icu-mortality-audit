"""Reproduce the additional aggregate analyses in Sections S9 and S10.

Run in a private working directory with authorized files. See README.txt.
Reads only local data. Outputs counts, estimates and digests, never row-level data.
"""
from pathlib import Path
import argparse, hashlib, json
import pandas as pd
import numpy as np
from sklearn.metrics import roc_auc_score, brier_score_loss
from verify_audit import read_source, FEATURES

OBS = [f + '_observed_min' for f in FEATURES[2:]]
ENT = [f + '_entered_min' for f in FEATURES[2:]]
LIMITS = [(18,120),(30,220),(8,60),(65,100),(32,42),(60,240)]
VARS = [FEATURES[0]] + FEATURES[2:]
COLUMNS = FEATURES + OBS + ENT + ['hospital_death','model_risk_pct']
def digest(f):
    return hashlib.sha256(Path(f).read_bytes()).hexdigest()

def summary(y,p,mask,seed=None):
    y,p = y[mask],p[mask]
    out=dict(n=len(y), events=int(sum(y)), observed=float(y.mean()),
             predicted=float(p.mean()), gap=float((y-p).mean()),
             auroc=float(roc_auc_score(y,p)),brier=float(brier_score_loss(y,p)))
    if seed is not None:
        rng=np.random.default_rng(seed)
        out['seed']=seed
        res=[(y-p)[rng.integers(len(y),size=len(y))].mean() for _ in range(5000)]
        out['ci']=np.percentile(res,[2.5,97.5]).tolist()
    return out

def compare(b,path):
    # Link workbook versions using export keys only. This does not identify people.
    a=read_source(path).set_index('case_token')
    z=b.set_index('case_token')
    if set(a.index)!=set(z.index): raise ValueError('Worksheet key sets differ')
    a=a.loc[z.index]
    if not a.columns.equals(z.columns): raise ValueError('Different field layout')
    eq=z.eq(a)
    return dict(sha256=digest(path), aligned=int(len(z)),
                same_per_column={k:int(eq[k].sum()) for k in eq},
                same_clinical_profile=int(eq[COLUMNS].all(axis=1).sum()),
                all_five_values_changed=int((~eq[FEATURES[2:]]).all(axis=1).sum()),
                same_ten_offsets=int(eq[OBS+ENT].all(axis=1).sum()),
                stats=summary(a.hospital_death.to_numpy(),a.model_risk_pct.to_numpy()/100,
                              np.ones(len(a),bool)))

def calculate(args):
    b=read_source(args.audit)
    p=b.model_risk_pct.to_numpy()/100
    y=b.hospital_death.to_numpy()
    obs=b[OBS].to_numpy()
    ent=b[ENT].to_numpy()
    if not ((0<=obs)&(obs<=360)&(ent>=0)&(ent<=360)).all(): raise ValueError('Offset outside window')
    out=dict(sha256=digest(args.audit),n=len(b), profile_fields=len(COLUMNS),
             baseline=summary(y,p,np.ones(len(y),bool)))
    if args.predecessor:
        out['predecessor']=compare(b,args.predecessor)
    if args.report:
        if not args.predecessor: raise ValueError('--report requires --predecessor')
        from openpyxl import load_workbook
        book=load_workbook(args.report,read_only=True,data_only=True)
        cells={str(v).strip().lower() for sheet in book for row in sheet.values
               for v in row if v is not None}
        book.close()
        out['report']=dict(sha256=digest(args.report),
                           predecessor_digest_documented=out['predecessor']['sha256'] in cells)
        if not out['report']['predecessor_digest_documented']: raise ValueError('Hash absent')
    if args.archived:
        out['archived']=compare(b,args.archived)
    if args.alternate:
        out['alternate']=compare(b,args.alternate)
    # Limits in the dated preliminary workbook, used only as descriptive flags.
    flagged=np.column_stack([~b[v].between(lo,hi).to_numpy()
                             for v,(lo,hi) in zip(VARS,LIMITS)])
    keep=~flagged.any(axis=1)
    out['range_flags']=dict(n=int((~keep).sum()), counts=flagged.sum(axis=0).tolist(),
                            retained=summary(y,p,keep,6705))
    ordered=(obs<=ent).all(axis=1)
    out['invalid_sequence_count']=int((~ordered).sum())
    out['observed_after_entry_by_sign']=(obs>ent).sum(0).tolist()
    out['batch_sizes']=b.recorded_utc.value_counts().tolist()
    out['order_sensitivity']=summary(y,p,ordered,5013)
    out['order_sensitivity_recency']={str(w):dict(any=int(((obs.max(1)>=360-w)&ordered).sum()),all=int(((obs.min(1)>=360-w)&ordered).sum())) for w in [5,15,30,60]}
    # Ages from observed offsets. Time of first visibility is unavailable.
    ages=360-obs
    out['oldest_minutes_quartiles']=np.percentile(ages.max(axis=1),[25,50,75]).tolist()
    out['span_quartiles']=np.percentile(np.ptp(obs,axis=1),[25,50,75]).tolist()
    out['recency']=[]
    for j,w in enumerate([5,15,30,60]):
        recent=ages<=w
        any_in=recent.any(axis=1)
        all_in=recent.all(axis=1)
        out['recency'].append(dict(window=w,any=int(any_in.sum()),all=int(all_in.sum()),
          partial=int((any_in&~all_in).sum()),none=int((~any_in).sum()),
          older_by_sign=(~recent).sum(axis=0).tolist(),
          only_older=((~recent)&((~recent).sum(axis=1)==1)[:,None]).sum(axis=0).tolist(),
          complete=summary(y,p,all_in,5100+2*j),older=summary(y,p,~all_in,5101+2*j)))
    # Record-wise resampling of the gap contrast at the illustrative 30-minute window.
    # Both groups are resampled separately at their observed sizes.
    recent=ages.max(axis=1)<=30
    delta=y-p
    rng=np.random.default_rng(5110)
    a,c=delta[recent],delta[~recent]
    boot=[rng.choice(a,len(a)).mean()-rng.choice(c,len(c)).mean() for _ in range(5000)]
    out['contrast30']=dict(gap_difference=float(a.mean()-c.mean()),seed=5110,
                            ci=np.percentile(boot,[2.5,97.5]).tolist())
    if args.comparison:
        comp=read_source(args.comparison)
        matched=pd.MultiIndex.from_frame(b[FEATURES]).isin(pd.MultiIndex.from_frame(comp[FEATURES]))
        ordered=(obs<=ent).all(axis=1)
        off_boundary=ent.max(axis=1)<360
        out['comparator_digest']=digest(args.comparison)
        out['unmatched_recency']=dict(n=int((~matched).sum()),any5=int(((ages.min(axis=1)<=5)&~matched).sum()),
                                       all5=int(((ages.max(axis=1)<=5)&~matched).sum()))
    # Eligibility here depends only on the ranges and the timing cut.
    # The earlier 56 profiles are excluded separately by history.py.
    out['ranges_and_before_360']=summary(y,p,keep & (ent.max(axis=1)<360),5012)
    # Conditional denominator example. Assumes each additional case has a fixed risk.
    residual=float(delta.sum())
    out['observed_minus_expected_count']=residual
    out['required_mean_overprediction']={str(k):residual/k for k in (100,250,500)}
    return out

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('audit',type=Path)
    for name in ('comparison','predecessor','report','alternate','archived'):
        parser.add_argument('--'+name,type=Path)
    results=calculate(parser.parse_args())
    Path('input_checks.json').write_text(json.dumps(results,indent=2,allow_nan=False),encoding='utf-8')
    print('Wrote aggregate input_checks.json')
