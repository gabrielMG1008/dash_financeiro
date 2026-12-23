# ═══════════════════════════════════════════
#  RISCO — concentração, volatilidade e maior queda
#
#  Concentração: quanto cada ativo e cada classe pesa
#  hoje, e o "número efetivo de ativos" (uma carteira de
#  10 ativos onde 1 pesa 90% se comporta como 1,2 ativo).
#
#  Volatilidade e maior queda: a carteira de HOJE (mesmas
#  quantidades) nos últimos 12 meses, comparada ao Ibovespa.
#  Mostra quanto ela costuma oscilar, não o que vai acontecer.
#  Tudo calculado aqui no computador.
# ═══════════════════════════════════════════
import math

import pandas as pd
import yfinance as yf

from Back_end.paineis.investimento.routes.investimento.carteira_service import cotas_por_ativo


def _classe(ticker: str) -> str:
    # Final 11 é FII na B3 (também usado por units e ETFs, que aparecem aqui como "FII / unit")
    return "FII / unit" if ticker.endswith("11") else "Ações"


def _historico(ticker: str) -> pd.Series:
    simbolo = ticker if ticker.startswith("^") else f"{ticker}.SA"
    h = yf.Ticker(simbolo).history(period="1y")
    if h is None or h.empty:
        raise RuntimeError(f"sem histórico para {ticker}")
    s = h["Close"].dropna()
    s.index = pd.to_datetime(s.index).tz_localize(None).normalize()
    return s


def _vol_e_queda(serie: pd.Series) -> dict:
    ret = serie.pct_change().dropna()
    vol = float(ret.std() * math.sqrt(252) * 100) if len(ret) > 20 else None
    pico = serie.cummax()
    queda = (serie / pico - 1)
    fundo_data = queda.idxmin()
    pico_data = serie.loc[:fundo_data].idxmax()
    return {
        "volatilidade_pct": round(vol, 1) if vol is not None else None,
        "maior_queda_pct":  round(float(queda.min()) * 100, 1),
        "queda_de":         pico_data.date().isoformat(),
        "queda_ate":        fundo_data.date().isoformat(),
        "retorno_12m_pct":  round(float(serie.iloc[-1] / serie.iloc[0] - 1) * 100, 1),
    }


def risco_carteira() -> dict:
    cotas = {t: c for t, c in cotas_por_ativo().items() if (c.get("cotas_atuais") or 0) > 0}
    if not cotas:
        raise RuntimeError("sem ativos na carteira")

    historicos, falhas = {}, []
    for t in cotas:
        try:
            historicos[t] = _historico(t)
        except Exception as e:
            falhas.append(t)
            print(f"⚠️ Risco: {e}")

    # Peso pelo valor de hoje (último fechamento); sem histórico usa o preço médio
    valores = {}
    for t, c in cotas.items():
        preco = float(historicos[t].iloc[-1]) if t in historicos else float(c.get("preco_medio") or 0)
        valores[t] = float(c["cotas_atuais"]) * preco
    total = sum(valores.values()) or 1.0

    ativos = sorted(
        ({"ticker": t, "classe": _classe(t), "valor": round(v, 2), "peso_pct": round(v / total * 100, 1)}
         for t, v in valores.items()),
        key=lambda a: a["valor"], reverse=True)

    classes = {}
    for a in ativos:
        classes[a["classe"]] = classes.get(a["classe"], 0) + a["peso_pct"]

    pesos = [v / total for v in valores.values()]
    efetivo = 1 / sum(p * p for p in pesos) if pesos else 0

    resultado = {
        "ativos":          ativos,
        "classes":         [{"classe": k, "peso_pct": round(v, 1)} for k, v in classes.items()],
        "maior_posicao":   ativos[0] if ativos else None,
        "ativos_efetivos": round(efetivo, 1),
        "total_ativos":    len(ativos),
        "carteira_12m":    None,
        "ibovespa_12m":    None,
        "sem_historico":   falhas,
    }

    if historicos:
        # Valor diário da carteira de hoje, só nos dias em que todos os ativos negociaram
        df = pd.DataFrame({t: s * float(cotas[t]["cotas_atuais"]) for t, s in historicos.items()}).dropna()
        if len(df) > 20:
            resultado["carteira_12m"] = _vol_e_queda(df.sum(axis=1))
    try:
        resultado["ibovespa_12m"] = _vol_e_queda(_historico("^BVSP"))
    except Exception as e:
        print(f"⚠️ Risco: {e}")

    return resultado
