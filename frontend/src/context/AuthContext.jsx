import { createContext, useContext, useState } from 'react'

import { api, CHAVE_TOKEN } from '../lib/api'

const CHAVE_USUARIO = 'gemlog_usuario'
const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [usuario, setUsuario] = useState(() => {
    const salvo = localStorage.getItem(CHAVE_USUARIO)
    return salvo ? JSON.parse(salvo) : null
  })

  function salvarSessao(token, dadosUsuario) {
    localStorage.setItem(CHAVE_TOKEN, token)
    localStorage.setItem(CHAVE_USUARIO, JSON.stringify(dadosUsuario))
    setUsuario(dadosUsuario)
  }

  async function cadastrar(nome, email, senha) {
    await api.cadastrar(nome, email, senha)
    await entrar(email, senha)
  }

  async function entrar(email, senha) {
    const resposta = await api.entrar(email, senha)
    salvarSessao(resposta.access_token, resposta.usuario)
  }

  function sair() {
    localStorage.removeItem(CHAVE_TOKEN)
    localStorage.removeItem(CHAVE_USUARIO)
    setUsuario(null)
  }

  return (
    <AuthContext.Provider value={{ usuario, cadastrar, entrar, sair }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  return useContext(AuthContext)
}
