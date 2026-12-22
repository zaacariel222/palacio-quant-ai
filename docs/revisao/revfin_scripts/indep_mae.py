import zipfile, csv, io, json, random, sys, os
from decimal import Decimal as Dc, getcontext
from datetime import datetime, timezone
getcontext().prec=40
ZIPS=sys.argv[1]; WT=sys.argv[2]
cand={}
for n in sorted(os.listdir(ZIPS)):
    if not n.endswith('.zip'): continue
    a=n.split('-')[0]
    with zipfile.ZipFile(os.path.join(ZIPS,n)) as z:
        for m in z.namelist():
            for row in csv.reader(io.TextIOWrapper(z.open(m),'utf-8')):
                if not row or not row[0].isdigit(): continue
                t=int(row[0]); t = t//10**6 if t>10**14 else t//1000
                cand.setdefault(a,{})[t]=(Dc(row[1]),Dc(row[2]),Dc(row[3]),Dc(row[4]))
def ts(s): return int(datetime.strptime(s,"%Y-%m-%dT%H:%M").replace(tzinfo=timezone.utc).timestamp())
ops=json.load(open(WT+'/research/fase24/auditoria_24k/OPERACOES_24K.json'))['operacoes']
mv={r['id']:r for r in csv.DictReader(open(WT+'/research/homologacao/mae_mfe_vision/mv_resultado.csv'))}
rng=random.Random(20261222+7)
ids=sorted(rng.sample(range(1,430),40))
maxd=Dc(0); bad=0
for i in ids:
    o=ops[i-1]; e=ts(o['entrada']); s=ts(o['saida']); ref=Dc(str(o['preco_ref_entrada']))
    ts_=[t for t in range(e,s,3600)]
    v=[cand[o['ativo']][t] for t in ts_]
    mae=(min(x[1] for x in v)/ref-1)*100; mfe=(max(x[0] for x in v)/ref-1)*100
    # (o,h,l,c): idx0=o? stored (o,h,l,c) -> h idx1, l idx2
    mae=(min(x[2] for x in v)/ref-1)*100; mfe=(max(x[1] for x in v)/ref-1)*100
    r=mv[str(i)]
    d1=abs(mae-Dc(r['mae_pct'])); d2=abs(mfe-Dc(r['mfe_pct']))
    maxd=max(maxd,d1,d2)
    if d1>Dc('1e-5') or d2>Dc('1e-5'): bad+=1; print('DIFF',i,mae,r['mae_pct'],mfe,r['mfe_pct'])
    if len(v)>1:
        a=(min(x[2] for x in v[:-1])/ref-1)*100
        if abs(a-Dc(r['mae_pct_sem_ult']))>Dc('1e-5'): bad+=1; print('DIFF sem_ult',i)
    # saida==close ultima vela
    if abs(v[-1][3]-Dc(str(o['preco_ref_saida'])))>Dc('0.0051'): print('saida!=close',i)
    if abs(cand[o['ativo']][e-3600][3]-ref)>Dc('0.0051'): print('ref!=close(e-1)',i)
print('amostra',len(ids),'ids',ids[:8],'... max|dif| pct pts',float(maxd),'divergencias',bad)
# totais do zero com Decimal
br=Dc(0);tx=Dc(0);sl=Dc(0);li=Dc(0);nw=0
for o in ops:
    q=Dc(str(o['quantidade']));pe=Dc(str(o['preco_ref_entrada']));ps=Dc(str(o['preco_ref_saida']))
    b=q*(ps-pe)
    fi=q*pe*Dc('1.0005'); fo=q*ps*Dc('0.9995')
    tax=Dc('0.001')*(fi+fo); slip=q*pe*Dc('0.0005')+q*ps*Dc('0.0005')
    br+=b;tx+=tax;sl+=slip;li+=fo-fi-tax
    nw+= (fo-fi-tax)>0
print('bruto',round(br,2),'taxas',round(tx,2),'slip',round(sl,2),'liquido',round(li,2),'venc',nw)
print('registro: bruto',sum(Dc(str(o['resultado_bruto'])) for o in ops).quantize(Dc('0.01')),'liq',sum(Dc(str(o['resultado_liquido'])) for o in ops).quantize(Dc('0.01')))
