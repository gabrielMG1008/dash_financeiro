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
from Back_end.paineis.central.services import filtros
import copy

bp = Blueprint("central", __name__)

# Prazo de validade de cada bloco, em minutos
TTL = {"clima": 30, "indicadores": 60, "noticias": 60}


def _forcar() -> bool:
    return request.args.get("atualizar") in ("1", "true", "sim")


@bp.route("/clima")
def clima():
    return jsonify(com_cache("clima", TTL["clima"], buscar_clima, _forcar()))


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
