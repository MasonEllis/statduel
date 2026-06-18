<script setup>
import { ref, watch, computed } from 'vue'
import { comparePlayers } from './api.js'
import PlayerSlot from './components/PlayerSlot.vue'
import ComparisonTable from './components/ComparisonTable.vue'
import { hasMismatchedPlayerTypes, MISMATCHED_TYPES_MESSAGE } from './playerTypes.js'

const player1 = ref(null)
const player2 = ref(null)
const timeRange = ref('season')
const comparisonData = ref(null)
const loading = ref(false)
const error = ref(null)

const timeRanges = [
  { value: 'season', label: 'Season' },
  { value: 'last15', label: '15 Games' },
  { value: 'last7', label: '7 Games' },
]

const bothSelected = computed(() => player1.value && player2.value)

async function loadComparison() {
  if (!bothSelected.value) {
    comparisonData.value = null
    error.value = null
    return
  }

  if (hasMismatchedPlayerTypes(player1.value, player2.value)) {
    comparisonData.value = null
    error.value = MISMATCHED_TYPES_MESSAGE
    return
  }

  loading.value = true
  error.value = null
  try {
    comparisonData.value = await comparePlayers(
      player1.value.id,
      player2.value.id,
      timeRange.value,
    )
  } catch (e) {
    error.value = e.message
    comparisonData.value = null
  } finally {
    loading.value = false
  }
}

watch([player1, player2, timeRange], loadComparison)
</script>

<template>
  <div class="app">
    <header class="header">
      <div class="brand">
        <svg class="brand-mark" viewBox="0 0 48 48" aria-hidden="true">
          <defs>
            <linearGradient id="sd-mark" x1="6" y1="3" x2="42" y2="45" gradientUnits="userSpaceOnUse">
              <stop stop-color="#fb3a5d" />
              <stop offset="1" stop-color="#9f1239" />
            </linearGradient>
          </defs>
          <rect width="48" height="48" rx="12" fill="url(#sd-mark)" />
          <g transform="rotate(45 24 24)">
            <rect x="8" y="21" width="30" height="6" rx="3" fill="#f7e9cf" />
            <circle cx="10" cy="24" r="2.6" fill="#f7e9cf" />
          </g>
          <g transform="rotate(-45 24 24)">
            <rect x="8" y="21" width="30" height="6" rx="3" fill="#ffd29e" />
            <circle cx="10" cy="24" r="2.6" fill="#ffd29e" />
          </g>
          <circle cx="24" cy="24" r="7.6" fill="#ffffff" />
          <path
            d="M20.4 18.6c1.9 3 1.9 7.8 0 10.8M27.6 18.6c-1.9 3-1.9 7.8 0 10.8"
            stroke="#e11d48" stroke-width="1.3" fill="none" stroke-linecap="round"
          />
        </svg>
        <div>
          <h1>Stat Duel</h1>
          <p>MLB head-to-head matchups</p>
        </div>
      </div>
      <span v-if="comparisonData" class="season-pill">
        {{ comparisonData.season }}
      </span>
    </header>

    <main class="main">
      <section class="panel controls-panel">
        <div class="matchup-bar">
          <PlayerSlot
            v-model="player1"
            label="Player 1"
            :exclude-id="player2?.id"
            :display-player="comparisonData?.player1 ?? player1"
          />
          <div class="vs-mark">VS</div>
          <PlayerSlot
            v-model="player2"
            label="Player 2"
            :exclude-id="player1?.id"
            :display-player="comparisonData?.player2 ?? player2"
          />
        </div>

        <div class="time-segment">
          <button
            v-for="opt in timeRanges"
            :key="opt.value"
            type="button"
            class="segment-btn"
            :class="{ active: timeRange === opt.value }"
            @click="timeRange = opt.value"
          >
            {{ opt.label }}
          </button>
        </div>
      </section>

      <section v-if="loading" class="panel status-panel">
        <div class="loader" />
        <p>Loading stats…</p>
      </section>

      <section v-else-if="error" class="panel status-panel error">
        <p class="status-message">{{ error }}</p>
      </section>

      <section v-else-if="!bothSelected" class="panel status-panel muted">
        <p>Search and select two players to compare.</p>
      </section>

      <section v-else-if="comparisonData" class="panel results-panel">
        <div class="results-meta">
          <h2>{{ comparisonData.rangeLabel }}</h2>
          <span class="stat-type">
            {{ comparisonData.player1.statGroup === 'pitching' ? 'Pitching' : 'Hitting' }}
          </span>
        </div>
        <ComparisonTable
          :comparison="comparisonData.comparison"
          :player1="comparisonData.player1"
          :player2="comparisonData.player2"
        />
      </section>
    </main>
  </div>
</template>