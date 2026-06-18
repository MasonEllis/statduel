<script setup>
import { computed } from 'vue'

const props = defineProps({
  name: { type: String, required: true },
  tag: { type: String, default: 'span' },
})

const nameParts = computed(() => {
  const trimmed = props.name.trim()
  const space = trimmed.indexOf(' ')
  if (space === -1) {
    return { first: trimmed, last: '' }
  }
  return {
    first: trimmed.slice(0, space),
    last: trimmed.slice(space + 1),
  }
})
</script>

<template>
  <component :is="tag" class="player-name-lines">
    <span class="name-line name-first">{{ nameParts.first }}</span>
    <span v-if="nameParts.last" class="name-line name-last">{{ nameParts.last }}</span>
  </component>
</template>