const API = '/api/v1'

const TOKEN_KEY = 'hospeda_access_token'

export async function login(email, senha) {
  const response = await fetch(`${API}/auth/login`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ email, senha }),
  })

  const data = await response.json()

  if (!response.ok) {
    throw new Error(data.detail || 'Não foi possível realizar o login.')
  }

  localStorage.setItem(TOKEN_KEY, data.access_token)

  return data
}

export async function getToken() {
  return localStorage.getItem(TOKEN_KEY)
}

export async function getCurrentUser() {
  const token = await getToken()

  if (!token) {
    return null
  }

  const response = await fetch(`${API}/auth/me`, {
    headers: {
      Authorization: `Bearer ${token}`,
    },
  })

  if (response.status === 401) {
    logout()
    return null
  }

  if (!response.ok) {
    throw new Error('Não foi possível verificar o usuário logado.')
  }

  return response.json()
}

export function logout() {
  localStorage.removeItem(TOKEN_KEY)
}

export async function adminRequest(url, options = {}) {
  const token = await getToken()

  if (!token) {
    throw new Error('É necessário estar autenticado.')
  }

  const response = await fetch(`${API}${url}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...options.headers,
      Authorization: `Bearer ${token}`,
    },
  })

  return response
}