# ═══════════════════════════════════════════
#  DESEMPENHO — TWR e XIRR por ativo
#  (ambos consideram os proventos recebidos,
#   lidos do extrato oficial da B3)
#
#  XIRR (Extended Internal Rate of Return):
#  rentabilidade efetiva da sua carteira. Considera
#  a data exata de cada aporte, cada provento
#  recebido e o patrimônio atual.
#
#  TWR (Time-Weighted Return): desempenho do
#  investimento independente de quanto ou quando
#  você aportou. Inclui os proventos como parte
#  do retorno (retorno total), sem reinvesti-los.
# ═══════════════════════════════════════════
import math

import pandas as pd
import yfinance as yf

from Back_end.data.pdf_notas import ler_pasta_notas
from Back_end.data.proventos_service import ler_proventos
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

    if not math.isfinite(taxa) or abs(npv(taxa)) > 1e-2 * max(abs(v) for _, v in fluxos):
        return None   # não convergiu: melhor "—" do que um número absurdo / NaN no JSON
    return round(taxa * 100, 2)


def _proventos_do_periodo(transacoes: pd.DataFrame, proventos: pd.DataFrame | None) -> pd.DataFrame:
    """
    Proventos do ativo a partir da primeira operação registrada nas notas.
    Proventos anteriores a isso não têm compra correspondente e distorceriam o cálculo.
    """
    if proventos is None or proventos.empty or transacoes.empty:
        return pd.DataFrame(columns=["data", "valor_liquido"])
    primeira = transacoes["data"].min()
    return proventos[proventos["data"] >= primeira]


def calcular_xirr_ativo(transacoes: pd.DataFrame, valor_atual: float,
                        proventos: pd.DataFrame | None = None) -> float | None:
    """
    Monta os fluxos de caixa de um ativo (compras negativas, vendas e
    proventos recebidos positivos, + valor atual como se vendesse hoje)
    e calcula o XIRR anualizado.
    """
    if transacoes.empty:
        return None

    fluxos = []
    for _, row in transacoes.iterrows():
        sinal = -1 if row['operacao'] == 'COMPRA' else 1
        fluxos.append((row['data'].date(), sinal * row['valor_total']))

    # Proventos recebidos entram como dinheiro que voltou para o bolso
    for _, row in _proventos_do_periodo(transacoes, proventos).iterrows():
        fluxos.append((row['data'].date(), float(row['valor_liquido'])))

    # Fluxo final: valor atual de mercado, como se vendesse tudo hoje
    fluxos.append((pd.Timestamp.today().date(), valor_atual))

    try:
        return _xirr(fluxos)
    except (OverflowError, ZeroDivisionError):
        return None


# ── TWR ──────────────────────────────────────────────────

def calcular_twr_ativo(ticker: str, transacoes: pd.DataFrame, preco_atual: float,
                       proventos: pd.DataFrame | None = None) -> dict | None:
    """
    Calcula o TWR (total e anualizado) de um ativo, usando o histórico
    diário de preços do yfinance para neutralizar o efeito do momento
    de cada aporte.

    Os proventos recebidos entram como parte do retorno de cada
    sub-período: retorno = (valor final + proventos) / valor inicial - 1.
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

    # Agrupa por dia: variação de cotas e proventos recebidos na data.
    # (vários eventos no mesmo dia viram um só, evitando sub-períodos de 0 dias)
    por_data = {}
    for _, row in transacoes.iterrows():
        dia   = pd.Timestamp(row['data']).normalize()
        delta = row['quantidade'] if row['operacao'] == 'COMPRA' else -row['quantidade']
        por_data.setdefault(dia, {"delta": 0.0, "renda": 0.0})["delta"] += delta
    for _, row in _proventos_do_periodo(transacoes, proventos).iterrows():
        dia = pd.Timestamp(row['data']).normalize()
        por_data.setdefault(dia, {"delta": 0.0, "renda": 0.0})["renda"] += float(row['valor_liquido'])

    datas = sorted(por_data)

    quantidade     = 0.0
    sub_retornos   = []
    data_anterior  = None

    for dia in datas:
        evento = por_data[dia]

        if data_anterior is not None and quantidade != 0:
            preco_inicio = precos.asof(data_anterior)
            preco_fim    = precos.asof(dia - pd.Timedelta(days=1))

            if pd.notna(preco_inicio) and pd.notna(preco_fim) and preco_inicio > 0:
                v_inicio = quantidade * preco_inicio
                v_fim    = quantidade * preco_fim + evento["renda"]
                sub_retornos.append(v_fim / v_inicio - 1)

        quantidade   += evento["delta"]
        data_anterior = dia

    # Último sub-período: do último evento até hoje
    if data_anterior is not None and quantidade != 0:
        preco_inicio = precos.asof(data_anterior)
        if pd.notna(preco_inicio) and preco_inicio > 0:
            v_inicio = quantidade * preco_inicio
            v_fim    = quantidade * preco_atual
            sub_retornos.append(v_fim / v_inicio - 1)

    if not sub_retornos:
        return None

    twr_total = 1.0
    for r in sub_retornos:
        twr_total *= (1 + r)
    twr_total -= 1

    dias_totais = (pd.Timestamp.today() - datas[0]).days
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

    todos_proventos = ler_proventos()   # extrato oficial da B3

    resultado = []

    for ticker in cotas.keys():
        transacoes_ativo = todas_transacoes[todas_transacoes['ticker'] == ticker]
        if transacoes_ativo.empty:
            continue

        try:
            preco_atual = yf.Ticker(f"{ticker}.SA").fast_info.last_price
        except Exception:
            preco_atual = 0.0
        if not preco_atual or preco_atual != preco_atual:   # None / NaN
            # Sem cotação não dá para calcular nada honesto para este ativo
            resultado.append({"ticker": ticker, "xirr_pct": None,
                              "twr_pct": None, "twr_anualizado_pct": None})
            continue

        cotas_atuais = cotas[ticker].get('cotas_atuais') or 0
        valor_atual  = round(cotas_atuais * preco_atual, 2) if preco_atual else 0.0

        proventos_ativo = todos_proventos[todos_proventos['ticker'] == ticker]

        xirr_pct = calcular_xirr_ativo(transacoes_ativo, valor_atual, proventos_ativo)
        twr      = calcular_twr_ativo(ticker, transacoes_ativo, preco_atual, proventos_ativo)

        resultado.append({
            "ticker":             ticker,
            "xirr_pct":           xirr_pct,
            "twr_pct":            twr["twr_pct"] if twr else None,
            "twr_anualizado_pct": twr["twr_anualizado_pct"] if twr else None,
        })

    return resultado