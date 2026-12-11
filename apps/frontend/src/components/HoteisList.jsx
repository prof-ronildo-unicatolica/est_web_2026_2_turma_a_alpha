import { useEffect, useState } from 'react'

const API = '/api/v1'

export default function HoteisList() {
  const [hoteis, setHoteis] = useState([])
  const [carregando, setCarregando] = useState(true)
  const [erro, setErro] = useState(null)

  useEffect(() => {
    const controller = new AbortController()

    async function carregarHoteis() {
      setCarregando(true)
      setErro(null)

      try {
        const res = await fetch(`${API}/hoteis`, { signal: controller.signal })
        if (!res.ok) {
          throw new Error(`GET /hoteis devolveu status ${res.status}`)
        }

        const data = await res.json()
        if (!Array.isArray(data)) {
          throw new Error('Formato de resposta inválido recebido da API.')
        }

        setHoteis(data)
      } catch (err) {
        if (err.name === 'AbortError') return
        setErro(err.message || 'Erro inesperado ao buscar hotéis.')
      } finally {
        if (!controller.signal.aborted) {
          setCarregando(false)
        }
      }
    }

    carregarHoteis()

    return () => {
      controller.abort()
    }
  }, [])

  return (
    <section className="my-5" id="hoteis-list">
      <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
        <h2 className="text-secondary mb-0 fs-4">Hotéis Cadastrados</h2>
        {!carregando && !erro && (
          <span className="badge bg-primary-subtle text-primary-emphasis">
            {hoteis.length} {hoteis.length === 1 ? 'hotel' : 'hotéis'}
          </span>
        )}
      </div>

      {carregando && (
        <div className="d-flex align-items-center gap-2 py-4 text-secondary" role="status">
          <div className="spinner-border spinner-border-sm text-primary" aria-hidden="true" />
          <span>Carregando hotéis...</span>
        </div>
      )}

      {!carregando && erro && (
        <div className="alert alert-danger mb-0" role="alert">
          <strong>Não foi possível carregar os hotéis:</strong> {erro}
        </div>
      )}

      {!carregando && !erro && hoteis.length === 0 && (
        <div className="alert alert-info mb-0" role="status">
          Nenhum hotel cadastrado no momento.
        </div>
      )}

      {!carregando && !erro && hoteis.length > 0 && (
        <div className="row row-cols-1 row-cols-md-2 row-cols-lg-3 g-4">
          {hoteis.map((hotel) => (
            <div className="col" key={hotel.id ?? hotel.nome}>
              <article className="card h-100 shadow-sm hotel-card">
                <div className="card-body d-flex flex-column justify-content-between">
                  <h3 className="card-title fs-5 fw-bold text-primary mb-2">
                    {hotel.nome}
                  </h3>
                  <p className="card-text text-muted small mb-0">
                    Cidade:{' '}
                    <span className="fw-semibold text-body">
                      {hotel.cidade?.nome ?? 'Cidade não informada'}
                    </span>
                  </p>
                  {hotel.id && (
                    <a
                      href={`/?hotel_id=${encodeURIComponent(hotel.id)}`}
                      className="btn btn-outline-primary mt-3"
                      aria-label={`Ver detalhes de ${hotel.nome}`}
                    >
                      Ver detalhes
                    </a>
                  )}
                </div>
              </article>
            </div>
          ))}
        </div>
      )}
    </section>
  )
}
