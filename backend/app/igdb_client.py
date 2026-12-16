"""Cliente simples para a IGDB API (requisito RF07/RF08 e tecnologia
listada no Termo de Abertura do GemLog).

A IGDB usa autenticação via Twitch (OAuth2 client_credentials). O token
é cacheado em memória e renovado automaticamente quando expira.
"""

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
    """Busca jogos por nome na IGDB (usado em 'adicionar jogo à biblioteca')."""
    corpo = (
        f'search "{termo}"; '
        "fields name,genres.name,platforms.name,total_rating,cover.url; "
        f"limit {limite};"
    )
    return await _igdb_query("games", corpo)


async def obter_jogo_por_id(igdb_id: int) -> dict | None:
    """Busca os detalhes de um jogo específico, usado ao cachear um jogo
    localmente na tabela 'jogo' pela primeira vez."""
    corpo = (
        "fields name,genres.name,platforms.name,total_rating,cover.url; "
        f"where id = {igdb_id};"
    )
    resultados = await _igdb_query("games", corpo)
    return resultados[0] if resultados else None


def formatar_url_capa(url: str | None) -> str | None:
    """A IGDB devolve URLs de capa no formato //images.igdb.com/.../t_thumb/...
    Trocamos para HTTPS e para uma resolução maior (t_cover_big)."""
    if not url:
        return None
    url_https = f"https:{url}" if url.startswith("//") else url
    return url_https.replace("t_thumb", "t_cover_big")


# ---------------------------------------------------------------------
# Candidatos para recomendação
# ---------------------------------------------------------------------

# A IGDB identifica gêneros por número. Buscamos a lista uma vez e guardamos
# o mapa nome -> id em memória (são só ~20 gêneros).
_generos_cache: dict[str, int] = {}


async def _mapa_generos() -> dict[str, int]:
    if not _generos_cache:
        for genero in await _igdb_query("genres", "fields id,name; limit 50;"):
            _generos_cache[genero["name"]] = genero["id"]
    return _generos_cache


async def buscar_candidatos(nomes_generos: list[str], limite: int = 40) -> list[dict]:
    """Busca na IGDB jogos populares de qualquer um dos gêneros informados.

    Devolve os jogos já no mesmo formato da nossa tabela 'jogo'
    (igdb_id, titulo, genero, plataforma...), para a pontuação tratar
    candidatos e jogos da biblioteca do mesmo jeito.
    """
    mapa = await _mapa_generos()
    ids = [str(mapa[nome]) for nome in nomes_generos if nome in mapa]
    if not ids:
        return []

    corpo = (
        "fields name,genres.name,platforms.name,total_rating,cover.url; "
        f"where genres = [{','.join(ids)}] & total_rating_count > 50 & cover != null; "
        "sort total_rating_count desc; "
        f"limit {limite};"
    )
    resultados = await _igdb_query("games", corpo)
    return [_normalizar(r) for r in resultados]


def _normalizar(r: dict) -> dict:
    """Converte um jogo da IGDB para o formato da nossa tabela 'jogo'."""
    return {
        "igdb_id": r["id"],
        "titulo": r.get("name"),
        "genero": ", ".join(g["name"] for g in r.get("genres", [])),
        "plataforma": ", ".join(p["name"] for p in r.get("platforms", [])),
        "capa_url": formatar_url_capa((r.get("cover") or {}).get("url")),
        "popularidade": r.get("total_rating") or 0,
    }


async def buscar_similares(igdb_ids: list[int]) -> dict[int, list[int]]:
    """Para cada jogo informado, os ids dos jogos que a própria IGDB aponta
    como parecidos (campo 'similar_games')."""
    if not igdb_ids:
        return {}
    lista = ",".join(str(i) for i in igdb_ids)
    corpo = f"fields similar_games; where id = ({lista}); limit 50;"
    resultados = await _igdb_query("games", corpo)
    return {r["id"]: r.get("similar_games", []) for r in resultados}


async def buscar_jogos_por_ids(igdb_ids: list[int]) -> list[dict]:
    """Busca os dados de vários jogos de uma vez, pelo id da IGDB."""
    if not igdb_ids:
        return []
    lista = ",".join(str(i) for i in igdb_ids)
    corpo = (
        "fields name,genres.name,platforms.name,total_rating,cover.url; "
        f"where id = ({lista}); limit 50;"
    )
    return [_normalizar(r) for r in await _igdb_query("games", corpo)]
