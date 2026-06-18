<script setup>
import { computed } from 'vue'
import { teamLogoUrl } from '../teamLogos.js'

const props = defineProps({
  team: { type: Object, default: null },
  size: { type: String, default: 'md' },
})

const src = computed(() => teamLogoUrl(props.team))
</script>

<template>
  <img
    v-if="src"
    :src="src"
    :alt="team?.name || team?.abbreviation || 'Team logo'"
    class="team-logo-img"
    :class="size"
    loading="lazy"
  />
</template>