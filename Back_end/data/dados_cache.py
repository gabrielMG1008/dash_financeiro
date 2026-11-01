# ═══════════════════════════════════════════
#  CACHE DOS DADOS BANCÁRIOS
#  Lê e trata os CSVs do banco uma única vez e
#  reaproveita o resultado. Se a pasta mudar
#  (arquivo novo ou alterado), recarrega sozinho
#  na próxima chamada — sem precisar reiniciar.
# ═══════════════════════════════════════════
import os
import time
import threading

from Back_end.data.repository import dados_bancarios
from Back_end.treatment.treatment import preparar_base_financeira

_lock  = threading.Lock()
_cache = {}   # chave da pasta -> {"assinatura": ..., "df": DataFrame}


def _assinatura(pasta: str) -> tuple:
    """Impressão digital da pasta: nome, tamanho e data de cada CSV."""
    itens = []
    with os.scandir(pasta) as it:
        for e in it:
            if e.is_file() and e.name.lower().endswith(".csv"):
                st = e.stat()
                itens.append((e.name, st.st_size, st.st_mtime_ns))
    return tuple(sorted(itens))


def carregar_df(pasta: str):
    """
    DataFrame pronto (lido + tratado). Se a pasta não mudou desde a última
    leitura, devolve o mesmo DataFrame sem reler nada. Chamadas simultâneas
    esperam a primeira terminar em vez de ler tudo várias vezes.
    """
    pasta      = os.path.normpath(pasta)
    chave      = os.path.normcase(os.path.abspath(pasta))   # mesma pasta = mesma chave
    assinatura = _assinatura(pasta)

    with _lock:
        atual = _cache.get(chave)
        if atual and atual["assinatura"] == assinatura:
            return atual["df"]

        inicio = time.perf_counter()
        df = preparar_base_financeira(dados_bancarios(pasta))
        print(f"[dados] {len(df)} linhas carregadas em {time.perf_counter() - inicio:.1f}s")

        _cache[chave] = {"assinatura": assinatura, "df": df}
        return df