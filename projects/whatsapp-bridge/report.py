"""Standalone operational report. No recipient, content, token or consent record exposed."""
from html import escape
from pathlib import Path


def render_report(store, destination):
    data = store.overview()
    counts = data["counts"]
    labels = {"queued": "Na fila", "accepted": "Aceitas pela API", "sent": "Enviadas",
              "delivered": "Entregues", "read": "Lidas", "retry": "Aguardando nova tentativa",
              "uncertain": "Conferência necessária", "failed": "Falhas"}
    cards = "".join(f'<article><span>{label}</span><strong>{counts.get(state, 0)}</strong></article>'
                    for state, label in labels.items())
    rows = "".join(f'<tr><td><code>{escape(t["id"][:8])}</code></td><td>{labels.get(t["state"], escape(t["state"]))}</td>'
                   f'<td>{t["attempts"]}</td><td>{escape(t["error"] or "—")}</td></tr>' for t in data["tasks"])
    mode = "Demonstração local · dados sintéticos" if data["mode"] == "demo" else "Ambiente live · relatório local privado"
    html = '''<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Ponte · Operação WhatsApp</title><style>
:root{font-family:system-ui,sans-serif;color:#18342e;background:#f4f6f3}body{margin:0}main{max-width:1080px;margin:auto;padding:48px 24px}
header{border-bottom:1px solid #cbd7d0;padding-bottom:28px}small{letter-spacing:.12em;font-weight:700;color:#42665a}h1{font-size:42px;margin:14px 0}
p{line-height:1.6;max-width:78ch}aside{background:#e3eee5;border-left:4px solid #27705a;padding:16px;margin:24px 0}.cards{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}
article{background:white;border:1px solid #d5ded8;border-radius:12px;padding:20px}article span{display:block;font-size:14px;min-height:40px}strong{font-size:36px}
section{margin-top:32px}.table{overflow-x:auto}table{width:100%;border-collapse:collapse;background:white}th,td{text-align:left;padding:14px;border-bottom:1px solid #dce4de}
th{font-size:13px;color:#436257}code{font-size:13px}footer{margin-top:28px;color:#536a61;font-size:13px}@media(max-width:650px){main{padding:28px 16px}.cards{grid-template-columns:repeat(2,1fr)}h1{font-size:30px}}
</style><main><header><small>PONTE / IMPLANTAÇÃO E INTEGRAÇÃO</small><h1>Da solicitação à entrega.</h1>
<p>Uma visão da operação de mensagens: filas, confirmações e exceções que precisam de acompanhamento.</p></header>'''
    html += f'<aside>{mode}. Esta página é uma fotografia do banco; gere novamente para atualizar.</aside><div class="cards">{cards}</div>'
    html += f'<section><h2>Rastreabilidade</h2><p>{data["events"]} eventos únicos persistidos · {data["inbound"]} mensagens recebidas registradas. Conteúdo e números não aparecem no relatório.</p>'
    html += f'<div class="table"><table><thead><tr><th>Operação</th><th>Estado atual</th><th>Tentativas</th><th>Diagnóstico</th></tr></thead><tbody>{rows}</tbody></table></div></section>'
    html += '<section><h2>O que conferir primeiro</h2><p><b>Conferência necessária:</b> a resposta pode ter se perdido após o envio. Aguarde o webhook e investigue antes de reenviar. <b>Falhas:</b> corrija a causa. Uma resposta de aceite da API ainda não comprova entrega ao aparelho.</p></section><footer>Case demonstrativo de integração com WhatsApp Cloud API. Não comprova operação em produção ou validação remota.</footer></main></html>'
    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html, encoding="utf-8")
    return path
