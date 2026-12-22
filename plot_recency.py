"""Generate Figure S13 from study-level counts only."""
from pathlib import Path
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import matplotlib.ticker as mt
d=json.loads(Path('recency_audit.json').read_text())
Path('figures').mkdir(exist_ok=True)
plt.rcParams.update({'font.family':'DejaVu Sans','text.color':'#123049','axes.labelcolor':'#123049','axes.titleweight':'bold','axes.titlecolor':'#123049','axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'axes.edgecolor':'#8095AA','xtick.color':'#123049','ytick.color':'#123049','pdf.fonttype':42})
f,(a,b)=plt.subplots(1,2,figsize=(10.9,3.55))
f.subplots_adjust(left=.10,right=.975,wspace=.44,bottom=.20,top=.80)
for ax,lab,vals,ttl,mx in [(a,['6–10','11–15','16–30','31–60','>60'],d['bp']['bins'],'A   Age of systolic pressure (min)',160),(b,['0–5','0–4','1–5'],[v['all'] for v in d['windows']],'B   All five within interval (min)',300)]:
 y=np.arange(len(vals))
 ax.barh(y,vals,color=(['#2C608F']*3+['#B44B20']*2 if ax==a else ['#007772','#2C608F','#2C608F']),height=.55)
 for i,x in enumerate(vals):ax.text(x+mx*.017,i,str(x),va='center',fontsize=11)
 ax.set_yticks(y,lab);ax.invert_yaxis();ax.set_xlim(0,mx);ax.tick_params(axis='y',length=0,pad=6,labelsize=11)
 ax.xaxis.set_major_locator(mt.MultipleLocator(40 if ax==a else 75))
 ax.grid(axis='x',color='#DFE7ED');ax.set_axisbelow(True);ax.set_title(ttl,loc='left',fontsize=12,pad=14);ax.set_xlabel('ICU stays',fontsize=11)
f.savefig('figures/Figure_S13.pdf');f.savefig('figures/Figure_S13.png',dpi=440)
