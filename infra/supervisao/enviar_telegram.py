"""Envia UM alerta ao chat já vinculado do bot do Palácio. Roda DENTRO do contêiner do bot:

    docker exec -i -e PALACIO_ALERTA_TEXTO="..." palacio-quant-ai-telegram-1 python - < enviar_telegram.py

O token e o endereço do banco ficam no ambiente do contêiner e nunca são impressos. Só lê o vínculo (tabela state);
não grava nada no banco. Só envia mensagem: não lê comandos e não executa nenhuma ação.
Saída: "enviado", "sem_vinculo", "sem_config" ou "erro:<tipo>".
"""
import json
import os
import sys
import urllib.parse
import urllib.request

texto = os.environ.get("PALACIO_ALERTA_TEXTO", "")[:3900]
token = os.environ.get("PALACIO_TELEGRAM_TOKEN", "")
url = os.environ.get("DATABASE_URL", "")
if not (texto and token and url):
    print("sem_config")
    sys.exit(3)
try:
    from palacio.db import Database
    db = Database(url)
    linha = db.execute("SELECT value FROM state WHERE key=?", ("telegram:vinculo",))
    db.close() if hasattr(db, "close") else None
    chat = (json.loads(linha[0][0]) or {}).get("chat_id") if linha else None
    if not chat:
        print("sem_vinculo")
        sys.exit(4)
    dados = urllib.parse.urlencode({"chat_id": chat, "text": texto, "disable_web_page_preview": "true"}).encode()
    with urllib.request.urlopen(urllib.request.Request(f"https://api.telegram.org/bot{token}/sendMessage", data=dados),
                                timeout=15) as r:
        ok = json.loads(r.read().decode()).get("ok")
    print("enviado" if ok else "erro:resposta")
    sys.exit(0 if ok else 5)
except Exception as exc:  # noqa: BLE001  (só o tipo: mensagens de erro podem conter a URL com o token)
    print(f"erro:{type(exc).__name__}")
    sys.exit(5)
