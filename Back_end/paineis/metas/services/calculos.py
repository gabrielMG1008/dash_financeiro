# ═══════════════════════════════════════════
#  METAS — Cálculos
# ═══════════════════════════════════════════
from Back_end.paineis.metas.models import Objetivo
from Back_end.paineis.metas.repository import listar


def progresso_objetivo(objetivo: Objetivo, saldo_atual: float) -> dict:
    if objetivo.concluido:
        return {
            **objetivo.to_dict(),
            "progresso_pct": 100.0,
            "falta":         0.0,
        }

    if objetivo.custo > 0:
        pct = (saldo_atual / objetivo.custo) * 100
        pct = max(0.0, min(pct, 100.0))  # ← trava entre 0% e 100%
    else:
        pct = 0.0

    falta = round(max(objetivo.custo - saldo_atual, 0), 2)

    return {
        **objetivo.to_dict(),
        "progresso_pct": round(pct, 1),
        "falta":         falta,
    }

def resumo_metas(saldo_atual: float) -> dict:
    objetivos  = listar()
    ativos     = [o for o in objetivos if not o.concluido]
    concluidos = [o for o in objetivos if o.concluido]

    lista_progresso = [progresso_objetivo(o, saldo_atual) for o in ativos]

    # Global = total investido (saldo) / total necessário (soma dos custos)
    custo_total = sum(o.custo for o in ativos)
    if custo_total > 0:
        global_pct = (saldo_atual / custo_total) * 100
        global_pct = max(0.0, min(round(global_pct, 1), 100.0))
    else:
        global_pct = 0.0

    paineis = {}
    for p in lista_progresso:
        painel = p["painel"]
        if painel not in paineis:
            paineis[painel] = {"custo": 0, "count": 0}
        paineis[painel]["custo"] += p["custo"]

    # Progresso por painel = mesmo saldo / soma dos custos daquele painel
    progresso_por_painel = {
        painel: max(0.0, min(round((saldo_atual / dados["custo"]) * 100, 1), 100.0)) if dados["custo"] > 0 else 0.0
        for painel, dados in paineis.items()
    }

    em_foco = next((p for p in lista_progresso if p["em_foco"]), None)

    return {
        "global_pct":           global_pct,
        "progresso_por_painel": progresso_por_painel,
        "em_foco":              em_foco,
        "objetivos":            lista_progresso,
        "concluidos":           [o.to_dict() for o in concluidos],
    }