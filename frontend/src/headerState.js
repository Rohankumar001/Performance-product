import { reactive } from 'vue'

export const headerState = reactive({
  breadcrumb: 'PerfProof',
  title: 'PerfProof',
  pill: null, // { text: string, type: 'ok'|'warn'|'bad'|'gray', dot: boolean }
  chips: [],  // array of { text: string, mono?: boolean, isSite?: boolean }
  segmented: null, // { modelValue: string, options: string[], onChange: Function }
  timer: null, // { elapsed: string, total: string, pct: number, stage: string }
  actions: []  // array of { id, label, icon: Component, variant: 'primary'|'secondary'|'danger', onClick: Function }
})

export function setHeader(config) {
  headerState.breadcrumb = config.breadcrumb || 'PerfProof'
  headerState.title = config.title || 'PerfProof'
  headerState.pill = config.pill || null
  headerState.chips = config.chips || []
  headerState.segmented = config.segmented || null
  headerState.timer = config.timer || null
  headerState.actions = config.actions || []
}
