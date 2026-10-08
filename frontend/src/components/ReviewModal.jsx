import { useState } from 'react'

export function ReviewModal({ item, onFechar, onSalvar }) {
  const [nota, setNota] = useState(item.avaliacao?.nota ?? 8)
  const [comentario, setComentario] = useState(item.avaliacao?.comentario ?? '')

  function handleSubmit(evento) {
    evento.preventDefault()
    onSalvar(nota, comentario)
  }

  return (
    <div className="sobreposicao-modal" onClick={onFechar}>
      <div className="modal-cartao" onClick={(e) => e.stopPropagation()}>
        <h2>{item.jogo.titulo}</h2>
        <p className="texto-apoio">
          Esta avaliação é só sua: o GemLog não tem perfis públicos nem
          compartilhamento de biblioteca, então ninguém além de você vê
          essa nota ou comentário. A nota será usada para calcular a média de avaliação do jogo.
        </p>

        <form onSubmit={handleSubmit}>
          <label htmlFor="nota">Sua nota (1 a 10)</label>
          <input
            id="nota"
            type="number"
            min={1}
            max={10}
            value={nota}
            onChange={(evento) => setNota(Number(evento.target.value))}
            required
          />

          <label htmlFor="comentario">Comentário (opcional)</label>
          <textarea
            id="comentario"
            rows={4}
            placeholder="Escreva sua avaliação..."
            value={comentario}
            onChange={(evento) => setComentario(evento.target.value)}
          />

          <div className="acoes-modal">
            <button type="button" className="botao-secundario" onClick={onFechar}>
              Cancelar
            </button>
            <button type="submit" className="botao-primario">
              Salvar avaliação
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
