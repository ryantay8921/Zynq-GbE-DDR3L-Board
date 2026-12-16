import sys,re,math,glob,os,json
def parse(s):
    tok=re.compile(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()"]+')
    st=[[]]
    for m in tok.finditer(s):
        t=m.group(0)
        if t=='(':st.append([])
        elif t==')':x=st.pop();st[-1].append(x)
        else:
            if t[0]=='"':t=t[1:-1].replace('\\"','"')
            st[-1].append(t)
    return st[0][0]
def find(n,k):return [c for c in n[1:] if isinstance(c,list) and c and c[0]==k]
def one(n,k):
    r=find(n,k);return r[0] if r else None
def prop(n,k):
    for p in find(n,'property'):
        if p[1]==k:return p[2]
R=lambda v:round(float(v),2)
def libpins(ls):
    pins={}
    for sym in find(ls,'symbol'):
        name=sym[1];power=one(sym,'power') is not None
        lst=[]
        def walk(n,unit):
            for c in n[1:]:
                if isinstance(c,list):
                    if c[0]=='symbol':
                        m=re.search(r'_(\d+)_(\d+)$',c[1]);u=int(m.group(1)) if m else 0
                        walk(c,u)
                    elif c[0]=='pin':
                        at=one(c,'at');nm=one(c,'name');nb=one(c,'number')
                        lst.append((unit,float(at[1]),float(at[2]),nm[1] if nm else '',nb[1] if nb else ''))
        walk(sym,0)
        pins[name]=(lst,power)
    return pins
def xf(px,py,x,y,ang,mir):
    vx,vy=px,-py
    a=math.radians(ang);c,s=round(math.cos(a)),round(math.sin(a))
    rx=vx*c+vy*s; ry=-vx*s+vy*c
    if mir=='x':ry=-ry
    if mir=='y':rx=-rx
    return (R(x+rx),R(y+ry))
def load(fn):
    t=parse(open(fn,encoding='utf-8').read())
    lp=libpins(one(t,'lib_symbols'))
    items=[] # (point, kind, data)
    segs=[]
    for w in find(t,'wire'):
        p=one(w,'pts');a=find(p,'xy');segs.append(((R(a[0][1]),R(a[0][2])),(R(a[1][1]),R(a[1][2]))))
    for b in find(t,'bus'):pass
    for k in ('label','global_label','hierarchical_label'):
        for l in find(t,k):
            at=one(l,'at');items.append(((R(at[1]),R(at[2])),k,l[1]))
    for nc in find(t,'no_connect'):
        at=one(nc,'at');items.append(((R(at[1]),R(at[2])),'nc',''))
    for j in find(t,'junction'):
        at=one(j,'at');items.append(((R(at[1]),R(at[2])),'junc',''))
    for s in find(t,'symbol'):
        lid=one(s,'lib_id')[1];ln=one(s,'lib_name');lid=ln[1] if ln else lid;at=one(s,'at');unit=one(s,'unit');unit=int(unit[1]) if unit else 1
        mir=one(s,'mirror');mir=mir[1] if mir else None
        ref=prop(s,'Reference');val=prop(s,'Value')
        inst=one(s,'instances')
        if inst:
            for pr in find(inst,'project'):
                for pa in find(pr,'path'):
                    r=one(pa,'reference')
                    if r:ref=r[1]
        dnp=one(s,'dnp');dnp=dnp and dnp[1]=='yes'
        pl,power=lp.get(lid,([],False))
        for (u,px,py,nm,nb) in pl:
            if u not in (0,unit):continue
            pt=xf(px,py,float(at[1]),float(at[2]),float(at[3]) if len(at)>3 else 0,mir)
            if power:items.append((pt,'power',val))
            else:items.append((pt,'pin',(ref,nb,nm,val,dnp,lid)))
    return segs,items
def onseg(p,a,b):
    (x,y),(x1,y1),(x2,y2)=p,a,b
    if (x-x1)*(y2-y1)-(y-y1)*(x2-x1)!=0 and abs((x-x1)*(y2-y1)-(y-y1)*(x2-x1))>1e-3:return False
    return min(x1,x2)-1e-3<=x<=max(x1,x2)+1e-3 and min(y1,y2)-1e-3<=y<=max(y1,y2)+1e-3
def nets(fn):
    segs,items=load(fn)
    par={}
    def f(a):
        while par.setdefault(a,a)!=a:par[a]=par[par[a]];a=par[a]
        return a
    def u(a,b):par[f(a)]=f(b)
    pts=set([p for p,_,_ in items])
    for a,b in segs:
        pts.add(a);pts.add(b);u(a,b)
    for p in pts:
        for a,b in segs:
            if p!=a and p!=b and onseg(p,a,b):u(p,a)
    groups={}
    for p,k,d in items:groups.setdefault(f(p),[]).append((k,d))
    return groups
out={}
for fn in sys.argv[1:]:
    g=nets(fn);res=[]
    for key,lst in g.items():
        names=sorted(set(d for k,d in lst if k in('label','global_label','hierarchical_label','power')))
        pins=[d for k,d in lst if k=='pin']
        nc=any(k=='nc' for k,_ in lst)
        res.append((names,pins,nc))
    out[os.path.basename(fn)]=res
json.dump(out,open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'nets.json'),'w'))
print('ok')
