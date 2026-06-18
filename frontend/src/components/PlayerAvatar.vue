<script setup>
defineProps({
  player: { type: Object, required: true },
  size: { type: String, default: 'md' },
})
</script>

<template>
  <div class="player-avatar" :class="size">
    <div class="photo-wrap" :class="player.photoType">
      <img
        v-if="player.photoUrl"
        :src="player.photoUrl"
        :alt="player.fullName"
        class="player-photo"
        loading="lazy"
      />
      <div v-else class="photo-placeholder">{{ player.position || '?' }}</div>
    </div>
  </div>
</template>