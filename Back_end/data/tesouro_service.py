# ═══════════════════════════════════════════
#  TESOURO DIRETO — Leitor de extrato consolidado
#  Cada arquivo XLSX é um snapshot mensal da
#  carteira de Tesouro Direto, com valor investido,
#  bruto atual (marcação a mercado) e líquido atual
#  (já descontado IR/IOF), por título.
# ═══════════════════════════════════════════
import os
import re
import pandas as pd

PATH_TESOURO = r"D:\Extratos\data_tesouro"


def _mes_ref_do_titulo(titulo_celula: str) -> str | None:
    """
    Extrai o mês de referência do texto do cabeçalho.
    Ex: "EXTRATO CONSOLIDADO - 08/2026" → "2026-08"
    """
    match = re.search(r'(\d{2})/(\d{4})', str(titulo_celula))
    if not match:
        return None
    mes, ano = match.groups()
    return f"{ano}-{mes}"


def ler_extrato(caminho_xlsx: str) -> pd.DataFrame:
    """
    Lê um único extrato consolidado XLSX e retorna
    DataFrame com uma linha por título (papel) do Tesouro.
    """
    df_raw = pd.read_excel(caminho_xlsx, sheet_name=0, header=None)

    mes_ref = _mes_ref_do_titulo(df_raw.iloc[0, 0])

    linhas = []
    # Dados começam na linha 4 (índice 4), terminam antes da linha "Total"
    for i in range(4, len(df_raw)):
        nome = df_raw.iloc[i, 0]
        if pd.isna(nome) or str(nome).strip().lower() == 'total':
            break

        linhas.append({
            'mes_ref':         mes_ref,
            'titulo':          str(nome).strip(),
            'vencimento':      str(df_raw.iloc[i, 1])[:10],
            'valor_investido': float(df_raw.iloc[i, 2]),
            'valor_bruto':     float(df_raw.iloc[i, 3]),
            'valor_liquido':   float(df_raw.iloc[i, 4]),
            'quantidade':      float(df_raw.iloc[i, 5]),
        })

    return pd.DataFrame(linhas)


def ler_pasta_tesouro(pasta: str = PATH_TESOURO) -> pd.DataFrame:
    """Lê todos os extratos XLSX de uma pasta."""
    if not os.path.isdir(pasta):
        print(f"⚠️ Pasta de extratos do Tesouro não encontrada: {pasta}")
        return pd.DataFrame()

    dfs = []
    for arquivo in os.listdir(pasta):
        if arquivo.lower().endswith('.xlsx'):
            caminho = os.path.join(pasta, arquivo)
            try:
                df = ler_extrato(caminho)
                if not df.empty:
                    dfs.append(df)
            except Exception as e:
                print(f"❌ Erro ao ler {arquivo}: {e}")

    if not dfs:
        return pd.DataFrame()

    return pd.concat(dfs, ignore_index=True)


def historico_tesouro(pasta: str = PATH_TESOURO) -> list[dict]:
    """
    Retorna o total (investido, bruto, líquido) por mês,
    somando todos os títulos daquele extrato.
    """
    df = ler_pasta_tesouro(pasta)
    if df.empty:
        return []

    resumo = (
        df.groupby('mes_ref')
        .agg({
            'valor_investido': 'sum',
            'valor_bruto':     'sum',
            'valor_liquido':   'sum',
        })
        .reset_index()
        .sort_values('mes_ref')
    )

    return [
        {
            "mes_ref":         row['mes_ref'],
            "valor_investido": round(row['valor_investido'], 2),
            "valor_bruto":     round(row['valor_bruto'], 2),
            "valor_liquido":   round(row['valor_liquido'], 2),
        }
        for _, row in resumo.iterrows()
    ]


def resumo_atual(pasta: str = PATH_TESOURO) -> dict:
    """
    Retorna o resumo do extrato mais recente:
    totais gerais + detalhamento por título com rentabilidade.
    """
    df = ler_pasta_tesouro(pasta)
    if df.empty:
        return {
            "mes_ref": None, "total_investido": 0.0,
            "total_bruto": 0.0, "total_liquido": 0.0,
            "rentabilidade_pct": 0.0, "titulos": []
        }

    ultimo_mes = df['mes_ref'].max()
    df_atual   = df[df['mes_ref'] == ultimo_mes]

    total_investido = float(df_atual['valor_investido'].sum())
    total_bruto     = float(df_atual['valor_bruto'].sum())
    total_liquido   = float(df_atual['valor_liquido'].sum())

    rentabilidade_pct = round(
        ((total_liquido - total_investido) / total_investido) * 100, 2
    ) if total_investido > 0 else 0.0

    titulos = []
    for _, row in df_atual.iterrows():
        rent_titulo = round(
            ((row['valor_liquido'] - row['valor_investido']) / row['valor_investido']) * 100, 2
        ) if row['valor_investido'] > 0 else 0.0

        titulos.append({
            "titulo":            row['titulo'],
            "vencimento":        row['vencimento'],
            "valor_investido":   round(row['valor_investido'], 2),
            "valor_bruto":       round(row['valor_bruto'], 2),
            "valor_liquido":     round(row['valor_liquido'], 2),
            "quantidade":        row['quantidade'],
            "rentabilidade_pct": rent_titulo,
        })

    return {
        "mes_ref":           ultimo_mes,
        "total_investido":   round(total_investido, 2),
        "total_bruto":       round(total_bruto, 2),
        "total_liquido":     round(total_liquido, 2),
        "rentabilidade_pct": rentabilidade_pct,
        "titulos":           sorted(titulos, key=lambda x: x['valor_investido'], reverse=True),
    }