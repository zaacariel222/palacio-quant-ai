import zipfile, csv, io, json, os, sys
from datetime import datetime, timezone
ZIPS,WT=sys.argv[1:3]
c={}
for n in sorted(os.listdir(ZIPS)):
    if not n.endswith('.zip'): continue
    a=n.split('-')[0]
    with zipfile.ZipFile(os.path.join(ZIPS,n)) as z:
        for m in z.namelist():
            for row in csv.reader(io.TextIOWrapper(z.open(m),'utf-8')):
                if row and row[0].isdigit():
                    t=int(row[0]); t=t//10**6 if t>10**14 else t//1000
                    c.setdefault(a,{})[t]=tuple(map(float,row[1:5]))
ts=lambda s:int(datetime.strptime(s,"%Y-%m-%dT%H:%M").replace(tzinfo=timezone.utc).timestamp())
ops=json.load(open(WT+'/research/fase24/auditoria_24k/OPERACOES_24K.json'))['operacoes']
W=[];L=[]
rows=[]
for o in ops:
    e,s=ts(o['entrada']),ts(o['saida']); ref=o['preco_ref_entrada']
    v=[c[o['ativo']][t] for t in range(e,s,3600)]
    low=min(x[2] for x in v); high=max(x[1] for x in v); cl=[x[3] for x in v]
    pe=ref*1.0005*1.001/(0.9995*0.999)
    rows.append(dict(o=o,low=low,high=high,cl=cl,ref=ref,pe=pe,liq=o['resultado_liquido'],v=v))
Wn=[r for r in rows if r['liq']>0]; Ln=[r for r in rows if r['liq']<0]
print('W',len(Wn),'L',len(Ln),'zero',len(rows)-len(Wn)-len(Ln))
print('129 (low<ref em vencedoras):',sum(r['low']<r['ref'] for r in Wn),' 297 (high>ref em perdedoras):',sum(r['high']>r['ref'] for r in Ln))
n69=sum(r['high']<r['pe'] for r in Ln); n168=sum(any(x>=r['pe'] for x in r['cl']) for r in Ln)
n61=sum(r['high']>=r['pe'] and not any(x>=r['pe'] for x in r['cl']) for r in Ln)
print('69/61/168 =',n69,n61,n168)
top=sorted(Wn,key=lambda r:-r['liq'])
lw=sum(r['liq'] for r in Wn)
for k in (10,20,30):
    s=sum(r['liq'] for r in top[:k]); print('top',k,round(s,2),'parcela',round(s/lw,4),'liq sem',round(sum(r['liq'] for r in rows)-s,2))
# R3 em top10 (sai no 1o fechamento>=pe na abertura da vela seguinte), liquido com custos oficiais
def liq(q,ref,px,fee_in): return q*px*0.9995-q*ref*1.0005-fee_in-0.001*q*px*0.9995
def R(reg,r):
    o=r['o'];q=o['quantidade'];ref=r['ref'];fee=0.001*q*ref*1.0005;v=r['v'];armed=False
    for t in range(len(v)-1):
        cl=v[t][3]; g=False
        if reg=='R3': g=cl>=r['pe']
        elif armed and cl<r['pe']: g=True
        if not armed:
            if reg=='R1' and cl>=r['pe']: armed=True
            if reg=='R2' and cl>=ref*1.01: armed=True
        if g: return liq(q,ref,v[t+1][0],fee)-r['liq'],True
    return 0.0,False
for reg in ('R1','R2','R3'):
    res=[R(reg,r) for r in top[:10]]; print(reg,'top10 acionadas',sum(d for _,d in res),'efeito',round(sum(e for e,_ in res),2))
    allr=[R(reg,r) for r in rows]; print('   total 429 efeito',round(sum(e for e,_ in allr),2),'acionadas',sum(d for _,d in allr))
