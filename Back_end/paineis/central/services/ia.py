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


_modelo_descoberto: str | None = None


def _versao(nome: str) -> tuple:
    """'gemini-3.1-flash' → (3, 1); usado para preferir a versão mais nova."""
    m = re.search(r"gemini-(\d+)(?:\.(\d+))?", nome)
    return (int(m.group(1)), int(m.group(2) or 0)) if m else (0, 0)


def descobrir_modelo_gemini(chave: str) -> str:
    """
    Pergunta ao Google quais modelos a chave pode usar e escolhe o "flash"
    estável mais novo (rápido e com bom limite grátis). Fica guardado
    enquanto o dash estiver aberto.
    """
    global _modelo_descoberto
    if _modelo_descoberto:
        return _modelo_descoberto
    r = requests.get("https://generativelanguage.googleapis.com/v1beta/models",
                     params={"key": chave, "pageSize": 200}, timeout=30)
    r.raise_for_status()
    evitar = ("lite", "preview", "exp", "thinking", "image", "tts", "audio", "live", "embedding", "vision")
    candidatos = []
    for m in r.json().get("models", []):
        nome = m.get("name", "").removeprefix("models/")
        if "generateContent" not in m.get("supportedGenerationMethods", []):
            continue
        if "flash" in nome and not any(p in nome for p in evitar):
            candidatos.append(nome)
    if not candidatos:   # nenhum flash estável: aceita qualquer gemini que gere texto
        candidatos = [m["name"].removeprefix("models/") for m in r.json().get("models", [])
                      if "generateContent" in m.get("supportedGenerationMethods", [])
                      and m["name"].startswith("models/gemini")]
    if not candidatos:
        raise RuntimeError("Gemini: a chave não tem nenhum modelo de texto disponível")
    # mais nova primeiro; nomes curtos ('gemini-3-flash') antes de variantes datadas
    candidatos.sort(key=lambda n: (_versao(n), -len(n)), reverse=True)
    _modelo_descoberto = candidatos[0]
    print(f"ℹ️ Central/IA: usando o modelo {_modelo_descoberto}")
    return _modelo_descoberto


def _gemini(chave: str, modelo: str | None, sistema: str, pedido: str) -> dict:
    global _modelo_descoberto
    escolhido = modelo or descobrir_modelo_gemini(chave)
    try:
        return _gemini_chamar(chave, escolhido, sistema, pedido)
    except requests.HTTPError as e:
        # 404 = nome de modelo que o Google aposentou: descobre o atual e tenta de novo
        if e.response is not None and e.response.status_code == 404 and not modelo:
            _modelo_descoberto = None
            return _gemini_chamar(chave, descobrir_modelo_gemini(chave), sistema, pedido)
        if e.response is not None and e.response.status_code == 404:
            raise RuntimeError(f"Gemini: o modelo '{modelo}' do GEMINI_MODELO no .env não existe mais; "
                               "apague essa linha para o dash escolher sozinho") from None
        raise


def _gemini_chamar(chave: str, modelo: str, sistema: str, pedido: str) -> dict:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent"
    corpo = {
        "systemInstruction": {"parts": [{"text": sistema}]},
        "contents": [{"role": "user", "parts": [{"text": pedido}]}],
        "generationConfig": {"temperature": 0.3, "responseMimeType": "application/json"},
    }
    r = requests.post(url, params={"key": chave}, json=corpo, timeout=90)
    if r.status_code == 429:
        raise RuntimeError("Gemini: limite do plano grátis atingido")
    r.raise_for_status()
    partes = r.json()["candidates"][0]["content"]["parts"]
    return _json_da_resposta("".join(p.get("text", "") for p in partes))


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
