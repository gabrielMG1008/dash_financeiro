# ═══════════════════════════════════════════
#  FATURAS — Leitor de CSV do cartão Nubank
#  Cada arquivo representa uma fatura fechada
#  naquele mês (mesmo contendo compras do mês
#  anterior). Agrupamos pelo mês do NOME do
#  arquivo, não pela data de cada transação.
# ═══════════════════════════════════════════
import os
import re
import pandas as pd

PATH_FATURAS = r"F:\Extratos\data_NU_faturas"

# Nome do arquivo: Nubank_YYYY-MM-DD.csv
PADRAO_ARQUIVO = re.compile(r'(\d{4})-(\d{2})-\d{2}')


def _mes_ref_do_arquivo(nome_arquivo: str) -> str | None:
    """Extrai o mês de referência (YYYY-MM) do nome do arquivo."""
    match = PADRAO_ARQUIVO.search(nome_arquivo)
    if not match:
        return None
    ano, mes = match.groups()
    return f"{ano}-{mes}"


def _parse_valor(valor_str: str) -> float:
    """
    Converte o valor do CSV para float.
    Ex: "- 199,21" → -199.21   |   "217,93" → 217.93
    """
    valor_str = str(valor_str).strip()
    negativo  = valor_str.startswith('-')
    valor_str = valor_str.replace('-', '').replace(' ', '').replace(',', '.')
    valor = float(valor_str) if valor_str else 0.0
    return -valor if negativo else valor


def ler_fatura(caminho_csv: str) -> pd.DataFrame:
    """Lê um único CSV de fatura e retorna DataFrame tratado."""
    df = pd.read_csv(caminho_csv, encoding='utf-8')

    df['amount'] = df['amount'].apply(_parse_valor)
    df['date']   = pd.to_datetime(df['date'], errors='coerce')

    mes_ref = _mes_ref_do_arquivo(os.path.basename(caminho_csv))
    df['mes_ref'] = mes_ref

    return df.rename(columns={
        'date':   'data',
        'title':  'descricao',
        'amount': 'valor',
    })


def ler_pasta_faturas(pasta: str = PATH_FATURAS) -> pd.DataFrame:
    """Lê todos os CSVs de fatura de uma pasta."""
    dfs = []
    if not os.path.isdir(pasta):
        print(f"⚠️ Pasta de faturas não encontrada: {pasta}")
        return pd.DataFrame()

    for arquivo in os.listdir(pasta):
        if arquivo.lower().endswith('.csv'):
            caminho = os.path.join(pasta, arquivo)
            try:
                df = ler_fatura(caminho)
                dfs.append(df)
            except Exception as e:
                print(f"❌ Erro ao ler {arquivo}: {e}")

    if not dfs:
        return pd.DataFrame()

    return pd.concat(dfs, ignore_index=True)


def historico_gastos_fatura(pasta: str = PATH_FATURAS) -> list[dict]:
    """
    Retorna o total gasto (compras) por fatura/mês.
    Apenas valores positivos (compras) são somados —
    pagamentos (negativos) não entram no total de gasto.
    """
    df = ler_pasta_faturas(pasta)
    if df.empty:
        return []

    compras = df[df['valor'] > 0]

    resultado = (
        compras.groupby('mes_ref')['valor']
        .sum()
        .reset_index()
        .sort_values('mes_ref')
    )

    return [
        {"mes_ref": row['mes_ref'], "total_gasto": round(float(row['valor']), 2)}
        for _, row in resultado.iterrows()
    ]


def projecao_gastos_futuros(mes_atual: str, pasta: str = PATH_FATURAS) -> list[dict]:
    """
    Retorna a projeção de gastos futuros com base nas faturas
    já baixadas (incluindo parcelas futuras que o Nubank
    disponibiliza antecipadamente).

    Considera "futuro" qualquer fatura com mes_ref >= mes_atual,
    já que a fatura do mês corrente ainda não foi paga.
    """
    hist = historico_gastos_fatura(pasta)
    return [h for h in hist if h["mes_ref"] > mes_atual]


def resumo_fatura_mes(mes_ref: str, pasta: str = PATH_FATURAS) -> dict:
    """
    Retorna o resumo de uma fatura específica:
    total de compras, total pago e lista de transações.
    """
    df = ler_pasta_faturas(pasta)
    if df.empty:
        return {"total_compras": 0.0, "total_pago": 0.0, "transacoes": []}

    df_mes = df[df['mes_ref'] == mes_ref]

    compras = df_mes[df_mes['valor'] > 0]
    pagos   = df_mes[df_mes['valor'] < 0]

    transacoes = df_mes.sort_values('data', ascending=False)[
        ['data', 'descricao', 'valor']
    ].copy()
    transacoes['data'] = transacoes['data'].astype(str)

    return {
        "total_compras": round(float(compras['valor'].sum()), 2),
        "total_pago":    round(float(abs(pagos['valor'].sum())), 2),
        "transacoes":    transacoes.to_dict(orient='records'),
    }