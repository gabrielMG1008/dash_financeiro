# ═══════════════════════════════════════════
#  CÂMBIO — Cotações em tempo real via yfinance
#  Usado para converter valores entre BRL, USD e EUR.
#  Cache simples em memória (10 min) para não
#  bater na API a cada requisição.
# ═══════════════════════════════════════════
import time
import yfinance as yf

_CACHE = {}
_CACHE_TTL = 600  # 10 minutos


def _buscar_cotacao(par: str, fallback: float) -> float:
    """
    Busca a cotação de um par de câmbio via yfinance.
    Ex: par='USDBRL=X' retorna quantos R$ vale 1 dólar.
    Usa cache de 10 minutos. Se a API falhar, usa o fallback.
    """
    agora = time.time()
    cache_entry = _CACHE.get(par)

    if cache_entry and (agora - cache_entry['timestamp']) < _CACHE_TTL:
        return cache_entry['valor']

    try:
        ticker = yf.Ticker(par)
        preco  = ticker.fast_info.last_price
        if preco and preco > 0:
            _CACHE[par] = {'valor': float(preco), 'timestamp': agora}
            return float(preco)
    except Exception as e:
        print(f"⚠️ Erro ao buscar cotação {par}: {e}")

    # Fallback: usa cache antigo se existir, senão valor padrão
    if cache_entry:
        return cache_entry['valor']
    return fallback


def cotacao_dolar() -> float:
    """Retorna quantos R$ vale 1 USD."""
    return _buscar_cotacao("USDBRL=X", fallback=5.20)


def cotacao_euro() -> float:
    """Retorna quantos R$ vale 1 EUR."""
    return _buscar_cotacao("EURBRL=X", fallback=5.60)


def taxa_cambio(moeda: str) -> float:
    """
    Retorna quantos R$ vale 1 unidade da moeda informada.
    BRL sempre retorna 1.0 (sem conversão).
    """
    moeda = (moeda or "BRL").upper()
    if moeda == "USD":
        return cotacao_dolar()
    if moeda == "EUR":
        return cotacao_euro()
    return 1.0


def converter_para_brl(valor: float, moeda: str) -> float:
    """Converte um valor de qualquer moeda para BRL."""
    return valor * taxa_cambio(moeda)


def converter_de_brl(valor_brl: float, moeda: str) -> float:
    """Converte um valor em BRL para a moeda informada."""
    taxa = taxa_cambio(moeda)
    return valor_brl / taxa if taxa > 0 else valor_brl