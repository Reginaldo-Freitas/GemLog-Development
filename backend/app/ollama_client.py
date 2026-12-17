
import re

import httpx

from .config import OLLAMA_MODEL, OLLAMA_TIMEOUT, OLLAMA_URL

INSTRUCAO_DO_SISTEMA = (
    "Você é o assistente de recomendações do GemLog. Responda sempre em "
    "português do Brasil, em uma única frase curta, usando apenas os dados fornecidos."
)


async def gerar_texto(prompt: str) -> str:
    corpo = {
        "model": OLLAMA_MODEL,
        "messages": [
            {"role": "system", "content": INSTRUCAO_DO_SISTEMA},
            {"role": "user", "content": prompt},
        ],
        "stream": False, 
        "think": False,   
        "keep_alive": "10m",      
        "options": {
            "temperature": 0.3,   
            "num_predict": 200,   
        },
    }
    async with httpx.AsyncClient(timeout=OLLAMA_TIMEOUT) as client:
        resposta = await client.post(f"{OLLAMA_URL}/api/chat", json=corpo)
        if resposta.status_code != 200:
            raise RuntimeError(f"Ollama respondeu {resposta.status_code}: {resposta.text[:200]}")

    dados = resposta.json()
    mensagem = dados.get("message", {})
    texto = mensagem.get("content", "")
    texto = re.sub(r"<think>.*?</think>", "", texto, flags=re.DOTALL).strip()
    if not texto:
        raise ValueError(
            "O modelo devolveu texto vazio "
            f"(raciocinou: {bool(mensagem.get('thinking'))}, motivo de parada: {dados.get('done_reason')})"
        )
    return texto
