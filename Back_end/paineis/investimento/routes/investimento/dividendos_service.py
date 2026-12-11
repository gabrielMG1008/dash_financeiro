# ═══════════════════════════════════════════
#  DIVIDENDOS SERVICE
#  Proventos recebidos, lidos do extrato oficial
#  da B3 (planilha "Proventos Recebidos").
#  Não há mais estimativa nem cruzamento com o
#  extrato do banco: o valor e a data são reais.
# ═══════════════════════════════════════════
from Back_end.data.proventos_service import proventos_registros


def atribuir_dividendos(df=None) -> list:
    """
    Lista todos os proventos recebidos (mais recentes primeiro).
    O parâmetro df é ignorado; fica apenas para manter a assinatura antiga.

    data_credito = data de pagamento informada pela B3
    (mantido com esse nome porque o front já usa).
    """
    return [
        {
            "ticker":         r["ticker"],
            "tipo_evento":    r["tipo_evento"],
            "data_pagamento": r["data_pagamento"],
            "data_credito":   r["data_pagamento"],
            "cotas":          r["quantidade"],
            "div_por_cota":   r["div_por_cota"],
            "valor_recebido": r["valor_liquido"],
        }
        for r in proventos_registros()
    ]


def resumo_dividendos_por_ticker(df=None) -> list:
    """Total de proventos recebidos agrupado por ativo."""
    resumo = {}
    for d in atribuir_dividendos():
        t = d["ticker"]
        if t not in resumo:
            resumo[t] = {"ticker": t, "total_recebido": 0.0, "n_pagamentos": 0}
        resumo[t]["total_recebido"] += d["valor_recebido"]
        resumo[t]["n_pagamentos"]   += 1

    for item in resumo.values():
        item["total_recebido"] = round(item["total_recebido"], 2)

    return sorted(resumo.values(), key=lambda x: x["total_recebido"], reverse=True)
