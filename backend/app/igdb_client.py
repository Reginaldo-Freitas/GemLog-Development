

import time

import httpx

from .config import IGDB_CLIENT_ID, IGDB_CLIENT_SECRET

_token_cache: dict = {"access_token": None, "expires_at": 0}


async def _get_igdb_token() -> str:
    agora = time.time()
    if _token_cache["access_token"] and agora < _token_cache["expires_at"] - 60:
        return _token_cache["access_token"]

    async with httpx.AsyncClient(timeout=10) as client:
        resposta = await client.post(
            "https://id.twitch.tv/oauth2/token",
            params={
                "client_id": IGDB_CLIENT_ID,
                "client_secret": IGDB_CLIENT_SECRET,
                "grant_type": "client_credentials",
            },
        )
        resposta.raise_for_status()
        dados = resposta.json()
        _token_cache["access_token"] = dados["access_token"]
        _token_cache["expires_at"] = agora + dados["expires_in"]
        return _token_cache["access_token"]


async def _igdb_query(endpoint: str, corpo: str) -> list[dict]:
    token = await _get_igdb_token()
    headers = {
        "Client-ID": IGDB_CLIENT_ID,
        "Authorization": f"Bearer {token}",
        "Accept": "application/json",
    }
    async with httpx.AsyncClient(timeout=10) as client:
        resposta = await client.post(
            f"https://api.igdb.com/v4/{endpoint}",
            headers=headers,
            content=corpo,
        )
        resposta.raise_for_status()
        return resposta.json()


async def buscar_jogos(termo: str, limite: int = 10) -> list[dict]:
    corpo = (
        f'search "{termo}"; '
        "fields name,genres.name,platforms.name,total_rating,cover.url; "
        f"limit {limite};"
    )
    return await _igdb_query("games", corpo)


async def obter_jogo_por_id(igdb_id: int) -> dict | None:
    corpo = (
        "fields name,genres.name,platforms.name,total_rating,cover.url; "
        f"where id = {igdb_id};"
    )
    resultados = await _igdb_query("games", corpo)
    return resultados[0] if resultados else None


def formatar_url_capa(url: str | None) -> str | None:
    if not url:
        return None
    url_https = f"https:{url}" if url.startswith("//") else url
    return url_https.replace("t_thumb", "t_cover_big")
