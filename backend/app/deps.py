from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .config import get_supabase_client
esquema_bearer = HTTPBearer(auto_error=False)


async def get_current_user(
    credenciais: HTTPAuthorizationCredentials | None = Depends(esquema_bearer),
):
    if credenciais is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Cabeçalho Authorization ausente ou inválido",
        )

    token = credenciais.credentials.strip()
    client = get_supabase_client(token)

    try:
        resposta = client.auth.get_user(token)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sessão inválida ou expirada. Faça login novamente.",
        )

    if resposta is None or resposta.user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sessão inválida ou expirada. Faça login novamente.",
        )

    return {"user": resposta.user, "token": token, "client": client}
