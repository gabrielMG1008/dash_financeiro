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

MODELO_GEMINI = "gemini-2.5-flash"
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


def _gemini(chave: str, modelo: str, sistema: str, pedido: str) -> dict:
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
        tentativas.append(("Gemini", lambda: _gemini(env["GEMINI_API_KEY"], env.get("GEMINI_MODELO", MODELO_GEMINI), sistema, pedido)))
    if env.get("GROQ_API_KEY"):
        tentativas.append(("Groq", lambda: _groq(env["GROQ_API_KEY"], env.get("GROQ_MODELO", MODELO_GROQ), sistema, pedido)))
    if not tentativas:
        raise SemChave("nenhuma chave de IA no arquivo .env")

    erros = []
    for nome, chamar in tentativas:
        try:
            return chamar(), nome
        except Exception as e:
            # nunca mostra a chave: a mensagem do requests pode conter a URL com ?key=
            msg = re.sub(r"key=[^&\s]+", "key=***", str(e))
            print(f"⚠️ Central/IA: {nome} falhou: {msg}")
            erros.append(f"{nome}: {msg[:150]}")
    raise RuntimeError(" | ".join(erros))
