#!/bin/sh
# Instala a observação descritiva da hipótese B (autorizada pelo dono, diretiva 24-I). Não toca operação oficial nem o V3.
# Desinstalar: systemctl disable --now palacio-v4-sombra-b.timer && rm /etc/systemd/system/palacio-v4-sombra-b.*
set -eu
B=/var/lib/palacio-v4
mkdir -p $B/sombra_b/dados/d1 $B/sombra_b/registro
[ -n "$(ls -A $B/sombra_b/dados/d1)" ] || cp $B/dados/d1/*_1d.csv $B/sombra_b/dados/d1/
chown -R 10001:10001 $B/sombra_b
install -m 644 $B/codigo_sombra_b/lab_v4/infra/palacio-v4-sombra-b.service /etc/systemd/system/
install -m 644 $B/codigo_sombra_b/lab_v4/infra/palacio-v4-sombra-b.timer /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now palacio-v4-sombra-b.timer
systemctl list-timers palacio-v4-sombra-b.timer --no-pager
