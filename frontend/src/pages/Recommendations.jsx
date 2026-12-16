import { useEffect, useState } from 'react'

import { Sidebar } from '../components/Sidebar'
import { api } from '../lib/api'

export function Recommendations() {
  const [recomendacoes, setRecomendacoes] = useState([])
  const [carregando, setCarregando] = useState(true)
  const [gerando, setGerando] = useState(false)
  const [erro, setErro] = useState('')
  const [aviso, setAviso] = useState('')
  const [adicionados, setAdicionados] = useState({}) // { [id da recomendação]: true }
  const [biblioteca, setBiblioteca] = useState([])
  const [base, setBase] = useState([]) // igdb_id dos jogos escolhidos (até 5)
  const [usarFeedback, setUsarFeedback] = useState(true)

  const LIMITE_BASE = 5

  async function carregar() {
    try {
      setRecomendacoes(await api.listarRecomendacoes())
    } catch (e) {
      setErro(e.message)
    } finally {
      setCarregando(false)
    }
  }

  useEffect(() => {
    carregar()
    api.listarBiblioteca().then(setBiblioteca).catch((e) => setErro(e.message))
  }, [])

  function alternarBase(igdbId) {
    setBase((atual) => {
      if (atual.includes(igdbId)) return atual.filter((id) => id !== igdbId)
      if (atual.length >= LIMITE_BASE) return atual
      return [...atual, igdbId]
    })
  }

  async function handleGerar() {
    setGerando(true)
    setErro('')
    setAviso('')
    try {
      const novas = await api.gerarRecomendacoes(base, usarFeedback)
      if (novas.length === 0) {
        setAviso('Não encontramos novas recomendações agora. Avalie mais jogos ou tente depois.')
      } else if (novas.some((n) => !n.explicacao_por_ia)) {
        setAviso('A IA local não respondeu para alguns jogos, que ficaram com uma explicação padrão.')
      }
      await carregar()
    } catch (e) {
      setErro(e.message)
    } finally {
      setGerando(false)
    }
  }

  // Clicar no feedback já marcado remove; em outro, cria ou troca.
  async function handleFeedback(rec, valor) {
    setErro('')
    try {
      if (rec.feedback?.avaliacao === valor) {
        await api.removerFeedback(rec.id)
      } else {
        await api.salvarFeedback(rec.id, valor)
      }
      await carregar()
    } catch (e) {
      setErro(e.message)
    }
  }

  async function handleAdicionar(rec) {
    setErro('')
    try {
      await api.adicionarJogo(rec.igdb_id)
      setAdicionados((atual) => ({ ...atual, [rec.id]: true }))
    } catch (e) {
      setErro(e.message)
    }
  }

  async function handleExcluir(rec) {
    if (!window.confirm(`Remover "${rec.titulo}" do histórico de recomendações?`)) return
    setErro('')
    try {
      await api.excluirRecomendacao(rec.id)
      await carregar()
    } catch (e) {
      setErro(e.message)
    }
  }

  return (
    <div className="pagina-biblioteca">
      <Sidebar />

      <main className="conteudo-principal">
        <h2>Recomendações</h2>
        <p className="texto-apoio">
          Escolhidas pelo seu perfil de gostos. A explicação é escrita por uma IA que roda no
          seu computador.
        </p>

        <section className="escolha-base">
          <h3>Jogos-base</h3>
          <p className="texto-apoio">
            Escolha até {LIMITE_BASE} jogos da sua biblioteca para guiar a recomendação
            ({base.length}/{LIMITE_BASE}). Sem escolher nenhum, usamos os seus favoritos.
          </p>
          {biblioteca.length === 0 ? (
            <p className="texto-apoio">Sua biblioteca está vazia.</p>
          ) : (
            <div className="grade-base">
              {biblioteca.map((item) => {
                const marcado = base.includes(item.jogo.igdb_id)
                const bloqueado = !marcado && base.length >= LIMITE_BASE
                return (
                  <label
                    key={item.id}
                    className={`opcao-base${marcado ? ' marcada' : ''}${bloqueado ? ' bloqueada' : ''}`}
                  >
                    <input
                      type="checkbox"
                      checked={marcado}
                      disabled={bloqueado}
                      onChange={() => alternarBase(item.jogo.igdb_id)}
                    />
                    {item.jogo.titulo}
                  </label>
                )
              })}
            </div>
          )}
          <label className="opcao-feedback">
            <input
              type="checkbox"
              checked={usarFeedback}
              onChange={(e) => setUsarFeedback(e.target.checked)}
            />
            Considerar meus &quot;gostei / não gostei&quot; das recomendações anteriores
          </label>
        </section>

        <div className="barra-gerar">
          <button className="botao-primario" onClick={handleGerar} disabled={gerando}>
            {gerando
              ? 'A IA local está trabalhando...'
              : base.length > 0
                ? `Gerar com ${base.length} jogo${base.length > 1 ? 's' : ''} escolhido${base.length > 1 ? 's' : ''}`
                : 'Gerar recomendações'}
          </button>
          {gerando && <span className="texto-apoio">Pode levar de 10 a 40 segundos.</span>}
        </div>

        {erro && <p className="mensagem-erro">{erro}</p>}
        {aviso && <p className="texto-apoio">{aviso}</p>}

        {carregando ? (
          <p className="texto-apoio">Carregando seu histórico...</p>
        ) : recomendacoes.length === 0 ? (
          <p className="texto-apoio">
            Você ainda não tem recomendações. Avalie alguns jogos na biblioteca e clique em
            &quot;Gerar recomendações&quot;.
          </p>
        ) : (
          <div className="lista-recomendacoes">
            {recomendacoes.map((rec) => (
              <article key={rec.id} className="cartao-recomendacao">
                {rec.capa_url && <img src={rec.capa_url} alt={rec.titulo} />}

                <div className="corpo-recomendacao">
                  <h3>{rec.titulo}</h3>
                  {rec.genero && <p className="texto-apoio">{rec.genero}</p>}

                  <p className="explicacao">{rec.explicacao}</p>
                  <p className="texto-apoio">
                    {rec.explicacao_por_ia ? `Explicação da IA local (${rec.modelo})` : 'Explicação padrão'}
                    {rec.parecido_com.length > 0 && ` · Parecido com: ${rec.parecido_com.join(', ')}`}
                  </p>

                  <div className="acoes-recomendacao">
                    <button
                      className={rec.feedback?.avaliacao === 'gostei' ? 'botao-primario' : 'botao-secundario'}
                      onClick={() => handleFeedback(rec, 'gostei')}
                    >
                      Gostei
                    </button>
                    <button
                      className={rec.feedback?.avaliacao === 'nao_gostei' ? 'botao-primario' : 'botao-secundario'}
                      onClick={() => handleFeedback(rec, 'nao_gostei')}
                    >
                      Não gostei
                    </button>
                    <button
                      className="botao-secundario"
                      onClick={() => handleAdicionar(rec)}
                      disabled={adicionados[rec.id]}
                    >
                      {adicionados[rec.id] ? 'Adicionado' : 'Adicionar à biblioteca'}
                    </button>
                    <button className="botao-perigo" onClick={() => handleExcluir(rec)}>
                      Excluir
                    </button>
                  </div>
                </div>
              </article>
            ))}
          </div>
        )}
      </main>
    </div>
  )
}
