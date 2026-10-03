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

def patrimonio_total(df):
    """Soma total aportada em investimentos (valor absoluto das compras)."""
    inv = _df_investimentos(df)
    return float(inv["gastos"].sum())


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
    """Total de dividendos identificados via cruzamento yfinance."""
    divs = atribuir_dividendos(df)
    return float(sum(d['valor_recebido'] for d in divs if d['ticker'] != '?'))


def dividendos_mes(df, mes_ref):
    """Dividendos identificados no mês."""
    mes_str = str(mes_ref)[:7]  # YYYY-MM
    divs = atribuir_dividendos(df)
    return float(sum(
        d['valor_recebido']
        for d in divs
        if d['ticker'] != '?' and d['data_credito'] and d['data_credito'][:7] == mes_str
    ))


def historico_dividendos(df):
    """Dividendos mensais identificados."""
    divs = atribuir_dividendos(df)
    identificados = [d for d in divs if d['ticker'] != '?']

    por_mes = {}
    for d in identificados:
        mes = d['data_credito'][:7]
        por_mes[mes] = por_mes.get(mes, 0) + d['valor_recebido']

    return [
        {"mes_ref": mes, "dividendos": round(val, 2)}
        for mes, val in sorted(por_mes.items())
    ]



# ── RENTABILIDADE ────────────────────────────────────────

def rentabilidade(df):
    """Rentabilidade: dividendos identificados / patrimônio investido."""
    pat  = patrimonio_total(df)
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