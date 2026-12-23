# ═══════════════════════════════════════════
#  CENTRAL — Notícias dos seus ativos
#  Procura, nas notícias já baixadas, o código ou o nome
#  de cada ativo da sua carteira. A busca é feita aqui no
#  computador: a lista dos seus ativos não vai para a IA
#  nem para nenhum outro serviço.
#
#  Os nomes procurados ficam em preferencias/ativos.json.
#  Ativo novo entra sozinho, com o código; acrescente
#  o nome da empresa/fundo lá para achar mais notícias.
# ═══════════════════════════════════════════
import json
import os
import re
import unicodedata

from Back_end.paineis.central.services.filtros import PASTA_PREF, rejeitadas

ARQ_ATIVOS = os.path.join(PASTA_PREF, "ativos.json")

# Nomes como costumam aparecer nas notícias (a busca respeita maiúsculas,
# para "Vale" empresa não confundir com "vale a pena", por exemplo)
NOMES_CONHECIDOS = {
    "ITSA": ["Itaúsa"], "ITUB": ["Itaú Unibanco"], "BBDC": ["Bradesco"], "BBAS": ["Banco do Brasil"],
    "PETR": ["Petrobras"], "TAEE": ["Taesa"], "CMIG": ["Cemig"], "WEGE": ["WEG"], "ABEV": ["Ambev"],
    "BBSE": ["BB Seguridade"], "SANB": ["Santander Brasil"], "EGIE": ["Engie Brasil"], "CPLE": ["Copel"],
    "MXRF": ["Maxi Renda"], "HGLG": ["CSHG Logística"], "KNRI": ["Kinea Renda"], "XPML": ["XP Malls"],
    "VGIP": ["Valora CRI"],
}


def _sem_acento(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn")


def apelidos(tickers: list[str]) -> dict[str, list[str]]:
    try:
        with open(ARQ_ATIVOS, encoding="utf-8") as f:
            salvo = json.load(f)
    except (OSError, ValueError):
        salvo = {}
    lista = salvo.get("apelidos", {})
    mudou = False
    for t in tickers:
        if t not in lista:
            lista[t] = NOMES_CONHECIDOS.get(t[:4], [])
            mudou = True
    if mudou or not os.path.exists(ARQ_ATIVOS):
        os.makedirs(PASTA_PREF, exist_ok=True)
        with open(ARQ_ATIVOS, "w", encoding="utf-8") as f:
            json.dump({"_como_usar": "Para cada código, os nomes que devem ser procurados nas notícias "
                                     "(maiúsculas importam; acentos não).",
                       "apelidos": lista}, f, ensure_ascii=False, indent=2)
    return {t: lista.get(t, []) for t in tickers}


def noticias_dos_ativos(tickers: list[str], categorias: list[dict]) -> list[dict]:
    nomes = apelidos(tickers)
    links_rejeitados = {r["link"] for r in rejeitadas()}

    # todas as notícias baixadas, sem repetir
    todas, vistos = [], set()
    for cat in categorias:
        for n in cat["noticias"]:
            if n["link"] not in vistos and n["link"] not in links_rejeitados:
                vistos.add(n["link"])
                todas.append({**n, "categoria": cat["nome"]})

    resultado = []
    for t in tickers:
        padroes = [re.compile(rf"\b{re.escape(t)}\b", re.I)]   # o código, em qualquer caixa
        padroes += [re.compile(rf"\b{re.escape(_sem_acento(nome))}\b") for nome in nomes[t] if nome.strip()]
        achadas = []
        for n in todas:
            texto = _sem_acento(f"{n['titulo']} {n.get('resumo') or ''}")
            if any(p.search(texto) for p in padroes):
                achadas.append(n)
        resultado.append({"ticker": t, "nomes": nomes[t], "noticias": achadas[:5]})
    return resultado
