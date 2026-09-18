# ═══════════════════════════════════════════
#  CARTEIRA SERVICE — usa apenas PDFs de notas
# ═══════════════════════════════════════════
import os
import pandas as pd
from Back_end.paineis.investimento.routes.investimento.yfinance_service import carteira_resumo, dividendos_historico
from Back_end.data.pdf_notas import carteira_real

PATH_NOTAS = r"F:\\Extratos\\data_NU_Invest"


def cotas_por_ativo(df: pd.DataFrame = None) -> dict:
    """Retorna cotas reais a partir dos PDFs de notas."""
    if not os.path.isdir(PATH_NOTAS):
        print(f"⚠️ Pasta de PDFs não encontrada: {PATH_NOTAS}")
        return {}
    try:
        return carteira_real(PATH_NOTAS)
    except Exception as e:
        print(f"❌ Erro ao ler PDFs: {e}")
        return {}


def carteira_com_cotacao(df: pd.DataFrame = None) -> list:
    cotas   = cotas_por_ativo()
    if not cotas:
        return []

    mercado = carteira_resumo(list(cotas.keys()))

    resultado = []
    for item in mercado:
        codigo = item['codigo']
        dados  = cotas.get(codigo, {})

        if 'erro' in item:
            resultado.append({'codigo': codigo, 'erro': item['erro']})
            continue

        valor_investido = float(dados.get('valor_comprado') or 0)
        preco_atual     = float(item.get('preco') or 0)
        cotas_atuais    = int(dados.get('cotas_atuais') or 0)
        preco_medio     = float(dados.get('preco_medio') or 0)

        valor_atual   = round(cotas_atuais * preco_atual, 2)
        custo_real    = round(cotas_atuais * preco_medio, 2) if preco_medio else valor_investido
        rentabilidade = round((valor_atual - custo_real) / custo_real * 100, 2) if custo_real > 0 else 0

        resultado.append({
            'codigo':            codigo,
            'valor_investido':   valor_investido,
            'preco_medio':       preco_medio,
            'cotas_atuais':      cotas_atuais,
            'preco_atual':       preco_atual,
            'variacao_dia_pct':  item.get('variacao_pct', 0),
            'valor_atual':       valor_atual,
            'rentabilidade_pct': rentabilidade,
            'ultimo_dividendo':  item.get('ultimo_dividendo', 0),
            'data_dividendo':    item.get('data_dividendo'),
            'dy_mensal':         item.get('dy_mensal', 0),
        })

    return sorted(resultado, key=lambda x: x.get('valor_investido', 0), reverse=True)


def proventos_esperados(df: pd.DataFrame = None) -> list:
    cotas   = cotas_por_ativo()
    if not cotas:
        return []

    resultado = []
    for codigo, dados in cotas.items():
        cotas_atuais    = int(dados.get('cotas_atuais') or 0)
        valor_investido = float(dados.get('valor_comprado') or 0)
        divs            = dividendos_historico(codigo, meses=12)

        for div in divs:
            resultado.append({
                'codigo':             codigo,
                'data':               div['data'],
                'valor_por_cota':     div['valor'],
                'cotas_atuais':       cotas_atuais,
                'provento_esperado':  round(cotas_atuais * div['valor'], 2),
                'valor_investido':    valor_investido,
            })

    return sorted(resultado, key=lambda x: x['data'], reverse=True)