# ═══════════════════════════════════════════
#  DESEMPENHO — TWR e XIRR por ativo
#
#  TWR (Time-Weighted Return): desempenho puro
#  do investimento, neutralizando o efeito do
#  momento dos aportes. Bom para comparar a
#  qualidade do ativo em si.
#
#  XIRR (Extended Internal Rate of Return):
#  retorno anualizado real do seu dinheiro,
#  considerando a data exata de cada aporte.
#  Bom para saber se valeu a pena pra você.
# ═══════════════════════════════════════════
import pandas as pd
import yfinance as yf

from Back_end.data.pdf_notas import ler_pasta_notas
from Back_end.paineis.investimento.routes.investimento.carteira_service import cotas_por_ativo


# ── XIRR ─────────────────────────────────────────────────

def _xirr(fluxos: list[tuple]) -> float | None:
    """
    Calcula o XIRR (taxa anualizada) de uma série de fluxos de caixa.
    fluxos: lista de (data, valor) — valor negativo = saída (compra),
    valor positivo = entrada (venda ou valor atual de mercado).
    Resolve via Newton-Raphson.
    """
    if len(fluxos) < 2:
        return None

    fluxos = sorted(fluxos, key=lambda x: x[0])
    d0 = fluxos[0][0]

    def npv(taxa: float) -> float:
        total = 0.0
        for data, valor in fluxos:
            t = (data - d0).days / 365.0
            total += valor / ((1 + taxa) ** t)
        return total

    taxa = 0.1  # chute inicial: 10% ao ano
    for _ in range(100):
        f  = npv(taxa)
        h  = 1e-6
        f2 = npv(taxa + h)
        derivada = (f2 - f) / h
        if derivada == 0:
            return None
        nova_taxa = taxa - f / derivada
        if abs(nova_taxa - taxa) < 1e-6:
            taxa = nova_taxa
            break
        taxa = nova_taxa
        if taxa <= -0.9999:
            taxa = -0.9999

    return round(taxa * 100, 2)


def calcular_xirr_ativo(transacoes: pd.DataFrame, valor_atual: float) -> float | None:
    """
    Monta os fluxos de caixa de um ativo (compras negativas,
    vendas positivas, + valor atual como se vendesse hoje)
    e calcula o XIRR anualizado.
    """
    if transacoes.empty:
        return None

    fluxos = []
    for _, row in transacoes.iterrows():
        sinal = -1 if row['operacao'] == 'COMPRA' else 1
        fluxos.append((row['data'].date(), sinal * row['valor_total']))

    # Fluxo final: valor atual de mercado, como se vendesse tudo hoje
    fluxos.append((pd.Timestamp.today().date(), valor_atual))

    return _xirr(fluxos)


# ── TWR ──────────────────────────────────────────────────

def calcular_twr_ativo(ticker: str, transacoes: pd.DataFrame, preco_atual: float) -> dict | None:
    """
    Calcula o TWR (total e anualizado) de um ativo, usando
    o histórico diário de preços do yfinance para neutralizar
    o efeito do momento de cada aporte.
    """
    if transacoes.empty or preco_atual <= 0:
        return None

    try:
        t      = yf.Ticker(f"{ticker}.SA")
        inicio = transacoes['data'].min()
        hist   = t.history(start=inicio, end=pd.Timestamp.today() + pd.Timedelta(days=1))
        precos = hist['Close']
        precos.index = precos.index.tz_localize(None)
    except Exception:
        return None

    if precos.empty:
        return None

    eventos = transacoes.sort_values('data').to_dict('records')

    quantidade      = 0.0
    sub_retornos     = []
    data_anterior    = eventos[0]['data']

    # Aplica o primeiro evento (abre a posição)
    delta = eventos[0]['quantidade'] if eventos[0]['operacao'] == 'COMPRA' else -eventos[0]['quantidade']
    quantidade += delta

    for i in range(1, len(eventos)):
        data_atual = eventos[i]['data']

        preco_inicio = precos.asof(data_anterior)
        preco_fim    = precos.asof(data_atual - pd.Timedelta(days=1))

        if pd.notna(preco_inicio) and pd.notna(preco_fim) and quantidade != 0 and preco_inicio > 0:
            v_inicio = quantidade * preco_inicio
            v_fim    = quantidade * preco_fim
            sub_retornos.append(v_fim / v_inicio - 1)

        delta = eventos[i]['quantidade'] if eventos[i]['operacao'] == 'COMPRA' else -eventos[i]['quantidade']
        quantidade += delta
        data_anterior = data_atual

    # Último sub-período: do último evento até hoje
    preco_inicio = precos.asof(data_anterior)
    if pd.notna(preco_inicio) and quantidade != 0 and preco_inicio > 0:
        v_inicio = quantidade * preco_inicio
        v_fim    = quantidade * preco_atual
        sub_retornos.append(v_fim / v_inicio - 1)

    if not sub_retornos:
        return None

    twr_total = 1.0
    for r in sub_retornos:
        twr_total *= (1 + r)
    twr_total -= 1

    dias_totais = (pd.Timestamp.today() - pd.Timestamp(eventos[0]['data'])).days
    twr_anualizado = (1 + twr_total) ** (365 / dias_totais) - 1 if dias_totais > 0 else twr_total

    return {
        "twr_pct":            round(twr_total * 100, 2),
        "twr_anualizado_pct": round(twr_anualizado * 100, 2),
    }


# ── Combinação geral ─────────────────────────────────────

def desempenho_por_ativo() -> list[dict]:
    """
    Retorna TWR e XIRR para cada ativo atualmente na carteira.
    """
    cotas = cotas_por_ativo()
    if not cotas:
        return []

    todas_transacoes = ler_pasta_notas(r"F:\\Extratos\\data_NU_Invest")
    if todas_transacoes.empty:
        return []

    resultado = []

    for ticker in cotas.keys():
        transacoes_ativo = todas_transacoes[todas_transacoes['ticker'] == ticker]
        if transacoes_ativo.empty:
            continue

        try:
            preco_atual = yf.Ticker(f"{ticker}.SA").fast_info.last_price
        except Exception:
            preco_atual = 0.0

        cotas_atuais = cotas[ticker].get('cotas_atuais') or 0
        valor_atual  = round(cotas_atuais * preco_atual, 2) if preco_atual else 0.0

        xirr_pct = calcular_xirr_ativo(transacoes_ativo, valor_atual)
        twr      = calcular_twr_ativo(ticker, transacoes_ativo, preco_atual)

        resultado.append({
            "ticker":             ticker,
            "xirr_pct":           xirr_pct,
            "twr_pct":            twr["twr_pct"] if twr else None,
            "twr_anualizado_pct": twr["twr_anualizado_pct"] if twr else None,
        })

    return resultado