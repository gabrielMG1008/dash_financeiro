# ═══════════════════════════════════════════
#  CENTRAL — Clima (Open-Meteo)
#  Gratuito, sem cadastro e sem chave.
#  Uma única chamada traz todas as cidades.
# ═══════════════════════════════════════════
import requests

URL = "https://api.open-meteo.com/v1/forecast"

# Região oeste da Grande São Paulo. Para trocar/adicionar, edite aqui.
LOCAIS = [
    {"nome": "Itapevi",              "lat": -23.5489, "lon": -46.9342},
    {"nome": "Barueri",              "lat": -23.5107, "lon": -46.8761},
    {"nome": "Alphaville",           "lat": -23.4956, "lon": -46.8485},
    {"nome": "Santana de Parnaíba",  "lat": -23.4440, "lon": -46.9179},
    {"nome": "Cotia",                "lat": -23.6039, "lon": -46.9190},
    {"nome": "Jandira",              "lat": -23.5275, "lon": -46.9025},
]

# Códigos WMO usados pelo Open-Meteo → descrição em português
CONDICOES = {
    0: "Céu limpo", 1: "Quase limpo", 2: "Parcialmente nublado", 3: "Nublado",
    45: "Neblina", 48: "Neblina com geada",
    51: "Garoa fraca", 53: "Garoa", 55: "Garoa forte",
    61: "Chuva fraca", 63: "Chuva", 65: "Chuva forte",
    66: "Chuva congelante", 67: "Chuva congelante forte",
    80: "Pancadas fracas", 81: "Pancadas de chuva", 82: "Pancadas fortes",
    95: "Trovoadas", 96: "Trovoadas com granizo", 99: "Trovoadas fortes com granizo",
}


def _recomendacao(maxima: float, minima: float, chuva_pct: int, codigo: int) -> str:
    dicas = []
    if chuva_pct >= 60 or codigo >= 80:
        dicas.append("leve guarda-chuva")
    elif chuva_pct >= 30:
        dicas.append("pode chover, vale ter guarda-chuva por perto")
    if maxima >= 30:
        dicas.append("dia quente, hidrate-se")
    if minima <= 14:
        dicas.append("leve um casaco para a manhã/noite")
    if codigo >= 95:
        dicas.append("risco de temporal no fim do dia")
    return (dicas[0][0].upper() + "; ".join(dicas)[1:] + ".") if dicas else "Dia tranquilo, sem cuidados especiais."


def buscar_clima() -> list[dict]:
    params = {
        "latitude":  ",".join(str(l["lat"]) for l in LOCAIS),
        "longitude": ",".join(str(l["lon"]) for l in LOCAIS),
        "current":   "temperature_2m,apparent_temperature,weather_code,precipitation",
        "daily":     "temperature_2m_max,temperature_2m_min,precipitation_probability_max,weather_code",
        "timezone":  "America/Sao_Paulo",
        "forecast_days": 7,
    }
    r = requests.get(URL, params=params, timeout=15)
    r.raise_for_status()
    resposta = r.json()
    if isinstance(resposta, dict):   # com um só local a API devolve objeto, não lista
        resposta = [resposta]

    resultado = []
    for local, d in zip(LOCAIS, resposta):
        atual  = d["current"]
        diario = d["daily"]
        maxima = round(diario["temperature_2m_max"][0])
        minima = round(diario["temperature_2m_min"][0])
        chuva  = int(diario["precipitation_probability_max"][0] or 0)
        codigo = int(diario["weather_code"][0])
        semana = []
        for k, dia in enumerate(diario["time"]):
            mx = round(diario["temperature_2m_max"][k])
            mn = round(diario["temperature_2m_min"][k])
            ch = int(diario["precipitation_probability_max"][k] or 0)
            cd = int(diario["weather_code"][k])
            semana.append({"data": dia, "maxima": mx, "minima": mn, "chuva_pct": ch, "codigo": cd,
                           "condicao": CONDICOES.get(cd, "—"), "recomendacao": _recomendacao(mx, mn, ch, cd)})
        resultado.append({
            "semana":        semana,
            "codigo_agora":  int(atual["weather_code"]),
            "codigo_dia":    codigo,
            "local":         local["nome"],
            "temperatura":   round(atual["temperature_2m"]),
            "sensacao":      round(atual["apparent_temperature"]),
            "condicao_agora": CONDICOES.get(int(atual["weather_code"]), "—"),
            "condicao_dia":  CONDICOES.get(codigo, "—"),
            "maxima":        maxima,
            "minima":        minima,
            "chuva_pct":     chuva,
            "recomendacao":  _recomendacao(maxima, minima, chuva, codigo),
        })
    return resultado
