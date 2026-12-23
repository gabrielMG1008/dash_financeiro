# ═══════════════════════════════════════════
#  INVESTIMENTOS — Rotas Flask
# ═══════════════════════════════════════════
from flask import Blueprint, jsonify, request
import pandas as pd
from Back_end.paineis.investimento.routes.investimento.bola_de_neve import progresso_bola_de_neve as _bola_de_neve
from Back_end.data.repository import dados_bancarios
from Back_end.treatment.treatment import preparar_base_financeira
from Back_end.paineis.investimento.services.calculos import *
from Back_end.paineis.investimento.routes.investimento.carteira_service import (
    carteira_com_cotacao,
    cotas_por_ativo
)
from Back_end.data.proventos_service import proventos_registros
from Back_end.paineis.investimento.routes.investimento.reservaEmergencia import reserva_emergencia as _reserva_emergencia
from Back_end.paineis.investimento.services.tendencia_service import prever_patrimonio as _prever_patrimonio
from Back_end.paineis.investimento.routes.investimento.desempenho_service import desempenho_por_ativo as desempenho_por_ativo

bp = Blueprint("investimentos", __name__)

PATH_DADOS = r"F:\\Extratos\\data_NU_bank"
df = dados_bancarios(PATH_DADOS)
df = preparar_base_financeira(df)


@bp.route("/resumo")
def resumo():
    mes = request.args.get("mes")
    mes_ref = pd.Period(mes, freq="M")
    return jsonify({
        "patrimonio_total":    patrimonio_total(df),
        "patrimonio_aplicado": patrimonio_aplicado(df),
        "aportes_mes":         aportes_mes(df, mes_ref),
        "dividendos_mes":      dividendos_mes(df, mes_ref),
        "dividendos_total":    dividendos_total(df),
        "rentabilidade":       rentabilidade(df),
        "aporte_medio_mensal": aporte_medio_mensal(df),
    })


@bp.route("/carteira")
def carteira():
    """Distribuição do patrimônio por tipo de investimento."""
    return jsonify(patrimonio_por_tipo(df))


@bp.route("/carteira/detalhada")
def carteira_detalhada():
    """Carteira com cotação atual, rentabilidade e dividendos via yfinance."""
    try:
        dados = carteira_com_cotacao(df)
        return jsonify(dados)
    except Exception as e:
        return jsonify({"erro": str(e)}), 500


@bp.route("/carteira/ativos")
def ativos():
    """Lista de ativos com valor total investido por ticker."""
    cotas = cotas_por_ativo(df)
    return jsonify(list(cotas.values()))


@bp.route("/historico")
def historico():
    """Aportes mensais por categoria."""
    return jsonify(historico_aportes(df))


@bp.route("/historico/mensal")
def historico_mensal():
    """Total de aportes por mês."""
    return jsonify(historico_aportes_mensal(df))


@bp.route("/dividendos")
def dividendos():
    """Histórico mensal de proventos recebidos (extrato da B3)."""
    return jsonify(historico_dividendos(df))


@bp.route("/proventos/recebidos")
def proventos_recebidos():
    """Proventos recebidos, direto do extrato oficial da B3."""
    try:
        return jsonify(proventos_registros())
    except Exception as e:
        return jsonify({"erro": str(e)}), 500


# ── Rotas de dividendos identificados ────────────────────

from Back_end.paineis.investimento.routes.investimento.dividendos_service import (
    atribuir_dividendos,
    resumo_dividendos_por_ticker
)

@bp.route("/dividendos/identificados")
def dividendos_identificados():
    """Lista todos os proventos recebidos (extrato da B3)."""
    try:
        return jsonify(atribuir_dividendos(df))
    except Exception as e:
        return jsonify({"erro": str(e)}), 500


@bp.route("/dividendos/por-ticker")
def dividendos_por_ticker():
    """Total de proventos recebidos agrupado por ativo."""
    try:
        return jsonify(resumo_dividendos_por_ticker(df))
    except Exception as e:
        return jsonify({"erro": str(e)}), 500
    
# ── Rota bola de neve ─────────────────────────────────────

@bp.route("/bola-de-neve")
def bola_de_neve():
    """Progresso de autofinanciamento por ativo."""
    try:
        return jsonify(_bola_de_neve(df))
    except Exception as e:
        return jsonify({"erro": str(e)}), 500
    
# -- Rota emergencia
@bp.route("/reserva-emergencia")
def reserva_emergencia_route():
    try:
        return jsonify(_reserva_emergencia(df))
    except Exception as e:
        return jsonify({"erro": str(e)}), 500
    
@bp.route("/tendencia")
def tendencia():
    """Previsão de patrimônio para os próximos 3 meses (regressão linear + IPCA)."""
    try:
        df_mensal = (
            df.groupby("mes_ref")
            .agg({"Valor": "sum"})
            .reset_index()
            .sort_index()
        )
        df_mensal["saldo_acumulado"] = df_mensal["Valor"].cumsum()
        historico = df_mensal["saldo_acumulado"].tolist()

        resultado = _prever_patrimonio(historico, meses_futuro=3)
        return jsonify(resultado)
    except Exception as e:
        return jsonify({"erro": str(e)}), 500

@bp.route("/desempenho")
def desempenho():
    """TWR e XIRR por ativo — desempenho real vs desempenho do dinheiro."""
    try:
        return jsonify(desempenho_por_ativo())
    except Exception as e:
        return jsonify({"erro": str(e)}), 500

# ── Fase 3: comparativo com índices e risco ──────────────
from Back_end.paineis.investimento.routes.investimento.comparativo_service import comparar_carteira
from Back_end.paineis.investimento.routes.investimento.risco_service import risco_carteira
from Back_end.paineis.investimento.routes.investimento.renda_fixa_service import renda_fixa_vs_cdi


@bp.route("/comparativo")
def comparativo():
    """Sua carteira x CDI, IPCA e Ibovespa com o mesmo dinheiro nas mesmas datas."""
    try:
        return jsonify(comparar_carteira())
    except Exception as e:
        return jsonify({"erro": str(e)}), 500


@bp.route("/risco")
def risco():
    """Concentração, volatilidade e maior queda dos últimos 12 meses."""
    try:
        return jsonify(risco_carteira())
    except Exception as e:
        return jsonify({"erro": str(e)}), 500


@bp.route("/renda-fixa")
def renda_fixa():
    """Renda fixa e Tesouro x CDI, pelos extratos de custódia mensais."""
    try:
        return jsonify(renda_fixa_vs_cdi())
    except Exception as e:
        return jsonify({"erro": str(e)}), 500
