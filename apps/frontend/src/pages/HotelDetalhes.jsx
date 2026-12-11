import { useEffect, useState } from 'react'

import QuartosDoHotel from '../components/QuartosDoHotel'

const API = '/api/v1'

export default function HotelDetalhes({ hotelId }) {
  const [hotel, setHotel] = useState(null)
  const [carregando, setCarregando] = useState(true)
  const [erro, setErro] = useState(null)

  useEffect(() => {
    const controller = new AbortController()

    async function carregarHotel() {
      setCarregando(true)
      setErro(null)
      setHotel(null)

      try {
        const resposta = await fetch(`${API}/hoteis`, {
          signal: controller.signal,
        })

        if (!resposta.ok) {
          throw new Error('Não foi possível consultar os hotéis.')
        }

        const hoteis = await resposta.json()

        if (!Array.isArray(hoteis)) {
          throw new Error('Formato inválido de resposta da API.')
        }

        const encontrado = hoteis.find(
          (item) => item.id === hotelId
        )

        setHotel(encontrado ?? null)
      } catch (error) {
        if (error.name === 'AbortError') return
        setErro(error.message)
      } finally {
        if (!controller.signal.aborted) {
          setCarregando(false)
        }
      }
    }

    carregarHotel()

    return () => controller.abort()
  }, [hotelId])

  return (
    <main className="container my-5">
      <a href="/" className="btn btn-outline-secondary mb-4">
        Voltar aos hotéis
      </a>

      {carregando && (
        <div className="alert alert-info" role="status">
          Carregando informações do hotel...
        </div>
      )}

      {!carregando && erro && (
        <div className="alert alert-danger" role="alert">
          {erro}
        </div>
      )}

      {!carregando && !erro && !hotel && (
        <div className="alert alert-warning" role="status">
          Hotel não encontrado.
        </div>
      )}

    {!carregando && !erro && hotel && (
      <>
        <section className="card shadow-sm">
          <div className="card-body">
            <h1 className="h2 text-primary">{hotel.nome}</h1>

            <p className="mb-2">
              <strong>Cidade:</strong>{' '}
              {hotel.cidade?.nome ?? 'Não informada'}
            </p>

            {hotel.categoria_estrelas != null && (
              <p className="mb-0">
                <strong>Categoria:</strong>{' '}
                {hotel.categoria_estrelas}{' '}
                {hotel.categoria_estrelas === 1 ? 'estrela' : 'estrelas'}
              </p>
            )}
          </div>
        </section>

        <QuartosDoHotel hotelId={hotel.id} />
      </>
    )}
    </main>
  )
}
