from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, EmailStr, Field


class StatusBiblioteca(str, Enum):
    jogando = "jogando"
    jogou = "jogou"
    deseja_jogar = "deseja_jogar"
    abandonado = "abandonado"
    sem_interesse = "sem_interesse"



class CadastroRequest(BaseModel):
    nome: str = Field(min_length=2, max_length=120)
    email: EmailStr
    senha: str = Field(min_length=8, max_length=72)


class LoginRequest(BaseModel):
    email: EmailStr
    senha: str



class JogoOut(BaseModel):
    id: str
    igdb_id: int
    titulo: str
    genero: Optional[str] = None
    plataforma: Optional[str] = None
    popularidade: Optional[float] = None
    capa_url: Optional[str] = None



class BibliotecaItemCreate(BaseModel):
    igdb_id: int
    status: StatusBiblioteca = StatusBiblioteca.deseja_jogar


class BibliotecaItemUpdate(BaseModel):
    status: Optional[StatusBiblioteca] = None



class AvaliacaoCreate(BaseModel):
    nota: int = Field(ge=1, le=10)
    comentario: Optional[str] = Field(default=None, max_length=2000)


class AvaliacaoOut(BaseModel):
    id: str
    biblioteca_jogo_id: str
    nota: int
    comentario: Optional[str] = None
    avaliado_em: datetime


class ListaCreate(BaseModel):
    nome: str = Field(min_length=1, max_length=60)
    descricao: str | None = None

class ListaUpdate(BaseModel):
    nome: str | None = Field(default=None, min_length=1, max_length=60)
    descricao: str | None = None

class ListaJogoAdd(BaseModel):
    jogo_id: str