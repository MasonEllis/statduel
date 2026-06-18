export const SHOHEI_OHTANI_ID = 660271

export const MISMATCHED_TYPES_MESSAGE =
  'Select two hitters or two pitchers to compare.'

export function isTwoWayPlayer(player) {
  return player?.id === SHOHEI_OHTANI_ID
}

export function hasMismatchedPlayerTypes(player1, player2) {
  if (!player1 || !player2) return false
  if (player1.isPitcher === player2.isPitcher) return false
  return !isTwoWayPlayer(player1) && !isTwoWayPlayer(player2)
}