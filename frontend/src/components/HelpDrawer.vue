<script setup>
import { ref, computed } from 'vue'
import { store, GLOSSARY, HELP, stepStatuses } from '@/store'
import { X } from 'lucide-vue-next'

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
</script>

<template>
  <div v-if="store.helpDrawerOpen">
    <div class="overlay" @click="close"></div>
    <aside class="drawer" role="dialog" aria-label="Help">
      <div class="dr-head">
        <div class="tabs">
          <button
            :class="{ on: store.helpDrawerTab === 'step' }"
            @click="store.helpDrawerTab = 'step'"
          >
            This step
          </button>
          <button
            :class="{ on: store.helpDrawerTab === 'glossary' }"
            @click="store.helpDrawerTab = 'glossary'"
          >
            Glossary
          </button>
        </div>
        <button class="x" @click="close" aria-label="Close">
          <X :size="18" />
        </button>
      </div>

      <div class="dr-body">
        <!-- Tab 1: This step -->
        <template v-if="store.helpDrawerTab === 'step'">
          <div class="crumb" style="margin-bottom: 2px">Step {{ currentStepInfo.n }} of 4</div>
          <h3>How to finish “{{ currentStepInfo.title }}”</h3>
          <ol class="how-list">
            <li v-for="(item, idx) in currentHelp.how" :key="idx">{{ item }}</li>
          </ol>
          <h3>Common questions</h3>
          <div v-for="(q, idx) in currentHelp.faq" :key="idx" class="faq">
            <b>{{ q[0] }}</b>
            <p>{{ q[1] }}</p>
          </div>
        </template>

        <!-- Tab 2: Glossary -->
        <template v-else>
          <input
            v-model="searchQuery"
            class="gl-search"
            placeholder="Search a word, e.g. p95, index, SLA"
            autofocus
          />
          <div v-if="filteredGlossary.length > 0">
            <div v-for="g in filteredGlossary" :key="g.t" class="gl-item">
              <b>{{ g.t }}</b>
              <p>{{ g.d }}</p>
            </div>
          </div>
          <p v-else class="hint">No matching words.</p>
        </template>
      </div>
    </aside>
  </div>
</template>
