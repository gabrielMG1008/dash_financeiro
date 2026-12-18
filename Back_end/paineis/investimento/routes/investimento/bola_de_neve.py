# ═══════════════════════════════════════════
#  BOLA DE NEVE — Progresso de autofinanciamento
#  Sistema de níveis: ao atingir a meta de
#  autofinanciar 1 cota/mês, a meta sobe 10x
#  (0.1x → 1x → 10x → 100x → 1000x → 10000x)
# ═══════════════════════════════════════════
import yfinance as yf
from Back_end.paineis.investimento.routes.investimento.carteira_service import cotas_por_ativo
from Back_end.data.proventos_service import ultimo_provento_por_ticker

# Escala de níveis: cada nível é 10x maior que o anterior
NIVEIS = [0.1, 1, 10, 100, 1000, 10000]


def _dados_mercado(ticker: str, ultimos: dict) -> dict:
    """Preço atual (yfinance) + último provento por cota REAL (extrato da B3)."""
    try:
        preco = yf.Ticker(f"{ticker}.SA").fast_info.last_price
    except Exception:
        preco = 0.0
    div_por_cota = float(ultimos.get(ticker, {}).get("div_por_cota") or 0.0)
    return {"preco": preco, "div_por_cota": div_por_cota}


def _nivel_atual(cotas_atuais: float, cotas_base: float) -> tuple[int, float, float]:
    """
    Determina em qual nível o ativo está e qual é o próximo.

    Retorna:
        nivel_idx     — índice do nível atual alcançado
        fator_atual   — multiplicador do nível atual (ex: 1, 10, 100...)
        fator_proximo — multiplicador do próximo nível a perseguir
    """
    if cotas_base <= 0:
        return 0, NIVEIS[0], NIVEIS[1]

    razao = cotas_atuais / cotas_base

    nivel_idx = 0
    for i, fator in enumerate(NIVEIS):
        if razao >= fator:
            nivel_idx = i

    proximo_idx   = min(nivel_idx + 1, len(NIVEIS) - 1)
    fator_atual   = NIVEIS[nivel_idx]
    fator_proximo = NIVEIS[proximo_idx]

    return nivel_idx, fator_atual, fator_proximo


def progresso_bola_de_neve(df=None) -> list:
    cotas     = cotas_por_ativo()
    ultimos   = ultimo_provento_por_ticker()
    resultado = []

    for ticker, dados in cotas.items():
        mercado      = _dados_mercado(ticker, ultimos)
        preco        = mercado["preco"]
        div_por_cota = mercado["div_por_cota"]

        cotas_atuais = int(dados.get('cotas_atuais') or 0)

        # Ativo novo (ainda sem provento no extrato da B3) ou sem cotação:
        # continua aparecendo na tabela, com progresso zerado, em vez de sumir.
        if not preco or preco != preco or preco <= 0 or div_por_cota <= 0:
            resultado.append({
                "ticker":            ticker,
                "preco":             round(preco, 2) if preco and preco == preco else None,
                "div_por_cota":      round(div_por_cota, 4),
                "cotas_atuais":      cotas_atuais,
                "cotas_base":        None,
                "nivel_atual":       "0.1x",
                "nivel_proximo":     None,
                "cotas_necessarias": None,
                "progresso_pct":     0.0,
                "faltam_cotas":      None,
                "faltam_reais":      None,
                "nivel_maximo":      False,
                "valor_investido":   float(dados.get('valor_comprado') or 0),
                "aviso":             "sem cotação" if not preco or preco != preco or preco <= 0
                                     else "aguardando 1º provento",
            })
            continue

        # Base: cotas necessárias para autofinanciar 1 cota/mês (nível "1x")
        cotas_base = preco / div_por_cota

        nivel_idx, fator_atual, fator_proximo = _nivel_atual(cotas_atuais, cotas_base)

        # Meta do próximo nível
        cotas_necessarias_proximo = cotas_base * fator_proximo

        # Progresso dentro do nível atual em direção ao próximo
        no_nivel_maximo = (nivel_idx == len(NIVEIS) - 1)
        if no_nivel_maximo:
            progresso_pct = 100.0
            faltam_cotas  = 0
            faltam_reais  = 0.0
        else:
            progresso_pct = min(round((cotas_atuais / cotas_necessarias_proximo) * 100, 1), 100.0)
            faltam_cotas  = max(round(cotas_necessarias_proximo - cotas_atuais), 0)
            faltam_reais  = round(faltam_cotas * preco, 2)

        # Rótulo do nível — ex: "10x" significa autofinancia 10 cotas/mês
        label_nivel_atual   = f"{fator_atual:g}x"
        label_nivel_proximo = f"{fator_proximo:g}x"

        resultado.append({
            "ticker":             ticker,
            "preco":              round(preco, 2),
            "div_por_cota":       round(div_por_cota, 4),
            "cotas_atuais":       cotas_atuais,
            "cotas_base":         round(cotas_base, 1),
            "nivel_atual":        label_nivel_atual,
            "nivel_proximo":      label_nivel_proximo,
            "cotas_necessarias":  round(cotas_necessarias_proximo, 1),
            "progresso_pct":      progresso_pct,
            "faltam_cotas":       faltam_cotas,
            "faltam_reais":       faltam_reais,
            "nivel_maximo":       no_nivel_maximo,
            "valor_investido":    float(dados.get('valor_comprado') or 0),
            "aviso":              None,
        })

    return sorted(resultado, key=lambda x: x["progresso_pct"], reverse=True)