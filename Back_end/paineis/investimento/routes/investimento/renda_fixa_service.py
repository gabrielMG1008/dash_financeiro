# ═══════════════════════════════════════════
#  RENDA FIXA x CDI — pelos extratos de custódia
#
#  O extrato de custódia mensal traz o saldo de cada tipo
#  (Renda Fixa, Tesouro, RDB…), mas não as datas das
#  aplicações. Então, entre dois extratos seguidos:
#   - se o saldo cresceu num ritmo parecido com o do CDI,
#     a diferença é rendimento → dá para calcular "% do CDI";
#   - se pulou muito (aporte) ou caiu (resgate), o mês é
#     ignorado e marcado, para não distorcer a conta.
#  Usa o saldo BRUTO (antes do IR), comparável ao CDI.
#  Tudo calculado aqui no computador.
# ═══════════════════════════════════════════
from datetime import date

from Back_end.data.custodia_service import ler_pasta_custodia
from Back_end.data.indices_service import Indice, indices_desde

# crescimento acima de 2,5x o CDI do período = teve aporte no meio
LIMITE_SEM_APORTE = 2.5


def renda_fixa_vs_cdi() -> dict:
    extratos = [e for e in ler_pasta_custodia() if e.get("data")]
    if len(extratos) < 2:
        raise RuntimeError("são precisos pelo menos 2 extratos de custódia (meses diferentes)")

    datas = [date.fromisoformat(e["data"]) for e in extratos]
    cdi = indices_desde(datas[0]).get("CDI")
    if not isinstance(cdi, Indice):
        raise RuntimeError(f"CDI indisponível agora: {cdi}")

    # tipos que não são bolsa (bolsa já tem o comparativo pelas notas)
    tipos = []
    for e in extratos:
        for item in e["resumo"]:
            if "bolsa" not in item["tipo"].lower() and item["tipo"] not in tipos:
                tipos.append(item["tipo"])

    resultado = []
    for tipo in tipos:
        saldos = []
        for e, d in zip(extratos, datas):
            item = next((i for i in e["resumo"] if i["tipo"] == tipo), None)
            saldos.append((d, item["saldo_bruto"] if item else 0.0))

        meses, fator_rf, fator_cdi = [], 1.0, 1.0
        for (d1, s1), (d2, s2) in zip(saldos, saldos[1:]):
            cdi_periodo = cdi.nivel(d2) / cdi.nivel(d1) - 1
            linha = {"de": d1.isoformat(), "ate": d2.isoformat(),
                     "saldo_inicio": round(s1, 2), "saldo_fim": round(s2, 2),
                     "cdi_pct": round(cdi_periodo * 100, 2)}
            if s1 <= 0:
                linha["obs"] = "sem saldo no início"
            elif cdi_periodo <= 0:
                linha["obs"] = "sem CDI no período"
            else:
                g = s2 / s1 - 1
                linha["rendimento_pct"] = round(g * 100, 2)
                if g < 0:
                    linha["obs"] = "teve resgate (ou marcação a mercado)"
                elif g > LIMITE_SEM_APORTE * cdi_periodo:
                    linha["obs"] = "teve aporte no meio"
                else:
                    linha["pct_do_cdi"] = round(g / cdi_periodo * 100, 1)
                    fator_rf *= 1 + g
                    fator_cdi *= 1 + cdi_periodo
            meses.append(linha)

        validos = [m for m in meses if "pct_do_cdi" in m]
        resultado.append({
            "tipo":          tipo,
            "saldo_atual":   round(saldos[-1][1], 2),
            "meses":         meses,
            "meses_validos": len(validos),
            # média ponderada pelo tempo: rendimento acumulado / CDI acumulado nos meses válidos
            "pct_do_cdi":    round((fator_rf - 1) / (fator_cdi - 1) * 100, 1) if validos and fator_cdi > 1 else None,
            "aviso": ("Tesouro é marcado a mercado: o saldo sobe e desce com os juros, "
                      "então o % do CDI mês a mês oscila bastante." if "tesouro" in tipo.lower() else None),
        })
    return {"tipos": resultado, "primeiro_extrato": datas[0].isoformat(), "ultimo_extrato": datas[-1].isoformat()}
