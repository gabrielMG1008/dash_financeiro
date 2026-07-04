# ═══════════════════════════════════════════
#  CATEGORIAS — Regras por palavra-chave
#  Cada regra tem: palavras-chave (lista) e categoria
#  A primeira regra que der match vence.
#  Edite à vontade para refletir seus dados reais.
# ═══════════════════════════════════════════

REGRAS = [
    # ── GANHOS ──────────────────────────────
    {
        "categoria": "Salário",
        "keywords": ["salario", "salário", "folha", "pagamento recebido","GABRIEL MATHEUS GONCALVES DOS SANTOS"]
    },
    {
        "categoria": "Pix Recebido",
        "keywords": ["transferência recebida pelo pix", "pix recebido"]
    },
    {
        "categoria": "Rendimento",
        "keywords": ["rendimento", "juros", "cdi", "yield"]
    },

    # ── INVESTIMENTOS ────────────────────────
    {
        "categoria": "FII",
        "keywords": ["compra de fii", "FII", "mxrf", "hglg", "xpml", "visc", "vgip","ITSA"]
    },
    {
        "categoria": "Ações",
        "keywords": ["compra de ação", "compra de ações", "bovespa", "b3"]
    },
    {
        "categoria": "Tesouro Direto",
        "keywords": ["tesouro direto", "tesouro selic", "tesouro ipca"]
    },

    # ── GASTOS DO DIA A DIA ──────────────────
    {
        "categoria": "Alimentação",
        "keywords": ["restaurante", "lanchonete", "ifood", "rappi", "uber eats",
                     "padaria", "mercado", "supermercado", "hortifruti"]
    },
    {
        "categoria": "Transporte",
        "keywords": ["uber", "99", "combustivel", "combustível", "posto",
                     "estacionamento", "metro", "metrô", "ônibus", "onibus"]
    },
    {
        "categoria": "Saúde",
        "keywords": ["farmácia", "farmacia", "drogaria", "hospital", "clínica",
                     "clinica", "médico", "medico", "plano de saúde"]
    },
    {
        "categoria": "Lazer",
        "keywords": ["cinema", "netflix", "spotify", "steam", "jogos",
                     "show", "teatro", "parque"]
    },
    {
        "categoria": "Educação",
        "keywords": ["escola", "faculdade", "curso", "udemy", "alura",
                     "mensalidade", "livro", "livraria", "Regiani Ap Goncalves Anduja"]
    },
    {
        "categoria": "Moradia",
        "keywords": ["aluguel", "condomínio", "condominio", "energia", "luz",
                     "água", "agua", "internet", "telefone"]
    },
    {
        "categoria": "Pix Enviado",
        "keywords": ["transferência enviada pelo pix", "pix enviado",
                     "pix marketplace", "mercado pago"]
    },
    {
        "categoria": "Cabelereiro",
        "keywords": ["Danilo Gabriel Moura de Jesus"]
    },
    # ── FALLBACK ─────────────────────────────
    {
        "categoria": "Outros",
        "keywords": []   # captura tudo que não foi categorizado
    },
]


def categorizar(descricao: str) -> str:
    """
    Retorna a categoria da transação com base na descrição.
    Case-insensitive. Primeira regra que der match vence.
    """
    if not descricao:
        return "Outros"

    desc = descricao.lower()

    for regra in REGRAS:
        for kw in regra["keywords"]:
            if kw.lower() in desc:
                return regra["categoria"]

    return "Outros"