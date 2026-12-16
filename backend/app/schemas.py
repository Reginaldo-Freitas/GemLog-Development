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


# ---- Autenticação (US01, US02) ----

class CadastroRequest(BaseModel):
    nome: str = Field(min_length=2, max_length=120)
    email: EmailStr
    senha: str = Field(min_length=8, max_length=72)


class LoginRequest(BaseModel):
    email: EmailStr
    senha: str


# ---- Catálogo / Jogo (cache local da IGDB) ----

class JogoOut(BaseModel):
    id: str
    igdb_id: int
    titulo: str
    genero: Optional[str] = None
    plataforma: Optional[str] = None
    popularidade: Optional[float] = None
    capa_url: Optional[str] = None


# ---- Biblioteca pessoal (US03, US04, US05, US05b) ----

class BibliotecaItemCreate(BaseModel):
    igdb_id: int
    status: StatusBiblioteca = StatusBiblioteca.deseja_jogar


class BibliotecaItemUpdate(BaseModel):
    status: Optional[StatusBiblioteca] = None


# ---- Avaliação privada (US08) ----

class AvaliacaoCreate(BaseModel):
    nota: int = Field(ge=1, le=10)
    comentario: Optional[str] = Field(default=None, max_length=2000)


class AvaliacaoOut(BaseModel):
    id: str
    biblioteca_jogo_id: str
    nota: int
    comentario: Optional[str] = None
    avaliado_em: datetime


# ---- Listas personalizadas ----

class ListaCreate(BaseModel):
    nome: str = Field(min_length=1, max_length=60)
    descricao: Optional[str] = Field(default=None, max_length=200)


class ListaUpdate(BaseModel):
    nome: Optional[str] = Field(default=None, min_length=1, max_length=60)
    descricao: Optional[str] = Field(default=None, max_length=200)


class ListaJogoAdd(BaseModel):
    jogo_id: str


# ---- Recomendações com IA local ----

class AvaliacaoRecomendacao(str, Enum):
    gostei = "gostei"
    nao_gostei = "nao_gostei"


class FeedbackCreate(BaseModel):
    avaliacao: AvaliacaoRecomendacao
    comentario: Optional[str] = Field(default=None, max_length=500)


class GerarRecomendacaoRequest(BaseModel):
    """Corpo opcional do POST /recomendacoes: até 5 jogos da biblioteca
    (pelo igdb_id) que servirão de base. Sem corpo, usa os 5 favoritos."""

    jogos_base: list[int] = Field(default_factory=list, max_length=5)
    # False: ignora o "gostei/não gostei" das recomendações anteriores no perfil
    usar_feedback: bool = True


class FeedbackOut(BaseModel):
    avaliacao: str
    comentario: Optional[str] = None


class RecomendacaoOut(BaseModel):
    id: str
    igdb_id: int
    titulo: str
    genero: Optional[str] = None
    plataforma: Optional[str] = None
    capa_url: Optional[str] = None
    pontuacao: Optional[float] = None
    generos_em_comum: list[str] = []
    parecido_com: list[str] = []
    tags_em_comum: list[str] = []  # só preenchido ao gerar (não fica no histórico)
    explicacao: str
    explicacao_por_ia: bool
    modelo: Optional[str] = None
    gerada_em: Optional[str] = None
    feedback: Optional[FeedbackOut] = None
    erro_ia: Optional[str] = None  # só preenchido ao gerar, para diagnóstico
