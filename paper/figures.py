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
colors = [navy,rust,teal]
names = ["single","stall","forward"]


def table(file):
    with (BASE.parent/"research"/file).open() as f:
        return list(csv.DictReader(f))


def save(fig, name):
    fig.savefig(OUT/(name+".pdf"), bbox_inches="tight", pad_inches=.025,
                metadata={"CreationDate":None,"Creator":"RV32I study"})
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
    ax.text(2.57,1.50,"WB bypass",ha="center",color=teal)
    line([(2.42,.66),(2.42,.43),(1.73,.43),(1.73,.66)],teal,"--")
    ax.text(2.62,.39,"Nonload",color=teal,fontsize=7.3)
    line([(3.12,.66),(3.12,.12),(1.02,.12),(1.02,.66)])
    ax.text(.05,.10,"WB to ID",color=navy,fontsize=7.5)
    save(fig,"paths")

    fig,ax=panel(3.44,1.72)
    for i in range(8):
        ax.text(.67+i*.365,1.56,str(i+1),ha="center")
    ax.text(.015,1.56,"Cycle")
    for j,(title,steps) in enumerate([("I: A","FDXMW"),("I: B"," FDDDXMW"),
                                      ("F: A","FDXMW"),("F: B"," FDXMW")]):
        y=1.33-j*.34
        ax.text(.01,y,title,va="center",weight="bold",color=rust if j<2 else teal)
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
    _,ci,cf=clocks
    ratios=[a/b for a,b in product(ci,cf)]
    print("First winning counts", [int(74*(v-1))+1 for v in ratios])
    sweep=table("bench/sweep.csv")
    assert len(sweep)==390
    for row in sweep:
        k=int(row["adjacent_pairs"])
        assert int(row["cycles"])==dict(single=144,stall=148+2*k,forward=148)[row["variant"]]
    energy=table("power/sweep.csv")
    assert len(energy)==80
    fig,axes=plt.subplots(1,2,figsize=(7.0,2.14))
    fig.subplots_adjust(wspace=.32,left=.07,right=.99,bottom=.21,top=.87)
    ax=axes[0]
    x=list(range(25))
    def delay(r):
        return [100*(1-148*r/(148+2*k)) for k in x]
    ax.fill_between(x,delay(min(ratios)),delay(max(ratios)),color="#d4e1ed",label="9 clock pairings")
    ax.plot(x,delay(statistics.median(ci)/statistics.median(cf)),color=navy,marker=".",lw=1.3,label="Median clocks")
    ax.set(xlim=(0,24),xticks=range(0,25,4),ylabel="Time saved (%)")
    ax.set_title("(a) ECP5, per-design clock",loc="left",fontsize=9)
    ax.legend(loc="upper left",frameon=False,fontsize=7)
    ax=axes[1]
    for order,color,style,marker in [("packed",teal,"-","o"),("spread",rust,"--","x")]:
        data=[r for r in energy if r["order"]==order and int(r["pairs"])<=16]
        pct=[100*(1-float(b["nj_per_increment"])/float(a["nj_per_increment"]))
             for a,b in zip(data[::2],data[1::2])]
        ax.plot(range(17),pct,style,marker=marker,mfc="white",ms=4,color=color,lw=1,label=order.capitalize())
    ax.set(xlim=(0,16),xticks=range(0,17,2),ylabel="Energy saved (%)")
    ax.set_title("(b) Nangate45, fixed 10 MHz",loc="left",fontsize=9)
    ax.legend(loc="upper left",frameon=False,fontsize=7)
    for ax in axes:
        ax.axhline(0,lw=.7,color="black")
        ax.set_xlabel("Adjacent dependent pairs, k")
        ax.grid(axis="y",color="#aaaaaa",alpha=.35)
    save(fig,"crossover")


def graphs():
    cycles=table("bench/results.csv")
    power=table("power/results.csv")
    speed=table("fpga/throughput.csv")
    fig,axes=plt.subplots(1,3,figsize=(7.0,2.28))
    fig.subplots_adjust(wspace=.43,bottom=.28,top=.87,left=.05,right=.99)
    for j,(data,col,title) in enumerate([(cycles,"cycles","(a) Cycles"),(speed,"est_us","(b) ECP5 time (µs)"),
                                         (power,"nj_per_item","(c) Core energy (nJ/item)")]):
        ax=axes[j]
        for i,label in enumerate(["Single-cycle","Interlocked","Forwarding"]):
            vals=[float(r[col]) for r in data if r["variant"]==names[i]]
            ax.bar([a+(i-1)*.255 for a in range(4)],vals,.234,label=label,color=colors[i],hatch=["","///","..."][i],edgecolor="white",lw=.25)
        ax.set_title(title,loc="left",fontsize=8.3)
        ax.set_xticks(range(4),["Chain","Interl.","SAD","Filter"],fontsize=7)
        ax.set_axisbelow(True)
        ax.grid(axis="y",color="#c9d1d9",lw=.5)
        ax.tick_params(axis="y",labelsize=7)
    fig.legend(*axes[0].get_legend_handles_labels(),loc="lower center",ncol=3,frameon=False)
    save(fig,"workloads")


if __name__=="__main__":
    diagram()
    crossover()
    graphs()
