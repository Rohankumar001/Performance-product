<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { store, GLOSSARY, HELP, stepStatuses } from '@/store'
import { X, Search, BookOpen, Compass } from 'lucide-vue-next'

const searchQuery = ref('')

const currentHelp = computed(() => HELP[store.step] || { how: [], faq: [] })
const currentStepInfo = computed(() => stepStatuses.value[store.step - 1] || { n: store.step, title: '' })

const filteredGlossary = computed(() => {
  const q = searchQuery.value.toLowerCase().trim()
  if (!q) return Object.values(GLOSSARY)
  return Object.values(GLOSSARY).filter(g => (g.t + ' ' + g.d).toLowerCase().includes(q))
})

function close() {
  store.helpDrawerOpen = false
}

function handleKeydown(e) {
  if (e.key === 'Escape' && store.helpDrawerOpen) {
    close()
  }
}

onMounted(() => window.addEventListener('keydown', handleKeydown))
onUnmounted(() => window.removeEventListener('keydown', handleKeydown))
</script>

<template>
  <Teleport to="body">
    <div v-if="store.helpDrawerOpen">
      <div class="overlay" @click="close"></div>
      <aside class="drawer" role="dialog" aria-modal="true" aria-label="Help and glossary">
        <div class="dr-head">
          <div class="tabs">
            <button
              type="button"
              :class="{ on: store.helpDrawerTab === 'step' }"
              @click="store.helpDrawerTab = 'step'"
            >
              <Compass :size="13" />
              <span>This step</span>
            </button>
            <button
              type="button"
              :class="{ on: store.helpDrawerTab === 'glossary' }"
              @click="store.helpDrawerTab = 'glossary'"
            >
              <BookOpen :size="13" />
              <span>Glossary</span>
            </button>
          </div>
          <button type="button" class="x" aria-label="Close help drawer" @click="close">
            <X :size="17" />
          </button>
        </div>

        <div class="dr-body">
          <template v-if="store.helpDrawerTab === 'step'">
            <div class="dr-step-pill">Step {{ currentStepInfo.n }} of 4</div>
            <h3>How to finish “{{ currentStepInfo.title }}”</h3>
            <ol class="how-list">
              <li v-for="(item, idx) in currentHelp.how" :key="idx">{{ item }}</li>
            </ol>

            <h3 style="margin-top: 6px;">Common questions</h3>
            <div v-for="(q, idx) in currentHelp.faq" :key="idx" class="faq">
              <b>{{ q[0] }}</b>
              <p>{{ q[1] }}</p>
            </div>
          </template>

          <template v-else>
            <div class="gl-search-wrap">
              <Search :size="14" class="gl-search-ic" />
              <input
                v-model="searchQuery"
                class="gl-search"
                placeholder="Search a term, e.g. p95, index, SLA..."
                autofocus
              />
            </div>
            <div v-if="filteredGlossary.length > 0">
              <div v-for="g in filteredGlossary" :key="g.t" class="gl-item">
                <b>{{ g.t }}</b>
                <p>{{ g.d }}</p>
              </div>
            </div>
            <p v-else class="hint">No matching terms found.</p>
          </template>
        </div>
      </aside>
    </div>
  </Teleport>
</template>
