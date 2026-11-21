<script setup>
import { store } from '@/store'
import { Check, AlertTriangle } from 'lucide-vue-next'
</script>

<template>
  <div id="toasts">
    <div
      v-for="t in store.toasts"
      :key="t.id"
      :class="['toast', { warn: t.kind === 'warn' }]"
    >
      <span class="ti">
        <AlertTriangle v-if="t.kind === 'warn'" :size="13" />
        <Check v-else :size="13" />
      </span>
      <div>
        <b>{{ t.title }}</b>
        <span v-if="t.sub">{{ t.sub }}</span>
      </div>
    </div>
  </div>
</template>
