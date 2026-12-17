
import math
from collections import Counter

PESO_STATUS = {
    "jogando": 2,
    "jogou": 2,
    "deseja_jogar": 1,
    "abandonado": -1,
    "sem_interesse": -2,
}

PESO_FEEDBACK = {"gostei": 3, "nao_gostei": -3}

ESPECIFICIDADE_MINIMA = 0.3

PESO_SIMILARIDADE = 0.25
PESO_TAGS = 0.5
PESO_GENEROS = 0.25


def separar_generos(texto: str | None) -> list[str]:
    return [g.strip() for g in (texto or "").split(",") if g.strip()]


def _nota(item: dict) -> int | None:
    avaliacao = item.get("avaliacao")
    if isinstance(avaliacao, list):
        avaliacao = avaliacao[0] if avaliacao else None
    return avaliacao["nota"] if avaliacao else None


def peso_do_item(item: dict) -> int:
    if "peso_base" in item:
        return item["peso_base"]
    nota = _nota(item)
    if nota is not None:
        return nota - 5
    return PESO_STATUS.get(item.get("status"), 0)


def feedback_do_registro(registro: dict) -> dict | None:
    feedback = registro.get("feedback_recomendacao")
    if isinstance(feedback, list):
        feedback = feedback[0] if feedback else None
    return feedback or None


def _somar_pesos(itens, recomendacoes_anteriores, extrair) -> dict:
    perfil: dict = {}
    for item in itens:
        peso = peso_do_item(item)
        for atributo in extrair(item["jogo"]):
            perfil[atributo] = perfil.get(atributo, 0) + peso
    for rec in recomendacoes_anteriores or []:
        feedback = feedback_do_registro(rec)
        if not feedback:
            continue
        peso = PESO_FEEDBACK.get(feedback["avaliacao"], 0)
        for atributo in extrair(rec["jogo"]):
            perfil[atributo] = perfil.get(atributo, 0) + peso
    return perfil


def calcular_perfil(itens: list[dict], recomendacoes_anteriores: list[dict] | None = None) -> dict[str, int]:
    return _somar_pesos(
        itens, recomendacoes_anteriores, lambda jogo: separar_generos(jogo.get("genero"))
    )


def calcular_perfil_tags(
    itens: list[dict],
    tags_por_igdb_id: dict[int, list[str]],
    recomendacoes_anteriores: list[dict] | None = None,
) -> dict[str, int]:
    return _somar_pesos(
        itens,
        recomendacoes_anteriores,
        lambda jogo: tags_por_igdb_id.get(jogo["igdb_id"], []),
    )


def generos_preferidos(perfil: dict[str, int], quantidade: int = 3) -> list[str]:
    positivos = [(g, p) for g, p in perfil.items() if p > 0]
    positivos.sort(key=lambda par: par[1], reverse=True)
    return [g for g, _ in positivos[:quantidade]]


def marcar_como_base(itens: list[dict]) -> list[dict]:
    return [{**i, "peso_base": max(peso_do_item(i), 1)} for i in itens]


def jogos_favoritos(itens: list[dict], quantidade: int = 5) -> list[dict]:
    com_gosto = [i for i in itens if peso_do_item(i) > 0]
    com_gosto.sort(key=peso_do_item, reverse=True)
    return com_gosto[:quantidade]


def mapa_parecidos(
    favoritos: list[dict], similares_por_favorito: dict[int, list[int]]
) -> dict[int, list[dict]]:
    mapa: dict[int, list[dict]] = {}
    for favorito in favoritos:
        igdb_id = favorito["jogo"]["igdb_id"]
        for similar_id in similares_por_favorito.get(igdb_id, []):
            mapa.setdefault(similar_id, []).append(
                {"titulo": favorito["jogo"]["titulo"], "peso": peso_do_item(favorito)}
            )
    return mapa


def ids_mais_parecidos(parecidos: dict[int, list[dict]], limite: int) -> list[int]:
    return sorted(
        parecidos, key=lambda i: sum(o["peso"] for o in parecidos[i]), reverse=True
    )[:limite]


def especificidade_das_tags(candidatos: list[dict]) -> dict[str, float]:
    total = len(candidatos)
    contagem = Counter(tag for c in candidatos for tag in set(c.get("tags", [])))
    return {tag: math.log((total + 1) / quantos) for tag, quantos in contagem.items()}


def _componentes(
    perfil: dict[str, int],
    perfil_tags: dict[str, int],
    especificidade: dict[str, float],
    candidato: dict,
    parecidos: dict[int, list[dict]],
) -> dict:
    generos = separar_generos(candidato.get("genero"))
    origem = parecidos.get(candidato["igdb_id"], [])
    tags_comuns = sorted(
        (
            t
            for t in candidato.get("tags", [])
            if perfil_tags.get(t, 0) > 0 and especificidade.get(t, 0) >= ESPECIFICIDADE_MINIMA
        ),
        key=lambda t: perfil_tags[t] * especificidade.get(t, 0),
        reverse=True,
    )
    return {
        **candidato,
        "pontos_similaridade": sum(o["peso"] for o in origem),
        "pontos_tags": sum(perfil_tags[t] * especificidade.get(t, 0) for t in tags_comuns),
        "pontos_generos": sum(perfil.get(g, 0) for g in generos),
        "parecido_com": [o["titulo"] for o in origem],
        "generos_em_comum": [g for g in generos if perfil.get(g, 0) > 0],
        "tags_em_comum": tags_comuns[:5],
    }


def _normalizar(valores: list[float]) -> list[float]:
    maximo = max(max(valores, default=0), 0)
    return [max(v, 0) / maximo if maximo else 0 for v in valores]


def ranquear(
    perfil: dict[str, int],
    candidatos: list[dict],
    igdb_ids_ja_possuidos: set[int],
    quantidade: int,
    parecidos: dict[int, list[dict]] | None = None,
    perfil_tags: dict[str, int] | None = None,
) -> list[dict]:
    parecidos = parecidos or {}
    perfil_tags = perfil_tags or {}
    unicos = {c["igdb_id"]: c for c in candidatos}.values()
    restantes = [c for c in unicos if c["igdb_id"] not in igdb_ids_ja_possuidos]
    especificidade = especificidade_das_tags(restantes)

    brutos = [_componentes(perfil, perfil_tags, especificidade, c, parecidos) for c in restantes]
    brutos = [
        c for c in brutos if c["parecido_com"] or c["generos_em_comum"] or c["tags_em_comum"]
    ]

    sim = _normalizar([c["pontos_similaridade"] for c in brutos])
    tag = _normalizar([c["pontos_tags"] for c in brutos])
    gen = _normalizar([c["pontos_generos"] for c in brutos])
    for c, s, t, g in zip(brutos, sim, tag, gen):
        final = PESO_SIMILARIDADE * s + PESO_TAGS * t + PESO_GENEROS * g
        c["pontuacao"] = round(final * 100, 1)
    brutos.sort(key=lambda c: (c["pontuacao"], c.get("popularidade") or 0), reverse=True)
    return brutos[:quantidade]


def montar_prompt(favoritos: list[dict], candidato: dict) -> str:
    gostos = "; ".join(
        f"{f['jogo']['titulo']}"
        + (f" (nota {_nota(f)})" if _nota(f) is not None else "")
        for f in favoritos
    )
    linhas = [
        f"Perfil do usuário: gostou de {gostos}.",
        f"Jogo recomendado: {candidato['titulo']}.",
        f"Gêneros do jogo: {candidato.get('genero') or 'não informado'}.",
    ]
    if candidato["tags_em_comum"]:
        linhas.append(
            "Características em comum com o gosto do usuário: "
            + ", ".join(candidato["tags_em_comum"])
            + "."
        )
    if candidato["parecido_com"]:
        linhas.append(
            "A IGDB aponta este jogo como parecido com: "
            + ", ".join(candidato["parecido_com"])
            + "."
        )
    linhas.append(
        "Em uma frase, em português, explique por que este jogo combina com o "
        "usuário, citando no máximo dois motivos concretos dos dados acima. "
        "Use SOMENTE as informações escritas acima: não use o que você sabe "
        "sobre o jogo (prêmios, enredo, cenário) nem mencione plataformas. "
        "Se houver pouca informação, diga apenas o que os dados mostram."
    )
    return "\n".join(linhas)


def explicacao_padrao(candidato: dict) -> str:
    if candidato["parecido_com"]:
        return f"Recomendado por ser parecido com {', '.join(candidato['parecido_com'])}, que você curtiu."
    if candidato["tags_em_comum"]:
        return f"Recomendado por ter em comum com o seu gosto: {', '.join(candidato['tags_em_comum'][:3])}."
    comuns = ", ".join(candidato["generos_em_comum"])
    return f"Recomendado por compartilhar os gêneros {comuns} com os jogos que você mais gosta."
