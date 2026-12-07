from fastapi import APIRouter, Depends, HTTPException, status
from ..deps import get_current_user
from ..schemas import ListaCreate, ListaUpdate, ListaJogoAdd

router = APIRouter(prefix="/listas", tags=["listas"])

@router.get("")                                   # Read
async def listar(atual=Depends(get_current_user)):
    r = (atual["client"].table("lista")
         .select("*, lista_jogo(id, jogo(*))")
         .eq("usuario_id", atual["user"].id)
         .order("criada_em", desc=True).execute())
    return r.data

@router.post("", status_code=status.HTTP_201_CREATED)   # Create
async def criar(payload: ListaCreate, atual=Depends(get_current_user)):
    r = (atual["client"].table("lista")
         .insert({"usuario_id": atual["user"].id, **payload.model_dump()}).execute())
    return r.data[0]

@router.patch("/{lista_id}")                      # Update
async def atualizar(lista_id: str, payload: ListaUpdate, atual=Depends(get_current_user)):
    dados = payload.model_dump(exclude_none=True)
    if not dados:
        raise HTTPException(400, "Nenhum campo para atualizar")
    r = (atual["client"].table("lista").update(dados)
         .eq("id", lista_id).eq("usuario_id", atual["user"].id).execute())
    if not r.data:
        raise HTTPException(404, "Lista não encontrada")
    return r.data[0]

@router.delete("/{lista_id}")                     # Delete
async def excluir(lista_id: str, atual=Depends(get_current_user)):
    r = (atual["client"].table("lista").delete()
         .eq("id", lista_id).eq("usuario_id", atual["user"].id).execute())
    if not r.data:
        raise HTTPException(404, "Lista não encontrada")
    return {"removido": True}

@router.post("/{lista_id}/jogos", status_code=status.HTTP_201_CREATED)
async def adicionar_jogo(lista_id: str, payload: ListaJogoAdd, atual=Depends(get_current_user)):
    try:
        r = (atual["client"].table("lista_jogo")
             .insert({"lista_id": lista_id, "jogo_id": payload.jogo_id}).execute())
    except Exception:
        raise HTTPException(409, "Este jogo já está na lista (ou a lista não é sua)")
    return r.data[0]

@router.delete("/{lista_id}/jogos/{jogo_id}")
async def remover_jogo(lista_id: str, jogo_id: str, atual=Depends(get_current_user)):
    r = (atual["client"].table("lista_jogo").delete()
         .eq("lista_id", lista_id).eq("jogo_id", jogo_id).execute())
    if not r.data:
        raise HTTPException(404, "Jogo não encontrado na lista")
    return {"removido": True}