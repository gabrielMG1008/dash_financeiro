# ═══════════════════════════════════════════
#  DIVIDENDOS SERVICE
#  Cruza "Crédito em conta" do CSV com
#  histórico de dividendos do yfinance
#  para identificar a origem dos proventos.
# ═══════════════════════════════════════════
import pandas as pd
import yfinance as yf
from Back_end.paineis.investimento.routes.investimento.carteira_service import cotas_por_ativo


def _dividendos_yfinance(ticker: str, meses: int = 24) -> pd.DataFrame:
    """Busca histórico de dividendos do yfinance para um ticker."""
    try:
        t    = yf.Ticker(f"{ticker}.SA")
        divs = t.dividends
        if divs.empty:
            return pd.DataFrame()

        cutoff = pd.Timestamp.now(tz='America/Sao_Paulo') - pd.DateOffset(months=meses)
        divs   = divs[divs.index >= cutoff].copy()
        divs.index = divs.index.tz_localize(None)  # remove timezone para comparar
        return divs
    except Exception:
        return pd.DataFrame()


def _creditos_csv(df: pd.DataFrame) -> pd.DataFrame:
    """Filtra apenas os créditos em conta do DataFrame."""
    col_desc = [c for c in df.columns if 'escri' in c.lower()][0]
    creditos = df[
        (df[col_desc].str.contains('dito em conta|Cr.dito em conta', case=False, na=False, regex=True)) &
        (df['Valor'] > 0)
    ].copy()
    creditos['Data'] = pd.to_datetime(creditos['Data'], dayfirst=True)
    return creditos[['Data', 'Valor']].sort_values('Data')


def atribuir_dividendos(df: pd.DataFrame, janela_dias: int = 20) -> list:
    """
    Para cada FII da carteira, busca dividendos pagos via yfinance
    e tenta atribuir créditos do CSV correspondentes.

    Retorna lista de dividendos identificados com FII de origem.
    """
    cotas     = cotas_por_ativo(df)
    creditos  = _creditos_csv(df)
    resultado = []

    # Marca créditos já atribuídos para não duplicar
    creditos['atribuido'] = False

    for ticker, dados in cotas.items():
        valor_investido = dados.get('valor_comprado') or dados.get('valor_total', 0)
        divs = _dividendos_yfinance(ticker)

        if divs.empty:
            continue

        # Estima preço médio de compra ≈ valor_investido / cotas_estimadas
        # Usa preço atual como proxy se não tiver histórico
        try:
            preco_atual = yf.Ticker(f"{ticker}.SA").fast_info.last_price
            cotas_est = dados.get('cotas_atuais', 0)
        except Exception:
            cotas_est = 0

        for data_pagamento, div_por_cota in divs.items():
            data_pagamento = pd.Timestamp(data_pagamento)
            provento_esp   = round(cotas_est * float(div_por_cota), 2)

            # Janela de crédito: até 20 dias após o pagamento
            inicio = data_pagamento
            fim    = data_pagamento + pd.Timedelta(days=janela_dias)

            # Filtra créditos não atribuídos na janela
            candidatos = creditos[
                (~creditos['atribuido']) &
                (creditos['Data'] >= inicio) &
                (creditos['Data'] <= fim)
            ]

            if candidatos.empty:
                continue

            # Encontra o crédito com valor mais próximo do provento esperado
            if provento_esp > 0:
                idx_melhor = (candidatos['Valor'] - provento_esp).abs().idxmin()
            else:
                idx_melhor = candidatos.index[0]

            credito_val  = creditos.loc[idx_melhor, 'Valor']
            credito_data = creditos.loc[idx_melhor, 'Data']

            # Marca como atribuído
            creditos.loc[idx_melhor, 'atribuido'] = True

            resultado.append({
                'ticker':          ticker,
                'data_pagamento':  str(data_pagamento.date()),
                'data_credito':    str(credito_data.date()),
                'div_por_cota':    round(float(div_por_cota), 4),
                'cotas_estimadas': cotas_est,
                'provento_esperado': provento_esp,
                'valor_recebido':  round(float(credito_val), 2),
                'diferenca':       round(float(credito_val) - provento_esp, 2),
            })

    # Créditos que não foram atribuídos a nenhum FII
    nao_atribuidos = creditos[~creditos['atribuido']]
    for _, row in nao_atribuidos.iterrows():
        resultado.append({
            'ticker':          '?',
            'data_pagamento':  None,
            'data_credito':    str(row['Data'].date()),
            'div_por_cota':    None,
            'cotas_estimadas': None,
            'provento_esperado': None,
            'valor_recebido':  round(float(row['Valor']), 2),
            'diferenca':       None,
        })

    return sorted(resultado, key=lambda x: x['data_credito'] or '', reverse=True)


def resumo_dividendos_por_ticker(df: pd.DataFrame) -> list:
    """
    Agrega dividendos identificados por ticker.
    Retorna total recebido por FII.
    """
    atribuidos = [d for d in atribuir_dividendos(df) if d['ticker'] != '?']

    resumo = {}
    for d in atribuidos:
        t = d['ticker']
        if t not in resumo:
            resumo[t] = {'ticker': t, 'total_recebido': 0.0, 'n_pagamentos': 0}
        resumo[t]['total_recebido'] += d['valor_recebido']
        resumo[t]['n_pagamentos']   += 1

    return sorted(resumo.values(), key=lambda x: x['total_recebido'], reverse=True)