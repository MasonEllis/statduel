<script setup>
import { ref, watch, nextTick } from 'vue'
import { searchPlayers } from '../api.js'
import PlayerAvatar from './PlayerAvatar.vue'
import PlayerName from './PlayerName.vue'
import TeamLogo from './TeamLogo.vue'

const props = defineProps({
  modelValue: { type: Object, default: null },
  displayPlayer: { type: Object, default: null },
  label: { type: String, required: true },
  excludeId: { type: Number, default: null },
})

const emit = defineEmits(['update:modelValue'])

const query = ref('')
const results = ref([])
const isOpen = ref(false)
const loading = ref(false)
const activeIndex = ref(-1)
const inputRef = ref(null)
const editing = ref(!props.modelValue)

let debounceTimer = null
let viewportCleanup = null

const isMobile = () => window.matchMedia('(max-width: 720px)').matches

const shownPlayer = () => props.displayPlayer ?? props.modelValue

watch(
  () => props.modelValue,
  (player) => {
    if (player) {
      query.value = player.fullName
      editing.value = false
    } else {
      query.value = ''
      editing.value = true
    }
  },
  { immediate: true },
)

async function fetchResults(text) {
  if (text.trim().length < 2) {
    results.value = []
    return
  }
  loading.value = true
  try {
    const players = await searchPlayers(text)
    results.value = players.filter((p) => p.id !== props.excludeId)
  } catch {
    results.value = []
  } finally {
    loading.value = false
  }
}

function onInput() {
  isOpen.value = true
  activeIndex.value = -1
  clearTimeout(debounceTimer)
  debounceTimer = setTimeout(() => fetchResults(query.value), 250)
}

function selectPlayer(player) {
  emit('update:modelValue', player)
  query.value = player.fullName
  isOpen.value = false
  results.value = []
  editing.value = false
}

async function startEditing() {
  emit('update:modelValue', null)
  query.value = ''
  results.value = []
  editing.value = true
  await nextTick()
  inputRef.value?.focus()
}

function releaseViewportLock() {
  viewportCleanup?.()
  viewportCleanup = null
}

function lockViewportOnFocus() {
  if (!isMobile()) return

  releaseViewportLock()

  const scrollY = window.scrollY
  const stabilize = () => window.scrollTo(0, scrollY)

  stabilize()
  requestAnimationFrame(stabilize)
  window.setTimeout(stabilize, 0)
  window.setTimeout(stabilize, 100)
  window.setTimeout(stabilize, 300)

  const viewport = window.visualViewport
  if (!viewport) return

  const onViewportChange = () => stabilize()
  viewport.addEventListener('resize', onViewportChange)
  viewport.addEventListener('scroll', onViewportChange)
  viewportCleanup = () => {
    viewport.removeEventListener('resize', onViewportChange)
    viewport.removeEventListener('scroll', onViewportChange)
  }
}

function onFocus() {
  isOpen.value = true
  lockViewportOnFocus()
}

function onBlur() {
  lockViewportOnFocus()
  setTimeout(() => {
    isOpen.value = false
    releaseViewportLock()
  }, 150)
}

function onKeydown(e) {
  if (!isOpen.value || results.value.length === 0) return

  if (e.key === 'ArrowDown') {
    e.preventDefault()
    activeIndex.value = Math.min(activeIndex.value + 1, results.value.length - 1)
  } else if (e.key === 'ArrowUp') {
    e.preventDefault()
    activeIndex.value = Math.max(activeIndex.value - 1, 0)
  } else if (e.key === 'Enter' && activeIndex.value >= 0) {
    e.preventDefault()
    selectPlayer(results.value[activeIndex.value])
  } else if (e.key === 'Escape') {
    isOpen.value = false
  }
}
</script>

<template>
  <div class="player-slot">
    <div class="slot-surface">
      <span class="slot-label">{{ label }}</span>
      <button
        v-if="modelValue && !editing"
        class="slot-edit"
        type="button"
        aria-label="Change player"
        @click="startEditing"
      >
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7" />
          <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z" />
        </svg>
      </button>

      <div v-if="modelValue && !editing" class="slot-body slot-filled">
        <PlayerAvatar :player="shownPlayer()" size="slot" />
        <div class="slot-info">
          <PlayerName class="slot-name" :name="shownPlayer().fullName" tag="h3" />
          <div v-if="shownPlayer().team" class="team-row">
            <TeamLogo :team="shownPlayer().team" size="md" />
            <span class="team-name">{{ shownPlayer().team.name }}</span>
          </div>
          <span class="position-tag">{{ shownPlayer().position }}</span>
        </div>
      </div>

      <div v-else class="slot-body slot-empty">
        <div class="search-input-wrap">
          <svg class="search-icon" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <circle cx="11" cy="11" r="8" />
            <path d="m21 21-4.3-4.3" />
          </svg>
          <input
            ref="inputRef"
            type="text"
            class="search-input"
            placeholder="Search player…"
            v-model="query"
            @input="onInput"
            @focus="onFocus"
            @blur="onBlur"
            @keydown="onKeydown"
            autocomplete="off"
            inputmode="search"
            enterkeyhint="search"
          />
          <span v-if="loading" class="search-spinner" />

          <ul v-if="isOpen && results.length > 0" class="search-results">
            <li
              v-for="(player, i) in results"
              :key="player.id"
              :class="{ active: i === activeIndex }"
              @mousedown.prevent="selectPlayer(player)"
            >
              <PlayerAvatar :player="player" size="sm" />
              <div class="result-text">
                <span class="player-name">{{ player.fullName }}</span>
                <div class="player-meta">
                  <div v-if="player.team" class="team-row compact">
                    <TeamLogo :team="player.team" size="sm" />
                    <span class="team-name">{{ player.team.name }}</span>
                  </div>
                  <span class="position-tag">{{ player.position }}</span>
                </div>
              </div>
            </li>
          </ul>
        </div>
      </div>
    </div>
  </div>
</template>