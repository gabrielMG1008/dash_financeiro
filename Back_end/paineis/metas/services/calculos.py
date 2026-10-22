# ═══════════════════════════════════════════
#  METAS — Cálculos
#  Moedas (BRL/USD/EUR) + peso efetivo (peso base
#  + bônus diário conforme o prazo se aproxima).
# ═══════════════════════════════════════════
from Back_end.paineis.metas.models import Objetivo
from Back_end.paineis.metas.repository import listar
from Back_end.data.cambio_service import converter_de_brl


def progresso_objetivo(objetivo: Objetivo, saldo_atual_brl: float) -> dict:
    extras = {
        "peso_efetivo":   objetivo.peso_efetivo(),
        "dias_restantes": objetivo.dias_restantes(),
        "sem_valor":      not objetivo.tem_valor,
    }

    if objetivo.concluido:
        return {
            **objetivo.to_dict(),
            **extras,
            "progresso_pct": 100.0,
            "falta":         0.0,
        }

    # Sem valor: não há porcentagem — fica 0% até ser concluído (100%)
    if not objetivo.tem_valor:
        return {
            **objetivo.to_dict(),
            **extras,
            "progresso_pct": 0.0,
            "falta":         None,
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
        **extras,
        "progresso_pct": round(pct, 1),
        "falta":         falta,
    }


def resumo_metas(saldo_atual_brl: float) -> dict:
    objetivos  = listar()
    concluidos = [o for o in objetivos if o.concluido]

    # Considera todos (concluídos = 100%); o global é ponderado pelo peso EFETIVO
    todos_progresso = [progresso_objetivo(o, saldo_atual_brl) for o in objetivos]

    peso_total = sum(p["peso_efetivo"] for p in todos_progresso)
    if peso_total > 0:
        global_pct = sum(p["progresso_pct"] * p["peso_efetivo"] for p in todos_progresso) / peso_total
        global_pct = round(global_pct, 1)
    else:
        global_pct = 0.0

    paineis = {}
    for p in todos_progresso:
        painel = p["painel"]
        if painel not in paineis:
            paineis[painel] = {"soma_ponderada": 0.0, "peso_total": 0.0}
        paineis[painel]["soma_ponderada"] += p["progresso_pct"] * p["peso_efetivo"]
        paineis[painel]["peso_total"]     += p["peso_efetivo"]

    progresso_por_painel = {
        painel: round(dados["soma_ponderada"] / dados["peso_total"], 1) if dados["peso_total"] > 0 else 0.0
        for painel, dados in paineis.items()
    }

    lista_ativos = [p for p in todos_progresso if not p["concluido"]]
    em_foco      = next((p for p in lista_ativos if p["em_foco"]), None)

    return {
        "global_pct":           global_pct,
        "progresso_por_painel": progresso_por_painel,
        "em_foco":              em_foco,
        "objetivos":            lista_ativos,
        "concluidos":           [o.to_dict() for o in concluidos],
    }