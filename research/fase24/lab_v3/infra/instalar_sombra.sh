#!/bin/sh
# Instala o job isolado da sombra do Lab V3 (autorizado pelo dono em 16/12/2026). Não toca a operação oficial.
# Desinstalar: systemctl disable --now palacio-v3-sombra.timer && rm /etc/systemd/system/palacio-v3-sombra.*
set -eu
B=/var/lib/palacio-fase24
mkdir -p $B/v3/sombra/dados/1d $B/v3/sombra/dados/4h $B/v3/sombra/registro
[ -n "$(ls -A $B/v3/sombra/dados/1d)" ] || cp -n $B/v3/d1/*_1d.csv $B/v3/sombra/dados/1d/
[ -n "$(ls -A $B/v3/sombra/dados/4h)" ] || cp -n $B/v3/h4/*_4h.csv $B/v3/sombra/dados/4h/ 2>/dev/null || true
chown -R 10001:10001 $B/v3/sombra
install -m 644 $B/codigo/lab_v3/infra/palacio-v3-sombra.service /etc/systemd/system/
install -m 644 $B/codigo/lab_v3/infra/palacio-v3-sombra.timer /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now palacio-v3-sombra.timer
systemctl list-timers palacio-v3-sombra.timer --no-pager
