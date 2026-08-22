# ═══════════════════════════════════════════
#  METAS — Cálculos
#  Agora com suporte a múltiplas moedas
#  (BRL, USD, EUR) usando cotação real via yfinance.
# ═══════════════════════════════════════════
from Back_end.paineis.metas.models import Objetivo
from Back_end.paineis.metas.repository import listar
from Back_end.data.cambio_service import converter_de_brl, converter_para_brl


def progresso_objetivo(objetivo: Objetivo, saldo_atual_brl: float) -> dict:
    if objetivo.concluido:
        return {
            **objetivo.to_dict(),
            "progresso_pct": 100.0,
            "falta":         0.0,
        }

    saldo_na_moeda = converter_de_brl(saldo_atual_brl, objetivo.moeda)

    if objetivo.custo > 0:
        pct = (saldo_na_moeda / objetivo.custo) * 100
        pct = max(0.0, min(pct, 100.0))
    else:
        pct = 0.0

    falta = round(max(objetivo.custo - saldo_na_moeda, 0), 2)

    return {
        **objetivo.to_dict(),
        "progresso_pct": round(pct, 1),
        "falta":         falta,
    }


def resumo_metas(saldo_atual_brl: float) -> dict:
    objetivos  = listar()
    ativos     = [o for o in objetivos if not o.concluido]
    concluidos = [o for o in objetivos if o.concluido]

    # Progresso considera TODOS (ativos + concluídos), pois concluídos = 100%
    todos_progresso = [progresso_objetivo(o, saldo_atual_brl) for o in objetivos]

    # Global ponderado por peso — não mais pelo valor monetário
    peso_total = sum(p["peso"] for p in todos_progresso)
    if peso_total > 0:
        global_pct = sum(p["progresso_pct"] * p["peso"] for p in todos_progresso) / peso_total
        global_pct = round(global_pct, 1)
    else:
        global_pct = 0.0

    # Progresso por painel, também ponderado por peso
    paineis = {}
    for p in todos_progresso:
        painel = p["painel"]
        if painel not in paineis:
            paineis[painel] = {"soma_ponderada": 0.0, "peso_total": 0}
        paineis[painel]["soma_ponderada"] += p["progresso_pct"] * p["peso"]
        paineis[painel]["peso_total"]     += p["peso"]

    progresso_por_painel = {
        painel: round(dados["soma_ponderada"] / dados["peso_total"], 1) if dados["peso_total"] > 0 else 0.0
        for painel, dados in paineis.items()
    }

    lista_progresso_ativos = [p for p in todos_progresso if not p["concluido"]]
    em_foco = next((p for p in lista_progresso_ativos if p["em_foco"]), None)

    return {
        "global_pct":           global_pct,
        "progresso_por_painel": progresso_por_painel,
        "em_foco":              em_foco,
        "objetivos":            lista_progresso_ativos,
        "concluidos":           [o.to_dict() for o in concluidos],
    }