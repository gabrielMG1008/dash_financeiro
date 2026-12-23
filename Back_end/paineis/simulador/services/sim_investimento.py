# ═══════════════════════════════════════════
#  SIMULADOR — "E se eu comprar X cotas de Y?"
#
#  Mostra, antes de comprar: quanto vai pagar, como fica
#  o preço médio, o peso de cada ativo e de cada tipo de
#  investimento, a renda mensal estimada, a bola de neve
#  e o saldo da conta. Nada é comprado nem salvo.
#  Tudo calculado aqui no computador.
# ═══════════════════════════════════════════
from datetime import datetime, timedelta

import yfinance as yf

from Back_end.data.dados_cache import carregar_df
from Back_end.data.proventos_service import ultimo_provento_por_ticker
from Back_end.paineis.investimento.routes.investimento.carteira_service import cotas_por_ativo
from Back_end.paineis.investimento.routes.investimento.risco_service import _segmento
from Back_end.paineis.investimento.routes.investimento.yfinance_service import preco_atual
from Back_end.paineis.pessoal.services.calculos import saldo_atual, reserva_seguranca

PATH_DADOS = r"F:\\Extratos\\data_NU_bank"
TAXA_B3 = 0.0003          # emolumentos + liquidação da B3 ≈ 0,03% (corretagem zero na NuInvest)
_div_cache: dict = {}


def _dividendo_mensal(ticker: str, ultimos: dict) -> tuple[float, str]:
    """
    Média mensal dos proventos por cota nos últimos 12 meses (Yahoo).
    Se não houver histórico, usa o último provento que você recebeu (extrato B3).
    """
    if ticker in _div_cache:
        return _div_cache[ticker]
    valor, fonte = 0.0, "sem proventos nos últimos 12 meses"
    try:
        divs = yf.Ticker(f"{ticker}.SA").dividends
        if divs is not None and not divs.empty:
            desde = datetime.now() - timedelta(days=365)
            idx = divs.index.tz_localize(None) if divs.index.tz is not None else divs.index
            soma = float(divs[idx >= desde].sum())
            if soma > 0:
                valor, fonte = soma / 12, "média dos proventos dos últimos 12 meses"
    except Exception:
        pass
    if valor == 0 and ticker in ultimos and ultimos[ticker].get("div_por_cota"):
        valor, fonte = float(ultimos[ticker]["div_por_cota"]), "último provento que você recebeu"
    _div_cache[ticker] = (valor, fonte)
    return valor, fonte


def _foto(posicoes: dict, precos: dict, divs: dict) -> dict:
    """Pesos, tipos de investimento e renda de uma carteira {ticker: cotas}."""
    valores = {t: q * precos[t] for t, q in posicoes.items() if q > 0}
    total = sum(valores.values()) or 1.0
    segs = {}
    for t, v in valores.items():
        s = _segmento(t)
        g = segs.setdefault(s["id"], {"nome": s["nome"], "valor": 0.0, "ativos": []})
        g["valor"] += v
        g["ativos"].append(t)
    segmentos = sorted(({"id": k, "nome": g["nome"], "ativos": g["ativos"],
                         "peso_pct": round(g["valor"] / total * 100, 1)} for k, g in segs.items()),
                       key=lambda g: g["peso_pct"], reverse=True)
    financeiro = sum(g["peso_pct"] for g in segmentos if g["id"] in ("cri", "banco", "seguros"))
    renda = sum(q * divs[t] for t, q in posicoes.items())
    return {
        "total":      round(sum(valores.values()), 2),
        "ativos":     sorted(({"ticker": t, "valor": round(v, 2), "peso_pct": round(v / total * 100, 1)}
                              for t, v in valores.items()), key=lambda a: a["valor"], reverse=True),
        "segmentos":  segmentos,
        "juros_credito_pct": round(financeiro, 1),
        "renda_mensal": round(renda, 2),
    }


def simular_compra_ativo(ticker: str, cotas: int, usar_saldo: bool = True) -> dict:
    ticker = ticker.strip().upper()
    if not ticker or cotas <= 0:
        raise ValueError("informe o código e a quantidade de cotas")

    try:
        preco = preco_atual(ticker)["preco"]
    except Exception:
        raise ValueError(f"não encontrei cotação para {ticker}; confira o código")

    carteira = {t: c for t, c in cotas_por_ativo().items() if (c.get("cotas_atuais") or 0) > 0}
    precos, sem_cotacao = {ticker: preco}, []
    for t, c in carteira.items():
        if t == ticker:
            continue
        try:
            precos[t] = preco_atual(t)["preco"]
        except Exception:
            precos[t] = float(c.get("preco_medio") or 0)
            sem_cotacao.append(t)

    ultimos = ultimo_provento_por_ticker()
    divs, fontes = {}, {}
    for t in set(carteira) | {ticker}:
        divs[t], fontes[t] = _dividendo_mensal(t, ultimos)

    antes  = {t: float(c["cotas_atuais"]) for t, c in carteira.items()}
    depois = dict(antes)
    depois[ticker] = depois.get(ticker, 0) + cotas

    valor = cotas * preco
    taxas = round(valor * TAXA_B3, 2)
    total_pagar = round(valor + taxas, 2)

    # Preço médio
    atual = carteira.get(ticker)
    pm_antes = float(atual["preco_medio"]) if atual else None
    pm_depois = (((antes[ticker] * pm_antes) + valor) / depois[ticker]) if atual else preco

    # Bola de neve (cotas para o ativo "se pagar" 1 cota/mês)
    div_mes = divs[ticker]
    bola = None
    if div_mes > 0:
        alvo = preco / div_mes
        bola = {"cotas_para_1_por_mes": round(alvo, 1),
                "antes_pct": round(min(antes.get(ticker, 0) / alvo * 100, 100), 1),
                "depois_pct": round(min(depois[ticker] / alvo * 100, 100), 1)}

    # Conta corrente e reserva
    conta = None
    if usar_saldo:
        try:
            df = carregar_df(PATH_DADOS)
            saldo = float(saldo_atual(df))
            reserva = float(reserva_seguranca(df))
            conta = {"saldo_antes": round(saldo, 2), "saldo_depois": round(saldo - total_pagar, 2),
                     "reserva_seguranca": round(reserva, 2),
                     "fica_abaixo_da_reserva": saldo - total_pagar < reserva,
                     "falta": round(max(total_pagar - saldo, 0), 2)}
        except Exception as e:
            conta = {"erro": str(e)}

    foto_antes, foto_depois = _foto(antes, precos, divs), _foto(depois, precos, divs)
    seg = _segmento(ticker)

    return {
        "ticker": ticker, "cotas": cotas, "preco": round(preco, 2),
        "segmento": seg["nome"], "segmento_info": {k: seg.get(k) for k in ("o_que_afeta", "equilibra")},
        "valor": round(valor, 2), "taxas": taxas, "total_pagar": total_pagar,
        "ja_tem": bool(atual), "cotas_antes": antes.get(ticker, 0), "cotas_depois": depois[ticker],
        "preco_medio_antes": round(pm_antes, 2) if pm_antes else None,
        "preco_medio_depois": round(pm_depois, 2),
        "dividendo_mensal_cota": round(div_mes, 4), "fonte_dividendo": fontes[ticker],
        "renda_extra_mes": round(cotas * div_mes, 2),
        "dy_12m_pct": round(div_mes * 12 / preco * 100, 2) if div_mes else None,
        "bola_de_neve": bola,
        "conta": conta,
        "antes": foto_antes, "depois": foto_depois,
        "sem_cotacao": sem_cotacao,
    }
