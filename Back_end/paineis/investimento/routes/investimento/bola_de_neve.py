# ═══════════════════════════════════════════
#  BOLA DE NEVE — Progresso de autofinanciamento
# ═══════════════════════════════════════════
import yfinance as yf
from Back_end.paineis.investimento.routes.investimento.carteira_service import cotas_por_ativo


def _dados_yfinance(ticker: str) -> dict:
    try:
        t     = yf.Ticker(f"{ticker}.SA")
        fi    = t.fast_info
        preco = fi.last_price
        divs  = t.dividends
        div_por_cota = float(divs.iloc[-1]) if not divs.empty else 0.0
        return {"preco": preco, "div_por_cota": div_por_cota}
    except Exception:
        return {"preco": 0.0, "div_por_cota": 0.0}


def progresso_bola_de_neve(df=None) -> list:
    cotas    = cotas_por_ativo()
    resultado = []

    for ticker, dados in cotas.items():
        mercado      = _dados_yfinance(ticker)
        preco        = mercado["preco"]
        div_por_cota = mercado["div_por_cota"]

        if preco <= 0 or div_por_cota <= 0:
            continue

        cotas_atuais      = int(dados.get('cotas_atuais') or 0)
        cotas_necessarias = preco / div_por_cota
        progresso_pct     = min(round((cotas_atuais / cotas_necessarias) * 100, 1), 100.0)
        faltam_cotas      = max(round(cotas_necessarias - cotas_atuais), 0)
        faltam_reais      = round(faltam_cotas * preco, 2)

        resultado.append({
            "ticker":             ticker,
            "preco":              round(preco, 2),
            "div_por_cota":       round(div_por_cota, 4),
            "cotas_atuais":       cotas_atuais,
            "cotas_necessarias":  round(cotas_necessarias, 1),
            "progresso_pct":      progresso_pct,
            "faltam_cotas":       faltam_cotas,
            "faltam_reais":       faltam_reais,
            "valor_investido":    float(dados.get('valor_comprado') or 0),
        })

    return sorted(resultado, key=lambda x: x["progresso_pct"], reverse=True)