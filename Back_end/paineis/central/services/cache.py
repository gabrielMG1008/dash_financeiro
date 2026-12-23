# ═══════════════════════════════════════════
#  CENTRAL — Cache em arquivo
#  Cada bloco (clima, indicadores, notícias) é
#  guardado em JSON com a hora da coleta. Só é
#  buscado de novo quando passa do prazo (ttl)
#  ou quando o usuário pede "Atualizar".
#  Se a busca falhar, devolve o último dado salvo
#  marcado como desatualizado — nunca como atual.
# ═══════════════════════════════════════════
import json
import os
import threading
from datetime import datetime, timedelta

PASTA_CACHE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "cache")

_lock = threading.Lock()


def _caminho(nome: str) -> str:
    return os.path.join(PASTA_CACHE, f"{nome}.json")


def _ler(nome: str) -> dict | None:
    try:
        with open(_caminho(nome), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _gravar(nome: str, conteudo: dict) -> None:
    os.makedirs(PASTA_CACHE, exist_ok=True)
    tmp = _caminho(nome) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(conteudo, f, ensure_ascii=False, indent=1)
    os.replace(tmp, _caminho(nome))


def com_cache(nome: str, ttl_min: int, buscar, forcar: bool = False) -> dict:
    """
    Devolve {"dados": ..., "coletado_em": "ISO", "desatualizado": bool, "erro": str|None}.
    buscar() é chamada só quando o cache venceu (ou forcar=True).
    """
    with _lock:
        salvo = _ler(nome)
        agora = datetime.now()

        if salvo and not forcar:
            coletado = datetime.fromisoformat(salvo["coletado_em"])
            if agora - coletado < timedelta(minutes=ttl_min):
                return {**salvo, "desatualizado": False, "erro": None}

        try:
            dados = buscar()
            novo = {"dados": dados, "coletado_em": agora.isoformat(timespec="seconds")}
            _gravar(nome, novo)
            return {**novo, "desatualizado": False, "erro": None}
        except Exception as e:
            print(f"⚠️ Central: falha ao buscar '{nome}': {e}")
            if salvo:
                return {**salvo, "desatualizado": True, "erro": str(e)}
            return {"dados": None, "coletado_em": None, "desatualizado": True, "erro": str(e)}
