from itertools import product
P={c:(4/13 if c==10 else 1/13) for c in range(1,11)}
def score(cs):
    t=sum(cs)
    for _ in range(cs.count(1)):
        if t+10<=21: t+=10
    return t
def opp_dist(oc1,rule):
    d={}
    for oc2 in P:
        p=P[oc2]; two=[oc1,oc2]
        if rule(score(two)):
            for oc3 in P: s=score(two+[oc3]); d[s]=d.get(s,0)+p*P[oc3]
        else: s=score(two); d[s]=d.get(s,0)+p
    return d
def pwin(m,od):
    if m>21: return 0
    return sum(p for o,p in od.items() if o>21 or m>o)
rules={'13 (hits<=12)':lambda s:s<13,'15 default':lambda s:s<15,'17 (hits<=16)':lambda s:s<17,'reckless':lambda s:True,'never hits':lambda s:False}
pol={}
for name,r in rules.items():
    tot=stay=hit=0; pol[name]={}
    for mc1,mc2,oc1 in product(P,P,P):
        w=P[mc1]*P[mc2]*P[oc1]; od=opp_dist(oc1,r)
        ps=pwin(score([mc1,mc2]),od); ph=sum(P[c]*pwin(score([mc1,mc2,c]),od) for c in P)
        tot+=w*max(ps,ph); stay+=w*ps; hit+=w*ph; pol[name][(mc1,mc2,oc1)]=(ph>ps,w)
    nh=sum(w for h,w in pol[name].values() if h)
    print(f"{name:15s} optimal {tot:.3f}  always-stay {stay:.3f}  always-hit {hit:.3f}  optimal hits on {nh:.0%} of hands")
names=list(rules)
for a in names:
    print(a[:12].ljust(13),' '.join(f"{sum(w for k,(h,w) in pol[a].items() if h!=pol[b][k][0]):.2f}" for b in names))
