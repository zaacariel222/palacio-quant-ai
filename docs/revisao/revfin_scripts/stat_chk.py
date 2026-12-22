import sys, json, numpy as np, itertools
sys.path.insert(0,'wt-revfin/research/homologacao/operacao')
import op_stat as S
rng=np.random.default_rng(5)
# AUC vs brute-force pairs, with many ties
mx=0
for k in range(300):
    n=rng.integers(5,60)
    s=rng.integers(0,6,n).astype(float) if k%2 else rng.normal(size=n)
    y=rng.random(n)<rng.random()
    if y.all() or (~y).all(): continue
    p=s[y]; q=s[~y]
    bf=sum((a>b)+0.5*(a==b) for a in p for b in q)/(len(p)*len(q))
    mx=max(mx,abs(bf-S.auc(s,y)))
print('AUC max |dif| vs pares:',mx)
# Holm vs formula independente
def holm_ind(p):
    m=len(p); o=sorted(range(m),key=lambda i:p[i]); out=[0]*m; prev=0
    for r,i in enumerate(o):
        prev=max(prev,min(1,(m-r)*p[i])); out[i]=prev
    return out
mx=0
for _ in range(200):
    p=rng.random(rng.integers(1,15)); 
    if _%3==0: p=np.round(p,1)
    mx=max(mx,np.max(np.abs(np.array(holm_ind(list(p)))-S.holm(p))))
print('Holm max|dif|:',mx)
# postos com empates vs scipy-like
x=np.array([3,1,1,2,2,2,5.]); print(S.postos(x))
# ic_p: piso 1/(n+1)
print('p piso', S.ic_p(np.full(5000,1.0),0.0))
# p-valor bicaudal: valores todos > nulo -> p=2/5001=0.0004 ; empates no nulo: v<=nulo e v>=nulo ambos contam
print('p com empate no nulo (todos==0):', S.ic_p(np.zeros(100),0.0))
# bootstrap por blocos: cada replica tem nb blocos sorteados? 
b=S.BlocoBoot(np.array([0,0,1,1,1,2]),reps=3,seed=1); print([ix.tolist() for ix in b.amostras()])
# dados
d=json.load(open('wt-revfin/docs/homologacao/dados/op_autopsia.json'))
q7=d['Q7_pre_entrada']['rotulo_primario_liquido_positivo']
print({k:(v['auc'],v['p_holm']) for k,v in q7.items()})
print('min p_boot Q7:',min(v['p_boot'] for v in q7.values()))
q8=d['Q8_durante_posicao']
for lab in ('primario_liquido_final_positivo','secundario_continuacao_bruta_positiva'):
    L=q8[lab]; print(lab,'n discrimina',sum(v['discrimina'] for v in L.values()),'min p_holm',min(v['p_holm'] for v in L.values()))
print(d['Q9_informacao_suficiente']['q8_regra_ic_inteiramente_positivo'], d['Q9_informacao_suficiente']['q8_regra_positiva_apos_holm'])
r=d['Q9_informacao_suficiente']['q8_regra_saida_antecipada_2a_metade']; print(len(r), {k:(v['efeito_liquido_total_usd'],v['ic95'],v['p_holm_sobre_as_regras']) for k,v in r.items() if v['ic95'][0]>0})
