"""Reprodução ChatGPT. Python 3.10+, biblioteca padrão. Veja RESULTADO_429.md."""
import csv
import hashlib
import io
import json
import sys
import zipfile
from datetime import datetime, timezone
from decimal import Decimal as D
from pathlib import Path
from statistics import median

def check(test, context):
    if not test:
        raise ValueError(context)

def hour(s):
    t = datetime.fromisoformat(s)
    if t.tzinfo is None:
        t = t.replace(tzinfo=timezone.utc)
    check(t.timestamp() % 3600 == 0, s)
    return int(t.timestamp() / 3600)

def key(symbol, start, end):
    return symbol, hour(start), hour(end)

def candles(folder):
    index = {}
    dates = [f'{2025+i//12}-{i%12+1:02}' for i in range(23)]
    dates += [f'2026-12-{i:02}' for i in range(1, 16)]
    for sym in ('BTCUSDT', 'ETHUSDT'):
        book = {}
        for date in dates:
            path = folder / f'{sym}-1h-{date}.zip'
            with zipfile.ZipFile(path) as z:
                check(len(z.namelist()) == 1 and z.testzip() is None, path)
                for r in csv.reader(io.StringIO(z.read(z.namelist()[0]).decode())):
                    h, rest = divmod(int(r[0]), 3600000000)
                    stamp = datetime.fromtimestamp(h*3600, timezone.utc).isoformat()
                    o, high, low, close, vol = map(D, r[1:6])
                    check(not rest and stamp.startswith(date) and h not in book, stamp)
                    check(0 < low <= min(o,close) <= max(o,close) <= high and vol >= 0, stamp)
                    book[h] = (low, high, close)
        check(set(book) == set(range(hour('2025-01-01'),hour('2026-12-16'))), sym)
        index[sym] = book
    return index

def audit(operations, folder, original=None):
    source = json.loads(operations.read_text(encoding='utf8'), parse_float=D)['operacoes']
    ops = {key(o['ativo'],o['entrada'],o['saida']):o for o in source}
    check(len(ops)==len(source)==429, 'operações')
    reference = {}
    if original:
        print('CSV SHA256',hashlib.sha256(original.read_bytes()).hexdigest())
        with original.open(encoding='utf-8-sig',newline='') as f:
            raw = list(csv.DictReader(f,delimiter=';'))
        reference = {key(r['ativo'],r['entrada_utc'],r['saida_utc']):r for r in raw}
        check(len(raw)==429 and reference.keys()==ops.keys(), 'chaves CSV')
    prices = candles(folder)
    results = []
    first = {}
    for (sym,i,j),op in sorted(ops.items(),key=lambda item:item[0][1:]):
        x,y,q = (D(op[k]) for k in ('preco_ref_entrada','preco_ref_saida','quantidade'))
        b = prices[sym]
        check(i<j and b[i-1][2]==x and b[j-1][2]==y, (sym,i,j))
        costs = sum(op[k] for k in ('taxa_entrada','taxa_saida','deslize_entrada','deslize_saida'))
        net = (y-x)*q-costs
        check(abs(net-op['resultado_liquido'])<=D('0.000051'),net)
        bars = [b[h] for h in range(i,j)]
        lows,highs,closes = [list(col) for col in zip(*bars)]
        lows.insert(0,x)
        highs.insert(0,x)
        lo,hi = min(lows),max(highs)
        mae,mfe,peak = [(p/x-1)*100 for p in (lo,hi,max(closes))]
        def positive(p):
            return p*D('0.9995')*D('0.999') > x*D('1.0005')*D('1.001')
        hits = [h for h,p in enumerate(closes,1) if positive(p)]
        reason = op['motivo_saida'].split()[0]
        vals = [sym,i,j,x,y,q,reason,op['resultado_liquido'],mae,mfe,lows.index(lo),
                highs.index(hi),int(positive(hi)),int(bool(hits)),min(hits,default=''),peak]
        if original:
            r = reference[sym,i,j]
            check(len(r)==16 and r['motivo']==reason,(sym,i,j))
            for k,cell in enumerate(r.values()):
                if k in (0,1,2,6):
                    continue
                tol = D('0.00000051') if k in (8,9,15) else 0
                check(cell=='' if vals[k]=='' else abs(D(cell.replace(',','.'))-vals[k])<=tol,(sym,i,k,cell,vals[k]))
        vals.append((q*(closes[hits[0]-1]*D("0.9995")*D("0.999")-x*D("1.0005")*D("1.001")) if hits else net))
        results.append(vals)
        if hits:
            first[sym,i,j] = q*(closes[hits[0]-1]*D("0.9995")*D("0.999")-x*D("1.0005")*D("1.001"))
    with open('recalculado_429.csv','w',newline='',encoding='utf8') as f:
        w = csv.writer(f)
        w.writerow('ativo inicio_h_unix fim_h_unix entrada saida quantidade motivo liquido mae_pct mfe_pct hora_min hora_max maxima_liquida_positiva fechamento_liquido_positivo primeira_hora_positiva max_fechamento_bruto_pct cenario_primeiro_positivo_usd'.split())
        w.writerows(results)
    for name,group in [('total',results),('ganho',[r for r in results if r[7]>0]),
                       ('perda',[r for r in results if r[7]<0]),('stop',[r for r in results if r[6]=='stop']),
                       ('TREND negativo',[r for r in results if r[6]=='TREND' and r[7]<0])]:
        print(name,len(group),'MAE/MFE',*[round(median(r[k] for r in group),3) for k in (8,9)],
              'alta bruta, máxima líquida, fechamento líquido, queda bruta',
              sum(r[9]>0 for r in group),sum(r[12] for r in group),sum(r[13] for r in group),sum(r[8]<0 for r in group))
        hits = [r for r in group if r[13]]
        print("mediana primeira hora positiva",median(r[14] for r in hits),"liquido original e na primeira hora positiva dos casos com sinal",round(sum(r[7] for r in hits),2),round(sum(first[tuple(r[:3])] for r in hits),2))
    print("Cenario total",round(sum(r[16] for r in results),2))
    print('CSV conferido' if original else 'Sem comparação com CSV externo')

if __name__=='__main__':
    audit(*map(Path,sys.argv[1:]))
