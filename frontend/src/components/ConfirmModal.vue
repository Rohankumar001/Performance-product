<script setup>
import { onMounted, onUnmounted } from 'vue'
import { AlertTriangle, Info, ShieldAlert, X } from 'lucide-vue-next'

const props = defineProps({
  open: { type: Boolean, default: false },
  title: { type: String, required: true },
  description: { type: String, default: '' },
  reason: { type: String, default: '' },
  confirmText: { type: String, default: 'Confirm' },
  cancelText: { type: String, default: 'Cancel' },
  variant: {
    type: String,
    default: 'danger', // 'danger' | 'warning' | 'primary'
  },
  loading: { type: Boolean, default: false },
})

const emit = defineEmits(['confirm', 'cancel'])

function handleKeydown(e) {
  if (e.key === 'Escape' && props.open && !props.loading) {
    emit('cancel')
  }
}

onMounted(() => window.addEventListener('keydown', handleKeydown))
onUnmounted(() => window.removeEventListener('keydown', handleKeydown))
</script>

<template>
  <Teleport to="body">
    <div
      v-if="open"
      class="modal-overlay"
      role="dialog"
      aria-modal="true"
      :aria-label="title"
      @click.self="!loading && emit('cancel')"
    >
      <div class="modal-card confirm-modal">
        <div class="modal-header">
          <div class="confirm-modal-head">
            <span class="confirm-icon" :class="`is-${variant}`">
              <ShieldAlert v-if="variant === 'danger'" :size="18" />
              <AlertTriangle v-else-if="variant === 'warning'" :size="18" />
              <Info v-else :size="18" />
            </span>
            <h3>{{ title }}</h3>
          </div>
          <button
            type="button"
            class="icon-btn"
            aria-label="Close"
            :disabled="loading"
            @click="emit('cancel')"
          >
            <X :size="16" />
          </button>
        </div>

        <div class="modal-body confirm-modal-body">
          <p v-if="description" class="confirm-desc">{{ description }}</p>
          <p v-if="reason" class="confirm-reason">{{ reason }}</p>
          <slot />
        </div>

        <div class="modal-footer">
          <button
            type="button"
            class="btn btn-secondary"
            :disabled="loading"
            @click="emit('cancel')"
          >
            {{ cancelText }}
          </button>
          <button
            type="button"
            class="btn"
            :class="variant === 'danger' ? 'btn-danger-solid' : 'btn-primary'"
            :disabled="loading"
            @click="emit('confirm')"
          >
            <span v-if="loading" class="proc-spinner proc-spinner-white"></span>
            <span>{{ confirmText }}</span>
          </button>
        </div>
      </div>
    </div>
  </Teleport>
</template>
