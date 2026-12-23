# ═══════════════════════════════════════════
#  CENTRAL DE INTELIGÊNCIA — Rotas Flask
#  Fase 1: clima, indicadores e manchetes.
#  ?atualizar=1 ignora o cache e busca de novo.
# ═══════════════════════════════════════════
from flask import Blueprint, jsonify, request

from Back_end.paineis.central.services.cache import com_cache
from Back_end.paineis.central.services.clima import buscar_clima
from Back_end.paineis.central.services.indicadores import buscar_indicadores
from Back_end.paineis.central.services.noticias import buscar_noticias, MAX_POR_CATEGORIA
from Back_end.paineis.central.services import filtros, briefing
from Back_end.paineis.central.services.ia import provedores_configurados
import copy

bp = Blueprint("central", __name__)

# Prazo de validade de cada bloco, em minutos
TTL = {"clima": 30, "indicadores": 60, "noticias": 60, "ia": 180}


def _forcar() -> bool:
    return request.args.get("atualizar") in ("1", "true", "sim")


@bp.route("/clima")
def clima():
    # "clima_semana": nome novo para não reaproveitar o cache antigo, que só tinha o dia de hoje
    return jsonify(com_cache("clima_semana", TTL["clima"], buscar_clima, _forcar()))


@bp.route("/indicadores")
def indicadores():
    return jsonify(com_cache("indicadores", TTL["indicadores"], buscar_indicadores, _forcar()))


@bp.route("/noticias")
def noticias():
    # O cache guarda tudo que os jornais trouxeram; o filtro roda a cada pedido,
    # então "não me interessa" vale na hora, sem buscar os feeds de novo.
    bloco = copy.deepcopy(com_cache("noticias", TTL["noticias"], buscar_noticias, _forcar()))
    if bloco.get("dados"):
        bloco["dados"]["categorias"] = filtros.filtrar(bloco["dados"]["categorias"], MAX_POR_CATEGORIA)
    return jsonify(bloco)


def _noticias_filtradas() -> list[dict]:
    bloco = copy.deepcopy(com_cache("noticias", TTL["noticias"], buscar_noticias))
    if not bloco.get("dados"):
        raise RuntimeError(bloco.get("erro") or "sem notícias")
    return filtros.filtrar(bloco["dados"]["categorias"], MAX_POR_CATEGORIA)


def _sem_chave():
    return jsonify({"sem_chave": True, "dados": None, "coletado_em": None,
                    "desatualizado": False, "erro": None})


# ── Fase 2: IA ───────────────────────────────────────────
# Cada resposta fica guardada 3 h (ou até "Gerar de novo"): poucas chamadas por dia,
# bem dentro do plano grátis.
@bp.route("/resumo-ia")
def resumo_ia():
    if not provedores_configurados():
        return _sem_chave()
    return jsonify(com_cache("resumo_ia", TTL["ia"],
                             lambda: briefing.gerar_resumo_do_dia(_noticias_filtradas()), _forcar()))


@bp.route("/explicar")
def explicar():
    cat = request.args.get("categoria", "")
    if not cat.isidentifier():
        return jsonify({"erro": "categoria inválida"}), 400
    if not provedores_configurados():
        return _sem_chave()
    return jsonify(com_cache(f"explicar_{cat}", TTL["ia"],
                             lambda: briefing.explicar_categoria(_noticias_filtradas(), cat), _forcar()))


# ── Fase 3: notícias dos seus ativos (busca local) ───────
@bp.route("/meus-ativos")
def meus_ativos():
    from Back_end.paineis.investimento.routes.investimento.carteira_service import cotas_por_ativo
    from Back_end.paineis.central.services.meus_ativos import noticias_dos_ativos
    try:
        tickers = [t for t, c in cotas_por_ativo().items() if (c.get("cotas_atuais") or 0) > 0]
        bloco = com_cache("noticias", TTL["noticias"], buscar_noticias)
        if not bloco.get("dados"):
            return jsonify({"ativos": [], "erro": bloco.get("erro")})
        return jsonify({"ativos": noticias_dos_ativos(tickers, bloco["dados"]["categorias"]),
                        "coletado_em": bloco["coletado_em"]})
    except Exception as e:
        return jsonify({"ativos": [], "erro": str(e)}), 500


@bp.route("/noticias/rejeitar", methods=["POST"])
def noticias_rejeitar():
    d = request.get_json(silent=True) or {}
    if not d.get("link") or not d.get("titulo"):
        return jsonify({"erro": "informe titulo e link"}), 400
    filtros.rejeitar(d["titulo"], d["link"])
    return jsonify({"ok": True})


@bp.route("/noticias/restaurar", methods=["POST"])
def noticias_restaurar():
    d = request.get_json(silent=True) or {}
    if not d.get("link"):
        return jsonify({"erro": "informe o link"}), 400
    filtros.restaurar(d["link"])
    return jsonify({"ok": True})
