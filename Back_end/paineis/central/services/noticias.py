# ═══════════════════════════════════════════
#  CENTRAL — Notícias por RSS
#  Lê os feeds públicos dos jornais, sem chave e
#  sem servidor extra. Um feed que falhar é só
#  pulado (e listado em "falhas"), não derruba o resto.
# ═══════════════════════════════════════════
import html
import re
from datetime import datetime, timedelta, timezone

import feedparser
import requests

# Categoria → lista de (fonte, url do feed).
# Se algum endereço parar de funcionar, ele aparece em "falhas" na tela:
# basta trocar ou apagar a linha aqui.
FEEDS = {
    "destaques": [
        ("g1",            "https://g1.globo.com/rss/g1/"),
        ("Agência Brasil", "https://agenciabrasil.ebc.com.br/rss/ultimasnoticias/feed.xml"),
        ("BBC Brasil",    "https://feeds.bbci.co.uk/portuguese/rss.xml"),
    ],
    "regiao": [
        ("g1 SP",         "https://g1.globo.com/rss/g1/sao-paulo/"),
    ],
    "economia": [
        ("InfoMoney",     "https://www.infomoney.com.br/feed/"),
        ("g1 Economia",   "https://g1.globo.com/rss/g1/economia/"),
        ("Agência Brasil", "https://agenciabrasil.ebc.com.br/rss/economia/feed.xml"),
    ],
    "negocios": [
        ("InfoMoney Negócios", "https://www.infomoney.com.br/negocios/feed/"),
        ("Exame Negócios",     "https://exame.com/negocios/feed/"),
    ],
    "tecnologia": [
        ("g1 Tecnologia",  "https://g1.globo.com/rss/g1/tecnologia/"),
        ("Tecnoblog",      "https://tecnoblog.net/feed/"),
        ("Olhar Digital",  "https://olhardigital.com.br/feed/"),
    ],
    "politica": [
        ("g1 Política",   "https://g1.globo.com/rss/g1/politica/"),
        ("Agência Brasil", "https://agenciabrasil.ebc.com.br/rss/politica/feed.xml"),
    ],
    "mundo": [
        ("g1 Mundo",      "https://g1.globo.com/rss/g1/mundo/"),
        ("Agência Brasil", "https://agenciabrasil.ebc.com.br/rss/internacional/feed.xml"),
    ],
    "ciencia": [
        ("g1 Ciência",    "https://g1.globo.com/rss/g1/ciencia-e-saude/"),
    ],
}

NOMES_CATEGORIA = {
    "destaques": "Destaques",
    "regiao":    "São Paulo e região",
    "economia":  "Economia",
    "politica":  "Política e governo",
    "mundo":     "Notícias globais",
    "negocios":   "Negócios",
    "tecnologia": "Tecnologia",
    "ciencia":    "Ciência e saúde",
}

MAX_POR_CATEGORIA = 8           # quantas aparecem na tela, depois do filtro
MAX_BRUTO         = 40          # quantas guardar por categoria antes do filtro
JANELA_HORAS      = 36          # notícia mais velha que isso não entra
CABECALHO         = {"User-Agent": "Mozilla/5.0 (dash_financeiro; leitor RSS pessoal)"}


def _limpar(texto: str, limite: int = 220) -> str:
    texto = html.unescape(re.sub(r"<[^>]+>", " ", texto or ""))
    texto = re.sub(r"\s+", " ", texto).strip()
    return texto if len(texto) <= limite else texto[:limite].rsplit(" ", 1)[0] + "…"


def _data(entrada) -> datetime | None:
    for campo in ("published_parsed", "updated_parsed"):
        t = entrada.get(campo)
        if t:
            return datetime(*t[:6], tzinfo=timezone.utc)
    return None


def _chave(titulo: str) -> str:
    """Normaliza o título para achar a mesma notícia em jornais diferentes."""
    return re.sub(r"[^a-z0-9]", "", titulo.lower())[:60]


def _ler_feed(fonte: str, url: str) -> list[dict]:
    r = requests.get(url, headers=CABECALHO, timeout=15)
    r.raise_for_status()
    feed = feedparser.parse(r.content)
    if feed.bozo and not feed.entries:
        raise ValueError("feed inválido")
    itens = []
    for e in feed.entries:
        titulo = _limpar(e.get("title", ""), 200)
        link   = e.get("link")
        if not titulo or not link or not link.startswith(("http://", "https://")):
            continue
        itens.append({
            "titulo":    titulo,
            "link":      link,
            "fonte":     fonte,
            "resumo":    _limpar(e.get("summary", "")),
            "publicado": _data(e),
        })
    return itens


def buscar_noticias() -> dict:
    limite  = datetime.now(timezone.utc) - timedelta(hours=JANELA_HORAS)
    saida   = {"categorias": [], "falhas": []}
    for cat, feeds in FEEDS.items():
        vistos = set()   # a mesma manchete vinda de dois jornais aparece uma vez só
        itens  = []
        for fonte, url in feeds:
            try:
                itens.extend(_ler_feed(fonte, url))
            except Exception as e:
                saida["falhas"].append({"fonte": fonte, "url": url, "erro": str(e)[:120]})

        # mais recentes primeiro; sem data vai para o fim
        itens.sort(key=lambda i: i["publicado"] or datetime.min.replace(tzinfo=timezone.utc), reverse=True)

        escolhidos = []
        for i in itens:
            if i["publicado"] and i["publicado"] < limite:
                continue
            k = _chave(i["titulo"])
            if k in vistos:
                continue
            vistos.add(k)
            escolhidos.append({**i, "publicado": i["publicado"].isoformat() if i["publicado"] else None})
            if len(escolhidos) >= MAX_BRUTO:
                break

        saida["categorias"].append({
            "id":       cat,
            "nome":     NOMES_CATEGORIA.get(cat, cat),
            "noticias": escolhidos,
        })

    if not any(c["noticias"] for c in saida["categorias"]):
        raise RuntimeError("nenhum feed respondeu")
    return saida
