"""Aggregate comparison of scored exports. Run in a private work directory."""
from verify_audit import *
from check_inputs import OBS, ENT, VARS, LIMITS
def rows_as_set(df,cols):
    return set(df[cols].itertuples(index=False,name=None))
def run(current,prior,other):
    b=read_source(Path(current))
    a=pd.read_excel(prior,sheet_name=1,header=5).iloc[:,:29]
    e=read_source(Path(other))
    assert len(a)==len(b)==879 and a.case_token.is_unique
    a=a.set_index('case_token').loc[b.case_token].reset_index()
    assert (a.hospital_death==b.hospital_death).all()
    y=b.hospital_death.to_numpy(int); p=b.model_risk_pct.to_numpy()/100
    old=a.model_risk_pct.to_numpy()/100
    def mask(frame,cols):
        keys=rows_as_set(e,cols)
        return np.array([r in keys for r in frame[cols].itertuples(index=False,name=None)])
    key=FEATURES+['hospital_death','model_risk_pct']
    match=mask(a,FEATURES);strict=mask(a,key+OBS+ENT)
    change=a[FEATURES].ne(b[FEATURES]); changed=change.any(axis=1).to_numpy()
    assert np.array_equal(changed,match) and np.array_equal(match,mask(a,key))
    assert (a[OBS+ENT]==b[OBS+ENT]).all().all()
    d=a.loc[match,FEATURES+OBS+ENT].merge(e[FEATURES+OBS+ENT],on=FEATURES,validate='one_to_one')
    diff=np.stack([(d[k+'_x']-d[k+'_y']).to_numpy() for k in OBS+ENT],1)
    same=(diff==0).all(1);shifted=(np.ptp(diff,axis=1)==0)&~same
    assert same.sum()==strict.sum()
    flagged=np.any([~b[v].between(lo,hi).to_numpy() for v,(lo,hi) in zip(VARS,LIMITS)],axis=0)
    before=b[ENT].max(axis=1).to_numpy()<360
    masks=[np.ones(len(b),bool),~strict,~match,old==p,before,~flagged,before&~flagged&~match]
    def group(m,score=p):
        z=y[m];pred=score[m]
        return dict(n=int(m.sum()),deaths=int(z.sum()),observed=float(z.mean()),**qa(z,pred))
    result=dict(prior_sha256=hashlib.sha256(Path(prior).read_bytes()).hexdigest(),
        before=group(masks[0],old),changed_cells=change.sum().to_dict(),
        revisions=int(changed.sum()),revised_deaths=int(y[changed].sum()),
        revised_old_mean=old[match].mean(),revised_new_mean=p[match].mean(),original_exact=int(same.sum()),
        uniform_shift=int(shifted.sum()),other=int((~shifted&~same).sum()),
        original_matches=int(match.sum()),final_matches=int(mask(b,FEATURES).sum()),
        changed_scores=int((old!=p).sum()),score_only=int(((old!=p)&~changed).sum()),
        unchanged_inputs=int((~changed).sum()),unchanged_scores=int((old==p).sum()),
        earlier_all_five=int(mask(a,FEATURES[2:]).sum()),final_all_five=int(mask(b,FEATURES[2:]).sum()))
    result['analyses']=[]
    names=['all','exclude_16_prior_time_matches','exclude_56_revised','exclude_57_rescored',
           'before_360','within_ranges','ranges_and_before_360_excluding_56']
    for j,m in enumerate(masks):
        v=group(m); yy=y[m];pp=p[m];n=len(yy)
        v['analysis']=names[j]; v['seed']=20261213 if j==0 else 6700+j
        rng=np.random.default_rng(v['seed'])
        reps=[]
        for _ in range(20):
            ids=rng.integers(n,size=(250,n)); t=yy[ids];q=pp[ids];k=t.sum(1)
            area=((rankdata(q,axis=1)*t).sum(1)-k*(k+1)/2)/(k*(n-k))
            reps.extend(zip((t-q).mean(1),area))
        v['ci']=np.percentile(reps,[2.5,97.5],axis=0).T.tolist()
        result['analyses'].append(v)
    Path('history.json').write_text(json.dumps(result,indent=2,allow_nan=False))
if __name__=='__main__':run(*sys.argv[1:])

