# ═══════════════════════════════════════════
#  YFINANCE SERVICE — Cotações e Dividendos
#  Busca dados de FIIs, Ações e ETFs via
#  Yahoo Finance (gratuito, sem cadastro).
# ═══════════════════════════════════════════
import yfinance as yf
import pandas as pd


def _ticker(codigo: str) -> str:
    """Adiciona .SA ao código se necessário."""
    codigo = codigo.upper().strip()
    return codigo if codigo.endswith('.SA') else f'{codigo}.SA'


def preco_atual(codigo: str) -> dict:
    """
    Retorna o preço atual e variação do dia.
    Ex: preco_atual('MXRF11') → { 'preco': 9.85, 'variacao_pct': 0.5 }
    """
    t = yf.Ticker(_ticker(codigo))
    fi = t.fast_info
    try:
        ultimo   = fi.last_price
        anterior = fi.previous_close
    except Exception:
        # Ex.: KeyError 'exchangeTimezoneName' quando o Yahoo não conhece o código
        raise ValueError(f"cotação não encontrada para '{codigo}' — confira o ticker")
    if not ultimo or ultimo != ultimo:   # None, 0 ou NaN
        raise ValueError(f"cotação não encontrada para '{codigo}' — confira o ticker")
    variacao = (ultimo / anterior - 1) * 100 if anterior and anterior == anterior else 0.0
    return {
        'codigo':       codigo.upper(),
        'preco':        round(ultimo, 2),
        'variacao_pct': round(variacao, 2)
    }


def dividendos_historico(codigo: str, meses: int = 12) -> list:
    """
    Retorna histórico de dividendos pagos nos últimos N meses.
    Ex: dividendos_historico('MXRF11', 12)
    """
    t    = yf.Ticker(_ticker(codigo))
    divs = t.dividends

    if divs.empty:
        return []

    # Filtra pelos últimos N meses
    cutoff = pd.Timestamp.now(tz='America/Sao_Paulo') - pd.DateOffset(months=meses)
    divs   = divs[divs.index >= cutoff]

    return [
        {
            'data':      str(d.date()),
            'valor':     round(float(v), 4),
            'codigo':    codigo.upper()
        }
        for d, v in divs.items()
    ]


def ultimo_dividendo(codigo: str) -> dict:
    """
    Retorna o último dividendo pago e a data.
    """
    historico = dividendos_historico(codigo, meses=3)
    if not historico:
        return {'codigo': codigo.upper(), 'valor': 0.0, 'data': None}
    return historico[-1]


def carteira_resumo(codigos: list[str]) -> list:
    """
    Recebe lista de códigos e retorna o preço atual de cada um.
    Os proventos NÃO vêm mais daqui: usam o extrato da B3 (proventos_service).
    Ex: carteira_resumo(['MXRF11', 'HGLG11', 'ITSA4'])
    """
    resultado = []
    for codigo in codigos:
        try:
            preco = preco_atual(codigo)
            resultado.append({
                'codigo':       codigo.upper(),
                'preco':        preco['preco'],
                'variacao_pct': preco['variacao_pct'],
            })
        except Exception as e:
            resultado.append({
                'codigo': codigo.upper(),
                'erro':   str(e)
            })
    return resultado
