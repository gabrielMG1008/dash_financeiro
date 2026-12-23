# ═══════════════════════════════════════════
#  SIMULADORES — Rotas Flask
#  POST /simulador/investimento  {ticker, cotas, usar_saldo}
#  POST /simulador/compra        {valor, forma, parcelas, juros_mes_pct, descricao}
#  Só calculam; não compram nem salvam nada.
# ═══════════════════════════════════════════
from flask import Blueprint, jsonify, request

from Back_end.paineis.simulador.services.sim_investimento import simular_compra_ativo
from Back_end.paineis.simulador.services.sim_pessoal import simular_compra_pessoal

bp = Blueprint("simulador", __name__)


def _num(d, chave, padrao=0.0):
    try:
        return float(str(d.get(chave, padrao)).replace(",", "."))
    except (TypeError, ValueError):
        return padrao


@bp.route("/investimento", methods=["POST"])
def investimento():
    d = request.get_json(silent=True) or {}
    try:
        return jsonify(simular_compra_ativo(str(d.get("ticker", "")), int(_num(d, "cotas")),
                                            bool(d.get("usar_saldo", True))))
    except ValueError as e:
        return jsonify({"erro": str(e)}), 400
    except Exception as e:
        return jsonify({"erro": str(e)}), 500


@bp.route("/compra", methods=["POST"])
def compra():
    d = request.get_json(silent=True) or {}
    try:
        return jsonify(simular_compra_pessoal(
            _num(d, "valor"), str(d.get("forma", "avista")), int(_num(d, "parcelas", 1)),
            _num(d, "juros_mes_pct"), str(d.get("descricao", ""))))
    except ValueError as e:
        return jsonify({"erro": str(e)}), 400
    except Exception as e:
        return jsonify({"erro": str(e)}), 500
