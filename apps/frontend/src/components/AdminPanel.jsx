import { useEffect, useState } from 'react'
import { adminRequest } from '../services/auth'

const API = '/api/v1'

export default function AdminPanel({ onVoltar }) {
  const [cidades, setCidades] = useState([])
  const [hoteis, setHoteis] = useState([])
  const [erro, setErro] = useState('')
  const [mensagem, setMensagem] = useState('')
  const [nomeCidade, setNomeCidade] = useState('')
  const [carregandoCidade, setCarregandoCidade] = useState(false)
  const [nomeHotel, setNomeHotel] = useState('')
  const [cidadeHotel, setCidadeHotel] = useState('')
  const [categoriaEstrelas, setCategoriaEstrelas] = useState('')
  const [carregandoHotel, setCarregandoHotel] = useState(false)

  useEffect(() => {
    async function carregarDados() {
      try {
        const [cidadesResponse, hoteisResponse] = await Promise.all([
          fetch(`${API}/cidades`),
          fetch(`${API}/hoteis`),
        ])

        if (!cidadesResponse.ok || !hoteisResponse.ok) {
          throw new Error('Não foi possível carregar os dados.')
        }

        const cidadesData = await cidadesResponse.json()
        const hoteisData = await hoteisResponse.json()

        setCidades(cidadesData)
        setHoteis(hoteisData)
      } catch (error) {
        setErro(error.message)
      }
    }

    carregarDados()
  }, [])

  async function handleCriarCidade(event) {
    event.preventDefault()
    setErro('')
    setMensagem('')

    const nome = nomeCidade.trim()

    if (!nome) {
      setErro('Informe o nome da cidade.')
      return
    }

    setCarregandoCidade(true)

    try {
      const response = await adminRequest('/cidades', {
        method: 'POST',
        body: JSON.stringify({
          nome,
        }),
      })

      const data = await response.json()

      if (response.status === 401) {
        setErro('Sua sessão expirou. Faça login novamente.')
        return
      }

      if (response.status === 403) {
        setErro('Acesso permitido apenas para administradores.')
        return
      }

      if (!response.ok) {
        throw new Error(data.detail || 'Não foi possível cadastrar a cidade.')
      }

      setCidades((cidadesAtuais) => [...cidadesAtuais, data])
      setNomeCidade('')
      setMensagem('Cidade cadastrada com sucesso.')
    } catch (error) {
      setErro(error.message)
    } finally {
      setCarregandoCidade(false)
    }
  }

  async function handleCriarHotel(event) {
    event.preventDefault()
    setErro('')
    setMensagem('')

    const nome = nomeHotel.trim()

    if (!nome) {
      setErro('Informe o nome do hotel.')
      return
    }

    if (!cidadeHotel) {
      setErro('Selecione uma cidade.')
      return
    }

    setCarregandoHotel(true)

    try {
      const payload = {
        nome,
        cidade_id: cidadeHotel,
      }

      if (categoriaEstrelas) {
        payload.categoria_estrelas = Number(categoriaEstrelas)
      }

      const response = await adminRequest('/hoteis', {
        method: 'POST',
        body: JSON.stringify(payload),
      })

      const data = await response.json()

      if (response.status === 401) {
        setErro('Sua sessão expirou. Faça login novamente.')
        return
      }

      if (response.status === 403) {
        setErro('Acesso permitido apenas para administradores.')
        return
      }

      if (response.status === 404) {
        setErro('A cidade selecionada não foi encontrada.')
        return
      }

      if (response.status === 422) {
        setErro('Os dados do hotel são inválidos.')
        return
      }

      if (!response.ok) {
        throw new Error(data.detail || 'Não foi possível cadastrar o hotel.')
      }

      setHoteis((hoteisAtuais) => [...hoteisAtuais, data])
      setNomeHotel('')
      setCidadeHotel('')
      setCategoriaEstrelas('')
      setMensagem('Hotel cadastrado com sucesso.')
    } catch (error) {
      setErro(error.message)
    } finally {
      setCarregandoHotel(false)
    }
  }

  return (
    <main className="container py-4">
      <h1>Painel Administrativo</h1>
      <p>Gerenciamento de cidades e hotéis.</p>

      <button
        type="button"
        className="btn btn-outline-secondary mb-3"
        onClick={onVoltar}
      >
        Voltar
      </button>

      {erro && <p role="alert">{erro}</p>}
      {mensagem && <p role="status">{mensagem}</p>}

      <section className="mt-4">
        <h2>Cadastrar cidade</h2>

        <form onSubmit={handleCriarCidade}>
          <div className="mb-3">
            <label htmlFor="nome-cidade" className="form-label">
              Nome da cidade
            </label>

            <input
              id="nome-cidade"
              type="text"
              className="form-control"
              value={nomeCidade}
              onChange={(event) => setNomeCidade(event.target.value)}
              maxLength={100}
              required
            />
          </div>

          <button
            type="submit"
            className="btn btn-primary"
            disabled={carregandoCidade}
          >
            {carregandoCidade ? 'Cadastrando...' : 'Cadastrar cidade'}
          </button>
        </form>
      </section>

      <section className="mt-4">
        <h2>Cadastrar hotel</h2>

        <form onSubmit={handleCriarHotel}>
          <div className="mb-3">
            <label htmlFor="nome-hotel" className="form-label">
              Nome do hotel
            </label>

            <input
              id="nome-hotel"
              type="text"
              className="form-control"
              value={nomeHotel}
              onChange={(event) => setNomeHotel(event.target.value)}
              maxLength={100}
              required
            />
          </div>

          <div className="mb-3">
            <label htmlFor="cidade-hotel" className="form-label">
              Cidade
            </label>

            <select
              id="cidade-hotel"
              className="form-select"
              value={cidadeHotel}
              onChange={(event) => setCidadeHotel(event.target.value)}
              required
            >
              <option value="">Selecione uma cidade</option>

              {cidades.map((cidade) => (
                <option key={cidade.id} value={cidade.id}>
                  {cidade.nome}
                </option>
              ))}
            </select>
          </div>

          <div className="mb-3">
            <label htmlFor="categoria-estrelas" className="form-label">
              Categoria de estrelas
            </label>

            <select
              id="categoria-estrelas"
              className="form-select"
              value={categoriaEstrelas}
              onChange={(event) => setCategoriaEstrelas(event.target.value)}
            >
              <option value="">Não informado</option>
              <option value="1">1 estrela</option>
              <option value="2">2 estrelas</option>
              <option value="3">3 estrelas</option>
              <option value="4">4 estrelas</option>
              <option value="5">5 estrelas</option>
            </select>
          </div>

          <button
            type="submit"
            className="btn btn-primary"
            disabled={carregandoHotel}
          >
            {carregandoHotel ? 'Cadastrando...' : 'Cadastrar hotel'}
          </button>
        </form>
      </section>

      <section className="mt-4">
  <h2>Cidades</h2>

  {cidades.length === 0 ? (
    <p>Nenhuma cidade cadastrada.</p>
  ) : (
    <div className="list-group">
      {cidades.map((cidade) => (
        <div className="list-group-item" key={cidade.id}>
          <strong>{cidade.nome}</strong>
          <div className="small text-muted">
            ID: {cidade.id}
          </div>
        </div>
      ))}
    </div>
  )}
</section>

      <section className="mt-4">
  <h2>Hotéis</h2>

  {hoteis.length === 0 ? (
    <p>Nenhum hotel cadastrado.</p>
  ) : (
    <div className="list-group">
      {hoteis.map((hotel) => (
        <div className="list-group-item" key={hotel.id}>
          <strong>{hotel.nome}</strong>

          <div className="small text-muted">
            Cidade: {hotel.cidade?.nome || 'Não informada'}
          </div>

          <div className="small text-muted">
            Estrelas: {hotel.categoria_estrelas || 'Não informado'}
          </div>
        </div>
      ))}
    </div>
  )}
</section>
    </main>
  )
}