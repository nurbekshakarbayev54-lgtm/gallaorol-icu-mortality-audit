"""Figure 5. Recreate from hospital aggregates alone."""
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.special import expit, logit
from scipy.stats import norm
def draw():
    data=json.loads(Path("hospital_analysis.json").read_text())
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9.5,'axes.spines.top':False,'axes.spines.right':False,'axes.linewidth':.7,'axes.edgecolor':'#53646a','pdf.fonttype':42})
    f,axs=plt.subplots(1,2,figsize=(8,4.22))
    f.subplots_adjust(left=.09,right=.985,top=.886,bottom=.219,wspace=.13)
    for i,(ax,d) in enumerate(zip(axs,data)):
        ax.set(aspect='equal',xlim=(0,75),ylim=(0,75),xticks=range(0,76,15),yticks=range(0,76,15))
        ax.set_axisbelow(True)
        ax.grid(True,color="#e3e7e7",lw=.6)
        ax.tick_params(length=3,pad=4,labelsize=9)
        ax.set_title(f"{'AB'[i]}    Hospital 0{i+1}  (n = {d['n']})",loc='left',pad=10,fontsize=11.3,fontweight='bold')
        ref,=ax.plot([0,75],[0,75],linestyle=(0,(4,3)),lw=1.15,color='#657580')
        e=d['estimates']
        x=np.linspace(.01,.60,501)
        curve,=ax.plot(x*100,100*expit(e['joint_intercept'][0]+e['slope'][0]*logit(x)),lw=2.1,color='#046b72')
        g=d['groups']
        n=np.array([a['n'] for a in g])
        y=np.array([a['events'] for a in g])/n
        z=norm.ppf(.975)
        m=(y+z**2/(2*n))/(1+z**2/n)
        h=z*np.sqrt(y*(1-y)/n+z**2/(4*n*n))/(1+z**2/n)
        points=ax.errorbar([a['mean']*100 for a in g],y*100,yerr=100*np.array([y-m+h,m+h-y]),fmt='o',ms=5.7,color='#b84b19',mec='white',mew=.8,capsize=3,elinewidth=1.05,zorder=5)
        ax.set_xlabel('Predicted mortality (%)',labelpad=5)
        if not i:ax.set_ylabel('Observed mortality (%)',labelpad=5)
    f.legend([ref,curve,points],['Perfect calibration','Logistic calibration','Risk groups (95% CI)'],frameon=False,loc='lower center',ncol=3,bbox_to_anchor=(.5,.006),fontsize=9.5)
    return f
if __name__=='__main__':
    f=draw()
    Path('figures').mkdir(exist_ok=True)
    f.savefig('figures/Figure_05.png',dpi=1000)
    f.savefig('figures/Figure_05.pdf')
