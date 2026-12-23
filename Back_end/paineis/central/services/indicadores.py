# ═══════════════════════════════════════════
#  CENTRAL — Indicadores do dia
#  Banco Central (SGS): gratuito, sem chave.
#  Ibovespa: yfinance (^BVSP), que já é usado no dash.
# ═══════════════════════════════════════════
import requests
import yfinance as yf

URL_SGS = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados/ultimos/{n}?formato=json"

# Código da série no SGS → como mostrar
SERIES = {
    "selic":    {"codigo": 432,   "nome": "Selic (meta)",  "unidade": "% a.a."},
    "cdi":      {"codigo": 4389,  "nome": "CDI",           "unidade": "% a.a."},
    "ipca_12m": {"codigo": 13522, "nome": "IPCA 12 meses", "unidade": "%"},
    "dolar":    {"codigo": 1,     "nome": "Dólar (PTAX)",  "unidade": "R$"},
}


def _serie(codigo: int, n: int = 2) -> list[dict]:
    r = requests.get(URL_SGS.format(codigo=codigo, n=n), timeout=15)
    r.raise_for_status()
    return r.json()   # [{"data": "dd/mm/aaaa", "valor": "10.50"}, ...]


def _num(texto: str) -> float:
    return float(str(texto).replace(",", "."))


def buscar_indicadores() -> list[dict]:
    resultado = []
    for chave, s in SERIES.items():
        try:
            pontos = _serie(s["codigo"])
            ultimo = pontos[-1]
            valor  = _num(ultimo["valor"])
            anterior = _num(pontos[-2]["valor"]) if len(pontos) > 1 else None
            resultado.append({
                "chave":    chave,
                "nome":     s["nome"],
                "valor":    valor,
                "unidade":  s["unidade"],
                "variacao": round(valor - anterior, 4) if anterior is not None else None,
                "data":     ultimo["data"],
                "fonte":    "Banco Central (SGS)",
            })
        except Exception as e:
            resultado.append({"chave": chave, "nome": s["nome"], "erro": str(e)})

    try:
        fi = yf.Ticker("^BVSP").fast_info
        ultimo, anterior = fi.last_price, fi.previous_close
        if not ultimo or ultimo != ultimo:
            raise ValueError("sem cotação")
        resultado.append({
            "chave":    "ibovespa",
            "nome":     "Ibovespa",
            "valor":    round(ultimo),
            "unidade":  "pts",
            "variacao_pct": round((ultimo / anterior - 1) * 100, 2) if anterior else None,
            "data":     None,
            "fonte":    "Yahoo Finance",
        })
    except Exception as e:
        resultado.append({"chave": "ibovespa", "nome": "Ibovespa", "erro": str(e)})

    if all("erro" in i for i in resultado):
        raise RuntimeError("nenhum indicador respondeu")
    return resultado
