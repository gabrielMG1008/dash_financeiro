# ═══════════════════════════════════════════
#  INVESTIMENTOS — Cálculos
# ═══════════════════════════════════════════
import pandas as pd
# ── DIVIDENDOS / RENDIMENTOS ─────────────────────────────
from Back_end.data.tesouro_service import resumo_atual as _resumo_tesouro
from Back_end.paineis.investimento.routes.investimento.dividendos_service import (
    atribuir_dividendos,
    resumo_dividendos_por_ticker
)
from Back_end.data.custodia_service import extrato_mais_recente

CATEGORIAS_INVESTIMENTO = {"FII", "Ações", "Tesouro Direto"}


def _df_investimentos(df):
    """Filtra apenas transações de investimento."""
    return df[df["categoria"].isin(CATEGORIAS_INVESTIMENTO)].copy()


def _df_rendimentos(df):
    """Filtra apenas rendimentos/dividendos recebidos."""
    return df[(df["categoria"] == "Rendimento") & (df["Valor"] > 0)].copy()


# ── PATRIMÔNIO ───────────────────────────────────────────

def total_aportado_extrato(df):
    """
    Soma das saídas do extrato bancário classificadas como investimento
    (FII / Ações / Tesouro em categorias.py). Depende das palavras-chave:
    um ativo novo que não bate com nenhuma regra fica de fora.
    Usado só como reserva, quando não há notas nem extrato de custódia.
    """
    inv = _df_investimentos(df)
    return float(inv["gastos"].sum())


def _bolsa_e_outros():
    """
    Lê as duas fontes oficiais:
    - cotas atuais e preço médio por ativo (notas de negociação)
    - saldo dos demais tipos — Renda Fixa, Tesouro, RDB… (extrato de custódia)
    """
    from Back_end.paineis.investimento.routes.investimento.carteira_service import cotas_por_ativo

    cotas   = cotas_por_ativo()
    extrato = extrato_mais_recente()
    outros  = 0.0
    if extrato:
        for item in extrato["resumo"]:
            eh_bolsa = "bolsa" in item["tipo"].lower()
            # A bolsa vem das notas (mais atual); do extrato só se não houver notas
            if not eh_bolsa or not cotas:
                outros += item["saldo_liquido"]
    return cotas, outros


def patrimonio_aplicado(df):
    """
    Quanto você PAGOU pelo que tem hoje: cotas atuais x preço médio
    + demais investimentos do extrato de custódia.
    """
    cotas, outros = _bolsa_e_outros()
    bolsa = sum(
        float(c.get("cotas_atuais") or 0) * float(c.get("preco_medio") or 0)
        for c in cotas.values()
    )
    total = bolsa + outros
    if total <= 0:   # nenhuma fonte oficial disponível
        return total_aportado_extrato(df)
    return round(float(total), 2)


def patrimonio_total(df):
    """
    Quanto seus investimentos VALEM hoje (mesmo conceito da B3 e do Nubank):
    cotas atuais x preço atual (yfinance) + demais investimentos do
    extrato de custódia. Se a cotação de um ativo falhar, usa o preço médio.
    """
    from Back_end.paineis.investimento.routes.investimento.yfinance_service import preco_atual

    cotas, outros = _bolsa_e_outros()
    bolsa = 0.0
    for ticker, c in cotas.items():
        qtd = float(c.get("cotas_atuais") or 0)
        try:
            preco = preco_atual(ticker)["preco"]
        except Exception:
            preco = float(c.get("preco_medio") or 0)
        bolsa += qtd * preco

    total = bolsa + outros
    if total <= 0:
        return total_aportado_extrato(df)
    return round(float(total), 2)


def patrimonio_por_tipo(df=None):
    """
    Distribuição do patrimônio por tipo de investimento,
    lida exclusivamente do Extrato de Custódia (fonte oficial).
    Retorna lista vazia se nenhum extrato foi carregado ainda.
    """
    extrato = extrato_mais_recente()
    if not extrato:
        return []
 
    return [
        {"categoria": item["tipo"], "total": round(item["saldo_liquido"], 2)}
        for item in extrato["resumo"]
    ]


# ── APORTES ──────────────────────────────────────────────

def aportes_mes(df, mes_ref):
    """Total aportado no mês."""
    inv = _df_investimentos(df)
    return float(inv[inv["mes_ref"] == mes_ref]["gastos"].sum())


def historico_aportes(df):
    """Aportes mensais agrupados por mês e categoria."""
    inv = _df_investimentos(df)
    resultado = (
        inv.groupby(["mes_ref", "categoria"])["gastos"]
        .sum()
        .reset_index()
    )
    resultado["mes_ref"] = resultado["mes_ref"].astype(str)
    resultado["gastos"]  = resultado["gastos"].astype(float)
    return resultado.to_dict(orient="records")


def historico_aportes_mensal(df):
    """Total de aportes por mês (todas as categorias somadas)."""
    inv = _df_investimentos(df)
    resultado = (
        inv.groupby("mes_ref")["gastos"]
        .sum()
        .reset_index()
    )
    resultado["mes_ref"] = resultado["mes_ref"].astype(str)
    resultado["gastos"]  = resultado["gastos"].astype(float)
    return resultado.to_dict(orient="records")


# ── DIVIDENDOS / RENDIMENTOS ─────────────────────────────

def dividendos_total(df):
    """Total de proventos recebidos (extrato oficial da B3)."""
    return float(sum(d['valor_recebido'] for d in atribuir_dividendos()))


def dividendos_mes(df, mes_ref):
    """Proventos recebidos no mês (pela data de pagamento da B3)."""
    mes_str = str(mes_ref)[:7]  # YYYY-MM
    return float(sum(
        d['valor_recebido']
        for d in atribuir_dividendos()
        if d['data_credito'][:7] == mes_str
    ))


def historico_dividendos(df):
    """Proventos recebidos por mês (extrato oficial da B3)."""
    por_mes = {}
    for d in atribuir_dividendos():
        mes = d['data_credito'][:7]
        por_mes[mes] = por_mes.get(mes, 0) + d['valor_recebido']

    return [
        {"mes_ref": mes, "dividendos": round(val, 2)}
        for mes, val in sorted(por_mes.items())
    ]



# ── RENTABILIDADE ────────────────────────────────────────

def rentabilidade(df):
    """Rentabilidade: proventos recebidos / valor aplicado."""
    pat  = patrimonio_aplicado(df)
    divs = dividendos_total(df)
    if pat == 0:
        return 0.0
    return float(divs / pat)


def aporte_medio_mensal(df):
    """Média de aportes por mês."""
    hist = historico_aportes_mensal(df)
    if not hist:
        return 0.0
    total = sum(h["gastos"] for h in hist)
    return float(total / len(hist))