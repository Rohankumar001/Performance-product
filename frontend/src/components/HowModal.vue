<script setup>
import { store, GUIDE, stepStatuses } from '@/store'
import { useRouter } from 'vue-router'
import { X, Shield, ArrowRight } from 'lucide-vue-next'

const router = useRouter()

function close() {
  store.howModalOpen = false
}

function startStep1() {
  close()
  store.step = 1
  router.push('/connections')
}
</script>

<template>
  <div v-if="store.howModalOpen">
    <div class="overlay" @click="close"></div>
    <div class="modal" role="dialog" aria-label="How PerfProof works">
      <button class="x" style="position: absolute; top: 16px; right: 16px" @click="close" aria-label="Close">
        <X :size="18" />
      </button>
      <h2>How PerfProof works</h2>
      <p class="m-sub">
        PerfProof rehearses go-live day: it pretends to be many people using your ERPNext site at once and tells you if it stays fast.
      </p>

      <div class="how-grid">
        <div v-for="s in stepStatuses" :key="s.n" class="how-card">
          <div class="hn">{{ s.n }}</div>
          <b>{{ s.title }}</b>
          <p>{{ GUIDE[s.n].what }}</p>
        </div>
      </div>

      <div class="m-foot">
        <span style="display: inline-flex; align-items: center; gap: 6px">
          <Shield :size="14" style="color: var(--good)" />
          Production sites are always blocked. About 15 minutes in total.
        </span>
        <button class="btn btn-primary" @click="startStep1">
          Start with Step 1
          <ArrowRight :size="14" />
        </button>
      </div>
    </div>
  </div>
</template>
