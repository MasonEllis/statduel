const API_BASE = `${import.meta.env.BASE_URL}api`

export async function searchPlayers(query) {
  const res = await fetch(`${API_BASE}/players/search?q=${encodeURIComponent(query)}`)
  if (!res.ok) throw new Error('Failed to search players')
  const data = await res.json()
  return data.players
}

export async function comparePlayers(player1Id, player2Id, range) {
  const params = new URLSearchParams({
    player1: player1Id,
    player2: player2Id,
    range,
  })
  const res = await fetch(`${API_BASE}/players/compare?${params}`)
  if (!res.ok) {
    const err = await res.json().catch(() => ({}))
    throw new Error(err.detail || 'Failed to compare players')
  }
  return res.json()
}