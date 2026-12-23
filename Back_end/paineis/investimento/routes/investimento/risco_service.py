# ═══════════════════════════════════════════
#  RISCO — concentração, volatilidade e maior queda
#
#  Concentração: quanto cada ativo e cada classe pesa
#  hoje, e o "número efetivo de ativos" (uma carteira de
#  10 ativos onde 1 pesa 90% se comporta como 1,2 ativo).
#
#  Volatilidade e maior queda: a carteira de HOJE (mesmas
#  quantidades) nos últimos 12 meses, comparada ao Ibovespa.
#  Mostra quanto ela costuma oscilar, não o que vai acontecer.
#  Tudo calculado aqui no computador.
# ═══════════════════════════════════════════
import math

import pandas as pd
import yfinance as yf

from Back_end.paineis.investimento.routes.investimento.carteira_service import cotas_por_ativo


# ── Segmentos: o que move cada ativo ─────────────────────
# Ativo que não está aqui entra como "não cadastrado"; acrescente em
# Back_end/paineis/central/preferencias/segmentos.json  ({"TICKER": "id_do_segmento"}).
SEGMENTOS = {
    "cri":        {"nome": "CRIs (FII de papel)",
                   "o_que_afeta": "calote de quem pegou o crédito e queda do CDI/IPCA, que reduz os rendimentos",
                   "equilibra": "FIIs de tijolo (logística, shoppings, lajes), que rendem com aluguel e não com juros"},
    "logistica":  {"nome": "FII de tijolo · logística",
                   "o_que_afeta": "galpões vazios (vacância) e renegociação de aluguel",
                   "equilibra": "FIIs de papel (CRIs) ou de outros segmentos de tijolo"},
    "shopping":   {"nome": "FII de tijolo · shoppings",
                   "o_que_afeta": "consumo fraco e lojas vazias",
                   "equilibra": "FIIs de papel (CRIs) ou de logística"},
    "lajes":      {"nome": "FII de tijolo · escritórios",
                   "o_que_afeta": "escritórios vazios e trabalho remoto",
                   "equilibra": "FIIs de papel (CRIs) ou de logística"},
    "hibrido":    {"nome": "FII híbrido",
                   "o_que_afeta": "mistura de aluguel e crédito",
                   "equilibra": "ações de setores fora do imobiliário"},
    "banco":      {"nome": "Bancos",
                   "o_que_afeta": "inadimplência, juros e o ritmo da economia",
                   "equilibra": "ações de outros setores, como energia, saneamento e consumo"},
    "energia":    {"nome": "Energia elétrica",
                   "o_que_afeta": "regulação do governo e falta de chuva",
                   "equilibra": "bancos, consumo ou FIIs de tijolo"},
    "petroleo":   {"nome": "Petróleo",
                   "o_que_afeta": "preço do petróleo, dólar e decisões do governo",
                   "equilibra": "energia elétrica, saneamento ou FIIs"},
    "mineracao":  {"nome": "Mineração",
                   "o_que_afeta": "preço do minério e economia da China",
                   "equilibra": "setores ligados ao Brasil, como energia e bancos"},
    "consumo":    {"nome": "Consumo",
                   "o_que_afeta": "renda das famílias e juros altos",
                   "equilibra": "energia, saneamento ou FIIs de papel"},
    "seguros":    {"nome": "Seguros",
                   "o_que_afeta": "juros e sinistros",
                   "equilibra": "ações de outros setores ou FIIs de tijolo"},
    "industria":  {"nome": "Indústria",
                   "o_que_afeta": "economia global e dólar",
                   "equilibra": "energia, bancos ou FIIs"},
}

TICKER_SEGMENTO = {
    "MXRF11": "cri", "VGIP11": "cri", "KNCR11": "cri", "KNIP11": "cri", "IRDM11": "cri", "CPTS11": "cri",
    "RECR11": "cri", "HGCR11": "cri", "KNSC11": "cri", "RBRR11": "cri",
    "HGLG11": "logistica", "BTLG11": "logistica", "XPLG11": "logistica", "VILG11": "logistica",
    "VISC11": "shopping", "XPML11": "shopping", "HGBS11": "shopping",
    "HGRE11": "lajes", "PVBI11": "lajes", "KNRI11": "hibrido",
    "ITSA4": "banco", "ITSA3": "banco", "ITUB4": "banco", "ITUB3": "banco", "BBDC4": "banco", "BBDC3": "banco",
    "BBAS3": "banco", "SANB11": "banco", "BPAC11": "banco",
    "TAEE11": "energia", "CMIG4": "energia", "EGIE3": "energia", "CPLE6": "energia", "TRPL4": "energia",
    "PETR4": "petroleo", "PETR3": "petroleo", "PRIO3": "petroleo", "VALE3": "mineracao",
    "ABEV3": "consumo", "WEGE3": "industria", "BBSE3": "seguros",
}


def _segmento(ticker: str) -> dict:
    import json, os
    arq = os.path.join(os.path.dirname(__file__), "..", "..", "..", "central", "preferencias", "segmentos.json")
    try:
        with open(arq, encoding="utf-8") as f:
            extra = json.load(f)
    except (OSError, ValueError):
        extra = {}
    sid = extra.get(ticker) or TICKER_SEGMENTO.get(ticker)
    if sid in SEGMENTOS:
        return {"id": sid, **SEGMENTOS[sid]}
    tipo = "FII" if ticker.endswith("11") else "Ação"
    return {"id": f"desconhecido_{ticker}", "nome": f"{tipo} (segmento não cadastrado)",
            "o_que_afeta": None, "equilibra": None, "sem_cadastro": True}


def _classe(ticker: str) -> str:
    # Final 11 é FII na B3 (também usado por units e ETFs, que aparecem aqui como "FII / unit")
    return "FII / unit" if ticker.endswith("11") else "Ações"


def _historico(ticker: str) -> pd.Series:
    simbolo = ticker if ticker.startswith("^") else f"{ticker}.SA"
    h = yf.Ticker(simbolo).history(period="1y")
    if h is None or h.empty:
        raise RuntimeError(f"sem histórico para {ticker}")
    s = h["Close"].dropna()
    s.index = pd.to_datetime(s.index).tz_localize(None).normalize()
    return s


def _vol_e_queda(serie: pd.Series) -> dict:
    ret = serie.pct_change().dropna()
    vol = float(ret.std() * math.sqrt(252) * 100) if len(ret) > 20 else None
    pico = serie.cummax()
    queda = (serie / pico - 1)
    fundo_data = queda.idxmin()
    pico_data = serie.loc[:fundo_data].idxmax()
    return {
        "volatilidade_pct": round(vol, 1) if vol is not None else None,
        "maior_queda_pct":  round(float(queda.min()) * 100, 1),
        "queda_de":         pico_data.date().isoformat(),
        "queda_ate":        fundo_data.date().isoformat(),
        "retorno_12m_pct":  round(float(serie.iloc[-1] / serie.iloc[0] - 1) * 100, 1),
    }


def risco_carteira() -> dict:
    cotas = {t: c for t, c in cotas_por_ativo().items() if (c.get("cotas_atuais") or 0) > 0}
    if not cotas:
        raise RuntimeError("sem ativos na carteira")

    historicos, falhas = {}, []
    for t in cotas:
        try:
            historicos[t] = _historico(t)
        except Exception as e:
            falhas.append(t)
            print(f"⚠️ Risco: {e}")

    # Peso pelo valor de hoje (último fechamento); sem histórico usa o preço médio
    valores = {}
    for t, c in cotas.items():
        preco = float(historicos[t].iloc[-1]) if t in historicos else float(c.get("preco_medio") or 0)
        valores[t] = float(c["cotas_atuais"]) * preco
    total = sum(valores.values()) or 1.0

    ativos = sorted(
        ({"ticker": t, "classe": _classe(t), "segmento": _segmento(t)["nome"],
          "valor": round(v, 2), "peso_pct": round(v / total * 100, 1)}
         for t, v in valores.items()),
        key=lambda a: a["valor"], reverse=True)

    # Exposição por segmento (o que move o dinheiro), do maior para o menor
    seg = {}
    for t, v in valores.items():
        info = _segmento(t)
        g = seg.setdefault(info["id"], {**info, "valor": 0.0, "ativos": []})
        g["valor"] += v
        g["ativos"].append(t)
    segmentos = sorted(seg.values(), key=lambda g: g["valor"], reverse=True)
    for g in segmentos:
        g["peso_pct"] = round(g["valor"] / total * 100, 1)
        g["valor"] = round(g["valor"], 2)

    classes = {}
    for a in ativos:
        classes[a["classe"]] = classes.get(a["classe"], 0) + a["peso_pct"]

    pesos = [v / total for v in valores.values()]
    efetivo = 1 / sum(p * p for p in pesos) if pesos else 0

    resultado = {
        "ativos":          ativos,
        "classes":         [{"classe": k, "peso_pct": round(v, 1)} for k, v in classes.items()],
        "maior_posicao":   ativos[0] if ativos else None,
        "segmentos":       segmentos,
        "ativos_efetivos": round(efetivo, 1),
        "total_ativos":    len(ativos),
        "carteira_12m":    None,
        "ibovespa_12m":    None,
        "sem_historico":   falhas,
    }

    if historicos:
        # Valor diário da carteira de hoje, só nos dias em que todos os ativos negociaram
        df = pd.DataFrame({t: s * float(cotas[t]["cotas_atuais"]) for t, s in historicos.items()}).dropna()
        if len(df) > 20:
            resultado["carteira_12m"] = _vol_e_queda(df.sum(axis=1))
    try:
        resultado["ibovespa_12m"] = _vol_e_queda(_historico("^BVSP"))
    except Exception as e:
        print(f"⚠️ Risco: {e}")

    return resultado
