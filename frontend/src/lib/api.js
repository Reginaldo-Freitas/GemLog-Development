// Cliente HTTP simples para falar com o backend Python do GemLog.
// Guarda o token de sessão recebido no login e o envia em toda
// requisição autenticada (Authorization: Bearer <token>).

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'
const CHAVE_TOKEN = 'gemlog_token'

function obterToken() {
  return localStorage.getItem(CHAVE_TOKEN)
}

async function requisitar(caminho, opcoes = {}) {
  const token = obterToken()

  const resposta = await fetch(`${API_URL}${caminho}`, {
    ...opcoes,
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...opcoes.headers,
    },
  })

  if (!resposta.ok) {
    const erro = await resposta.json().catch(() => ({}))
    throw new Error(erro.detail || 'Ocorreu um erro inesperado. Tente novamente.')
  }

  if (resposta.status === 204) return null
  return resposta.json()
}

export const api = {
  cadastrar: (nome, email, senha) =>
    requisitar('/auth/cadastro', { method: 'POST', body: JSON.stringify({ nome, email, senha }) }),

  entrar: (email, senha) =>
    requisitar('/auth/login', { method: 'POST', body: JSON.stringify({ email, senha }) }),

  buscarJogosIGDB: (termo) =>
    requisitar(`/biblioteca/buscar-jogos?termo=${encodeURIComponent(termo)}`),

  listarBiblioteca: () => requisitar('/biblioteca'),

  adicionarJogo: (igdbId, status = 'deseja_jogar') =>
    requisitar('/biblioteca', { method: 'POST', body: JSON.stringify({ igdb_id: igdbId, status }) }),

  atualizarStatus: (itemId, status) =>
    requisitar(`/biblioteca/${itemId}`, { method: 'PATCH', body: JSON.stringify({ status }) }),

  removerJogo: (itemId) => requisitar(`/biblioteca/${itemId}`, { method: 'DELETE' }),

  salvarAvaliacao: (itemId, nota, comentario) =>
    requisitar(`/biblioteca/${itemId}/avaliacao`, {
      method: 'PUT',
      body: JSON.stringify({ nota, comentario }),
    }),

  removerAvaliacao: (itemId) =>
    requisitar(`/biblioteca/${itemId}/avaliacao`, { method: 'DELETE' }),
}

export { CHAVE_TOKEN }
