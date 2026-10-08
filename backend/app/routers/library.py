from fastapi import APIRouter, Depends, HTTPException, status

from ..deps import get_current_user
from ..igdb_client import buscar_jogos, formatar_url_capa, obter_jogo_por_id
from ..schemas import AvaliacaoCreate, BibliotecaItemCreate, BibliotecaItemUpdate

router = APIRouter(prefix="/biblioteca", tags=["biblioteca"])


async def _obter_ou_cachear_jogo(client, igdb_id: int) -> dict:
    existente = client.table("jogo").select("*").eq("igdb_id", igdb_id).execute()
    if existente.data:
        return existente.data[0]

    dados_igdb = await obter_jogo_por_id(igdb_id)
    if dados_igdb is None:
        raise HTTPException(status_code=404, detail="Jogo não encontrado na IGDB")

    novo_jogo = {
        "igdb_id": igdb_id,
        "titulo": dados_igdb.get("name", "Sem título"),
        "genero": ", ".join(g["name"] for g in dados_igdb.get("genres", [])) or None,
        "plataforma": ", ".join(p["name"] for p in dados_igdb.get("platforms", [])) or None,
        "popularidade": dados_igdb.get("total_rating"),
        "capa_url": formatar_url_capa((dados_igdb.get("cover") or {}).get("url")),
    }
    inserido = client.table("jogo").insert(novo_jogo).execute()
    return inserido.data[0]


@router.get("/buscar-jogos")
async def buscar(termo: str, atual=Depends(get_current_user)):
    resultados = await buscar_jogos(termo)
    return [
        {
            "igdb_id": r["id"],
            "titulo": r.get("name"),
            "genero": ", ".join(g["name"] for g in r.get("genres", [])),
            "plataforma": ", ".join(p["name"] for p in r.get("platforms", [])),
            "capa_url": formatar_url_capa((r.get("cover") or {}).get("url")),
        }
        for r in resultados
    ]


@router.get("")
async def listar_biblioteca(atual=Depends(get_current_user)):
    client = atual["client"]
    resposta = (
        client.table("biblioteca_jogo")
        .select("*, jogo(*), avaliacao(*)")
        .eq("usuario_id", atual["user"].id)
        .order("adicionado_em", desc=True)
        .execute()
    )
    return resposta.data


@router.post("", status_code=status.HTTP_201_CREATED)
async def adicionar_jogo(payload: BibliotecaItemCreate, atual=Depends(get_current_user)):
    client = atual["client"]
    jogo = await _obter_ou_cachear_jogo(client, payload.igdb_id)

    try:
        resposta = (
            client.table("biblioteca_jogo")
            .insert(
                {
                    "usuario_id": atual["user"].id,
                    "jogo_id": jogo["id"],
                    "status": payload.status.value,
                }
            )
            .execute()
        )
    except Exception:
        raise HTTPException(status_code=409, detail="Este jogo já está na sua biblioteca")

    return resposta.data[0]


@router.patch("/{item_id}")
async def atualizar_status(
    item_id: str, payload: BibliotecaItemUpdate, atual=Depends(get_current_user)
):
    client = atual["client"]
    dados = {k: v.value if hasattr(v, "value") else v for k, v in payload.model_dump(exclude_none=True).items()}

    if not dados:
        raise HTTPException(status_code=400, detail="Nenhum campo para atualizar")

    resposta = (
        client.table("biblioteca_jogo")
        .update(dados)
        .eq("id", item_id)
        .eq("usuario_id", atual["user"].id)
        .execute()
    )
    if not resposta.data:
        raise HTTPException(status_code=404, detail="Item não encontrado na sua biblioteca")
    return resposta.data[0]


@router.delete("/{item_id}", status_code=status.HTTP_200_OK)
async def remover_jogo(item_id: str, atual=Depends(get_current_user)):
    client = atual["client"]
    resposta = (
        client.table("biblioteca_jogo")
        .delete()
        .eq("id", item_id)
        .eq("usuario_id", atual["user"].id)
        .execute()
    )
    if not resposta.data:
        raise HTTPException(status_code=404, detail="Item não encontrado na sua biblioteca")
    return {"removido": True}


@router.put("/{item_id}/avaliacao")
async def avaliar_jogo(
    item_id: str, payload: AvaliacaoCreate, atual=Depends(get_current_user)
):
    client = atual["client"]

    dono = (
        client.table("biblioteca_jogo")
        .select("id")
        .eq("id", item_id)
        .eq("usuario_id", atual["user"].id)
        .execute()
    )
    if not dono.data:
        raise HTTPException(status_code=404, detail="Item não encontrado na sua biblioteca")

    existente = (
        client.table("avaliacao").select("id").eq("biblioteca_jogo_id", item_id).execute()
    )
    dados = {"nota": payload.nota, "comentario": payload.comentario}

    if existente.data:
        resposta = (
            client.table("avaliacao")
            .update(dados)
            .eq("biblioteca_jogo_id", item_id)
            .execute()
        )
    else:
        dados["biblioteca_jogo_id"] = item_id
        resposta = client.table("avaliacao").insert(dados).execute()

    return resposta.data[0]


@router.delete("/{item_id}/avaliacao")
async def remover_avaliacao(item_id: str, atual=Depends(get_current_user)):
    client = atual["client"]
    client.table("avaliacao").delete().eq("biblioteca_jogo_id", item_id).execute()
    return {"removido": True}
