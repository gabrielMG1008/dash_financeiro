# ═══════════════════════════════════════════
#  PROVENTOS — Leitor do extrato oficial da B3
#  Planilha "Proventos Recebidos" (Área do Investidor
#  B3). É a fonte única dos proventos no dash:
#  dividendos, rendimentos de FII e JCP, com a
#  data de pagamento e o valor líquido REAL.
#
#  Pode haver vários arquivos na pasta (cada
#  exportação cobre um período). Linhas repetidas
#  entre arquivos diferentes são contadas só uma vez.
#  Se a pasta mudar, recarrega sozinho (sem reiniciar).
# ═══════════════════════════════════════════
import os
import threading
import warnings

import pandas as pd

PATH_PROVENTOS = r"F:\Extratos\data_proventos"

COLUNAS = ["Produto", "Pagamento", "Tipo de Evento", "Quantidade", "Preço unitário", "Valor líquido"]
CHAVE   = ["ticker", "data", "tipo_evento", "quantidade", "preco_unitario", "valor_liquido"]

_lock  = threading.Lock()
_cache = {}   # chave da pasta -> {"assinatura": ..., "df": DataFrame}


def _num(valor) -> float:
    """Converte número da planilha (float, '104' ou '1.234,56') para float."""
    if isinstance(valor, (int, float)):
        return float(valor)
    texto = str(valor).strip()
    if texto in ("", "-"):
        return float("nan")
    if "," in texto:
        texto = texto.replace(".", "").replace(",", ".")
    try:
        return float(texto)
    except ValueError:
        return float("nan")


def _assinatura(pasta: str) -> tuple:
    """Impressão digital da pasta: nome, tamanho e data de cada XLSX."""
    itens = []
    with os.scandir(pasta) as it:
        for e in it:
            if e.is_file() and e.name.lower().endswith(".xlsx") and not e.name.startswith("~$"):
                st = e.stat()
                itens.append((e.name, st.st_size, st.st_mtime_ns))
    return tuple(sorted(itens))


def _ler_arquivo(caminho: str) -> pd.DataFrame:
    """Lê uma planilha da B3 e devolve uma linha por provento, já tratada."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")   # a B3 gera xlsx sem estilo padrão
        bruto = pd.read_excel(caminho, sheet_name=0, dtype=object)

    bruto.columns = [str(c).strip() for c in bruto.columns]
    faltando = [c for c in COLUNAS if c not in bruto.columns]
    if faltando:
        raise ValueError(f"colunas não encontradas: {', '.join(faltando)}")

    df = pd.DataFrame({
        "ticker":         bruto["Produto"].astype(str).str.split(" - ").str[0].str.strip().str.upper(),
        "produto":        bruto["Produto"].astype(str).str.strip(),
        "tipo_evento":    bruto["Tipo de Evento"].astype(str).str.strip(),
        "data":           pd.to_datetime(bruto["Pagamento"], format="%d/%m/%Y", errors="coerce"),
        "quantidade":     bruto["Quantidade"].apply(_num),
        "preco_unitario": bruto["Preço unitário"].apply(_num),
        "valor_liquido":  bruto["Valor líquido"].apply(_num),
    })

    # Descarta linhas em branco e o rodapé "Total" (não têm data/valor válidos)
    df = df[df["data"].notna() & df["valor_liquido"].notna()].copy()
    df["preco_unitario"] = df["preco_unitario"].fillna(0.0)
    df["quantidade"]     = df["quantidade"].fillna(0.0)

    # Ocorrência dentro do próprio arquivo: preserva linhas idênticas legítimas
    df["_ocorrencia"] = df.groupby(CHAVE).cumcount()
    return df


def _vazio() -> pd.DataFrame:
    return pd.DataFrame(columns=CHAVE + ["produto", "div_por_cota"])


def ler_proventos(pasta: str = None) -> pd.DataFrame:
    """
    DataFrame com todos os proventos recebidos (ordenado por data).
    Colunas: ticker, produto, tipo_evento, data, quantidade, preco_unitario,
    valor_liquido e div_por_cota (valor líquido por cota).
    """
    pasta = os.path.normpath(pasta or PATH_PROVENTOS)

    if not os.path.isdir(pasta):
        print(f"⚠️ Pasta de proventos não encontrada: {pasta}")
        return _vazio()

    chave      = os.path.normcase(os.path.abspath(pasta))
    assinatura = _assinatura(pasta)

    with _lock:
        atual = _cache.get(chave)
        if atual and atual["assinatura"] == assinatura:
            return atual["df"].copy()

        dfs = []
        for nome, _, _ in assinatura:
            try:
                dfs.append(_ler_arquivo(os.path.join(pasta, nome)))
            except Exception as e:
                print(f"❌ Erro ao ler {nome}: {e}")

        if not dfs:
            df = _vazio()
        else:
            df = pd.concat(dfs, ignore_index=True)
            # O mesmo provento em duas exportações diferentes conta uma vez só
            df = df.drop_duplicates(subset=CHAVE + ["_ocorrencia"]).drop(columns="_ocorrencia")
            df["div_por_cota"] = (df["valor_liquido"] / df["quantidade"]).where(df["quantidade"] > 0, 0.0)
            df = df.sort_values(["data", "ticker"]).reset_index(drop=True)

        _cache[chave] = {"assinatura": assinatura, "df": df}
        return df.copy()


def proventos_registros(pasta: str = None) -> list[dict]:
    """Lista de proventos (mais recentes primeiro), pronta para virar JSON."""
    df = ler_proventos(pasta)
    if df.empty:
        return []

    df = df.sort_values(["data", "ticker"], ascending=False)
    return [
        {
            "ticker":         r["ticker"],
            "produto":        r["produto"],
            "tipo_evento":    r["tipo_evento"],
            "data_pagamento": r["data"].strftime("%Y-%m-%d"),
            "quantidade":     int(r["quantidade"]) if float(r["quantidade"]).is_integer() else float(r["quantidade"]),
            "preco_unitario": round(float(r["preco_unitario"]), 4),
            "div_por_cota":   round(float(r["div_por_cota"]), 4),
            "valor_liquido":  round(float(r["valor_liquido"]), 2),
        }
        for _, r in df.iterrows()
    ]


def ultimo_provento_por_ticker(pasta: str = None) -> dict:
    """
    Último pagamento de cada ativo: {ticker: {"data": "YYYY-MM-DD", "div_por_cota": x, "valor_liquido": y}}.
    Se houve mais de um evento no mesmo dia (ex.: dois JCP), soma os dois.
    """
    df = ler_proventos(pasta)
    if df.empty:
        return {}

    resultado = {}
    for ticker, grupo in df.groupby("ticker"):
        ultima = grupo["data"].max()
        do_dia = grupo[grupo["data"] == ultima]
        resultado[ticker] = {
            "data":          ultima.strftime("%Y-%m-%d"),
            "div_por_cota":  round(float(do_dia["div_por_cota"].sum()), 4),
            "valor_liquido": round(float(do_dia["valor_liquido"].sum()), 2),
        }
    return resultado
