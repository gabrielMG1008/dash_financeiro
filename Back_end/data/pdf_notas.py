# ═══════════════════════════════════════════
#  LEITOR DE NOTAS DE NEGOCIAÇÃO — Nubank
#  Extrai compras e vendas dos PDFs de notas
#  da B3 gerados pelo Nubank Investimentos.
# ═══════════════════════════════════════════
import re
import os
import pdfplumber
import pandas as pd

# Mapa de nome por extenso → ticker
# Adicione novos ativos conforme necessário
NOME_PARA_TICKER = {
    "FII MAXI REN CI ES":  "MXRF11",
    "FII MAXI REN":        "MXRF11",
    "FII GUARD MU CI ER":  "GAME11",
    "FII GUARD MU":        "GAME11",
    "FII VALORAIP CI ER":  "VGIP11",
    "FII VALORAIP":        "VGIP11",
    "FII HGLG":            "HGLG11",
    "FII XPML":            "XPML11",
    "BRADESCO PN":         "BBDC4",
    "BRADESCO ON":         "BBDC3",
    "ITAUSA PN N1":        "ITSA4",
    "ITAUSA PN":           "ITSA4",
    "ITAUSA ON":           "ITSA3",
    "PETROBRAS PN":        "PETR4",
    "VALE ON":             "VALE3",
    "NVIF":                "NVIF11",
}


def _identificar_ticker(especificacao: str) -> str:
    """Converte nome por extenso da nota para ticker."""
    esp = especificacao.upper()
    for nome, ticker in NOME_PARA_TICKER.items():
        if nome.upper() in esp:
            return ticker
    # Fallback: tenta extrair padrão XXXX11 ou XXXX4
    match = re.search(r'\b([A-Z]{4}\d{1,2})\b', esp)
    if match:
        return match.group(1)
    # Nome não reconhecido: avisa no terminal para ser cadastrado acima
    print(f"⚠️ Ativo não reconhecido na nota: '{especificacao.strip()}' — "
          f"adicione-o em NOME_PARA_TICKER (Back_end/data/pdf_notas.py)")
    return esp.strip()


def _parse_data(texto_pagina: str) -> str | None:
    """Extrai a data do pregão do texto da página."""
    match = re.search(r'Data pregão\s*\n.*?(\d{2}/\d{2}/\d{4})', texto_pagina)
    if match:
        return match.group(1)
    # Fallback: procura padrão DD/MM/YYYY após "Nr. Nota"
    match = re.search(r'\d{5}\s+\d+\s+(\d{2}/\d{2}/\d{4})', texto_pagina)
    return match.group(1) if match else None


def _parse_negocios(texto_pagina: str, data: str) -> list:
    """
    Extrai as linhas de negócios realizados da página.
    """
    negocios = []

    match = re.search(
        r'Negocios realizados\n.*?D/C\n(.*?)Resumo dos Negócios',
        texto_pagina,
        re.DOTALL
    )
    if not match:
        return negocios

    bloco = match.group(1)

    # Processa linha a linha
    for linha in bloco.strip().split('\n'):
        if not linha.startswith('B3 RV LISTADO'):
            continue

        # Remove prefixo fixo
        resto = linha.replace('B3 RV LISTADO', '').strip()

        # C/V
        cv_match = re.match(r'^(C|V)\s+', resto)
        if not cv_match:
            continue
        cv   = cv_match.group(1)
        resto = resto[cv_match.end():]

        # Tipo mercado (VISTA, FRACIONARIO, etc)
        tipo_match = re.match(r'^\S+\s+', resto)
        if not tipo_match:
            continue
        resto = resto[tipo_match.end():]

        # Extrai quantidade, preço e D/C do final da linha
        fim_match = re.search(r'(\d+)\s+([\d.,]+)\s+[\d.,]+\s+(C|D)$', resto)
        if not fim_match:
            continue

        qtde  = int(fim_match.group(1))
        preco = float(fim_match.group(2).replace('.', '').replace(',', '.'))

        # Especificação = tudo antes dos números finais, sem obs (@, #)
        especificacao = resto[:fim_match.start()].strip()
        especificacao = re.sub(r'@[#\s]*$', '', especificacao).strip()

        ticker = _identificar_ticker(especificacao)

        negocios.append({
            'data':        data,
            'ticker':      ticker,
            'operacao':    'COMPRA' if cv == 'C' else 'VENDA',
            'quantidade':  qtde,
            'preco':       preco,
            'valor_total': round(qtde * preco, 2),
        })

    return negocios


def ler_notas_pdf(caminho_pdf: str) -> pd.DataFrame:
    """
    Lê um PDF de notas de negociação e retorna DataFrame
    com todas as operações encontradas.
    """
    todas = []

    with pdfplumber.open(caminho_pdf) as pdf:
        for page in pdf.pages:
            texto = page.extract_text()
            if not texto or 'Negocios realizados' not in texto:
                continue

            data     = _parse_data(texto)
            negocios = _parse_negocios(texto, data)
            todas.extend(negocios)

    if not todas:
        return pd.DataFrame()

    df = pd.DataFrame(todas)
    df['data'] = pd.to_datetime(df['data'], dayfirst=True)
    return df.sort_values('data').reset_index(drop=True)


def ler_pasta_notas(pasta: str) -> pd.DataFrame:
    """
    Lê todos os PDFs de notas em uma pasta.
    """
    dfs = []
    for arquivo in os.listdir(pasta):
        if arquivo.lower().endswith('.pdf') and 'nota' in arquivo.lower():
            caminho = os.path.join(pasta, arquivo)
            df = ler_notas_pdf(caminho)
            if not df.empty:
                dfs.append(df)

    if not dfs:
        return pd.DataFrame()

    return pd.concat(dfs, ignore_index=True).sort_values('data').reset_index(drop=True)


def carteira_real(pasta_pdfs: str) -> dict:
    """
    Calcula a carteira real com base nas notas:
    cotas atuais = compras - vendas por ticker.
    """
    df = ler_pasta_notas(pasta_pdfs)
    if df.empty:
        return {}

    resultado = {}
    for ticker, grupo in df.groupby('ticker'):
        compras = grupo[grupo['operacao'] == 'COMPRA']['quantidade'].sum()
        vendas  = grupo[grupo['operacao'] == 'VENDA']['quantidade'].sum()
        saldo   = int(compras - vendas)

        if saldo > 0:
            resultado[ticker] = {
                'ticker':           ticker,
                'cotas_compradas':  int(compras),
                'cotas_vendidas':   int(vendas),
                'cotas_atuais':     saldo,
                'valor_comprado':   round(float(grupo[grupo['operacao'] == 'COMPRA']['valor_total'].sum()), 2),
                'preco_medio':      round(float(grupo[grupo['operacao'] == 'COMPRA']['valor_total'].sum()) / int(compras), 2) if compras > 0 else 0,
            }

    return resultado