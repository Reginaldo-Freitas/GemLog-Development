import { useEffect, useState } from 'react'

import { GameCard } from '../components/GameCard'
import { ReviewModal } from '../components/ReviewModal'
import { useAuth } from '../context/AuthContext'
import { api } from '../lib/api'

const STATUS_OPCOES = [
  { valor: 'jogando', rotulo: 'Jogando' },
  { valor: 'jogou', rotulo: 'Jogou' },
  { valor: 'deseja_jogar', rotulo: 'Deseja jogar' },
  { valor: 'abandonado', rotulo: 'Abandonado' },
  { valor: 'sem_interesse', rotulo: 'Não tenho interesse' },
]

export function Library() {
  const { usuario, sair } = useAuth()

  const [itens, setItens] = useState([])
  const [carregando, setCarregando] = useState(true)
  const [erro, setErro] = useState('')

  const [termoBusca, setTermoBusca] = useState('')
  const [resultadosBusca, setResultadosBusca] = useState([])
  const [buscando, setBuscando] = useState(false)

  const [itemEmAvaliacao, setItemEmAvaliacao] = useState(null)

  async function carregarBiblioteca() {
    setCarregando(true)
    try {
      const dados = await api.listarBiblioteca()
      setItens(dados)
    } catch (e) {
      setErro(e.message)
    } finally {
      setCarregando(false)
    }
  }

  useEffect(() => {
    carregarBiblioteca()
  }, [])

  async function handleBuscar(evento) {
    evento.preventDefault()
    if (!termoBusca.trim()) return
    setBuscando(true)
    setErro('')
    try {
      const resultados = await api.buscarJogosIGDB(termoBusca)
      setResultadosBusca(resultados)
    } catch (e) {
      setErro(e.message)
    } finally {
      setBuscando(false)
    }
  }

  async function handleAdicionar(igdbId) {
    try {
      await api.adicionarJogo(igdbId)
      setResultadosBusca([])
      setTermoBusca('')
      await carregarBiblioteca()
    } catch (e) {
      setErro(e.message)
    }
  }

  async function handleAtualizarStatus(itemId, status) {
    try {
      await api.atualizarStatus(itemId, status)
      await carregarBiblioteca()
    } catch (e) {
      setErro(e.message)
    }
  }

  async function handleRemover(itemId) {
    const confirmar = window.confirm('Remover este jogo da sua biblioteca?')
    if (!confirmar) return
    try {
      await api.removerJogo(itemId)
      await carregarBiblioteca()
    } catch (e) {
      setErro(e.message)
    }
  }

  async function handleSalvarAvaliacao(nota, comentario) {
    try {
      await api.salvarAvaliacao(itemEmAvaliacao.id, nota, comentario)
      setItemEmAvaliacao(null)
      await carregarBiblioteca()
    } catch (e) {
      setErro(e.message)
    }
  }

  return (
    <div className="pagina-biblioteca">
      <aside className="barra-lateral">
        <h1 className="logo">GemLog</h1>
        <nav>
          <span className="item-ativo">Minha biblioteca</span>
        </nav>
        <div className="rodape-lateral">
          <span className="texto-apoio">{usuario?.nome || usuario?.email}</span>
          <button className="botao-link" onClick={sair}>
            Sair
          </button>
        </div>
      </aside>

      <main className="conteudo-principal">
        <h2>Minha biblioteca</h2>

        <form className="barra-busca" onSubmit={handleBuscar}>
          <input
            type="text"
            placeholder="Buscar jogos na IGDB para adicionar..."
            value={termoBusca}
            onChange={(evento) => setTermoBusca(evento.target.value)}
          />
          <button type="submit" className="botao-secundario" disabled={buscando}>
            {buscando ? 'Buscando...' : 'Buscar'}
          </button>
        </form>

        {resultadosBusca.length > 0 && (
          <ul className="lista-resultados-busca">
            {resultadosBusca.map((jogo) => (
              <li key={jogo.igdb_id}>
                <span>
                  {jogo.titulo} {jogo.genero && <small>· {jogo.genero}</small>}
                </span>
                <button className="botao-primario" onClick={() => handleAdicionar(jogo.igdb_id)}>
                  Adicionar à biblioteca
                </button>
              </li>
            ))}
          </ul>
        )}

        {erro && <p className="mensagem-erro">{erro}</p>}

        {carregando ? (
          <p className="texto-apoio">Carregando sua biblioteca...</p>
        ) : itens.length === 0 ? (
          <p className="texto-apoio">
            Sua biblioteca está vazia. Busque um jogo acima para começar.
          </p>
        ) : (
          <div className="grade-jogos">
            {itens.map((item) => (
              <GameCard
                key={item.id}
                item={item}
                opcoesStatus={STATUS_OPCOES}
                onMudarStatus={(status) => handleAtualizarStatus(item.id, status)}
                onRemover={() => handleRemover(item.id)}
                onAvaliar={() => setItemEmAvaliacao(item)}
              />
            ))}
          </div>
        )}
      </main>

      {itemEmAvaliacao && (
        <ReviewModal
          item={itemEmAvaliacao}
          onFechar={() => setItemEmAvaliacao(null)}
          onSalvar={handleSalvarAvaliacao}
        />
      )}
    </div>
  )
}
