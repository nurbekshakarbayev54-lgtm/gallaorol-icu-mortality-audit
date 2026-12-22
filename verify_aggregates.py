"""Run python verify_aggregates.py. No nonstandard dependencies or patient records."""
from pathlib import Path
import json
import math
if not __debug__:
    raise RuntimeError("Run without -O so checks remain enabled")
def read(name):
    return json.loads(Path(__file__).with_name(name+'.json').read_text(encoding='utf-8'))
def eq(a,b):
    assert math.isclose(a,b,abs_tol=1e-10,rel_tol=1e-10),(a,b)
A,Q,H=map(read,['audit_aggregate','input_checks','history'])
n,d,s=A['n'],A['deaths'],A['survivors']
assert (n,d,s)==(879,213,666) and n==d+s and Q['n']==n
assert A['sha256']==Q['sha256'] and A['comparison_sha256']==Q['comparator_digest']
assert A['valid_bootstrap_draws']==5000
E=A['estimates']
eq(d/n,A['event_rate'])
eq(E['expected'],n*E['mean_risk'])
eq(E['gap'],(d-E['expected'])/n)
eq(E['oe'],d/E['expected'])
eq(E['gap']*n,Q['observed_minus_expected_count'])
for k in ('auroc','gap','brier'):
    eq(Q['baseline'][k],E[k])
def total(k):
    return sum(g[k] for g in A['deciles'])
assert total('n')==n and total('deaths')==d
eq(total('expected'),E['expected'])
eq(total('sqerr')/n,E['brier'])
eq(total('logerr')/n,E['log_loss'])
eq((total('concordant')+.5*total('ties'))/(d*s),E['auroc'])
eq(total('precision_total')/d,E['ap'])
for g in A['deciles']:
    eq(g['gap'],(g['deaths']-g['expected'])/g['n'])
for part in [A['strata'][:2],A['strata'][2:6],A['strata'][6:]]:
    assert sum(g['n'] for g in part)==n and sum(g['deaths'] for g in part)==d
    eq(sum(g['expected'] for g in part),E['expected'])
assert sum(A['last_entry_histogram'])==n and A['any_360']==204
assert Q['invalid_sequence_count']==0
assert len(A['review_curve'])==90
for g in A['review_curve']:
    t=g['threshold']
    assert g['reviews']==g['true_positive']+g['false_positive']
    eq((g['true_positive']-g['false_positive']*t/(1-t))/n,g['model'])
    eq((d-s*t/(1-t))/n,g['all'])
for g in Q['recency']:
    assert g['all']+g['partial']==g['any']==n-g['none']
    left,right=g['complete'],g['older']
    assert left['n']==g['all'] and right['n']==n-g['all']
    assert left['events']+right['events']==d
    eq(sum(t['n']*t['gap'] for t in [left,right])/n,E['gap'])
w=Q['recency'][0]
assert (w['window'],w['any'],w['all'],w['only_older'][-1])==(5,867,265,472)
assert H['original_exact']+H['uniform_shift']+H['other']==H['original_matches']==56
assert H['final_matches']==A['seven']['n']==0
assert H['changed_scores']==H['revisions']+H['score_only']==57
assert sum(H['changed_cells'].values())==222 and H['unchanged_scores']==822
assert H['unchanged_inputs']==823
for g in H['analyses']:
    eq(g['gap'],g['deaths']/g['n']-g['mean_risk'])
for k in ('gap','auroc','ap','brier','log_loss','oe','slope'):
    eq(H['analyses'][0][k],E[k])
for i,k in enumerate(('gap','auroc')):
    for a,b in zip(H['analyses'][0]['ci'][i],A['ci'][k]):eq(a,b)
assert round(H['analyses'][3]['gap']*100,2)==9.09
by_name={z['analysis']:z for z in H['analyses']}
time_only=by_name['before_360']
ranges_only=by_name['within_ranges']
both=Q['ranges_and_before_360']
remaining=by_name['ranges_and_before_360_excluding_56']
assert [v['n'] for v in (time_only,ranges_only,both,remaining)]==[675,840,649,610]
assert both['n']-remaining['n']==39 and H['revisions']-39==17
assert time_only['n']==A['before_360']['n']
eq(time_only['gap'],A['before_360']['gap'])
assert ranges_only['seed']==Q['range_flags']['retained']['seed']==6705
for left,right in zip(ranges_only['ci'][0],Q['range_flags']['retained']['ci']): eq(left,right)
assert [round(v*100,2) for v in ranges_only['ci'][0]]==[5.85,11.30]
curve=A['smooth']['evaluation']
assert len(curve)==501 and all(0<x<1 and 0<y<1 for x,y in curve)
assert all(x[0]<y[0] for x,y in zip(curve,curve[1:]))
eq(curve[0][0],A['deciles'][0]['low'])
eq(curve[-1][0],A['deciles'][-1]['high'])
print('PASS | Timing, range and revised-record exclusions, common intervals and full spline support')
print('PASS | 879 scored records, 213 deaths, 56 revised profiles, 57 updated scores')
print('Mean risk %.5f%% | gap %.5f pp | AUROC %.5f | AP %.5f | Brier %.5f' %
      (100*E['mean_risk'],100*E['gap'],E['auroc'],E['ap'],E['brier']))

# Additional recency checks
R=json.loads(Path('recency_audit.json').read_text())
eq(R['gap_pp'],100*E['gap'])
assert R['bp']['n']==sum(R['bp']['bins'])==472
assert sum(R['bp']['bins'][-2:])==R['bp']['over30']==150
assert R['bp']['bins'][-1]==61
assert [sum(x[k] for x in R['sites']) for k in ('n','deaths','any','all','bp_only')]==[879,213,867,265,472]
assert [x['all'] for x in R['windows']]==[265,235,179]
assert [round(v,2) for v in R['contrast5']['ci']]==[-3.73,7.30]
print('Two-hospital recency and bootstrap checks passed.')

# Hospital-specific aggregates in Tables S21-S22 and Figure 5
sites=read('hospital_analysis')
assert len(sites)==2
for i,site in enumerate(sites):
    assert site['code']==f'GALLAOROL_0{i+1}'
    for k in ('n','deaths'):
        assert site[k]==R['sites'][i][k]
    assert site['draws']==5000 and site['seed']==6101+i
    assert len(site['groups'])==5
    assert sum(g['events'] for g in site['groups'])==site['deaths']
    assert sum(g['n'] for g in site['groups'])==site['n']
    eq(sum(g['n']*g['mean'] for g in site['groups']),site['expected'])
    eq(site['gap'],site['deaths']/site['n']-site['mean'])
    eq(site['estimates']['observed_expected'][0],site['deaths']/site['expected'])
    assert all(lo<=v<=hi for v,lo,hi in site['estimates'].values())
    assert all(a<=b<=c for a,b,c in site['quartiles'].values())
    assert round(site['estimates']['slope'][0],3)==[.876,.713][i]
eq(sum(h['expected'] for h in sites),E['expected'])
print('PASS | Hospital calibration and grouped outcomes')
