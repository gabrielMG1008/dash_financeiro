# ═══════════════════════════════════════════
#  CENTRAL — Filtro de notícias
#
#  Camada 1 · regras fixas: vídeos, programação de TV,
#            notícias regionais de fora da sua região.
#  Camada 2 · "Quem é fulano": só fica se houver no dia uma
#            notícia que explique por que ele importa; aí
#            aparece logo abaixo dela, como complemento.
#  Camada 3 · suas preferências (preferencias/filtros.json)
#            e o botão "não me interessa", que aprende com
#            as notícias que você rejeita.
#
#  Nada é apagado: o que sai vai para "ocultas", com o
#  motivo, para você conferir se o filtro errou.
# ═══════════════════════════════════════════
import json
import os
import re
import threading
import unicodedata
from datetime import datetime

PASTA_PREF   = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "preferencias")
ARQ_FILTROS  = os.path.join(PASTA_PREF, "filtros.json")
ARQ_REJEIT   = os.path.join(PASTA_PREF, "rejeitadas.json")

_lock = threading.Lock()

FILTROS_PADRAO = {
    "palavras_bloqueadas": [],
    "regioes_g1_permitidas": ["sp"],
    "cidades_prioridade": ["Itapevi", "Barueri", "Alphaville", "Santana de Parnaíba",
                           "Cotia", "Jandira", "Osasco", "Carapicuíba"],
    "semelhanca_rejeitada": 0.45,
    "categorias_prioridade": ["economia", "negocios", "tecnologia"],
}

# Palavras que não dizem nada sobre o assunto
STOP = set("""
a o as os um uma uns umas de da do das dos em na no nas nos por para pra com sem sob sobre
e ou que se ao aos à às pelo pela pelos pelas entre ate até apos após contra como mais menos
muito muita ja já nao não sim seu sua seus suas ele ela eles elas isso esse essa este esta
diz dizem afirma vai vao vão ser sao são foi era tem ter quem qual quais onde quando porque
anuncia anunciado anunciada nesta neste hoje ontem amanha amanhã apos the post appeared first
""".split())

# Nomes próprios muito genéricos para servir de "contexto"
GENERICOS = {"brasil", "governo", "federal", "estado", "nacional", "pais", "mundo", "sao", "paulo",
             "quem", "saiba", "conheca", "veja", "entenda"}

RE_FORMATO = [
    (re.compile(r"^\s*(v[íi]deos?|ao vivo|assista|ou[çc]a|podcast|playlist)\b", re.I), "vídeo ou áudio"),
    (re.compile(r"\b(eptv|tv tem|tv tribuna|tv integra[çc][ãa]o|rpc|nsc tv)\b", re.I), "programa de TV regional"),
    (re.compile(r"\bde (segunda|ter[çc]a|quarta|quinta|sexta)(-feira)?, \d{1,2} de \w+ de \d{4}\b", re.I),
     "edição de telejornal"),
    (re.compile(r"\b(hor[óo]scopo|signos?|resultado d[ao] (mega-sena|quina|lotof[áa]cil|lotomania))\b", re.I),
     "horóscopo ou loteria"),
]
RE_URL_VIDEO = re.compile(r"/(video|videos|playlist|ao-vivo)/", re.I)
RE_G1_REGIAO = re.compile(r"g1\.globo\.com/([a-z]{2})/([a-z0-9-]+)/", re.I)
RE_QUEM_E    = re.compile(r"^\s*(saiba )?(quem (é|e|são|sao|foi|era)|conhe[çc]a)\b", re.I)
RE_RODAPE    = re.compile(r"\s*The post .*? appeared first on .*$", re.I | re.S)


# ── Preferências ─────────────────────────────────────────
def _ler_json(caminho, padrao):
    try:
        with open(caminho, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return padrao


def _gravar_json(caminho, conteudo):
    os.makedirs(PASTA_PREF, exist_ok=True)
    tmp = caminho + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(conteudo, f, ensure_ascii=False, indent=2)
    os.replace(tmp, caminho)


def carregar_filtros() -> dict:
    if not os.path.exists(ARQ_FILTROS):
        _gravar_json(ARQ_FILTROS, FILTROS_PADRAO)   # cria o arquivo para você editar
    return {**FILTROS_PADRAO, **_ler_json(ARQ_FILTROS, {})}


def rejeitadas() -> list[dict]:
    return _ler_json(ARQ_REJEIT, [])


def rejeitar(titulo: str, link: str) -> None:
    with _lock:
        lista = rejeitadas()
        if not any(r["link"] == link for r in lista):
            lista.append({"titulo": titulo, "link": link,
                          "quando": datetime.now().isoformat(timespec="seconds")})
            _gravar_json(ARQ_REJEIT, lista[-500:])   # guarda as 500 mais recentes


def restaurar(link: str) -> None:
    with _lock:
        _gravar_json(ARQ_REJEIT, [r for r in rejeitadas() if r["link"] != link])


# ── Texto ────────────────────────────────────────────────
def _sem_acento(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn")


def _palavras(titulo: str) -> set[str]:
    t = _sem_acento(titulo.lower())
    return {p for p in re.findall(r"[a-z0-9]{3,}", t) if p not in STOP}


def _nomes_proprios(titulo: str) -> set[str]:
    """Palavras com inicial maiúscula (exceto a 1ª do título), sem acento e em minúsculas."""
    tokens = re.findall(r"\b[A-ZÁÉÍÓÚÂÊÔÃÕÇ][\wÀ-ÿ]{2,}", titulo)
    primeira = re.match(r"\s*(\w+)", titulo)
    nomes = {_sem_acento(t.lower()) for t in tokens}
    if primeira:
        nomes.discard(_sem_acento(primeira.group(1).lower()))
    return nomes - GENERICOS


def _pessoa_do_quem_e(titulo: str) -> set[str]:
    """Em 'Quem é Fulano de Tal, economista...' devolve {'fulano', 'tal'}."""
    resto = RE_QUEM_E.sub("", titulo, count=1)
    nome = re.split(r"[,:;–—-]| que | o | a | anunciad", resto, maxsplit=1)[0]
    return {_sem_acento(p.lower()) for p in re.findall(r"[\wÀ-ÿ]{3,}", nome)}


def semelhanca(a: set, b: set) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / min(len(a), len(b))


# ── Filtro ───────────────────────────────────────────────
def filtrar(categorias: list[dict], max_por_categoria: int) -> list[dict]:
    """
    Recebe [{id, nome, noticias:[...]}] com tudo que os feeds trouxeram e devolve
    a mesma lista com 'noticias' já filtradas (e 'relacionadas' dentro delas) e 'ocultas'.
    """
    prefs   = carregar_filtros()
    bloq    = [_sem_acento(p.lower()) for p in prefs.get("palavras_bloqueadas", []) if p.strip()]
    regioes = {r.lower().strip("/") for r in prefs.get("regioes_g1_permitidas", [])}
    limiar  = float(prefs.get("semelhanca_rejeitada", 0.45))
    rejeit  = rejeitadas()
    links_rejeitados = {r["link"] for r in rejeit}
    palavras_rejeit  = [_palavras(r["titulo"]) for r in rejeit]

    def motivo_fixo(n: dict) -> str | None:
        titulo, link = n["titulo"], n["link"]
        if link in links_rejeitados:
            return "você marcou como não interessa"
        for rx, motivo in RE_FORMATO:
            if rx.search(titulo):
                return motivo
        if RE_URL_VIDEO.search(link):
            return "vídeo ou áudio"
        m = RE_G1_REGIAO.search(link)
        if m and not any(f"{m.group(1)}/{m.group(2)}".lower().startswith(r) for r in regioes):
            return f"notícia regional ({m.group(1).upper()} · {m.group(2).replace('-', ' ')})"
        t = _sem_acento(titulo.lower())
        for p in bloq:
            if p in t:
                return f"palavra bloqueada: {p}"
        pal = _palavras(titulo)
        for pr in palavras_rejeit:
            if len(pal & pr) >= 2 and semelhanca(pal, pr) >= limiar:
                return "parecida com uma que você rejeitou"
        return None

    # 1ª passada: regras fixas; separa os "Quem é"
    for cat in categorias:
        cat["ocultas"], cat["_quem_e"], ok = [], [], []
        for n in cat["noticias"]:
            n["resumo"] = RE_RODAPE.sub("", n.get("resumo") or "").strip()
            motivo = motivo_fixo(n)
            if motivo:
                cat["ocultas"].append({**n, "motivo": motivo})
            elif RE_QUEM_E.search(n["titulo"]):
                cat["_quem_e"].append(n)
            else:
                ok.append({**n, "relacionadas": []})
        cat["noticias"] = ok

    # 2ª passada: cada "Quem é" procura uma notícia de contexto (em qualquer categoria)
    todas = [n for cat in categorias for n in cat["noticias"]]
    for cat in categorias:
        for q in cat.pop("_quem_e"):
            pessoa = _pessoa_do_quem_e(q["titulo"])
            pistas = _nomes_proprios(q["titulo"]) - pessoa
            contexto = None
            # procura primeiro na própria categoria, depois nas outras
            for n in cat["noticias"] + todas:
                nomes_n = _nomes_proprios(n["titulo"]) | _palavras(n["titulo"])
                if pistas & nomes_n:
                    contexto = n
                    break
            if contexto:
                chave = _sem_acento(q["titulo"].lower())[:80]
                if all(_sem_acento(r["titulo"].lower())[:80] != chave for r in contexto["relacionadas"]):
                    contexto["relacionadas"].append(q)   # o mesmo "quem é" de outro jornal não repete
            else:
                cat["ocultas"].append({**q, "motivo": "\"quem é\" sem notícia que explique o contexto"})

    # 3ª passada: preferência para a sua região
    cidades = [_sem_acento(c.lower()) for c in prefs.get("cidades_prioridade", []) if c.strip()]

    def prioridade(n: dict) -> int:
        texto = _sem_acento(f"{n['titulo']} {n.get('resumo', '')}".lower())
        if any(re.search(rf"\b{re.escape(c)}\b", texto) for c in cidades):
            n["local"] = "sua cidade"
            return 0
        m = RE_G1_REGIAO.search(n["link"])
        if m and m.group(1).lower() == "sp":
            n["local"] = "SP"
            return 1
        return 2

    # Destaques = o que os feeds gerais trouxeram + as 2 primeiras de cada categoria.
    # Assim ela nunca fica vazia só porque o feed geral veio cheio de vídeo/regional.
    # Categorias que você mais quer ver entram com 3 notícias e na frente; as outras, com 1.
    dest = next((c for c in categorias if c["id"] == "destaques"), None)
    preferidas = [c for c in prefs.get("categorias_prioridade", [])]
    if dest is not None:
        ja = {_sem_acento(n["titulo"].lower())[:80] for n in dest["noticias"]}
        outras = [c for c in categorias if c is not dest]
        outras.sort(key=lambda c: preferidas.index(c["id"]) if c["id"] in preferidas else len(preferidas))
        extras = []
        for cat in outras:
            ordenadas = sorted(cat["noticias"], key=lambda n: 0 if prioridade(n) == 0 else 1)
            for n in ordenadas[:3 if cat["id"] in preferidas else 1]:
                k = _sem_acento(n["titulo"].lower())[:80]
                if k not in ja:
                    ja.add(k)
                    extras.append({**n, "categoria": cat["nome"]})
        # o feed geral costuma vir com o que menos interessa: as preferidas vêm antes dele
        dest["noticias"] = extras + dest["noticias"]

    for cat in categorias:
        # sort estável: dentro de cada nível continua a ordem por horário
        # Nas outras categorias só a sua cidade sobe (SP marcado, mas sem passar na
        # frente de notícia nacional); em "São Paulo e região", cidade e depois SP.
        if cat["id"] == "regiao":
            cat["noticias"].sort(key=prioridade)
        else:
            cat["noticias"].sort(key=lambda n: 0 if prioridade(n) == 0 else 1)
        cat["noticias"] = cat["noticias"][:max_por_categoria]
    return categorias
