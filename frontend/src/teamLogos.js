import teamLogoMap from './team-logo-map.json'

const logoFilesByTeamId = Object.fromEntries(
  teamLogoMap.teams.map((team) => [team.id, team.file]),
)

export function teamLogoUrl(team) {
  if (!team?.id) return null
  const file = logoFilesByTeamId[team.id]
  if (!file) return null
  return `${import.meta.env.BASE_URL}team-logos/${file}.png`
}