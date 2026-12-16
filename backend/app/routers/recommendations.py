"""Recomendações de jogos com IA local, com histórico e feedback.

Funcionalidades (CRUD sobre as tabelas 'recomendacao' e
'feedback_recomendacao'):
  POST   /recomendacoes                    gera e salva novas recomendações
  GET    /recomendacoes                    histórico do usuário
  PUT    /recomendacoes/{id}/feedback      gostei / não gostei (cria ou altera)
  DELETE /recomendacoes/{id}/feedback      remove o feedback
  DELETE /recomendacoes/{id}               exclui a recomendação do histórico

Como o POST escolhe os jogos:
  1. lê a biblioteca e o histórico (com feedback) do usuário logado;
  2. define os jogos-base (os que o usuário escolheu, até 5, ou os 5
     favoritos) e calcula o perfil de gêneros e tags a partir deles;
  3. monta candidatos: parecidos com os favoritos (IGDB) + jogos com as mesmas
     palavras-chave + populares dos gêneros preferidos, sem repetir o que o usuário já tem ou já recebeu;
  4. pontua (similaridade, tags e gêneros) e escolhe os melhores
     (recomendacao.py);
  5. pede à IA local (Ollama) uma frase explicando cada escolha; se a IA
     falhar, usa uma explicação padrão montada pelo código.
"""

import logging

from fastapi import APIRouter, Depends, HTTPException, Query, status

from .. import ollama_client, recomendacao
from ..config import OLLAMA_MODEL
from ..deps import get_current_user
from ..igdb_client import (
    buscar_candidatos,
    buscar_jogos_por_ids,
    buscar_por_palavras_chave,
    buscar_similares,
)
from ..schemas import FeedbackCreate, GerarRecomendacaoRequest, RecomendacaoOut

router = APIRouter(prefix="/recomendacoes", tags=["recomendações"])
log = logging.getLogger("uvicorn.error")

CONSULTA_HISTORICO = "*, jogo(*), feedback_recomendacao(*)"


def _formatar(registro: dict, erro_ia: str | None = None) -> dict:
    """Junta a recomendação, o jogo e o feedback no formato devolvido ao frontend."""
    jogo = registro["jogo"]
    feedback = recomendacao.feedback_do_registro(registro)
    return {
        "id": registro["id"],
        "igdb_id": jogo["igdb_id"],
        "titulo": jogo["titulo"],
        "genero": jogo.get("genero"),
        "plataforma": jogo.get("plataforma"),
        "capa_url": jogo.get("capa_url"),
        "pontuacao": registro.get("pontuacao"),
        "generos_em_comum": registro.get("generos_em_comum") or [],
        "parecido_com": registro.get("parecido_com") or [],
        "tags_em_comum": registro.get("tags_em_comum") or [],
        "explicacao": registro["explicacao"],
        "explicacao_por_ia": registro["explicacao_por_ia"],
        "modelo": registro.get("modelo"),
        "gerada_em": registro.get("gerada_em"),
        "feedback": (
            {"avaliacao": feedback["avaliacao"], "comentario": feedback.get("comentario")}
            if feedback
            else None
        ),
        "erro_ia": erro_ia,
    }


def _garantir_jogo(client, candidato: dict) -> dict:
    """Garante que o jogo exista na tabela 'jogo' (cache do catálogo)."""
    existente = client.table("jogo").select("*").eq("igdb_id", candidato["igdb_id"]).execute()
    if existente.data:
        return existente.data[0]
    novo = {
        "igdb_id": candidato["igdb_id"],
        "titulo": candidato["titulo"],
        "genero": candidato.get("genero") or None,
        "plataforma": candidato.get("plataforma") or None,
        "popularidade": candidato.get("popularidade"),
        "capa_url": candidato.get("capa_url"),
    }
    return client.table("jogo").insert(novo).execute().data[0]


def _buscar_recomendacao_do_usuario(client, recomendacao_id: str, usuario_id: str):
    resposta = (
        client.table("recomendacao")
        .select("id")
        .eq("id", recomendacao_id)
        .eq("usuario_id", usuario_id)
        .execute()
    )
    if not resposta.data:
        raise HTTPException(status_code=404, detail="Recomendação não encontrada")


@router.get("", response_model=list[RecomendacaoOut])
async def listar_historico(atual=Depends(get_current_user)):
    """Read: histórico de recomendações do usuário, da mais recente para a mais antiga."""
    resposta = (
        atual["client"]
        .table("recomendacao")
        .select(CONSULTA_HISTORICO)
        .eq("usuario_id", atual["user"].id)
        .order("gerada_em", desc=True)
        .execute()
    )
    return [_formatar(r) for r in resposta.data]


@router.post("", response_model=list[RecomendacaoOut])
async def gerar_recomendacoes(
    quantidade: int = Query(3, ge=1, le=5),
    payload: GerarRecomendacaoRequest | None = None,
    atual=Depends(get_current_user),
):
    """Create: gera novas recomendações e as salva no histórico.

    Corpo opcional {"jogos_base": [igdb_id, ...]} (até 5 jogos da biblioteca):
    o perfil é montado só a partir deles. Sem corpo, usa os 5 favoritos."""
    client = atual["client"]
    usuario_id = atual["user"].id

    # 1. biblioteca e histórico de recomendações (com feedback)
    itens = (
        client.table("biblioteca_jogo")
        .select("*, jogo(*), avaliacao(*)")
        .eq("usuario_id", usuario_id)
        .execute()
        .data
    )
    anteriores = (
        client.table("recomendacao")
        .select(CONSULTA_HISTORICO)
        .eq("usuario_id", usuario_id)
        .execute()
        .data
    )

    # 2. jogos-base: os escolhidos pelo usuário ou, sem escolha, os 5 favoritos
    escolhidos_ids = list(dict.fromkeys(payload.jogos_base)) if payload else []
    if escolhidos_ids:
        por_igdb = {i["jogo"]["igdb_id"]: i for i in itens}
        faltando = [i for i in escolhidos_ids if i not in por_igdb]
        if faltando:
            raise HTTPException(
                status_code=400,
                detail="Os jogos-base precisam estar na sua biblioteca.",
            )
        base = recomendacao.marcar_como_base([por_igdb[i] for i in escolhidos_ids])
        base.sort(key=recomendacao.peso_do_item, reverse=True)
        favoritos = base
    else:
        base = itens
        favoritos = recomendacao.jogos_favoritos(itens)  # os 5 mais queridos

    # feedback das recomendações anteriores só entra no perfil se o usuário quiser
    # (o histórico continua valendo para não repetir recomendações)
    usar_feedback = payload.usar_feedback if payload else True
    feedbacks = anteriores if usar_feedback else []

    # perfil de gostos: só dos jogos-base (+ feedback das recomendações anteriores)
    perfil = recomendacao.calcular_perfil(base, feedbacks)
    preferidos = recomendacao.generos_preferidos(perfil)
    if not preferidos:
        raise HTTPException(
            status_code=400,
            detail="Adicione e avalie alguns jogos na biblioteca para receber recomendações.",
        )

    # 3. candidatos. Se a busca de parecidos falhar, seguimos só com gêneros.
    candidatos: list[dict] = []
    parecidos: dict[int, list[dict]] = {}
    try:
        similares = await buscar_similares([f["jogo"]["igdb_id"] for f in favoritos])
        parecidos = recomendacao.mapa_parecidos(favoritos, similares)
        candidatos += await buscar_jogos_por_ids(recomendacao.ids_mais_parecidos(parecidos, 60))
    except Exception as exc:
        log.warning("Busca de jogos parecidos na IGDB falhou: %r", exc)

    try:
        candidatos += await buscar_por_palavras_chave([f["jogo"]["igdb_id"] for f in favoritos])
    except Exception as exc:
        log.warning("Busca por palavras-chave na IGDB falhou: %r", exc)

    try:
        candidatos += await buscar_candidatos(preferidos)
    except Exception as exc:
        log.warning("Busca de candidatos por gênero na IGDB falhou: %r", exc)

    if not candidatos:
        raise HTTPException(
            status_code=502, detail="Não foi possível buscar jogos candidatos na IGDB."
        )

    # 4. perfil de tags: temas, modos de jogo e palavras-chave da IGDB dos
    #    jogos-base e das recomendações com feedback. Se falhar, seguimos sem.
    ids_para_tags = {i["jogo"]["igdb_id"] for i in base}
    ids_para_tags |= {
        r["jogo"]["igdb_id"] for r in feedbacks if recomendacao.feedback_do_registro(r)
    }
    try:
        jogos_com_tags = await buscar_jogos_por_ids(list(ids_para_tags))
        tags_por_jogo = {j["igdb_id"]: j["tags"] for j in jogos_com_tags}
    except Exception as exc:
        log.warning("Busca de tags na IGDB falhou: %r", exc)
        tags_por_jogo = {}
    perfil_tags = recomendacao.calcular_perfil_tags(base, tags_por_jogo, feedbacks)

    # 5. pontuação (código). Não repete o que já está na biblioteca nem no histórico.
    ja_possuidos = {item["jogo"]["igdb_id"] for item in itens}
    ja_possuidos |= {r["jogo"]["igdb_id"] for r in anteriores}
    escolhidos = recomendacao.ranquear(
        perfil, candidatos, ja_possuidos, quantidade, parecidos, perfil_tags
    )

    for c in escolhidos:  # diagnóstico: aparece no terminal do uvicorn
        log.info(
            "Recomendação '%s': pontuação %s | parecido_com=%s | tags=%s | gêneros=%s",
            c["titulo"], c["pontuacao"], c["parecido_com"], c["tags_em_comum"], c["generos_em_comum"],
        )

    # 6. explicação de cada escolha (IA local, com plano B) e gravação
    resultado = []
    for candidato in escolhidos:
        erro_ia = None
        try:
            explicacao = await ollama_client.gerar_texto(
                recomendacao.montar_prompt(favoritos, candidato)
            )
        except Exception as exc:
            erro_ia = f"{type(exc).__name__}: {exc}"
            log.warning("IA local falhou para '%s': %s", candidato["titulo"], erro_ia)
            explicacao = recomendacao.explicacao_padrao(candidato)

        jogo = _garantir_jogo(client, candidato)
        salva = (
            client.table("recomendacao")
            .insert(
                {
                    "usuario_id": usuario_id,
                    "jogo_id": jogo["id"],
                    "explicacao": explicacao,
                    "explicacao_por_ia": erro_ia is None,
                    "modelo": OLLAMA_MODEL,
                    "pontuacao": candidato["pontuacao"],
                    "generos_em_comum": candidato["generos_em_comum"],
                    "parecido_com": candidato["parecido_com"],
                }
            )
            .execute()
            .data[0]
        )
        resultado.append(
            _formatar(
                {
                    **salva,
                    "jogo": jogo,
                    "feedback_recomendacao": None,
                    "tags_em_comum": candidato["tags_em_comum"],
                },
                erro_ia,
            )
        )
    return resultado


@router.put("/{recomendacao_id}/feedback")
async def dar_feedback(
    recomendacao_id: str, payload: FeedbackCreate, atual=Depends(get_current_user)
):
    """Create/Update: marca a recomendação como 'gostei' ou 'não gostei'.
    O feedback ajusta o perfil de gêneros nas próximas recomendações."""
    client = atual["client"]
    _buscar_recomendacao_do_usuario(client, recomendacao_id, atual["user"].id)

    dados = {"avaliacao": payload.avaliacao.value, "comentario": payload.comentario}
    existente = (
        client.table("feedback_recomendacao")
        .select("id")
        .eq("recomendacao_id", recomendacao_id)
        .execute()
    )
    if existente.data:
        resposta = (
            client.table("feedback_recomendacao")
            .update(dados)
            .eq("recomendacao_id", recomendacao_id)
            .execute()
        )
    else:
        dados["recomendacao_id"] = recomendacao_id
        resposta = client.table("feedback_recomendacao").insert(dados).execute()
    return resposta.data[0]


@router.delete("/{recomendacao_id}/feedback")
async def remover_feedback(recomendacao_id: str, atual=Depends(get_current_user)):
    """Delete: remove o feedback (a recomendação continua no histórico)."""
    client = atual["client"]
    _buscar_recomendacao_do_usuario(client, recomendacao_id, atual["user"].id)
    client.table("feedback_recomendacao").delete().eq("recomendacao_id", recomendacao_id).execute()
    return {"removido": True}


@router.delete("/{recomendacao_id}", status_code=status.HTTP_200_OK)
async def excluir_recomendacao(recomendacao_id: str, atual=Depends(get_current_user)):
    """Delete: exclui a recomendação do histórico (o feedback vai junto, em cascata)."""
    resposta = (
        atual["client"]
        .table("recomendacao")
        .delete()
        .eq("id", recomendacao_id)
        .eq("usuario_id", atual["user"].id)
        .execute()
    )
    if not resposta.data:
        raise HTTPException(status_code=404, detail="Recomendação não encontrada")
    return {"removido": True}
