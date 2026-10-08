import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'

import { useAuth } from '../context/AuthContext'

export function Login() {
  const [email, setEmail] = useState('')
  const [senha, setSenha] = useState('')
  const [erro, setErro] = useState('')
  const [carregando, setCarregando] = useState(false)

  const { entrar } = useAuth()
  const navigate = useNavigate()

  async function handleSubmit(evento) {
    evento.preventDefault()
    setErro('')
    setCarregando(true)
    try {
      await entrar(email, senha)
      navigate('/biblioteca')
    } catch (e) {
      setErro(e.message)
    } finally {
      setCarregando(false)
    }
  }

  return (
    <div className="tela-auth">
      <div className="auth-cartao">
        <h1 className="logo">GemLog</h1>
        <p className="subtitulo">Sua biblioteca, suas descobertas</p>

        <h2>Bem-vindo de volta!</h2>
        <p className="texto-apoio">Entre na sua conta para continuar.</p>

        <form onSubmit={handleSubmit}>
          <label htmlFor="email">E-mail</label>
          <input
            id="email"
            type="email"
            placeholder="seu@email.com"
            value={email}
            onChange={(evento) => setEmail(evento.target.value)}
            required
          />

          <label htmlFor="senha">Senha</label>
          <input
            id="senha"
            type="password"
            placeholder="Digite sua senha"
            value={senha}
            onChange={(evento) => setSenha(evento.target.value)}
            required
          />

          {erro && <p className="mensagem-erro">{erro}</p>}

          <button type="submit" className="botao-primario" disabled={carregando}>
            {carregando ? 'Entrando...' : 'Entrar'}
          </button>
        </form>

        <p className="texto-rodape">
          Não tem uma conta? <Link to="/cadastro">Cadastre-se</Link>
        </p>
      </div>
    </div>
  )
}
