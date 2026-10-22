import pandas as pd

# =========================
# BASE AUXILIAR
# =========================

def _filtrar_mes(df, mes_ref):
    return df[df['mes_ref'] == mes_ref]

def _mes_anterior(mes_ref):
    return mes_ref - 1


# =========================
# SALDO
# =========================

# Saldo atual
def saldo_atual(df):
    return df['Valor'].sum()

# Variação de saldo (MoM)
def variacao_saldo(df, mes_ref):
    atual = df[df['mes_ref'] <= mes_ref]['Valor'].sum()
    anterior = df[df['mes_ref'] < mes_ref]['Valor'].sum()
    return atual - anterior


# =========================
# GANHOS E GASTOS
# =========================

# Ganhos do mês
def ganhos_mes(df, mes_ref):
    return _filtrar_mes(df, mes_ref)['ganhos'].sum()

# Gastos do mês
def gastos_mes(df, mes_ref):
    return _filtrar_mes(df, mes_ref)['gastos'].sum()

# Variação de gastos (MoM)
def variacao_gastos(df, mes_ref):
    atual = gastos_mes(df, mes_ref)
    anterior = gastos_mes(df, _mes_anterior(mes_ref))
    return atual - anterior

# Variação percentual de gastos
def variacao_percentual_gastos(df, mes_ref):
    anterior = gastos_mes(df, _mes_anterior(mes_ref))
    if anterior == 0:
        return 0
    return (variacao_gastos(df, mes_ref) / anterior) * 100

# Variação de ganhos (MoM)
def variacao_ganhos(df, mes_ref):
    atual = ganhos_mes(df, mes_ref)
    anterior = ganhos_mes(df, _mes_anterior(mes_ref))
    return atual - anterior

# Variação percentual de ganhos
def variacao_percentual_ganhos(df, mes_ref):
    anterior = ganhos_mes(df, _mes_anterior(mes_ref))
    if anterior == 0:
        return 0
    return (variacao_ganhos(df, mes_ref) / anterior) * 100

# =========================
# ACUMULADOS
# =========================

# Ganhos acumulados
def ganhos_acumulados(df):
    return df['ganhos'].cumsum()

# Gastos acumulados
def gastos_acumulados(df):
    return df['gastos'].cumsum()

# Saldo acumulado
def saldo_acumulado(df):
    return df['Valor'].cumsum()


# =========================
# INDICADORES
# =========================

# Fluxo líquido
def fluxo_liquido(df, mes_ref):
    return ganhos_mes(df, mes_ref) - gastos_mes(df, mes_ref)

# Taxa de economia
def taxa_economia(df, mes_ref):
    ganhos = ganhos_mes(df, mes_ref)
    if ganhos == 0:
        return 0
    return fluxo_liquido(df, mes_ref) / ganhos

# Taxa de gasto
def taxa_gasto(df, mes_ref):
    ganhos = ganhos_mes(df, mes_ref)
    if ganhos == 0:
        return 0
    return gastos_mes(df, mes_ref) / ganhos


# =========================
# MÉTRICAS DE GASTO
# =========================

# Média de gastos
def media_gastos(df):
    return df['gastos'].mean()

# Meta de gasto (ex: 10% do menor valor em 4 meses)
def meta_gasto(df, reducao=0.10, meses=4):
    mes_atual = df['mes_ref'].max()

    gastos_mensais = (
        df[df['mes_ref'] < mes_atual]  # ← exclui o mês atual
        .groupby('mes_ref')['gastos']
        .sum()
        .sort_index()
        .tail(meses)
    )
    if gastos_mensais.empty:
        return 0
    menor_gasto = gastos_mensais.min()
    return float(menor_gasto * (1 - reducao))

# Custo de vida (média mensal)
def custo_vida(df):

    mensal = (
        df.groupby('mes_ref')['gastos']
        .sum()
        .sort_index()
    )

    ultimos_6 = mensal.tail(6)

    return ultimos_6.mean()

# Ponto de equilíbrio (ganhos == gastos)
def ponto_equilibrio(df, mes_ref):
    return ganhos_mes(df, mes_ref) - gastos_mes(df, mes_ref)


# =========================
# ANÁLISE ESTATÍSTICA
# =========================

# Volatilidade (desvio padrão dos gastos)
def volatilidade(df):
    return df['gastos'].std()

# Maior gasto
def maior_gasto(df):
    return df['gastos'].max()

# Frequência de gastos (quantidade de transações negativas)
def frequencia_gastos(df):
    return (df['Valor'] < 0).sum()

# Ticket médio (valor médio por gasto)
def ticket_medio(df):
    gastos = df[df['Valor'] < 0]['Valor'].abs()
    if len(gastos) == 0:
        return 0
    return gastos.mean()


# =========================
# CRESCIMENTO
# =========================

# Crescimento de ganhos (MoM)
def crescimento_ganhos(df, mes_ref):
    atual = ganhos_mes(df, mes_ref)
    anterior = ganhos_mes(df, _mes_anterior(mes_ref))
    if anterior == 0:
        return 0
    return (atual - anterior) / anterior

# Crescimento de gastos (MoM)
def crescimento_gastos(df, mes_ref):
    atual = gastos_mes(df, mes_ref)
    anterior = gastos_mes(df, _mes_anterior(mes_ref))
    if anterior == 0:
        return 0
    return (atual - anterior) / anterior


# =========================
# COMPORTAMENTO
# =========================

# Aderência à meta
def aderencia_meta(df, mes_ref):
    gasto = gastos_mes(df, mes_ref)
    meta = meta_gasto(df)
    if meta == 0:
        return 0
    return gasto / meta

# Desvio da média
def desvio_media(df, mes_ref):
    gasto = gastos_mes(df, mes_ref)
    media = media_gastos(df)
    return gasto - media


# =========================
# PATRIMÔNIO
# =========================

# Crescimento do patrimônio
def crescimento_patrimonio(df):
    saldo = saldo_acumulado(df)
    return saldo.iloc[-1] - saldo.iloc[0]

# Reserva de segurança (quantos meses você aguenta)
def reserva_seguranca(df, meses=6):
    custo = custo_vida(df)
    return custo * meses