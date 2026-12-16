import { NavLink } from 'react-router-dom'

import { useAuth } from '../context/AuthContext'

export function Sidebar() {
  const { usuario, sair } = useAuth()

  return (
    <aside className="barra-lateral">
      <h1 className="logo">GemLog</h1>
      <nav>
        <NavLink to="/biblioteca" className={({ isActive }) => (isActive ? 'item-ativo' : 'item-menu')}>
          Minha biblioteca
        </NavLink>
        <NavLink to="/listas" className={({ isActive }) => (isActive ? 'item-ativo' : 'item-menu')}>
          Listas
        </NavLink>
        <NavLink to="/recomendacoes" className={({ isActive }) => (isActive ? 'item-ativo' : 'item-menu')}>
          Recomendações
        </NavLink>
      </nav>
      <div className="rodape-lateral">
        <span className="texto-apoio">{usuario?.nome || usuario?.email}</span>
        <button className="botao-link" onClick={sair}>
          Sair
        </button>
      </div>
    </aside>
  )
}
