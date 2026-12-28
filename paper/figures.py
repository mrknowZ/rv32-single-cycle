"""Rebuild the paper's vector figures from the committed result tables."""
from pathlib import Path
import csv
import statistics
from itertools import product
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

BASE = Path(__file__).resolve().parent
OUT = BASE/"figures"
OUT.mkdir(exist_ok=True)
plt.rcParams.update({"font.size":8, "font.family":"DejaVu Sans", "pdf.fonttype":42,
                     "axes.spines.top":False, "axes.spines.right":False,
                     "axes.linewidth":.6, "xtick.major.size":2, "ytick.major.size":2})
navy, rust, teal = "#253952", "#a34618", "#00665f"
colors = [navy,rust,teal,"#78458c"]
names = ["single","stall","forward","selective"]


def table(file):
    with (BASE.parent/"research"/file).open() as f:
        return list(csv.DictReader(f))


def save(fig, name):
    fig.savefig(OUT/(name+".pdf"), bbox_inches="tight", pad_inches=.025,
                metadata={"CreationDate":None,"Creator":"RV32I study"})
    if name in ("workloads", "crossover"):
        fig.savefig(OUT/(name+".png"), dpi=240, facecolor="white",
                    bbox_inches="tight", pad_inches=.09)
    plt.close(fig)


def panel(w,h):
    fig, ax = plt.subplots(figsize=(w,h))
    fig.subplots_adjust(left=0,right=1,bottom=0,top=1)
    ax.set(xlim=(0,w),ylim=(0,h))
    ax.set_axis_off()
    return fig,ax


def diagram():
    fig,ax=panel(3.44,1.66)
    def line(points, color=navy, style="-"):
        x,y=zip(*points)
        ax.plot(x,y,style,color=color,lw=.9)
        ax.annotate("",xy=points[-1],xytext=points[-2],
                    arrowprops=dict(arrowstyle="-|>",color=color,lw=.9,shrinkA=0,shrinkB=0))
    labels=["IF\nFetch","ID\nRegs","EX\nALU","MEM\nData","WB\nRetire"]
    for i,label in enumerate(labels):
        x=.32+i*.70
        ax.add_patch(Rectangle((x-.285,.66),.57,.48,ec=navy,fc="#eff3f7",lw=.85))
        ax.text(x,.9,label,ha="center",va="center",fontsize=7.4)
        if i<4: line([(x+.285,.9),(x+.41,.9)])
    line([(1.67,1.14),(1.67,1.45),(.32,1.45),(.32,1.14)])
    ax.text(.99,1.50,"Redirect",ha="center",color=navy)
    line([(3.13,1.14),(3.13,1.45),(1.96,1.45),(1.96,1.14)],teal,"--")
    ax.text(2.57,1.50,"WB (F only)",ha="center",color=teal)
    line([(2.42,.66),(2.42,.43),(1.73,.43),(1.73,.66)],teal,"--")
    ax.text(2.62,.39,"M, F",color=teal,fontsize=7.3)
    line([(3.12,.66),(3.12,.12),(1.02,.12),(1.02,.66)])
    ax.text(.05,.10,"WB to ID",color=navy,fontsize=7.5)
    save(fig,"paths")

    fig,ax=panel(3.44,1.72)
    for i in range(8):
        ax.text(.67+i*.365,1.56,str(i+1),ha="center")
    ax.text(.015,1.56,"Cycle")
    for j,(title,steps) in enumerate([("I: A","FDXMW"),("I: B"," FDDDXMW"),
                                      ("M,F: A","FDXMW"),("M,F: B"," FDXMW")]):
        y=1.33-j*.34
        ax.text(.01,y,title,fontsize=7,va="center",weight="bold",color=rust if j<2 else teal)
        for i,t in enumerate(steps):
            if t==" ": continue
            x=.67+i*.365
            hold=j==1 and i in (3,4)
            ax.add_patch(Rectangle((x-.175,y-.135),.35,.27,lw=.5,ec="#8392a3",
                                    fc="#f7dbc4" if hold else "#eff3f7"))
            ax.text(x,y,t,ha="center",va="center")
    ax.text(1.72,.02,"D repeated = decode held for an operand",ha="center",fontsize=7.5)
    save(fig,"timing")


def crossover():
    routes=table("fpga/routes.csv")
    clocks=[[float(r["fmax_mhz"]) for r in routes if r["variant"]==n] for n in names]
    _, ci, cf, cm = clocks
    sweep = table("bench/sweep.csv")
    assert len(sweep) == 520
    energy = table("power/sweep.csv")
    assert len(energy) == 120
    gaps = table("bench/distance.csv")
    assert len(gaps) == 136
    fig, axes = plt.subplots(1, 3, figsize=(7.0, 2.18))
    fig.subplots_adjust(wspace=.35,left=.05,right=.99,bottom=.24,top=.87)
    for n, label, rates, color, style in [
        ("forward", "Full", cf, teal, "-"),
        ("selective", "Selective", cm, colors[3], "--")]:
        ratios = [a/b for a,b in product(ci,rates)]
        print(label, "first wins", [int(74*(v-1))+1 for v in ratios])
        x = list(range(33))
        def delay(r):
            return [100*(1-148*r/(148+2*k)) for k in x]
        axes[0].fill_between(x,delay(min(ratios)),delay(max(ratios)),color=color,alpha=.12)
        axes[0].plot(x,delay(statistics.median(ci)/statistics.median(rates)),style,
                     color=color,lw=1.2,label=label)
        e = {(int(r["pairs"]),r["variant"]):float(r["nj_per_increment"])
             for r in energy if r["order"]=="packed"}
        pct = [100*(1-e[k,n]/e[k,"stall"]) for k in range(17)]
        axes[1].plot(range(17),pct,style,marker="o" if n=="forward" else "x",
                     ms=3,mfc="white",color=color,lw=1,label=label)
    for order, label, color, style in [("overlap","Shared",navy,"-"),("separate","Separate",rust,"--")]:
        data = [r for r in gaps if r["order"]==order and r["variant"]=="selective"]
        axes[2].plot([int(r["distance_two_pairs"]) for r in data],
                     [int(r["stall_cycles"]) for r in data],style,color=color,label=label)
    for ax, title, limit, xlabel in zip(axes, ["(a) Time saved (%)","(b) Energy saved (%)","(c) Selective stalls"],
                                       [32,16,32],["Adjacent pairs","Adjacent pairs","Distance-two pairs"]):
        ax.set(xlim=(0,limit),xticks=range(0,limit+1,limit//4))
        ax.set_title(title,loc="left",fontsize=8.5)
        ax.legend(loc="upper left",frameon=False,fontsize=7)
        ax.axhline(0,lw=.6,color="black")
        ax.set_xlabel(xlabel)
        ax.grid(axis="y",color="#aaaaaa",alpha=.35)
    save(fig,"crossover")


def graphs():
    cycles=table("bench/results.csv")
    power=table("power/results.csv")
    speed=table("fpga/throughput.csv")
    fig,axes=plt.subplots(1,3,figsize=(7.0,2.28))
    fig.subplots_adjust(wspace=.43,bottom=.28,top=.87,left=.05,right=.99)
    for j,(data,col,title) in enumerate([(cycles,"cycles","(a) Cycles"),(speed,"est_us","(b) ECP5 time (\u00b5s)"),
                                         (power,"nj_per_item","(c) Core energy (nJ/item)")]):
        ax=axes[j]
        for i,label in enumerate(["Single-cycle","Interlocked","Full","Selective"]):
            vals=[float(r[col]) for r in data if r["variant"]==names[i]]
            ax.bar([a+(i-1.5)*.21 for a in range(4)],vals,.20,label=label,color=colors[i],hatch=["","///","...","\\\\"][i],edgecolor="white",lw=.25)
        ax.set_title(title,loc="left",fontsize=8.3)
        ax.set_xticks(range(4),["Chain","Interl.","SAD","Filter"],fontsize=7)
        ax.set_axisbelow(True)
        ax.grid(axis="y",color="#c9d1d9",lw=.5)
        ax.tick_params(axis="y",labelsize=7)
    fig.legend(*axes[0].get_legend_handles_labels(),loc="lower center",ncol=4,frameon=False)
    save(fig,"workloads")


if __name__=="__main__":
    diagram()
    crossover()
    graphs()
