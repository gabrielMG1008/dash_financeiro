# ═══════════════════════════════════════════
#  METAS — Repository
#  Lê e salva objetivos em JSON.
# ═══════════════════════════════════════════
import json
import os
from typing import Optional
from Back_end.paineis.metas.models import Objetivo

METAS_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "metas.json"
)


def _carregar() -> list[Objetivo]:
    if not os.path.exists(METAS_PATH):
        return []
    with open(METAS_PATH, "r", encoding="utf-8") as f:
        dados = json.load(f)

    brutos    = dados.get("objetivos", [])
    objetivos = [Objetivo.from_dict(o) for o in brutos]

    # Migração (acontece uma única vez): objetivos antigos sem data_criacao
    # recebem a data de hoje e o JSON é regravado, para a contagem do
    # bônus de prazo não reiniciar a cada leitura.
    if any("data_criacao" not in o for o in brutos):
        _salvar(objetivos)

    return objetivos


def _salvar(objetivos: list[Objetivo]) -> None:
    with open(METAS_PATH, "w", encoding="utf-8") as f:
        json.dump(
            {"objetivos": [o.to_dict() for o in objetivos]},
            f,
            ensure_ascii=False,
            indent=2
        )


def listar() -> list[Objetivo]:
    return _carregar()


def buscar(id: str) -> Optional[Objetivo]:
    return next((o for o in _carregar() if o.id == id), None)


def criar(objetivo: Objetivo) -> Objetivo:
    objetivos = _carregar()
    objetivos.append(objetivo)
    _salvar(objetivos)
    return objetivo


def atualizar(id: str, dados: dict) -> Optional[Objetivo]:
    objetivos = _carregar()
    for o in objetivos:
        if o.id == id:
            o.nome   = dados.get("nome",   o.nome)
            if "custo" in dados:
                o.custo = float(dados["custo"]) if dados["custo"] else None   # vazio/0 = sem valor
            o.painel = dados.get("painel", o.painel)
            o.moeda  = dados.get("moeda",  o.moeda)
            o.peso   = float(dados.get("peso", o.peso))
            if "prazo" in dados:
                o.prazo = dados["prazo"] or None   # "" limpa o prazo
            _salvar(objetivos)
            return o
    return None


def definir_foco(id: str) -> Optional[Objetivo]:
    objetivos = _carregar()
    alvo = None
    for o in objetivos:
        if o.id == id:
            o.em_foco = True
            alvo = o
        else:
            o.em_foco = False
    if alvo:
        _salvar(objetivos)
    return alvo


def concluir(id: str) -> Optional[Objetivo]:
    from datetime import date
    objetivos = _carregar()
    for o in objetivos:
        if o.id == id:
            o.concluido      = True
            o.em_foco        = False
            o.data_conclusao = str(date.today())
            _salvar(objetivos)
            return o
    return None


def deletar(id: str) -> bool:
    objetivos = _carregar()
    nova_lista = [o for o in objetivos if o.id != id]
    if len(nova_lista) == len(objetivos):
        return False
    _salvar(nova_lista)
    return True