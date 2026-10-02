# ═══════════════════════════════════════════
#  CUSTÓDIA — Leitor do Extrato de Custódia (PDF)
#  Documento oficial da corretora com posição
#  exata de todos os investimentos: quantidade
#  real, saldo bruto e saldo líquido por ativo
#  e por tipo de investimento (Bolsa de Valores,
#  Renda Fixa, Tesouro Direto, etc).
# ═══════════════════════════════════════════
import os
import re
import pdfplumber
import pandas as pd

PATH_CUSTODIA = r"F:\\Extratos\\data_custodia"


def _extrair_texto(caminho_pdf: str) -> str:
    """
    Extrai o texto de todas as páginas do PDF mantendo o layout.
    Usa pdfplumber (biblioteca Python pura, funciona em qualquer SO
    sem depender de ferramentas externas como poppler/pdftotext).
    """
    partes = []
    with pdfplumber.open(caminho_pdf) as pdf:
        for pagina in pdf.pages:
            texto = pagina.extract_text()
            if texto:
                partes.append(texto)
    return "\n".join(partes)


def _data_custodia(texto: str) -> str | None:
    """Extrai a data de referência do extrato. Ex: 'Custódia em: 01/10/2026' → '2026-10-01'"""
    match = re.search(r'Cust[óo]dia em:\s*(\d{2})/(\d{2})/(\d{4})', texto)
    if not match:
        return None
    dia, mes, ano = match.groups()
    return f"{ano}-{mes}-{dia}"


def _mes_ref(data_custodia: str) -> str | None:
    """Converte a data completa (YYYY-MM-DD) para mês de referência (YYYY-MM)."""
    if not data_custodia:
        return None
    return data_custodia[:7]


def _parse_resumo_consolidado(texto: str) -> list[dict]:
    """
    Extrai a tabela 'Resumo da posição consolidada' (página 1).
    Retorna uma linha por tipo de investimento (Bolsa de Valores,
    Renda Fixa, Tesouro Direto, RDB, etc — o que existir no extrato).
    """
    linhas = []

    # Captura o bloco entre o cabeçalho da tabela e "Total geral"
    match = re.search(
        r'Tipo de investimento.*?Saldo l[íi]quido \(R\$\)\s*\n(.*?)Total geral',
        texto, re.DOTALL
    )
    if not match:
        return linhas

    bloco = match.group(1)

    # Cada linha de dado: "Nome do Tipo   1.234,56   0,00   0,00   1.234,56"
    padrao = re.compile(
        r'([A-Za-zÀ-ú ]+?)\s+([\d.]+,\d{2})\s+([\d.]+,\d{2})\s+([\d.]+,\d{2})\s+([\d.]+,\d{2})'
    )

    for match_linha in padrao.finditer(bloco):
        tipo, bruto, ir, iof, liquido = match_linha.groups()
        linhas.append({
            "tipo":          tipo.strip(),
            "saldo_bruto":   _parse_valor_br(bruto),
            "ir":            _parse_valor_br(ir),
            "iof":           _parse_valor_br(iof),
            "saldo_liquido": _parse_valor_br(liquido),
        })

    return linhas


def _parse_detalhamento_ativos(texto: str) -> list[dict]:
    """
    Extrai a tabela 'Custódia em Bolsa de Valores' (página 2) —
    detalhamento por ativo com ticker, quantidade e saldo.
    """
    ativos = []

    match = re.search(
        r'Custódia em Bolsa de Valores(.*?)Os valores de IR',
        texto, re.DOTALL
    )
    if not match:
        return ativos

    bloco = match.group(1)

    # Extrai o ticker de dentro dos parênteses: "Maxi Renda (MXRF11)"
    padrao = re.compile(
        r'(Fundo Imobiliário \(FII\)|Ação brasileira|ETF|BDR)\s+'
        r'([A-Za-zÀ-ú0-9 ]+?)\s*\(([A-Z0-9]+)\)\s+'
        r'([\d.]+,\d{2})\s+'
        r'([\d.]+,\d{2})'
    )

    for match_ativo in padrao.finditer(bloco):
        tipo_ativo, emissor, ticker, quantidade, saldo_bruto = match_ativo.groups()
        ativos.append({
            "tipo_ativo":   tipo_ativo.strip(),
            "emissor":      emissor.strip(),
            "ticker":       ticker.strip(),
            "quantidade":   _parse_valor_br(quantidade),
            "saldo_bruto":  _parse_valor_br(saldo_bruto),
        })

    return ativos


def _parse_valor_br(valor_str: str) -> float:
    """Converte '1.234,56' → 1234.56"""
    return float(valor_str.replace('.', '').replace(',', '.'))


def ler_extrato_custodia(caminho_pdf: str) -> dict:
    """
    Lê um único PDF de Extrato de Custódia e retorna:
    - mes_ref: mês de referência (YYYY-MM)
    - data: data exata da custódia
    - resumo: lista por tipo de investimento (totais)
    - ativos: lista detalhada por ativo (Bolsa de Valores)
    """
    texto = _extrair_texto(caminho_pdf)

    data    = _data_custodia(texto)
    mes_ref = _mes_ref(data)
    resumo  = _parse_resumo_consolidado(texto)
    ativos  = _parse_detalhamento_ativos(texto)

    return {
        "mes_ref": mes_ref,
        "data":    data,
        "resumo":  resumo,
        "ativos":  ativos,
    }


def ler_pasta_custodia(pasta: str = PATH_CUSTODIA) -> list[dict]:
    """Lê todos os extratos de custódia de uma pasta, ordenados por data."""
    if not os.path.isdir(pasta):
        print(f"⚠️ Pasta de custódia não encontrada: {pasta}")
        return []

    extratos = []
    for arquivo in os.listdir(pasta):
        if arquivo.lower().endswith('.pdf'):
            caminho = os.path.join(pasta, arquivo)
            try:
                extrato = ler_extrato_custodia(caminho)
                if extrato["mes_ref"]:
                    extratos.append(extrato)
            except Exception as e:
                print(f"❌ Erro ao ler {arquivo}: {e}")

    return sorted(extratos, key=lambda x: x["data"] or "")


def extrato_mais_recente(pasta: str = PATH_CUSTODIA) -> dict | None:
    """Retorna o extrato de custódia mais recente, ou None se não houver nenhum."""
    extratos = ler_pasta_custodia(pasta)
    return extratos[-1] if extratos else None


def saldo_por_tipo(tipo_busca: str, pasta: str = PATH_CUSTODIA) -> float | None:
    """
    Retorna o saldo líquido mais recente de um tipo de investimento específico.
    Ex: saldo_por_tipo('Renda Fixa'), saldo_por_tipo('Tesouro Direto')
    Busca por correspondência parcial (case-insensitive).

    Retorna:
        float  — o saldo encontrado (pode ser 0.0 se a categoria existe mas zerada)
        0.0    — se existe extrato de custódia carregado mas essa categoria
                 simplesmente não aparece nele (significa que você não tem
                 mais nada nessa categoria — o extrato é a posição completa)
        None   — apenas se NENHUM extrato de custódia foi encontrado ainda
                 (aqui sim o chamador deve usar uma fonte alternativa)
    """
    extrato = extrato_mais_recente(pasta)
    if not extrato:
        return None  # Sem nenhum extrato ainda — não temos como confiar

    tipo_busca_lower = tipo_busca.lower()
    for item in extrato["resumo"]:
        if tipo_busca_lower in item["tipo"].lower():
            return item["saldo_liquido"]

    # Existe extrato, mas essa categoria não está nele — significa R$ 0,00 real,
    # não "não sei". O extrato de custódia é a posição completa e oficial.
    return 0.0


def patrimonio_bolsa_atual(pasta: str = PATH_CUSTODIA) -> dict:
    """
    Retorna o patrimônio atual em Bolsa de Valores (Ações + FIIs),
    detalhado por ativo, direto do extrato mais recente.
    """
    extrato = extrato_mais_recente(pasta)
    if not extrato:
        return {"total": 0.0, "ativos": []}

    total = sum(a["saldo_bruto"] for a in extrato["ativos"])

    return {
        "mes_ref": extrato["mes_ref"],
        "total":   round(total, 2),
        "ativos":  extrato["ativos"],
    }