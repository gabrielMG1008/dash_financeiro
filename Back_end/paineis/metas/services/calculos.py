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

    lista_progresso = [progresso_objetivo(o, saldo_atual_brl) for o in ativos]

    custo_total_brl = sum(
        converter_para_brl(o.custo, o.moeda) for o in ativos
    )

    if custo_total_brl > 0:
        global_pct = (saldo_atual_brl / custo_total_brl) * 100
        global_pct = max(0.0, min(round(global_pct, 1), 100.0))
    else:
        global_pct = 0.0

    paineis = {}
    for o in ativos:
        painel = o.painel
        custo_brl = converter_para_brl(o.custo, o.moeda)
        if painel not in paineis:
            paineis[painel] = 0.0
        paineis[painel] += custo_brl

    progresso_por_painel = {
        painel: max(0.0, min(round((saldo_atual_brl / custo_brl) * 100, 1), 100.0)) if custo_brl > 0 else 0.0
        for painel, custo_brl in paineis.items()
    }

    em_foco = next((p for p in lista_progresso if p["em_foco"]), None)

    return {
        "global_pct":           global_pct,
        "progresso_por_painel": progresso_por_painel,
        "em_foco":              em_foco,
        "objetivos":            lista_progresso,
        "concluidos":           [o.to_dict() for o in concluidos],
    }