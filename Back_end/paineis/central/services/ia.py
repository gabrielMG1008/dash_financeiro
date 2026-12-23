# ═══════════════════════════════════════════
#  CENTRAL — Conexão com a IA (nuvem, plano grátis)
#
#  Usa o primeiro serviço que tiver chave no arquivo .env
#  (na raiz do projeto, fora do GitHub):
#     GEMINI_API_KEY=...      (Google AI Studio)
#     GROQ_API_KEY=...        (console.groq.com) — reserva
#  Se um falhar (limite do plano grátis, fora do ar), tenta o outro.
#
#  Só texto de notícias públicas é enviado. Nenhum dado
#  da sua carteira ou do seu extrato passa por aqui.
# ═══════════════════════════════════════════
import json
import os
import re
import time

import requests

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
ARQ_ENV = os.path.join(RAIZ, ".env")

# O modelo do Gemini é descoberto sozinho (o Google troca os nomes com frequência).
# Para fixar um, ponha GEMINI_MODELO=... no .env.
MODELO_GROQ   = "llama-3.3-70b-versatile"


class SemChave(Exception):
    """Nenhuma chave configurada no .env."""


def _env() -> dict:
    """Lê o .env (formato CHAVE=valor) sem precisar de biblioteca extra."""
    valores = {}
    try:
        with open(ARQ_ENV, encoding="utf-8") as f:
            for linha in f:
                linha = linha.strip()
                if not linha or linha.startswith("#") or "=" not in linha:
                    continue
                k, v = linha.split("=", 1)
                valores[k.strip()] = v.strip().strip('"').strip("'")
    except OSError:
        pass
    # variáveis do sistema também valem (e têm prioridade)
    for k in ("GEMINI_API_KEY", "GROQ_API_KEY", "GEMINI_MODELO", "GROQ_MODELO"):
        if os.environ.get(k):
            valores[k] = os.environ[k]
    return valores


def _json_da_resposta(texto: str) -> dict:
    texto = texto.strip()
    texto = re.sub(r"^```(?:json)?\s*|\s*```$", "", texto)   # alguns modelos embrulham em ```json
    try:
        return json.loads(texto)
    except ValueError:
        m = re.search(r"\{.*\}", texto, re.S)
        if not m:
            raise ValueError("a IA não devolveu JSON")
        return json.loads(m.group(0))


_modelos: list[str] = []          # descobertos, do preferido para o reserva
_modelo_descoberto: str | None = None   # o que respondeu por último


def _versao(nome: str) -> tuple:
    """'gemini-3.1-flash' → (3, 1); usado para preferir a versão mais nova."""
    m = re.search(r"gemini-(\d+)(?:\.(\d+))?", nome)
    return (int(m.group(1)), int(m.group(2) or 0)) if m else (0, 0)


def descobrir_modelos_gemini(chave: str, forcar: bool = False) -> list[str]:
    """
    Pergunta ao Google quais modelos a chave pode usar. Ordem de preferência:
    "flash" estáveis do mais novo ao mais velho, depois os "flash-lite".
    Fica guardado enquanto o dash estiver aberto.
    """
    global _modelos
    if _modelos and not forcar:
        return _modelos
    r = requests.get("https://generativelanguage.googleapis.com/v1beta/models",
                     params={"key": chave, "pageSize": 200}, timeout=30)
    r.raise_for_status()
    evitar = ("preview", "exp", "thinking", "image", "tts", "audio", "live", "embedding", "vision")
    flash, lite, outros = [], [], []
    for m in r.json().get("models", []):
        nome = m.get("name", "").removeprefix("models/")
        if "generateContent" not in m.get("supportedGenerationMethods", []) or not nome.startswith("gemini"):
            continue
        if any(p in nome for p in evitar):
            continue
        if "flash" in nome:
            (lite if "lite" in nome else flash).append(nome)
        else:
            outros.append(nome)
    ordem = lambda lst: sorted(lst, key=lambda n: (_versao(n), -len(n)), reverse=True)
    _modelos = ordem(flash) + ordem(lite) + ordem(outros)
    if not _modelos:
        raise RuntimeError("Gemini: a chave não tem nenhum modelo de texto disponível")
    print(f"ℹ️ Central/IA: modelos disponíveis, na ordem de uso: {', '.join(_modelos[:3])}")
    return _modelos


def _status(e: Exception) -> int | None:
    resp = getattr(e, "response", None)
    return resp.status_code if resp is not None else None


def _tentar_modelo(chave: str, nome: str, sistema: str, pedido: str):
    """Tenta um modelo até 3 vezes se o Google estiver sobrecarregado. Devolve (resposta, erro)."""
    erro = None
    for espera in (0, 3, 8):
        if espera:
            time.sleep(espera)
        try:
            return _gemini_chamar(chave, nome, sistema, pedido), None
        except requests.HTTPError as e:
            erro = e
            if _status(e) in (500, 502, 503, 504):
                print(f"⚠️ Central/IA: {nome} sobrecarregado ({_status(e)}), tentando de novo…")
                continue
            return None, e        # 404, 400, 403, 429: insistir não adianta
        except requests.Timeout as e:             # modelo lento demais: o próximo pode ser mais rápido
            print(f"⚠️ Central/IA: {nome} demorou demais, passando para o próximo modelo")
            return None, e
        except requests.RequestException as e:   # sem internet
            return None, e
    return None, erro


def _gemini(chave: str, modelo: str | None, sistema: str, pedido: str) -> dict:
    """
    503/500 (Google sobrecarregado): espera e tenta de novo; se continuar,
    passa para o próximo modelo da lista. 404 (modelo aposentado): pula para
    o próximo e, se nenhum servir, busca a lista de novo. 429 (limite grátis)
    ou erro de chave: desiste na hora (e o Groq assume, se configurado).
    """
    global _modelo_descoberto
    erro = None
    for rodada in (1, 2):
        candidatos = [modelo] if modelo else descobrir_modelos_gemini(chave, forcar=(rodada == 2))[:3]
        aposentado = False
        for nome in candidatos:
            resposta, erro = _tentar_modelo(chave, nome, sistema, pedido)
            if resposta is not None:
                _modelo_descoberto = nome
                return resposta
            st = _status(erro)
            if st == 404:
                aposentado = True
                continue
            if st in (500, 502, 503, 504) or isinstance(erro, requests.Timeout):
                continue
            raise erro
        if modelo or not aposentado:
            break

    if modelo and _status(erro) == 404:
        raise RuntimeError(f"Gemini: o modelo '{modelo}' do GEMINI_MODELO no .env não existe mais; "
                           "apague essa linha para o dash escolher sozinho")
    if _status(erro) in (500, 502, 503, 504):
        raise RuntimeError("Gemini: servidores do Google sobrecarregados agora; "
                           "tente 'gerar de novo' em alguns minutos")
    if isinstance(erro, requests.Timeout):
        raise RuntimeError("Gemini: os modelos demoraram demais para responder; "
                           "tente 'gerar de novo' em alguns minutos")
    raise erro


_rejeitam_raciocinio: set[str] = set()   # modelos que recusaram a configuração de raciocínio


def _config_raciocinio(modelo: str) -> dict | None:
    """
    Os modelos novos "pensam" antes de responder, o que é lento e desnecessário
    para resumir notícias. Pede o mínimo de raciocínio.
    """
    if modelo in _rejeitam_raciocinio:
        return None
    v = _versao(modelo)
    if v >= (3, 0):
        return {"thinkingLevel": "low"}
    if v >= (2, 5) and "pro" not in modelo:
        return {"thinkingBudget": 0}
    return None


def _gemini_chamar(chave: str, modelo: str, sistema: str, pedido: str) -> dict:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent"
    config = {"temperature": 0.3, "responseMimeType": "application/json", "maxOutputTokens": 8192}
    raciocinio = _config_raciocinio(modelo)
    if raciocinio:
        config["thinkingConfig"] = raciocinio
    corpo = {
        "systemInstruction": {"parts": [{"text": sistema}]},
        "contents": [{"role": "user", "parts": [{"text": pedido}]}],
        "generationConfig": config,
    }
    # 10 s para conectar, até 120 s esperando a resposta
    r = requests.post(url, params={"key": chave}, json=corpo, timeout=(10, 120))
    if r.status_code == 400 and raciocinio and "think" in r.text.lower():
        _rejeitam_raciocinio.add(modelo)          # este modelo não aceita: repete sem
        return _gemini_chamar(chave, modelo, sistema, pedido)
    if r.status_code == 429:
        raise RuntimeError("Gemini: limite do plano grátis atingido")
    r.raise_for_status()
    partes = r.json()["candidates"][0]["content"]["parts"]
    # ignora as partes de "pensamento", fica só com a resposta
    return _json_da_resposta("".join(p.get("text", "") for p in partes if not p.get("thought")))


def _groq(chave: str, modelo: str, sistema: str, pedido: str) -> dict:
    r = requests.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": f"Bearer {chave}"},
        json={
            "model": modelo,
            "temperature": 0.3,
            "response_format": {"type": "json_object"},
            "messages": [{"role": "system", "content": sistema},
                         {"role": "user", "content": pedido}],
        },
        timeout=90,
    )
    if r.status_code == 429:
        raise RuntimeError("Groq: limite do plano grátis atingido")
    r.raise_for_status()
    return _json_da_resposta(r.json()["choices"][0]["message"]["content"])


def provedores_configurados() -> list[str]:
    env = _env()
    return [nome for nome, k in (("Gemini", "GEMINI_API_KEY"), ("Groq", "GROQ_API_KEY")) if env.get(k)]


def perguntar_json(sistema: str, pedido: str) -> tuple[dict, str]:
    """Devolve (resposta em dict, nome do serviço que respondeu)."""
    env = _env()
    tentativas = []
    if env.get("GEMINI_API_KEY"):
        tentativas.append(("Gemini", lambda: _gemini(env["GEMINI_API_KEY"], env.get("GEMINI_MODELO") or None, sistema, pedido)))
    if env.get("GROQ_API_KEY"):
        tentativas.append(("Groq", lambda: _groq(env["GROQ_API_KEY"], env.get("GROQ_MODELO", MODELO_GROQ), sistema, pedido)))
    if not tentativas:
        raise SemChave("nenhuma chave de IA no arquivo .env")

    erros = []
    for nome, chamar in tentativas:
        try:
            resposta = chamar()
            if nome == "Gemini" and _modelo_descoberto and not env.get("GEMINI_MODELO"):
                nome = f"Gemini ({_modelo_descoberto})"
            return resposta, nome
        except Exception as e:
            # nunca mostra a chave: a mensagem do requests pode conter a URL com ?key=
            msg = re.sub(r"key=[^&\s]+", "key=***", str(e))
            print(f"⚠️ Central/IA: {nome} falhou: {msg}")
            erros.append(msg[:200] if msg.startswith(nome) else f"{nome}: {msg[:200]}")
    raise RuntimeError(" | ".join(erros))
