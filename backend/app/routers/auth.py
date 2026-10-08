from fastapi import APIRouter, HTTPException, status

from ..config import get_supabase_client
from ..schemas import CadastroRequest, LoginRequest

router = APIRouter(prefix="/auth", tags=["autenticação"])


@router.post("/cadastro", status_code=status.HTTP_201_CREATED)
async def cadastro(payload: CadastroRequest):
    client = get_supabase_client()
    try:
        resposta = client.auth.sign_up(
            {
                "email": payload.email,
                "password": payload.senha,
                "options": {"data": {"nome": payload.nome}},
            }
        )
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    if resposta.user is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Não foi possível criar a conta. O e-mail já pode estar em uso.",
        )

    return {"usuario_id": resposta.user.id, "email": resposta.user.email}


@router.post("/login")
async def login(payload: LoginRequest):
    client = get_supabase_client()
    try:
        resposta = client.auth.sign_in_with_password(
            {"email": payload.email, "password": payload.senha}
        )
    except Exception as exc:
     raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc))

    return {
        "access_token": resposta.session.access_token,
        "refresh_token": resposta.session.refresh_token,
        "usuario": {
            "id": resposta.user.id,
            "email": resposta.user.email,
            "nome": resposta.user.user_metadata.get("nome"),
        },
    }


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout():
    client = get_supabase_client()
    client.auth.sign_out()
    return None
