<script setup>
import PlayerName from './PlayerName.vue'

defineProps({
  comparison: { type: Array, required: true },
  player1: { type: Object, required: true },
  player2: { type: Object, required: true },
})
</script>

<template>
  <div class="stats-grid">
    <div class="stats-header">
      <span class="col-stat">Stat</span>
      <PlayerName class="col-p1" :name="player1.fullName" :title="player1.fullName" />
      <PlayerName class="col-p2" :name="player2.fullName" :title="player2.fullName" />
    </div>
    <div
      v-for="row in comparison"
      :key="row.key"
      class="stats-row"
    >
      <span class="col-stat">{{ row.label }}</span>
      <span
        class="col-p1"
        :class="{ win: row.winner === 'player1', lose: row.winner === 'player2' }"
      >
        {{ row.player1 ?? '—' }}
      </span>
      <span
        class="col-p2"
        :class="{ win: row.winner === 'player2', lose: row.winner === 'player1' }"
      >
        {{ row.player2 ?? '—' }}
      </span>
    </div>
  </div>
</template>