# ═══════════════════════════════════════════
#  TENDÊNCIA — Previsão de patrimônio com inflação
#  Usa regressão linear sobre o histórico de
#  saldo acumulado e aplica o IPCA (BCB) para
#  mostrar o poder de compra futuro real.
# ═══════════════════════════════════════════
import json
import urllib.request
import numpy as np
import pandas as pd


IPCA_URL = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados/ultimos/{n}?formato=json"


def _buscar_ipca(meses: int = 12) -> list[float]:
    """
    Busca os últimos N meses de IPCA mensal (%) do Banco Central.
    Retorna lista de valores decimais (ex: 0.45 = 0.45% no mês).
    """
    try:
        url = IPCA_URL.format(n=meses)
        with urllib.request.urlopen(url, timeout=8) as resp:
            dados = json.loads(resp.read().decode())
        return [float(d["valor"].replace(",", ".")) for d in dados]
    except Exception as e:
        print(f"⚠️ Erro ao buscar IPCA: {e}")
        return []


def _ipca_medio_mensal(meses: int = 12) -> float:
    """
    Retorna a média mensal do IPCA nos últimos N meses (em decimal, ex: 0.004 = 0.4%).
    Se a API falhar, usa um fallback conservador de 0.4% ao mês (~5% ao ano).
    """
    valores = _buscar_ipca(meses)
    if not valores:
        return 0.004  # fallback: ~0.4% ao mês
    media_pct = sum(valores) / len(valores)
    return media_pct / 100


def _regressao_linear(y: list[float]) -> tuple[float, float]:
    """
    Regressão linear simples: y = a + b*x
    Retorna (intercepto, inclinação).
    """
    x = np.arange(len(y))
    y = np.array(y)
    b, a = np.polyfit(x, y, 1)
    return a, b


def prever_patrimonio(saldo_acumulado: list[float], meses_futuro: int = 3) -> dict:
    """
    Prevê os próximos N meses de patrimônio usando regressão linear
    sobre o histórico, depois aplica o IPCA para mostrar o valor
    deflacionado (poder de compra real).

    Retorna:
        previsao_nominal   — valores previstos sem ajuste de inflação
        previsao_real       — valores previstos deflacionados pelo IPCA
        ipca_mensal_usado    — taxa de IPCA aplicada (decimal)
    """
    if len(saldo_acumulado) < 3:
        return {
            "previsao_nominal": [],
            "previsao_real":    [],
            "ipca_mensal_usado": 0.0,
        }

    intercepto, inclinacao = _regressao_linear(saldo_acumulado)
    n = len(saldo_acumulado)

    # Previsão nominal (sem inflação) para os próximos meses
    previsao_nominal = [
        round(intercepto + inclinacao * (n + i), 2)
        for i in range(meses_futuro)
    ]

    # IPCA médio mensal dos últimos 12 meses
    ipca_mensal = _ipca_medio_mensal(12)

    # Deflaciona: poder de compra real = nominal / (1 + ipca acumulado)
    previsao_real = []
    ipca_acumulado = 1.0
    for valor_nominal in previsao_nominal:
        ipca_acumulado *= (1 + ipca_mensal)
        valor_real = round(valor_nominal / ipca_acumulado, 2)
        previsao_real.append(valor_real)

    return {
        "previsao_nominal":  previsao_nominal,
        "previsao_real":     previsao_real,
        "ipca_mensal_usado": round(ipca_mensal * 100, 3),  # em % para exibição
    }