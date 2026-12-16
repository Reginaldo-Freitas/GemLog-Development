"""Lógica de recomendação do GemLog.

Divisão de trabalho (importante para entender o projeto):

  1. O CÓDIGO decide quem recomendar, com uma pontuação por gêneros.
     É previsível e dá para explicar linha por linha.
  2. A IA LOCAL (Ollama) só escreve a explicação de cada escolha, a partir
     dos dados que o código entrega no prompt (um RAG simples).

Este arquivo só tem funções "puras": recebem dados e devolvem dados, sem
falar com banco, IGDB ou Ollama. Por isso são fáceis de testar.
"""

# Quando o usuário não avaliou o jogo, usamos o status como sinal de gosto.
PESO_STATUS = {
    "jogando": 2,
    "jogou": 2,
    "deseja_jogar": 1,
    "abandonado": -1,
    "sem_interesse": -2,
}


def separar_generos(texto: str | None) -> list[str]:
    """'RPG, Adventure' -> ['RPG', 'Adventure']"""
    return [g.strip() for g in (texto or "").split(",") if g.strip()]


def _nota(item: dict) -> int | None:
    """Lê a nota do item da biblioteca (a avaliação pode vir como objeto
    ou como lista, dependendo de como o Supabase devolve a relação)."""
    avaliacao = item.get("avaliacao")
    if isinstance(avaliacao, list):
        avaliacao = avaliacao[0] if avaliacao else None
    return avaliacao["nota"] if avaliacao else None


def peso_do_item(item: dict) -> int:
    """Quanto o usuário gostou deste jogo, de -5 a +5.

    Com nota: nota 10 vale +5, nota 5 vale 0, nota 1 vale -4.
    Sem nota: usa o peso do status (jogando, jogou, deseja jogar...).
    """
    nota = _nota(item)
    if nota is not None:
        return nota - 5
    return PESO_STATUS.get(item.get("status"), 0)


# Feedback dado às recomendações anteriores também ajusta o perfil.
PESO_FEEDBACK = {"gostei": 3, "nao_gostei": -3}


def feedback_do_registro(registro: dict) -> dict | None:
    """Lê o feedback de uma recomendação salva (a relação pode vir como
    objeto, lista ou vazia, dependendo de como o Supabase devolve)."""
    feedback = registro.get("feedback_recomendacao")
    if isinstance(feedback, list):
        feedback = feedback[0] if feedback else None
    return feedback or None


def calcular_perfil(
    itens: list[dict], recomendacoes_anteriores: list[dict] | None = None
) -> dict[str, int]:
    """Soma o peso de cada jogo em cada um dos seus gêneros.

    Ex.: {'RPG': 12, 'Adventure': 7, 'Sport': -2}
    Gêneros com número alto são os que o usuário mais gosta.

    Além da biblioteca, o feedback às recomendações anteriores conta:
    'gostei' soma 3 aos gêneros daquele jogo e 'não gostei' subtrai 3.
    """
    perfil: dict[str, int] = {}
    for item in itens:
        peso = peso_do_item(item)
        for genero in separar_generos(item["jogo"].get("genero")):
            perfil[genero] = perfil.get(genero, 0) + peso

    for rec in recomendacoes_anteriores or []:
        feedback = feedback_do_registro(rec)
        if not feedback:
            continue
        peso = PESO_FEEDBACK.get(feedback["avaliacao"], 0)
        for genero in separar_generos(rec["jogo"].get("genero")):
            perfil[genero] = perfil.get(genero, 0) + peso
    return perfil


def generos_preferidos(perfil: dict[str, int], quantidade: int = 3) -> list[str]:
    """Os gêneros com maior pontuação positiva."""
    positivos = [(g, p) for g, p in perfil.items() if p > 0]
    positivos.sort(key=lambda par: par[1], reverse=True)
    return [g for g, _ in positivos[:quantidade]]


def jogos_favoritos(itens: list[dict], quantidade: int = 3) -> list[dict]:
    """Os jogos que o usuário mais gostou (peso positivo, do maior ao menor)."""
    com_gosto = [i for i in itens if peso_do_item(i) > 0]
    com_gosto.sort(key=peso_do_item, reverse=True)
    return com_gosto[:quantidade]


def mapa_parecidos(
    favoritos: list[dict], similares_por_favorito: dict[int, list[int]]
) -> dict[int, list[dict]]:
    """Inverte a informação da IGDB: de 'este favorito é parecido com A, B, C'
    para 'o jogo A é parecido com estes favoritos (e o peso de cada um)'."""
    mapa: dict[int, list[dict]] = {}
    for favorito in favoritos:
        igdb_id = favorito["jogo"]["igdb_id"]
        for similar_id in similares_por_favorito.get(igdb_id, []):
            mapa.setdefault(similar_id, []).append(
                {"titulo": favorito["jogo"]["titulo"], "peso": peso_do_item(favorito)}
            )
    return mapa


def pontuar_candidato(
    perfil: dict[str, int], candidato: dict, parecidos: dict[int, list[dict]] | None = None
) -> dict:
    """Pontua um candidato com dois sinais:

    - pontuacao: soma o perfil dos gêneros que ele tem (mais gêneros que
      você gosta = mais pontos). A popularidade (0 a 100) dividida por 100
      entra só como desempate.
    - pontos_similaridade: soma o peso dos seus jogos favoritos com os quais
      a IGDB diz que este candidato é parecido.
    """
    generos = separar_generos(candidato.get("genero"))
    pontos = sum(perfil.get(g, 0) for g in generos)
    pontos += (candidato.get("popularidade") or 0) / 100
    em_comum = [g for g in generos if perfil.get(g, 0) > 0]
    origem = (parecidos or {}).get(candidato["igdb_id"], [])
    return {
        **candidato,
        "pontuacao": round(pontos, 2),
        "generos_em_comum": em_comum,
        "parecido_com": [o["titulo"] for o in origem],
        "pontos_similaridade": sum(o["peso"] for o in origem),
    }


def ranquear(
    perfil: dict[str, int],
    candidatos: list[dict],
    igdb_ids_ja_possuidos: set[int],
    quantidade: int,
    parecidos: dict[int, list[dict]] | None = None,
) -> list[dict]:
    """Remove o que o usuário já tem, pontua e devolve os melhores.

    Ordem: primeiro os jogos que a IGDB aponta como parecidos com seus
    favoritos (do mais parecido ao menos); depois, os que têm mais pontos
    por gênero.
    """
    pontuados = [
        pontuar_candidato(perfil, c, parecidos)
        for c in candidatos
        if c["igdb_id"] not in igdb_ids_ja_possuidos
    ]
    # só vale recomendar quem é parecido com um favorito ou tem gênero em comum
    pontuados = [c for c in pontuados if c["parecido_com"] or c["generos_em_comum"]]
    pontuados.sort(key=lambda c: (c["pontos_similaridade"], c["pontuacao"]), reverse=True)
    return pontuados[:quantidade]


def montar_prompt(favoritos: list[dict], candidato: dict) -> str:
    """Texto enviado à IA local. Todos os fatos vão escritos aqui, para o
    modelo não precisar 'lembrar' nada sobre os jogos (RAG simples)."""
    gostos = "; ".join(
        f"{f['jogo']['titulo']} ({f['jogo'].get('genero') or 'sem gênero'}"
        + (f", nota {_nota(f)}" if _nota(f) is not None else "")
        + ")"
        for f in favoritos
    )
    return (
        f"Perfil do usuário: gostou de {gostos}.\n"
        f"Jogo recomendado: {candidato['titulo']}.\n"
        f"Dados do jogo: gêneros: {candidato.get('genero') or 'não informado'}.\n"
        f"Gêneros em comum com o perfil: {', '.join(candidato['generos_em_comum']) or 'nenhum'}.\n"
        + (
            f"A IGDB aponta este jogo como parecido com: {', '.join(candidato['parecido_com'])}.\n"
            if candidato["parecido_com"]
            else ""
        )
        +        "Em uma frase, em português, explique por que este jogo combina com o "
        "perfil. Use somente os gêneros e os jogos parecidos citados acima. "
        "Não mencione plataformas nem afirme nada que não esteja nos dados."
    )


def explicacao_padrao(candidato: dict) -> str:
    """Plano B, montado pelo código, caso a IA local falhe ou demore."""
    if candidato["parecido_com"]:
        parecidos = ", ".join(candidato["parecido_com"])
        return f"Recomendado por ser parecido com {parecidos}, que você curtiu."
    comuns = ", ".join(candidato["generos_em_comum"])
    return f"Recomendado por compartilhar os gêneros {comuns} com os jogos que você mais gosta."
