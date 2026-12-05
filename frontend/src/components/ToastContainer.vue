<script setup>
import { store, dismissToast } from '@/store'
import { Check, AlertTriangle, Info, XCircle, X } from 'lucide-vue-next'
</script>

<template>
  <div id="toasts" aria-live="polite" aria-atomic="true">
    <TransitionGroup name="toast-slide">
      <div
        v-for="t in store.toasts"
        :key="t.id"
        class="toast"
        :class="`toast-${t.kind || 'ok'}`"
        role="status"
      >
        <span class="ti">
          <AlertTriangle v-if="t.kind === 'warn'" :size="14" />
          <XCircle v-else-if="t.kind === 'error'" :size="14" />
          <Info v-else-if="t.kind === 'info'" :size="14" />
          <Check v-else :size="14" />
        </span>
        <div class="toast-copy">
          <b>{{ t.title }}</b>
          <span v-if="t.sub">{{ t.sub }}</span>
        </div>
        <button
          type="button"
          class="toast-close"
          aria-label="Dismiss notification"
          @click="dismissToast(t.id)"
        >
          <X :size="14" />
        </button>
      </div>
    </TransitionGroup>
  </div>
</template>
