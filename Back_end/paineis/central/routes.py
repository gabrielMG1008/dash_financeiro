# ═══════════════════════════════════════════
#  CENTRAL DE INTELIGÊNCIA — Rotas Flask
#  Fase 1: clima, indicadores e manchetes.
#  ?atualizar=1 ignora o cache e busca de novo.
# ═══════════════════════════════════════════
from flask import Blueprint, jsonify, request

from Back_end.paineis.central.services.cache import com_cache
from Back_end.paineis.central.services.clima import buscar_clima
from Back_end.paineis.central.services.indicadores import buscar_indicadores
from Back_end.paineis.central.services.noticias import buscar_noticias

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
    return jsonify(com_cache("noticias", TTL["noticias"], buscar_noticias, _forcar()))
