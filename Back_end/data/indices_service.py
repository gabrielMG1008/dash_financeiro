# ═══════════════════════════════════════════
#  ÍNDICES DE REFERÊNCIA — CDI, IPCA e Ibovespa
#  Devolve, para cada índice, uma função
#  nivel(data) → valor do índice naquela data
#  (base 1 no início do período), para simular
#  "e se o mesmo dinheiro tivesse ido para lá".
#
#  CDI e IPCA: Banco Central (SGS), gratuito.
#  Ibovespa: Yahoo Finance (^BVSP).
#  Fica em memória até o fim do dia.
# ═══════════════════════════════════════════
import bisect
from datetime import date, datetime, timedelta

import requests
import yfinance as yf

URL_SGS = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados"
SERIE_CDI_DIARIO  = 12    # % ao dia
SERIE_IPCA_MENSAL = 433   # % no mês

_cache: dict = {}


def _sgs(codigo: int, inicio: date, fim: date) -> list[tuple[date, float]]:
    """Busca a série em blocos de até 10 anos (limite da API para séries diárias)."""
    pontos, ini = [], inicio
    while ini <= fim:
        ate = min(fim, ini + timedelta(days=3650))
        r = requests.get(URL_SGS.format(codigo=codigo), timeout=30, params={
            "formato": "json",
            "dataInicial": ini.strftime("%d/%m/%Y"),
            "dataFinal":   ate.strftime("%d/%m/%Y"),
        })
        if r.status_code == 404:   # período sem dados (ex.: mês ainda não divulgado)
            break
        r.raise_for_status()
        for p in r.json():
            pontos.append((datetime.strptime(p["data"], "%d/%m/%Y").date(),
                           float(str(p["valor"]).replace(",", "."))))
        ini = ate + timedelta(days=1)
    return pontos


class Indice:
    """Série de níveis (data, valor) com consulta 'último valor até a data'."""

    def __init__(self, nome: str, pontos: list[tuple[date, float]], atualizado_ate: date | None):
        self.nome = nome
        self.datas = [d for d, _ in pontos]
        self.valores = [v for _, v in pontos]
        self.atualizado_ate = atualizado_ate

    def nivel(self, d: date) -> float:
        i = bisect.bisect_right(self.datas, d) - 1
        return self.valores[max(i, 0)]

    def hoje(self) -> float:
        return self.valores[-1]


def _cdi(inicio: date, hoje: date) -> Indice:
    pontos, nivel = [(inicio - timedelta(days=1), 1.0)], 1.0
    taxas = _sgs(SERIE_CDI_DIARIO, inicio, hoje)
    for d, taxa in taxas:
        nivel *= 1 + taxa / 100
        pontos.append((d, nivel))
    return Indice("CDI", pontos, taxas[-1][0] if taxas else None)


def _ipca(inicio: date, hoje: date) -> Indice:
    """
    O IPCA é mensal: a taxa do mês é espalhada pelos dias do mês (juros compostos),
    então uma compra no meio do mês pega só a parte que falta. Meses ainda não
    divulgados ficam parados no último valor.
    """
    primeiro_mes = inicio.replace(day=1)
    meses = _sgs(SERIE_IPCA_MENSAL, primeiro_mes, hoje)
    pontos, nivel = [(primeiro_mes - timedelta(days=1), 1.0)], 1.0
    for d, taxa in meses:              # d = 1º dia do mês de referência
        prox = (d.replace(day=28) + timedelta(days=4)).replace(day=1)
        dias = (prox - d).days
        fator_dia = (1 + taxa / 100) ** (1 / dias)
        for k in range(dias):
            nivel *= fator_dia
            pontos.append((d + timedelta(days=k), nivel))
    # o último mês divulgado vale até o fim dele
    ultimo = pontos[-1][0] if meses else None
    return Indice("IPCA", pontos, ultimo)


def _ibovespa(inicio: date, hoje: date) -> Indice:
    hist = yf.Ticker("^BVSP").history(start=inicio - timedelta(days=7), end=hoje + timedelta(days=1))
    if hist is None or hist.empty:
        raise RuntimeError("sem histórico do Ibovespa")
    fech = hist["Close"].dropna()
    pontos = [(ts.date(), float(v)) for ts, v in fech.items()]
    return Indice("Ibovespa", pontos, pontos[-1][0])


def indices_desde(inicio: date) -> dict[str, Indice | str]:
    """{'CDI': Indice, 'IPCA': Indice, 'Ibovespa': Indice}; um índice que falhar vem como texto do erro."""
    hoje = date.today()
    chave = (inicio, hoje)
    if chave in _cache:
        return _cache[chave]
    resultado = {}
    for nome, func in (("CDI", _cdi), ("IPCA", _ipca), ("Ibovespa", _ibovespa)):
        try:
            resultado[nome] = func(inicio, hoje)
        except Exception as e:
            print(f"⚠️ Índices: falha ao buscar {nome}: {e}")
            resultado[nome] = str(e)
    if all(isinstance(v, Indice) for v in resultado.values()):   # falha não fica guardada
        _cache.clear()
        _cache[chave] = resultado
    return resultado
