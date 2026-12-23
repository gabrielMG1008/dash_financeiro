# ═══════════════════════════════════════════
#  COMPARATIVO — sua carteira x CDI, IPCA e Ibovespa
#
#  Pergunta que responde: "se eu tivesse colocado o
#  MESMO dinheiro, nas MESMAS datas, no CDI (ou no
#  IPCA, ou no Ibovespa), quanto teria hoje?"
#
#  - cada compra da nota de negociação "compra" o índice naquela data
#  - cada venda "resgata" o mesmo valor do índice naquela data
#  - a carteira conta o valor de hoje + os proventos recebidos
#    (o índice já acumula o próprio rendimento)
#
#  Só a bolsa entra: o extrato de custódia não traz as datas
#  das aplicações em renda fixa e Tesouro.
#  Tudo é calculado aqui no computador.
# ═══════════════════════════════════════════
from datetime import date

from Back_end.data.indices_service import Indice, indices_desde
from Back_end.data.pdf_notas import ler_pasta_notas
from Back_end.data.proventos_service import ler_proventos
from Back_end.paineis.investimento.routes.investimento.carteira_service import cotas_por_ativo, PATH_NOTAS
from Back_end.paineis.investimento.routes.investimento.desempenho_service import _xirr
from Back_end.paineis.investimento.routes.investimento.yfinance_service import preco_atual


def _valor_bolsa_hoje(cotas: dict) -> tuple[float, list[str]]:
    total, sem_cotacao = 0.0, []
    for ticker, c in cotas.items():
        qtd = float(c.get("cotas_atuais") or 0)
        if qtd <= 0:
            continue
        try:
            preco = preco_atual(ticker)["preco"]
        except Exception:
            preco = float(c.get("preco_medio") or 0)
            sem_cotacao.append(ticker)
        total += qtd * preco
    return total, sem_cotacao


def _xirr_pct(fluxos) -> float | None:
    try:
        return _xirr(fluxos)
    except (OverflowError, ZeroDivisionError):
        return None


def comparar_carteira() -> dict:
    cotas = cotas_por_ativo()
    notas = ler_pasta_notas(PATH_NOTAS)
    if not cotas or notas.empty:
        raise RuntimeError("sem notas de negociação para comparar")

    hoje = date.today()
    notas = notas.sort_values("data")
    inicio = notas["data"].iloc[0].date()

    proventos = ler_proventos()
    total_proventos = float(proventos["valor_liquido"].sum()) if not proventos.empty else 0.0

    valor_hoje, sem_cotacao = _valor_bolsa_hoje(cotas)

    # Fluxos da carteira (para o XIRR): compra = saída, venda/provento = entrada
    fluxos = []
    for _, n in notas.iterrows():
        sinal = -1 if n["operacao"] == "COMPRA" else 1
        fluxos.append((n["data"].date(), sinal * float(n["valor_total"])))
    if not proventos.empty:
        for _, p in proventos.iterrows():
            fluxos.append((p["data"].date(), float(p["valor_liquido"])))
    fluxos_carteira = fluxos + [(hoje, valor_hoje)]

    total_comprado = float(notas.loc[notas["operacao"] == "COMPRA", "valor_total"].sum())
    total_vendido  = float(notas.loc[notas["operacao"] == "VENDA", "valor_total"].sum())
    aplicado_liquido = total_comprado - total_vendido

    carteira_final = valor_hoje + total_proventos   # vendas saíram dos dois lados igualmente
    resultado = {
        "inicio":            inicio.isoformat(),
        "aplicado_liquido":  round(aplicado_liquido, 2),
        "carteira": {
            "nome":          "Sua carteira (bolsa)",
            "valor_final":   round(carteira_final, 2),
            "valor_hoje":    round(valor_hoje, 2),
            "proventos":     round(total_proventos, 2),
            "ganho":         round(carteira_final - aplicado_liquido, 2),
            "xirr_pct":      _xirr_pct(fluxos_carteira),
        },
        "indices": [],
        "sem_cotacao": sem_cotacao,
        "observacao": ("Só a bolsa (notas de negociação). Renda fixa e Tesouro não entram porque o "
                       "extrato de custódia não traz as datas das aplicações."),
    }

    for nome, indice in indices_desde(inicio).items():
        if not isinstance(indice, Indice):
            resultado["indices"].append({"nome": nome, "erro": indice})
            continue
        unidades = 0.0
        fluxos_ind = []
        for _, n in notas.iterrows():
            d = n["data"].date()
            valor = float(n["valor_total"])
            nivel = indice.nivel(d)
            if n["operacao"] == "COMPRA":
                unidades += valor / nivel
                fluxos_ind.append((d, -valor))
            else:
                unidades -= valor / nivel
                fluxos_ind.append((d, valor))
        final = max(unidades, 0) * indice.hoje()
        resultado["indices"].append({
            "nome":           nome,
            "valor_final":    round(final, 2),
            "ganho":          round(final - aplicado_liquido, 2),
            "diferenca":      round(carteira_final - final, 2),   # >0: sua carteira ganhou do índice
            "xirr_pct":       _xirr_pct(fluxos_ind + [(hoje, final)]),
            "atualizado_ate": indice.atualizado_ate.isoformat() if indice.atualizado_ate else None,
        })
    return resultado
