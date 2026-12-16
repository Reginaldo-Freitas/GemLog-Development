"""Cliente da IA local (Ollama).

O Ollama roda no próprio computador e expõe uma API HTTP em localhost:11434.
Chamar o modelo é só uma requisição HTTP, igual à que fazemos na IGDB,
mas sem sair da máquina e sem nenhum serviço online de IA.
"""

import re

import httpx

from .config import OLLAMA_MODEL, OLLAMA_TIMEOUT, OLLAMA_URL

INSTRUCAO_DO_SISTEMA = (
    "Você é o assistente de recomendações do GemLog. Responda sempre em "
    "português do Brasil, em uma única frase curta, usando apenas os dados fornecidos."
)


async def gerar_texto(prompt: str) -> str:
    """Envia o prompt ao modelo local e devolve o texto da resposta.

    Levanta exceção se o Ollama estiver desligado, demorar mais que o
    limite (OLLAMA_TIMEOUT) ou devolver texto vazio; quem chama decide o
    que fazer (no GemLog, usa a explicação padrão).
    """
    corpo = {
        "model": OLLAMA_MODEL,
        "messages": [
            {"role": "system", "content": INSTRUCAO_DO_SISTEMA},
            {"role": "user", "content": prompt},
        ],
        "stream": False,          # devolve tudo de uma vez
        "think": False,           # desliga o raciocínio: mais rápido e previsível
        "keep_alive": "10m",      # mantém o modelo na memória entre chamadas
        "options": {
            "temperature": 0.3,   # baixa = respostas mais consistentes
            "num_predict": 200,   # limite de palavras geradas
        },
    }
    async with httpx.AsyncClient(timeout=OLLAMA_TIMEOUT) as client:
        resposta = await client.post(f"{OLLAMA_URL}/api/chat", json=corpo)
        if resposta.status_code != 200:
            raise RuntimeError(f"Ollama respondeu {resposta.status_code}: {resposta.text[:200]}")

    dados = resposta.json()
    mensagem = dados.get("message", {})
    texto = mensagem.get("content", "")
    # segurança: se o modelo escrever o raciocínio entre <think>, descarta
    texto = re.sub(r"<think>.*?</think>", "", texto, flags=re.DOTALL).strip()
    if not texto:
        raise ValueError(
            "O modelo devolveu texto vazio "
            f"(raciocinou: {bool(mensagem.get('thinking'))}, motivo de parada: {dados.get('done_reason')})"
        )
    return texto
