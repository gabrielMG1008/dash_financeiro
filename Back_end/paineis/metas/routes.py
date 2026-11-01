# ═══════════════════════════════════════════
#  METAS — Rotas Flask
# ═══════════════════════════════════════════
from flask import Blueprint, jsonify, request
import pandas as pd
from Back_end.data.dados_cache import carregar_df
from Back_end.data.repository import dados_bancarios
from Back_end.treatment.treatment import preparar_base_financeira
from Back_end.paineis.pessoal.services.calculos import saldo_atual
from Back_end.paineis.metas.models import Objetivo
from Back_end.paineis.metas import repository as repo
from Back_end.paineis.metas.services.calculos import resumo_metas, progresso_objetivo

bp = Blueprint("metas", __name__)

PATH_DADOS = r"F:\Extratos\data_NU_bank"


def _saldo() -> float:
    """Saldo atual do painel pessoal (usa o cache dos dados)."""
    return float(saldo_atual(carregar_df(PATH_DADOS)))


# ── GET /metas/resumo ────────────────────────────────────
@bp.route("/resumo")
def resumo():
    """Retorna % global, por painel, objetivo em foco e lista completa."""
    try:
        return jsonify(resumo_metas(_saldo()))
    except Exception as e:
        return jsonify({"erro": str(e)}), 500


# ── GET /metas/objetivos ─────────────────────────────────
@bp.route("/objetivos")
def listar():
    """Lista todos os objetivos com progresso."""
    try:
        saldo = _saldo()
        objetivos = repo.listar()
        return jsonify([progresso_objetivo(o, saldo) for o in objetivos])
    except Exception as e:
        return jsonify({"erro": str(e)}), 500


# ── POST /metas/objetivos ────────────────────────────────
@bp.route("/objetivos", methods=["POST"])
def criar():
    dados = request.get_json()
    if not dados or not dados.get("nome"):
        return jsonify({"erro": "nome é obrigatório"}), 400

    objetivo = Objetivo(
        nome   = dados["nome"],
        custo  = float(dados["custo"]) if dados.get("custo") else None,   # opcional
        painel = dados.get("painel", "pessoal"),
        moeda  = dados.get("moeda", "BRL"),
        peso   = float(dados.get("peso", 1)),
        prazo  = dados.get("prazo") or None,
    )
    repo.criar(objetivo)
    return jsonify(objetivo.to_dict()), 201


# ── PUT /metas/objetivos/<id> ────────────────────────────
@bp.route("/objetivos/<id>", methods=["PUT"])
def atualizar(id):
    """Edita nome, custo ou painel de um objetivo."""
    dados = request.get_json()
    objetivo = repo.atualizar(id, dados)
    if not objetivo:
        return jsonify({"erro": "objetivo não encontrado"}), 404
    return jsonify(objetivo.to_dict())


# ── POST /metas/objetivos/<id>/foco ─────────────────────
@bp.route("/objetivos/<id>/foco", methods=["POST"])
def definir_foco(id):
    """Define qual objetivo está em foco (desmarca todos os outros)."""
    objetivo = repo.definir_foco(id)
    if not objetivo:
        return jsonify({"erro": "objetivo não encontrado"}), 404
    return jsonify(objetivo.to_dict())


# ── POST /metas/objetivos/<id>/concluir ─────────────────
@bp.route("/objetivos/<id>/concluir", methods=["POST"])
def concluir(id):
    """Marca objetivo como concluído e registra a data."""
    objetivo = repo.concluir(id)
    if not objetivo:
        return jsonify({"erro": "objetivo não encontrado"}), 404
    return jsonify(objetivo.to_dict())


# ── DELETE /metas/objetivos/<id> ────────────────────────
@bp.route("/objetivos/<id>", methods=["DELETE"])
def deletar(id):
    """Remove um objetivo."""
    if not repo.deletar(id):
        return jsonify({"erro": "objetivo não encontrado"}), 404
    return jsonify({"ok": True})