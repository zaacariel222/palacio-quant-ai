import sys, copy, numpy as np
sys.path.insert(0,'wt-revfin/research/homologacao/operacao'); sys.path.insert(0,'wt-revfin/research/homologacao/mae_mfe_vision')
import op_dados as D, op_autopsia as A, op_motor as M
import mv_core as C, mv_analise as MA
velas=D.ler_candles(sys.argv[1]); ops=D.indexar(D.carregar_ops(),velas)
rng=np.random.default_rng(99)
def pert(v, de, manter_open_em=None):
    w={k:(a.copy() if isinstance(a,np.ndarray) else a) for k,a in v.items()}
    for k in ('o','h','l','c','v'):
        w[k][de:]=w[k][de:]*rng.uniform(0.5,2.0,len(w[k])-de)
    return w
# (a) features de entrada: perturbar tudo >= e
bad=0
for o in ops:
    v=velas[o['ativo']]; e=o['e']
    f0=A.feats_entrada(v,e); f1=A.feats_entrada(pert(v,e),e)
    if f0!=f1: bad+=1
print('A) feats_entrada alteradas por candles >= e (de 429):',bad)
# (b) checkpoint: perturbar >= e+k
bad=0;tot=0
for o in ops[:429]:
    v=velas[o['ativo']]; e=o['e']
    for k in A.CHECKPOINTS:
        if (o['x']-e)>k:
            tot+=1
            if A.feats_checkpoint(v,e,k,o['preco_ref_entrada'])!=A.feats_checkpoint(pert(v,e+k),e,k,o['preco_ref_entrada']): bad+=1
print('B) feats_checkpoint alteradas por candles >= e+k:',bad,'de',tot)
# (c) checkpoint universo: so abertas
print('C) universo k=1..24:',[int(sum(1 for o in ops if (o['x']-o['e'])>k)) for k in A.CHECKPOINTS])
# (d) regime 720h: feats usa c[:e]; verificar que med inclui/exclui e-1
o=ops[200]; v=velas[o['ativo']]; e=o['e']
print('D) mediana 720 usa c[e-720:e] =', float(np.median(v['c'][:e][-720:]))==float(np.median(v['c'][e-720:e])))
# (e) trades C/D: perturbar >= T, decisoes (e,x) com x<=T e e<T inalteradas
s0=(D.INICIO_S-velas['BTCUSDT']['t0'])//D.H
base_C=M.trades_C(velas,s0); base_D=M.trades_D(velas,s0)
nT=len(velas['BTCUSDT']['c'])
for T in (s0+5000, s0+9000, s0+12000):
    vp={a:pert(v,T) for a,v in velas.items()}
    for nome,fn,b in (('C',M.trades_C,base_C),('D',M.trades_D,base_D)):
        p=fn(vp,s0)
        f=lambda L:sorted((t['ativo'],t['e'],t['x']) for t in L if t['x']<=T)
        print(f'E) T={T} {nome}: decisoes (entrada,saida<=T) iguais =',f(b)==f(p),'n=',len(f(b)))
        # tb. entradas abertas: entradas com e<T
        g=lambda L:sorted((t['ativo'],t['e']) for t in L if t['e']<=T)
        print(f'   {nome}: entradas e<=T iguais =',g(b)==g(p))
# (f) replay R1-R3: decisao no fechamento de t, saida na abertura t+1; perturbar h,l,c de t+1.. e opens de t+2..
VM={a:{int(t):(float(o),float(hh),float(l),float(c)) for t,o,hh,l,c in zip(vel['t'],vel['o'],vel['h'],vel['l'],vel['c'])} for a,vel in velas.items()}
bad=0;n=0
for op in ops[:429]:
    r,(h,v)=C.analisar(op,VM)
    for reg in ('R1','R2','R3'):
        nl,disp,t=MA.replay(op,h,v,reg)
        if disp:
            n+=1
            v2=[x for x in v]
            for j in range(t+1,len(v)):
                o_,h_,l_,c_=v[j]
                v2[j]=(o_ if j==t+1 else o_*rng.uniform(.5,2), h_*2, l_*.5, c_*rng.uniform(.5,2))
            nl2,disp2,t2=MA.replay(op,h,v2,reg)
            if (disp2,t2)!=(disp,t) : bad+=1
print('F) replay: disparos',n,'decisoes alteradas por futuro (exceto abertura t+1):',bad)
