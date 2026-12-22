"""Render the article illustrations from aggregate results and published benchmarks.
Run in the directory containing the JSON files. Only S3 requires an authorized scored workbook.
"""
import argparse, json
from pathlib import Path
args=argparse.ArgumentParser()
args.add_argument('--scored',type=Path,help='Optional study workbook to regenerate Figure S3')
args.add_argument('--out',type=Path,default=Path('figures'))
opts=args.parse_args()
for subdir in ['PNG','PDF']:(opts.out/subdir).mkdir(parents=True,exist_ok=True)
def read(name):
    return json.loads(Path(__file__).with_name(name+'.json').read_text(encoding='utf-8'))
J=read('audit_aggregate')
H=read('history')
Q=read('input_checks')
analyses=H['analyses']
# Fixed published labels and benchmark cells for this version of Tables 2, S5 and S8.
labels=['All records', 'Exclude 16 time matches', 'Exclude 56 revised rows', 'Exclude all 57 rescored', 'All entries before 360', 'Within all ranges', 'Both criteria, excluding 56']
M={1:[['Evaluation cohort', 'N / deaths', 'AUROC (95% CI)', 'AP (95% CI)', 'CI method', 'Units'], ['MIMIC internal', '12,605 / 1,275', '0.7414\n(0.7273–0.7547)', '0.2601\n(0.2369–0.2821)', 'Patient cluster', '9,729'], ['eICU internal', '18,686 / 1,509', '0.7666\n(0.7543–0.7770)', '0.2831\n(0.2597–0.3054)', 'Patient cluster', '15,823'], ['eICU, 42 sites', '26,183 / 2,140', '0.7716\n(0.7593–0.7826)', '0.3142\n(0.2596–0.3545)', 'Hospital cluster', '42'], ['Local audit', '879 / 213', '0.7491\n(0.7089–0.7863)', '0.5178\n(0.4496–0.5872)', 'Record bootstrap', '879']]}
S={5:[['Predictor', 'MIMIC', 'Internal eICU', '42 eICU hospitals', 'Local'], ['Age at ICU (years)', '100.00', '100.00', '100.00', '100.00'], ['Female sex (binary)', '100.00', '99.96', '99.98', '100.00'], ['Heart rate (beats/min)', '98.21', '88.86', '92.36', '100.00'], ['Respiratory rate (/min)', '97.96', '86.35', '82.21', '100.00'], ['SpO₂ (%)', '98.01', '80.91', '79.36', '100.00'], ['Temperature (°C)', '90.29', '84.96', '84.75', '100.00'], ['Systolic BP (mmHg)', '80.02', '84.17', '83.85', '100.00']],8:[['Stratum'], ['Source 01'], ['Source 02'], ['18–39 years'], ['40–64 years'], ['65–79 years'], ['≥80 years'], ['Female'], ['Male']]}

import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt,numpy as np,pandas as pd,re
from sklearn.metrics import roc_curve,precision_recall_curve
D='#142f49';T='#007973';O='#bf4b20';B='#316399';G='#a4b5c1'
plt.rcParams.update({'font.size':9.7,'axes.titlesize':11,'axes.titleweight':'bold','axes.titlepad':12,'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'axes.edgecolor':G,'axes.labelcolor':D,'text.color':D,'xtick.color':D,'ytick.color':D,'ytick.major.size':0,'xtick.major.size':3,'axes.axisbelow':True,'legend.frameon':False,'legend.fontsize':8.5,'pdf.fonttype':42})
def duo(l,r,height=3.32):
 global F,a,b
 F,(a,b)=plt.subplots(1,2,figsize=(8.55,height),layout='constrained')
 F.get_layout_engine().set(w_pad=.12,h_pad=.11,wspace=.07)
 for ax,n,t in zip([a,b],'AB',[l,r]):
  ax.set_title(n+'   '+t,loc='left')
  ax.grid(axis='x',color='#e3eaee',lw=.7)
def save(k):
 z='Figure_'+k if k!='GA' else 'Graphical_Abstract'
 for ext in ['pdf','png']: F.savefig(opts.out/ext.upper()/(z+'.'+ext),dpi=350)
 plt.close(F)
def cats(ax,n):
 ax.set_yticks(range(len(n)),n);ax.set_ylim(len(n)-.48,-.52)
def bar(ax,n,x,c=T,fmt='.0f'):
 cats(ax,n);r=ax.barh(range(len(n)),x,height=.54,color=c);ax.bar_label(r,labels=[format(z,fmt) for z in x],padding=4,fontsize=9);ax.set_xlim(0,max(x)*1.30)
def forest(ax,n,z,c=T,f=1):
 x,l,u=np.array(z).T*f;cats(ax,n);ax.errorbar(x,range(len(x)),xerr=[x-l,u-x],fmt='o',color=c,ms=5,lw=1.6,capsize=3);ax.margins(x=.13)
def twins(n,o,p):
 y=np.arange(len(n));cats(a,n);a.hlines(y,o,p,color=G,lw=2);a.scatter(o,y,color=O,label='Observed',s=43);a.scatter(p,y,color=T,label='Predicted',marker='D',s=34);a.set_xlabel('Mortality (%)');a.set_xlim(0,max(o)*1.11)
 a.legend(ncol=2,loc='upper center',bbox_to_anchor=(.5,-.21),columnspacing=1)
us=['MIMIC internal','eICU internal','eICU, 42 sites','Gallaorol']
signs=['Heart rate','Resp. rate','SpO₂','Temperature','Systolic BP']
duo('Mortality and mean risk','Observed − predicted (pp)',3.09)
twins(us,[10.12,8.08,8.17,24.23],[9.02,8.75,8.74,16.08])
cats(b,us);g=[1.09,-.68,-.56,8.16];b.axvline(0,color=D,lw=.9);b.barh(range(4),g,.42,color=[O,T,T,O]);b.errorbar(8.16,3,xerr=[[2.57],[2.55]],color=D,capsize=4,fmt='o',ms=4);b.set_xlim(-3.9,11.5)
for i,z in enumerate(g):b.text(z+.35 if i==0 else z-.28 if i<3 else 2.5,i,f'{z:+.2f}',ha='right' if i in (1,2) else 'center' if i==3 else 'left',va='center',color=D if i<3 else 'white',weight='bold')
save('01')
rec=Q['recency'];duo('Records by lookback window','Only sign older than 5 min')
yy=np.arange(4);cats(a,[str(z['window'])+' min' for z in rec])
for j,key in enumerate(['any','all']):
 r=a.barh(yy-.18+.36*j,[z[key] for z in rec],.32,color=[B,T][j],label=['At least one','All five'][j]);a.bar_label(r,padding=3,fontsize=8.8)
a.set_xlim(0,1050);a.legend(loc='upper center',bbox_to_anchor=(.5,-.11),ncol=2)
bar(b,signs,rec[0]['only_older'],O);save('02')
duo('Calibration over the full risk range','Observed − predicted (pp)',3.88)
dec=J['deciles'];y=np.array([z['observed'] for z in dec])*100;l,u=np.array([z['wilson'] for z in dec]).T*100
a.plot([0,90],[0,90],'--',color='#8496a4',lw=1.3,label='Perfect calibration');a.plot(*(np.array(J['smooth']['evaluation']).T*100),color=T,lw=2,label='Fitted spline');a.errorbar([z['risk']*100 for z in dec],y,yerr=[y-l,u-y],color=D,fmt='o',capsize=3,ms=4)
a.set(xlabel='Predicted risk (%)',ylabel='Observed mortality (%)',xlim=(0,91),ylim=(0,91),xticks=range(0,91,15),yticks=range(0,91,15));a.legend(loc='upper left',fontsize=8.5)
g=[z['gap']*100 for z in dec];b.grid(False);b.axhline(0,color=D,lw=.8);bars=b.bar(range(1,11),g,color=[O if x>0 else T for x in g]);b.bar_label(bars,fmt='%.1f',fontsize=8.3,padding=2);b.set(xticks=range(1,11),xlabel='Risk group (low to high)',ylim=(-4,21));save('03')
duo('US allocation (237,113 records)','Recorded values (%)',3.25)
bar(a,['Training','Validation','Tests','Quarantine'],[145665,31566,57474,2408],B,',d');a.set_xlim(0,210000);a.set_xticks([0,50000,100000,150000],['0','50k','100k','150k'])
arr=np.array([r[1:] for r in S[5][3:]],float);b.grid(False);b.imshow(arr,cmap='GnBu',vmin=75,vmax=103,aspect='auto');b.set_xticks(range(4),['MIMIC','eICU\ninternal','eICU\n42 sites','Local']);b.set_yticks(range(5),signs)
for (i,j),v in np.ndenumerate(arr):b.text(j,i,f'{v:.1f}',ha='center',va='center',color='white' if v>94 else D)
save('04')
duo('Earlier offset matches','Revised vital sign entries',2.9)
bar(a,['Identical','Uniform shift','Other'],[16,27,13],B);bar(b,signs,list(H['changed_cells'].values())[2:]);save('S1')
duo('AUROC','Average precision',2.98)
for j,ax in enumerate([a,b]):forest(ax,us,[list(map(float,re.findall(r'0\.\d+',z[j+2]))) for z in M[1][1:]],[B,T][j])
save('S2')
if opts.scored is not None:
 import hashlib
 if hashlib.sha256(opts.scored.read_bytes()).hexdigest()!=J['sha256']:
  raise ValueError('Workbook differs from the designated scored export')
 df=pd.read_excel(opts.scored,sheet_name=1,header=5);yy=df.hospital_death;pp=df.model_risk_pct/100
 duo('ROC curve  ·  AUROC 0.749','Precision–recall  ·  AP 0.518')
 x,y,_=roc_curve(yy,pp);a.plot(x,y,color=B);a.plot([0,1],[0,1],'--',color=G);a.set(xlabel='False positive rate',ylabel='Sensitivity')
 y,x,_=precision_recall_curve(yy,pp);b.step(x,y,color=T);b.axhline(213/879,color=O,ls='--');b.set(xlabel='Recall',ylabel='Precision')
 for ax in (a,b):ax.set(xlim=(0,1.01),ylim=(0,1.02))
 save('S3')
else:
 print('Skipped S3. It requires the restricted workbook. All other plots use aggregate inputs.')

duo('Latest entry (ICU minute)','Entries at minute 360')
bar(a,['<355']+list(range(355,361)),J['last_entry_histogram'],B);bar(b,signs,J['at_360_by_field']);save('S4')
sub=[r[0] for r in S[8][1:]];strat=J['strata']
duo('AUROC','Observed − predicted (pp)',3.9)
for ax,k in zip([a,b],['auroc','gap']):forest(ax,sub,[[r[k],*ci[k]] for r,ci in zip(strat,J['stratum_ci'])],B if ax==a else O,1 if ax==a else 100)
b.axvline(0,color=D,lw=.8);save('S5')
duo('Net benefit','Records flagged (%)')
curve=pd.DataFrame(J['review_curve'][:50]);x=curve.threshold*100
for k,c,l in zip(['model','all','none'],[T,O,D],['Model','All','None']):a.plot(x,curve[k],color=c,label=l,lw=1.9 if k=='model' else 1.2)
a.set_ylim(-.07,.27);a.legend();b.plot(x,curve.reviews/8.79,color=B);b.set_ylim(0,100)
for ax in (a,b):ax.set(xlabel='Risk threshold (%)',xlim=(0,50))
save('S6')
duo('Flagged for review','Deaths below threshold')
idx=[5,10,20,30,40,50];rr=curve.iloc[np.array(idx)-1];n=[str(z)+'%' for z in idx];cats(a,n);y=np.arange(6)
a.barh(y,rr.true_positive,.55,color=O,label='Died');a.barh(y,rr.false_positive,.55,left=rr.true_positive,color=B,label='Survived');a.legend(ncol=2,loc='upper center',bbox_to_anchor=(.5,-.12))
bar(b,n,213-rr.true_positive,O);save('S7')
duo('Mortality gap (pp)','AUROC',3.75)
for j,(ax,k) in enumerate(zip([a,b],['gap','auroc'])):
 f=[100,1][j];forest(ax,labels if j==0 else ['']*7,[[z[k],*z['ci'][j]] for z in analyses],[O,B][j],f);ax.axvline(analyses[0][k]*f,color=D,ls='--',lw=1)
save('S8')
duo('Possible mortality gap (pp)','Required overprediction (pp)',2.7)
z=J['post_hoc_deletion_bounds'];cats(a,[k+' omitted' for k in z])
for i,r in enumerate(z.values()):
 x,y=r['lower']*100,r['upper']*100;a.plot([x,y],[i,i],'o-',color=B);a.text(x-.4,i,f'{x:.2f}',ha='right',va='center');a.text(y+.4,i,f'{y:.2f}',va='center')
a.set_xlim(-.6,15);a.axvline(0,color=D,lw=1);z=Q['required_mean_overprediction'];bar(b,[k+' added' for k in z],[v*100 for v in z.values()],O,'.1f');save('S9')
duo('All five signs recent • gap (pp)','At least one older • gap (pp)',3.04)
for ax,k,c in zip([a,b],['complete','older'],[T,O]):
 forest(ax,[str(r['window'])+' min' for r in rec],[[r[k]['gap'],*r[k]['ci']] for r in rec],c,100)
lim=np.array([a.get_xlim(),b.get_xlim()]);a.set_xlim(lim.min(),lim.max());b.set_xlim(a.get_xlim());save('S10')
duo('Mortality and mean risk','Observed − predicted (pp)',4.25)
twins(sub,[r['observed']*100 for r in strat],[r['mean_risk']*100 for r in strat]);bar(b,sub,[r['gap']*100 for r in strat],O,'.2f');save('S11')
F,axs=plt.subplots(2,3,figsize=(8.6,3.7),layout='constrained')
for ax,n,k in zip(axs.flat,['Age (years)','Heart rate (beats/min)','Resp. rate (/min)','SpO₂ (%)','Temperature (°C)','Systolic BP (mmHg)'],[z for z in J['quartiles'] if z!='sex_female']):
 cats(ax,['Survived','Died']);ax.set_title(n,fontsize=10.2);ax.grid(axis='x',color='#e3eaee')
 for i,(x,m,y) in enumerate(J['quartiles'][k][1:]):ax.errorbar(m,i,xerr=[[m-x],[y-m]],fmt='o',color=[B,O][i],capsize=4,lw=2)
 ax.margins(x=.15);ax.locator_params(axis='x',nbins=4)
save('S12')
F=plt.figure(figsize=(11,4.85));F.patch.set_facecolor('#f4f8fa')
def tx(x,y,s,sz=12,c=D,w='normal'):F.text(x,y,s,fontsize=sz,color=c,weight=w,va='center')
tx(.046,.91,'Hospital mortality at ICU hour six',22,D,'bold')
tx(.046,.816,'Gallaorol, Uzbekistan   /   Retrospective audit of 879 scored records   /   213 deaths',13)
for i,(x,v,l,subtxt,c) in enumerate([(.046,'24.23%','Observed mortality','213 of 879 records',O),(.373,'16.08%','Mean predicted risk','141.31 expected deaths',T),(.689,'8.16 pp','Observed − predicted','95% CI  5.59 to 10.71 pp',D)]):
 tx(x,.635,v,30,c,'bold');tx(x,.53,l,14,D,'bold');tx(x,.454,subtxt,12)
tx(.046,.312,'Vital signs recorded in the final five minutes',14,D,'bold')
tx(.046,.216,'At least one sign    867 / 879  (98.63%)',13,T,'bold');tx(.554,.216,'All five signs    265 / 879  (30.15%)',13,T,'bold')
tx(.046,.084,'Stored scores underestimated mortality. Independent prospective testing is needed before clinical use.',11.8)
save('GA')

