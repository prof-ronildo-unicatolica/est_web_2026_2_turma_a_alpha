import { useEffect, useState } from 'react'

const API = '/api/v1'

const formatadorMoeda = new Intl.NumberFormat('pt-BR', {
  style: 'currency',
  currency: 'BRL',
})

export default function QuartosDoHotel({ hotelId }) {
  const [quartos, setQuartos] = useState([])
  const [carregando, setCarregando] = useState(true)
  const [erro, setErro] = useState(null)

  useEffect(() => {
    const controller = new AbortController()

    async function carregarQuartos() {
      setCarregando(true)
      setErro(null)
      setQuartos([])

      try {
        const resposta = await fetch(
          `${API}/quartos?hotel_id=${encodeURIComponent(hotelId)}`,
          { signal: controller.signal }
        )

        if (!resposta.ok) {
          throw new Error('Não foi possível consultar os quartos.')
        }

        const dados = await resposta.json()

        if (!Array.isArray(dados)) {
          throw new Error('Formato inválido de resposta da API.')
        }

        setQuartos(dados)
      } catch (error) {
        if (error.name === 'AbortError') return
        setErro(error.message || 'Erro ao carregar quartos.')
      } finally {
        if (!controller.signal.aborted) {
          setCarregando(false)
        }
      }
    }

    carregarQuartos()

    return () => controller.abort()
  }, [hotelId])

  return (
    <section className="mt-4" aria-label="Quartos do hotel">
      <h2 className="h4 mb-3">Quartos do hotel</h2>

      {carregando && (
        <p role="status">Carregando quartos...</p>
      )}

      {!carregando && erro && (
        <div className="alert alert-danger" role="alert">
          {erro}
        </div>
      )}

      {!carregando && !erro && quartos.length === 0 && (
        <div className="alert alert-info" role="status">
          Este hotel ainda não possui quartos cadastrados.
        </div>
      )}

      {!carregando && !erro && quartos.length > 0 && (
        <div className="row row-cols-1 row-cols-md-2 g-3">
          {quartos.map((quarto) => (
            <div className="col" key={quarto.id}>
              <article className="card h-100 shadow-sm">
                <div className="card-body">
                  <h3 className="h5">
                    Quarto {quarto.numero}
                  </h3>

                  <p><strong>Tipo:</strong> {quarto.tipo}</p>

                  <p>
                    <strong>Preço-base da diária:</strong>{' '}
                    {formatadorMoeda.format(Number(quarto.preco_diaria))}
                  </p>

                  <p className="mb-1">
                    <strong>Máximo de adultos:</strong> {quarto.max_adultos}
                  </p>

                  <p className="mb-0">
                    <strong>Máximo de crianças:</strong> {quarto.max_criancas}
                  </p>
                </div>
              </article>
            </div>
          ))}
        </div>
      )}
    </section>
  )
}
