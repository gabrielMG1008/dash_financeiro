# ═══════════════════════════════════════════
#  CENTRAL — Resumo explicado pela IA (fase 2)
#
#  A IA recebe só as manchetes que já passaram pelo filtro,
#  numeradas. Ela devolve as fontes pelo NÚMERO, e o link
#  é colocado aqui no código: assim ela não consegue
#  inventar um link ou uma fonte que não existe.
# ═══════════════════════════════════════════
from Back_end.paineis.central.services import filtros
from Back_end.paineis.central.services.ia import perguntar_json

SISTEMA = """Você é a Central de Inteligência pessoal do Gabriel, que mora na região oeste da Grande São Paulo
(Itapevi, Barueri, Alphaville, Santana de Parnaíba, Cotia, Jandira). Ele investe em FIIs, ações brasileiras e renda fixa
(CDB, Selic, CDI). Assuntos prioritários para ele: economia, negócios e tecnologia; depois política que afete o
bolso e o que acontece em SP.

Regras obrigatórias:
1. Use SOMENTE as informações das notícias fornecidas. Não complete com conhecimento próprio, não invente números, datas,
   nomes ou fatos. Se a notícia não diz algo, escreva "a notícia não informa".
2. Separe fato de interpretação: "o_que_aconteceu" é só fato relatado; "quem_e_afetado", "impacto" e "oportunidade"
   são a sua interpretação e devem ser cautelosos ("pode", "tende a").
3. Política: neutro. Descreva o que foi decidido e o efeito prático, sem opinar sobre pessoas ou partidos.
4. "oportunidade": só oportunidades legítimas e concretas (ex.: renegociar dívida com juros menores, prazo para algum
   benefício). Se não houver uma clara, use null. Nunca recomende comprar ou vender um ativo específico.
5. Descarte o que não tem efeito prático (curiosidades, celebridades, crimes isolados, esporte), mesmo que esteja na lista.
6. Respostas curtas: cada campo com no máximo 2 frases. Português do Brasil.
7. "fontes" é a lista dos NÚMEROS das notícias usadas, como [3, 7].
Responda apenas com JSON válido."""

FORMATO = """Formato da resposta:
{"manchete": "uma frase que resume o dia",
 "itens": [{"titulo": "...", "categoria": "Economia|Negócios|Tecnologia|Política|Mundo|São Paulo|Ciência",
            "o_que_aconteceu": "...", "quem_e_afetado": "...", "impacto": "...",
            "oportunidade": "..." ou null, "fontes": [1, 2]}]}"""


def _lista_numerada(noticias: list[dict]) -> str:
    linhas = []
    for i, n in enumerate(noticias, 1):
        resumo = f" — {n['resumo']}" if n.get("resumo") else ""
        linhas.append(f"[{i}] ({n.get('_cat', '')}, {n['fonte']}) {n['titulo']}{resumo}")
    return "\n".join(linhas)


def _contexto_preferencias() -> str:
    rej = [r["titulo"] for r in filtros.rejeitadas()[-20:]]
    if not rej:
        return ""
    return ("\nO Gabriel marcou como SEM interesse notícias como estas (evite assuntos parecidos):\n- "
            + "\n- ".join(rej) + "\n")


def _montar_itens(resposta: dict, noticias: list[dict], max_itens: int) -> dict:
    itens = []
    for it in (resposta.get("itens") or [])[:max_itens]:
        fontes = []
        for num in it.get("fontes") or []:
            try:
                n = noticias[int(num) - 1]
            except (ValueError, IndexError, TypeError):
                continue   # número que não existe na lista: ignorado
            if all(f["link"] != n["link"] for f in fontes):
                fontes.append({"fonte": n["fonte"], "titulo": n["titulo"], "link": n["link"]})
        if not fontes:
            continue        # item sem fonte verificável não entra
        itens.append({
            "titulo":          str(it.get("titulo", ""))[:160],
            "categoria":       str(it.get("categoria", ""))[:30],
            "o_que_aconteceu": str(it.get("o_que_aconteceu", ""))[:500],
            "quem_e_afetado":  str(it.get("quem_e_afetado", ""))[:400],
            "impacto":         str(it.get("impacto", ""))[:400],
            "oportunidade":    (str(it["oportunidade"])[:400] if it.get("oportunidade") else None),
            "fontes":          fontes,
        })
    return {"manchete": str(resposta.get("manchete", ""))[:200], "itens": itens}


def _coletar(categorias: list[dict], ids: list[str] | None, por_cat: int) -> list[dict]:
    noticias, vistos = [], set()
    for cat in categorias:
        if ids and cat["id"] not in ids:
            continue
        for n in cat["noticias"][:por_cat]:
            for x in [n] + n.get("relacionadas", []):
                if x["link"] not in vistos:
                    vistos.add(x["link"])
                    noticias.append({**x, "_cat": cat["nome"]})
    return noticias


def gerar_resumo_do_dia(categorias: list[dict]) -> dict:
    # 4 por categoria (mais os "quem é" ligados a elas): pedido menor, resposta mais rápida
    preferidas = filtros.carregar_filtros().get("categorias_prioridade", [])
    cats = [c for c in categorias if c["id"] != "destaques"]
    cats.sort(key=lambda c: preferidas.index(c["id"]) if c["id"] in preferidas else len(preferidas))
    noticias = []
    for c in cats:   # 5 das preferidas, 3 das outras
        noticias += [n for n in _coletar([c], None, 5 if c["id"] in preferidas else 3)
                     if all(n["link"] != x["link"] for x in noticias)]
    if not noticias:
        raise RuntimeError("sem notícias para resumir")
    pedido = (f"Notícias de hoje (já filtradas):\n{_lista_numerada(noticias)}\n"
              f"{_contexto_preferencias()}\n"
              "Escolha as até 6 notícias com mais efeito prático na vida e no dinheiro do Gabriel, "
              "dando preferência a economia, negócios e tecnologia, "
              "e explique cada uma. Junte num item só as notícias que falam do mesmo assunto.\n" + FORMATO)
    resposta, servico = perguntar_json(SISTEMA, pedido)
    return {**_montar_itens(resposta, noticias, 6), "servico": servico}


def explicar_categoria(categorias: list[dict], cat_id: str) -> dict:
    cat = next((c for c in categorias if c["id"] == cat_id), None)
    if not cat:
        raise ValueError(f"categoria '{cat_id}' não existe")
    noticias = _coletar([cat], None, 6)
    if not noticias:
        raise RuntimeError("sem notícias nesta categoria")
    pedido = (f"Notícias de hoje da categoria {cat['nome']}:\n{_lista_numerada(noticias)}\n"
              f"{_contexto_preferencias()}\n"
              "Explique as notícias desta categoria que têm efeito prático (até 5), juntando as do mesmo assunto.\n"
              + FORMATO)
    resposta, servico = perguntar_json(SISTEMA, pedido)
    return {**_montar_itens(resposta, noticias, 5), "servico": servico, "categoria": cat["nome"]}
