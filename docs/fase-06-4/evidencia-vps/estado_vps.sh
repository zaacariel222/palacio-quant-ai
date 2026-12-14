cd /opt/palacio-quant-ai
P="docker compose -f research/fase063/deploy/docker-compose.pesquisa.yml"
echo "em: $(date -u +%FT%TZ)  commit: $(git rev-parse --short HEAD)"
docker compose exec -T postgres psql -U palacio -d palacio -At -c "
select 'reunioes='||count(*)||' ciclos_distintos='||count(distinct payload::json->>'cycle_id')||' repetidas_ativo_hora='||(count(*)-count(distinct (payload::json->>'symbol')||substr(payload::json->>'at',1,13))) from audit where event='meeting';
select 'checkpoint '||key||'='||value from state where key like 'last:%' order by key;
select 'ordens='||(select count(*) from orders)||' fills='||(select count(*) from fills)||' memoria='||(select count(*) from memory);
select 'por_ativo_hora '||s||' '||h||' '||count(*) from (select payload::json->>'symbol' s, substr(payload::json->>'at',1,13) h from audit where event='meeting') x group by s,h order by h,s;"
$P exec -T trabalhador python -c "
import sqlite3,json
a=sqlite3.connect('file:/dados/pesquisa/prospectivo.sqlite?mode=ro',uri=True); b=sqlite3.connect('file:/dados/pesquisa/prospectivo_previsoes.sqlite?mode=ro',uri=True)
q=lambda c,s: c.execute(s).fetchone()[0]
print('pesquisa fila=%s fila_feita=%s passos=%s previsoes=%s resultados=%s repetidos_passos=%s' % (q(a,'select count(*) from fila'), q(a,\"select count(*) from fila where estado='feito'\"), q(a,'select count(*) from passos'), q(b,'select count(*) from previsoes'), q(b,'select count(*) from resultados'), q(a,'select count(*)-count(distinct config||hora) from passos')))
print('pesquisa repetidos_fila=%s ultima_feita=%s' % (q(a,'select count(*)-count(distinct hora) from fila'), q(a,\"select max(hora) from fila where estado='feito'\")))
print('pesquisa checkpoint', json.dumps(json.load(open('/dados/pesquisa/checkpoint.json'))))
hb=json.load(open('/dados/pesquisa/heartbeat.json')); print('pesquisa heartbeat ultima_hora=%s versao=%s estado=%s' % (hb.get('ultima_hora'), hb.get('versao'), hb.get('estado')))"
