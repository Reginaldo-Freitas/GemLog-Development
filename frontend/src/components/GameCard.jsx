export function GameCard({ item, opcoesStatus, onMudarStatus, onRemover, onAvaliar }) {
  const { jogo, status, avaliacao } = item

  return (
    <div className="cartao-jogo">
      {jogo.capa_url && <img src={jogo.capa_url} alt={jogo.titulo} />}

      <div className="info-jogo">
        <h3>{jogo.titulo}</h3>
        {jogo.genero && <p className="texto-apoio">{jogo.genero}</p>}

        <select
          className="seletor-status"
          value={status}
          onChange={(evento) => onMudarStatus(evento.target.value)}
        >
          {opcoesStatus.map((opcao) => (
            <option key={opcao.valor} value={opcao.valor}>
              {opcao.rotulo}
            </option>
          ))}
        </select>

        {avaliacao ? (
          <p className="nota-avaliacao">Sua nota: {avaliacao.nota}/10</p>
        ) : (
          <p className="texto-apoio">Você ainda não avaliou este jogo.</p>
        )}

        <div className="acoes-cartao">
          <button className="botao-secundario" onClick={onAvaliar}>
            {avaliacao ? 'Editar avaliação' : 'Avaliar'}
          </button>
          <button className="botao-perigo" onClick={onRemover}>
            Remover
          </button>
        </div>
      </div>
    </div>
  )
}
