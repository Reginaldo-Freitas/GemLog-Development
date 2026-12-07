import { useEffect, useState } from 'react'

import { Sidebar } from '../components/Sidebar'
import { api } from '../lib/api'

export function Lists() {
  const [listas, setListas] = useState([])
  const [biblioteca, setBiblioteca] = useState([])
  const [carregando, setCarregando] = useState(true)
  const [erro, setErro] = useState('')

  // formulário de criação
  const [novoNome, setNovoNome] = useState('')
  const [novaDescricao, setNovaDescricao] = useState('')

  // edição inline (uma lista por vez)
  const [editandoId, setEditandoId] = useState(null)
  const [editNome, setEditNome] = useState('')
  const [editDescricao, setEditDescricao] = useState('')

  // jogo escolhido no seletor de cada lista: { [listaId]: jogoId }
  const [jogoEscolhido, setJogoEscolhido] = useState({})

  async function carregar() {
    try {
      const [dadosListas, dadosBiblioteca] = await Promise.all([
        api.listarListas(),
        api.listarBiblioteca(),
      ])
      setListas(dadosListas)
      setBiblioteca(dadosBiblioteca)
    } catch (e) {
      setErro(e.message)
    } finally {
      setCarregando(false)
    }
  }

  useEffect(() => {
    carregar()
  }, [])

  async function executar(acao) {
    setErro('')
    try {
      await acao()
      await carregar()
    } catch (e) {
      setErro(e.message)
    }
  }

  function handleCriar(evento) {
    evento.preventDefault()
    if (!novoNome.trim()) return
    executar(async () => {
      await api.criarLista(novoNome.trim(), novaDescricao.trim())
      setNovoNome('')
      setNovaDescricao('')
    })
  }

  function iniciarEdicao(lista) {
    setEditandoId(lista.id)
    setEditNome(lista.nome)
    setEditDescricao(lista.descricao || '')
  }

  function handleSalvarEdicao(evento) {
    evento.preventDefault()
    if (!editNome.trim()) return
    executar(async () => {
      await api.atualizarLista(editandoId, editNome.trim(), editDescricao.trim())
      setEditandoId(null)
    })
  }

  function handleExcluir(lista) {
    if (!window.confirm(`Excluir a lista "${lista.nome}"? Os jogos continuam na sua biblioteca.`)) return
    executar(() => api.excluirLista(lista.id))
  }

  function handleAdicionarJogo(lista) {
    const jogoId = jogoEscolhido[lista.id]
    if (!jogoId) return
    executar(async () => {
      await api.adicionarJogoNaLista(lista.id, jogoId)
      setJogoEscolhido((atual) => ({ ...atual, [lista.id]: '' }))
    })
  }

  function handleRemoverJogo(lista, jogoId) {
    executar(() => api.removerJogoDaLista(lista.id, jogoId))
  }

  // jogos da biblioteca que ainda não estão na lista
  function jogosDisponiveis(lista) {
    const naLista = new Set(lista.lista_jogo.map((vinculo) => vinculo.jogo_id))
    return biblioteca.filter((item) => !naLista.has(item.jogo_id))
  }

  return (
    <div className="pagina-biblioteca">
      <Sidebar />

      <main className="conteudo-principal">
        <h2>Minhas listas</h2>

        <form className="form-lista" onSubmit={handleCriar}>
          <input
            type="text"
            placeholder="Nome da lista (ex.: Para jogar nas férias)"
            maxLength={60}
            value={novoNome}
            onChange={(evento) => setNovoNome(evento.target.value)}
          />
          <input
            type="text"
            placeholder="Descrição (opcional)"
            maxLength={200}
            value={novaDescricao}
            onChange={(evento) => setNovaDescricao(evento.target.value)}
          />
          <button type="submit" className="botao-primario">
            Criar lista
          </button>
        </form>

        {erro && <p className="mensagem-erro">{erro}</p>}

        {carregando ? (
          <p className="texto-apoio">Carregando suas listas...</p>
        ) : listas.length === 0 ? (
          <p className="texto-apoio">Você ainda não criou nenhuma lista.</p>
        ) : (
          <div className="grade-listas">
            {listas.map((lista) => {
              const disponiveis = jogosDisponiveis(lista)
              return (
                <section key={lista.id} className="cartao-lista">
                  {editandoId === lista.id ? (
                    <form onSubmit={handleSalvarEdicao}>
                      <input
                        type="text"
                        maxLength={60}
                        value={editNome}
                        onChange={(evento) => setEditNome(evento.target.value)}
                      />
                      <input
                        type="text"
                        maxLength={200}
                        placeholder="Descrição (opcional)"
                        value={editDescricao}
                        onChange={(evento) => setEditDescricao(evento.target.value)}
                      />
                      <div className="acoes-cartao">
                        <button type="submit" className="botao-primario">
                          Salvar
                        </button>
                        <button type="button" className="botao-secundario" onClick={() => setEditandoId(null)}>
                          Cancelar
                        </button>
                      </div>
                    </form>
                  ) : (
                    <>
                      <h3>{lista.nome}</h3>
                      {lista.descricao && <p className="texto-apoio">{lista.descricao}</p>}
                      <p className="texto-apoio">
                        {lista.lista_jogo.length} {lista.lista_jogo.length === 1 ? 'jogo' : 'jogos'}
                      </p>
                    </>
                  )}

                  <ul className="jogos-da-lista">
                    {lista.lista_jogo.map((vinculo) => (
                      <li key={vinculo.id}>
                        <span>{vinculo.jogo.titulo}</span>
                        <button
                          className="botao-link"
                          onClick={() => handleRemoverJogo(lista, vinculo.jogo_id)}
                        >
                          Remover
                        </button>
                      </li>
                    ))}
                  </ul>

                  <div className="adicionar-na-lista">
                    <select
                      value={jogoEscolhido[lista.id] || ''}
                      onChange={(evento) =>
                        setJogoEscolhido((atual) => ({ ...atual, [lista.id]: evento.target.value }))
                      }
                      disabled={disponiveis.length === 0}
                    >
                      <option value="">
                        {disponiveis.length === 0 ? 'Sem jogos disponíveis' : 'Adicionar jogo da biblioteca...'}
                      </option>
                      {disponiveis.map((item) => (
                        <option key={item.jogo_id} value={item.jogo_id}>
                          {item.jogo.titulo}
                        </option>
                      ))}
                    </select>
                    <button
                      className="botao-secundario"
                      onClick={() => handleAdicionarJogo(lista)}
                      disabled={!jogoEscolhido[lista.id]}
                    >
                      Adicionar
                    </button>
                  </div>

                  {editandoId !== lista.id && (
                    <div className="acoes-cartao">
                      <button className="botao-secundario" onClick={() => iniciarEdicao(lista)}>
                        Editar
                      </button>
                      <button className="botao-perigo" onClick={() => handleExcluir(lista)}>
                        Excluir
                      </button>
                    </div>
                  )}
                </section>
              )
            })}
          </div>
        )}
      </main>
    </div>
  )
}
