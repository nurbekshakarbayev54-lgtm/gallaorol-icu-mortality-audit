"""Aggregate reanalysis of stored ICU scores. No model objects or clinical records included.
Run: python verify_audit.py local.xlsx [comparison.xlsx]
The code never exports individuals or tokens. Input is a study-specific scored workbook.
"""
from pathlib import Path
import sys, json, hashlib
import numpy as np
import pandas as pd
from scipy.special import logit, expit
from scipy.optimize import brentq
from sklearn.metrics import roc_auc_score, average_precision_score, log_loss, brier_score_loss
from scipy.stats import rankdata
import scipy, sklearn, openpyxl,platform
FEATURES=['age_icu','sex_female','heart_rate','respiratory_rate','spo2','temperature','systolic_bp']

def read_source(path):
    a,b=[pd.read_excel(path,sheet_name=j,header=5,engine='openpyxl') for j in range(2)]
    assert a.shape==(879,23) and b.shape==(879,29)
    assert a.case_token.is_unique and b.case_token.is_unique and not b.case_token.isna().any()
    a=a.set_index('case_token').sort_index()
    pd.testing.assert_frame_equal(a,b.set_index('case_token').sort_index()[a.columns])
    assert (b[['index_first_icu_stay','eligible_at_6h','outcome_verified']]=='YES').all().all()
    assert b.model_sha256_prefix.nunique()==1 and b.model_version.nunique()==1
    assert not b[FEATURES].isna().any().any() and b.age_icu.min()>=18
    assert set(b.hospital_death)=={0,1} 
    assert set(b.sex_female)=={0,1} and b.site_code.nunique()==2
    assert ((b.model_risk_pct>0)&(b.model_risk_pct<100)).all()
    return b
def coefs(y,p):
    lp=logit(p)
    ab=np.array([0.,1.]); X=np.stack([np.ones(len(y)),lp],axis=1)
    for j in range(80):
        mu=expit(X@ab); delta=np.linalg.solve((X.T*(mu*(1-mu)))@X,X.T@(y-mu))
        ab+=delta
        if np.max(abs(delta))<1e-10:break
    assert np.max(np.abs(X.T@(y-expit(X@ab))))<1e-6
    return ab
def metrics(y,p):
    order=np.argsort(-p,kind='stable');ss=p[order]; yy=y[order]
    ends=np.r_[np.diff(ss)!=0,True]
    tp=np.cumsum(yy)[ends];tally=np.arange(1,len(yy)+1)[ends]
    ap=np.dot(np.diff(np.r_[0,tp]),tp/tally)/tp[-1]
    ct=y.sum();auc=(rankdata(p)[y==1].sum()-ct*(ct+1)/2)/(ct*(len(y)-ct))
    return np.array([p.mean(),y.mean()-p.mean(),auc,ap,np.mean((y-p)**2),-np.mean(y*np.log(p)+(1-y)*np.log1p(-p)),*coefs(y,p),y.mean()/p.mean()])
KEYS=['mean_risk','gap','auroc','ap','brier','log_loss','joint_intercept','slope','oe']
def qa(y,p):
    z=metrics(y,p)
    np.testing.assert_allclose(z[2:6],[roc_auc_score(y,p),average_precision_score(y,p),brier_score_loss(y,p),log_loss(y,p)],rtol=1e-10)
    return dict(zip(KEYS,z.tolist()))
def main(path,comparison=None):
    b=read_source(path)
    p=b.model_risk_pct.to_numpy(dtype=float)/100
    y=b.hospital_death.to_numpy(dtype=int)
    def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
    def describe(indices):
        i=np.asarray(indices)
        return dict(n=int(len(y[i])),deaths=int(y[i].sum()),observed=float(y[i].mean()),**qa(y[i],p[i]))
    agg=dict(sha256=digest(path),n=len(b),deaths=int(y.sum()),survivors=int(len(b)-y.sum()),event_rate=y.mean(),
       prefix=str(b.model_sha256_prefix.iloc[0]),version=str(b.model_version.iloc[0]),score_times=int(b.recorded_utc.nunique()),
       versions=dict(python=platform.python_version(),sklearn=sklearn.__version__,numpy=np.__version__,scipy=scipy.__version__,pandas=pd.__version__,openpyxl=openpyxl.__version__))
    agg['estimates']=qa(y,p)
    agg['estimates']['offset_intercept']=brentq(lambda a:expit(logit(p)+a).mean()-y.mean(),-25,25)
    agg['estimates']['constant_brier']=y.mean()*(1-y.mean())
    agg['estimates']['skill']=1-agg['estimates']['brier']/agg['estimates']['constant_brier']
    agg['estimates']['expected']=p.sum()
    rng=np.random.default_rng(20261213)
    rep=[]
    for _ in range(5000):
        j=rng.integers(len(y),size=len(y))
        if 0<y[j].sum()<len(y):rep.append(metrics(y[j],p[j]))
    agg['valid_bootstrap_draws']=len(rep)
    agg['ci']=dict(zip(KEYS,np.percentile(rep,[2.5,97.5],axis=0).T.tolist()))
    tt=[x+s for x in FEATURES[2:] for s in ('_observed_min','_entered_min')]
    agg['timing']={}
    for x in FEATURES[2:]:
        t=b[x+'_observed_min'];e=b[x+'_entered_min']
        assert (t.between(0,360)&e.between(0,360)).all()
        agg['timing'][x]=dict(equal=int((t==e).sum()),at360=int((e==360).sum()),min=int(t.min()),max=int(t.max()),q=t.quantile([.25,.5,.75]).tolist())
    agg['all_timing_equal']=int((b[tt].nunique(axis=1)==1).sum())
    agg['quartiles']={x:[b[x].quantile([0,.25,.5,.75,1]).tolist()]+[b[x][y==k].quantile([.25,.5,.75]).tolist() for k in [0,1]] for x in FEATURES}
    agg['deciles']=[]
    for i,idx in enumerate(np.array_split(np.argsort(p,kind='stable'),10)):
        agg['deciles'].append(dict(decile=i+1,n=len(idx),deaths=int(y[idx].sum()),observed=float(y[idx].mean()),risk=float(p[idx].mean()),gap=float((y[idx]-p[idx]).mean()),low=float(p[idx].min()),high=float(p[idx].max())))
    masks=[b.site_code==k for k in sorted(b.site_code.unique())]+[b.age_icu.between(lo,hi) for lo,hi in [(18,39),(40,64),(65,79),(80,1000)]]+[b.sex_female==i for i in (1,0)]
    agg['strata']=[describe(m) for m in masks]
    key=FEATURES+['hospital_death','model_risk_pct']
    agg['duplicates_beyond_first']=int(b.duplicated(key+tt).sum())
    agg['sensitivity_drop_repeated_profile']=describe(~b.duplicated(key+tt))
    if comparison:
        c=read_source(comparison)
        assert c.hospital_death.sum()==50 and len(c)==879
        agg['comparison_sha256']=digest(comparison)
        agg['comparison_source_check']=dict(
            common_source_labels=len(set(b.input_source)&set(c.input_source)),
            source_labels_primary=int(b.input_source.nunique()),
            source_labels_comparator=int(c.input_source.nunique()),
            common_administrative_codes=len(set(b.site_code)&set(c.site_code)),
            primary_distinct_time_patterns=len(b[tt].drop_duplicates()),
            comparator_distinct_time_patterns=len(c[tt].drop_duplicates()),
            any_time_pattern_match=int(pd.MultiIndex.from_frame(b[tt]).isin(pd.MultiIndex.from_frame(c[tt])).sum()))
        agg['common_tokens']=int(b.case_token.isin(c.case_token).sum())
        for name,cols in [('seven',FEATURES),('seven_outcome',FEATURES+['hospital_death']),('seven_outcome_score',key),('including_timing',key+tt)]:
            k=pd.MultiIndex.from_frame(b[cols]).isin(pd.MultiIndex.from_frame(c[cols]))
            m=set(b[cols].itertuples(index=False,name=None)).intersection(c[cols].itertuples(index=False,name=None))
            agg[name]=dict(n=int(k.sum()),distinct_matches=len(m),events=int(y[k].sum()))
            if name in ('seven','including_timing'):agg[name]['remaining']=describe(~k)
    # Reconciliation of stored timestamps, sensitivity and sufficient statistics.
    obs=b[tt[::2]].to_numpy(); ent=b[tt[1::2]].to_numpy()
    last=ent.max(1)
    agg['last_entry_histogram']=[int((last<355).sum())]+[int((last==k).sum()) for k in range(355,361)]
    agg['all_pairs_equal']=int((obs==ent).all(axis=1).sum())
    agg['any_360']=int((last==360).sum())
    agg['at_360_by_field']=(ent==360).sum(0).tolist()
    agg['before_360']=describe(last<360)
    agg['on_360']=describe(last==360)
    agg['valid_time_order']=describe((ent>=obs).all(axis=1))
    agg['window_exceptions']=int(((obs<0)|(ent<obs)|(ent>360)).any(axis=1).sum())
    def wilson(k,n):
        z=1.959963984540054
        a=k/n
        mid=(a+z*z/(2*n))/(1+z*z/n)
        err=z*np.sqrt(a*(1-a)/n+z*z/(4*n*n))/(1+z*z/n)
        return [float(mid-err),float(mid+err)]
    agg['event_wilson']=wilson(int(y.sum()),len(y))
    agg['deaths_reconcile']=dict()
    
    from scipy.interpolate import CubicSpline
    # Natural cubic spline on the logit scale. Fixed score distribution knots.
    lp=logit(p)
    knots=np.quantile(lp,[.05,.35,.65,.95])
    spline=CubicSpline(knots,np.eye(4),bc_type='natural')
    def B(x):
        x=np.asarray(x)
        v=spline(np.clip(x,knots[0],knots[-1]))
        return v+np.minimum(x-knots[0],0)[:,None]*spline(knots[0],1)+np.maximum(x-knots[-1],0)[:,None]*spline(knots[-1],1)
    X=B(lp)
    beta=np.zeros(4)
    for it in range(40):
        mu=expit(X@beta); delta=np.linalg.solve((X.T*(mu*(1-mu)))@X,X.T@(y-mu));beta+=delta
        if max(abs(delta))<1e-10:break
    assert max(abs(X.T@(y-expit(X@beta))))<1e-6
    # Full observed risk range. Only a fitted curve and aggregate counts leave this program.
    grid=np.linspace(p.min(),p.max(),501)
    fit=expit(B(logit(grid))@beta)
    agg['smooth']=dict(logit_knots=knots.tolist(),parameters=beta.tolist(),
                       evaluation=np.column_stack((grid,fit)).tolist(),
                       below_5=int((p<.05).sum()),above_60=int((p>.60).sum()))
    # Exact pair and precision contributions, accounting for tied predictions.
    smaller=np.searchsorted(np.sort(p[y==0]),p,'left')
    ties=np.searchsorted(np.sort(p[y==0]),p,'right')-smaller
    prec=np.array([y[p>=v].mean() for v in p])
    for i,idx in enumerate(np.array_split(np.argsort(p,kind='stable'),10)):
        u=agg['deciles'][i]
        u.update(wilson=wilson(u['deaths'],u['n']),expected=float(p[idx].sum()),sqerr=float(np.sum((y[idx]-p[idx])**2)),logerr=float(-np.sum(y[idx]*np.log(p[idx])+(1-y[idx])*np.log1p(-p[idx]))),concordant=int(y[idx]@smaller[idx]),ties=int(y[idx]@ties[idx]),precision_total=float(y[idx]@prec[idx]))
    assert abs(sum(g['precision_total'] for g in agg['deciles'])/y.sum()-agg['estimates']['ap'])<1e-10
    assert abs(sum(g['concordant']+.5*g['ties'] for g in agg['deciles'])/(y.sum()*(len(y)-y.sum()))-agg['estimates']['auroc'])<1e-10
    for row,m in zip(agg['strata'],masks):row['expected']=float(p[m].sum())

    for row in [agg['sensitivity_drop_repeated_profile'],agg['before_360'],agg['on_360']]:
        row['expected']=row['mean_risk']*row['n']
    # Additional descriptive checks. All exclusions below are post hoc.
    low=b[['respiratory_rate','spo2','temperature']]
    extreme=low.eq(low.min()).any(axis=1)
    agg['minimum_check']={'minima':low.min().to_dict(),'excluded':int(extreme.sum()),'remaining':describe(~extreme)}
    # Within-stratum bootstrap. The audit has no patient link for clustering.
    def strat_ci(mask,seed):
        x=p[mask]; z=y[mask]; n=len(x)
        rng=np.random.default_rng(seed); draws=[]
        for _ in range(20):
            ids=rng.integers(n,size=(250,n)); ys=z[ids]; xs=x[ids]
            ct=ys.sum(1); valid=(ct>0)&(ct<n)
            ranks=rankdata(xs,method='average',axis=1)
            auc=(((ranks*ys).sum(1)-ct*(ct+1)/2)[valid]/(ct*(n-ct))[valid])
            gap=np.mean(ys-xs,axis=1)[valid]
            draws.extend(zip(auc,gap))
        q=np.percentile(draws,[2.5,97.5],axis=0)
        return dict(seed=seed,valid_draws=len(draws),auroc=q[:,0].tolist(),gap=q[:,1].tolist())
    agg['stratum_ci']=[strat_ci(np.asarray(m),20261214+j) for j,m in enumerate(masks)]
    # Hypothetical review thresholds. No thresholds are used to select cases or revise risk estimates.
    def net_benefit(grid):
        stats=[]
        for t in grid:
            positive=p>=t
            tp=int((positive&(y==1)).sum()); fp=int((positive&(y==0)).sum())
            odds=t/(1-t)
            nb=(tp-odds*fp)/len(p); allnb=y.mean()-odds*(1-y.mean())
            assert abs(nb-np.where(positive,(y-t)/(1-t),0).mean())<1e-10
            stats.append(dict(threshold=float(t),reviews=tp+fp,true_positive=tp,false_positive=fp,model=float(nb),all=float(allnb),none=0.0))
        return stats
    agg['review_curve']=net_benefit(np.arange(1,91,dtype=float)/100)
    # Exact deletion bounds for the unweighted, observed-minus-predicted mean.
    # Release only summary bounds at the three examined omission counts, never individual contributions.
    e=y-p
    residuals=np.sort(e)
    bounds={}
    for kdel in (16,43,56):
        keep=len(e)-kdel
        lower=float(np.mean(residuals[:keep]))
        upper=float(np.mean(residuals[kdel:]))
        # Independent cross-check by subtracting the k most influential residuals.
        np.testing.assert_allclose([lower,upper],[(sum(e)-sum(residuals[-kdel:]))/keep,
            (sum(e)-sum(residuals[:kdel]))/keep],atol=1e-13,rtol=1e-12)
        assert lower <= np.mean(e) <= upper
        bounds[str(kdel)]={'retained':keep,'lower':lower,'upper':upper}
    agg['post_hoc_deletion_bounds']=bounds
    agg.pop('deaths_reconcile')
    Path('audit_aggregate.json').write_text(json.dumps(agg,indent=2,allow_nan=False),encoding='utf-8')
    print('Wrote aggregate results only to audit_aggregate.json')
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]) if len(sys.argv)>2 else None)
