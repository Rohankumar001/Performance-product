import { reactive, computed } from 'vue'
import { api } from '@/api'

/* ================= GLOSSARY (single source of truth) ================= */
export const GLOSSARY = {
  load: { t: 'Load test', d: 'A rehearsal where PerfProof pretends to be many people using your site at once, to see if it stays fast.' },
  vu: { t: 'Virtual user', d: 'A pretend person controlled by PerfProof. Each one logs in and does real work, like creating a Sales Order.' },
  concurrent: { t: 'People at once (concurrent users)', d: 'People using the site at the same moment — not the total number of accounts.' },
  response: { t: 'Response time', d: 'How long the site takes to answer one request. Under 1 second feels instant to most people.' },
  p50: { t: 'p50 (median)', d: 'Half of all requests were faster than this. It describes a typical experience.' },
  p95: { t: 'p95', d: '95 out of 100 requests were faster than this. It shows what almost everyone experienced.' },
  p99: { t: 'p99', d: '99 out of 100 requests were faster than this. It shows the slowest moments — the worst 1%.' },
  rps: { t: 'Throughput (requests per second)', d: 'How many requests the site completed every second. Higher means more capacity.' },
  sla: { t: 'Pass mark (SLA)', d: 'The response time you promise users. The test passes if 99 of 100 requests finish within it and none fail.' },
  error: { t: 'Error rate', d: 'The share of requests that failed. For go-live this should be 0%.' },
  index: { t: 'Database index', d: 'A shortcut that lets the database find rows quickly — like the index at the back of a book.' },
  filesort: { t: 'Filesort', d: 'The database had to sort results by hand because no index matched. Gets slow as data grows.' },
  explain: { t: 'EXPLAIN plan', d: 'The database’s own description of how it runs a query. Developers use it to spot slow steps.' },
  bench: { t: 'Bench', d: 'The folder on a server where Frappe and its apps are installed. It contains apps/ and sites/ folders.' },
  site: { t: 'Site name', d: 'The name of the ERPNext site inside the bench. Usually the same as its domain.' },
  apikey: { t: 'API key & secret', d: 'A login pair for programs instead of people. Create it in ERPNext: User → Settings → API Access → Generate Keys. You can revoke it anytime.' },
  worker: { t: 'Traffic location (worker node)', d: 'A machine that sends test traffic. Using several countries shows how distance affects speed.' },
  env: { t: 'Environment', d: 'Which copy of the site this is. Local, Staging and UAT can be tested. Production is blocked so real users are never affected.' },
  tags: { t: 'Measured · Calculated · Verified', d: 'Measured = recorded during the test. Calculated = worked out from measured numbers. Verified = checked directly on your site.' },
}

export const GUIDE = {
  1: {
    what: 'You tell PerfProof which ERPNext site to test and give it a key to sign in.',
    why: 'PerfProof needs to reach your site to send test traffic and read how it is set up.',
    need: 'The site address, plus an API key & secret from ERPNext (takes about 2 minutes).'
  },
  2: {
    what: 'PerfProof checks that your site has the test logins, customers and items it needs.',
    why: 'A load test behaves like real people — and real people need logins, customers and products to create orders.',
    need: 'Nothing. The check is automatic, and PerfProof can create anything that is missing.'
  },
  3: {
    what: 'PerfProof pretends to be many people using your site at once and measures how fast it responds.',
    why: 'On go-live day everyone logs in together. This shows how the site copes before that happens.',
    need: 'Decide how many people will work at the same time on your busiest day.'
  },
  4: {
    what: 'A plain-English verdict on whether your site is ready, plus fixes ranked by importance.',
    why: 'Share it with your team and client as proof the site was tested before go-live.',
    need: 'Nothing. Read the verdict, apply the fixes you want, and download the certificate.'
  },
}

export const HELP = {
  1: {
    how: [
      'Pick the environment — Local, Staging or UAT. Production is blocked.',
      'Enter the site address you open in your browser.',
      'Paste an API key & secret (open “Where do I get these?” for steps).',
      'Optional: link your custom code so PerfProof can scan it.',
      'Click “Test connection”. When the green “Connected” box appears, go to Step 2.'
    ],
    faq: [
      ['Is it safe to connect?', 'Yes. PerfProof only tests Local, Staging and UAT sites. Production is blocked so real users are never affected.'],
      ['Why an API key instead of my password?', 'A key can be revoked anytime without changing anyone’s login password.']
    ]
  },
  2: {
    how: [
      'PerfProof checks your site automatically when you open this step.',
      'Green rows are ready. Amber rows show what is missing and how much.',
      'If anything is missing, click “Create missing data for me”.',
      'When every row is green, go to Step 3.'
    ],
    faq: [
      ['Will this add data to my site?', 'Only clearly named test records, such as “PerfProof Customer 01”. Your real data is not touched.'],
      ['Why 30 customers for 100 people?', 'Spreading orders across many customers is realistic and stops everyone waiting on the same record.']
    ]
  },
  3: {
    how: [
      'Choose how many people should use the site at once.',
      'Check what each person will do (create a Sales Order).',
      'Pick how long the test runs and your pass mark (1 second is typical).',
      'Choose where the traffic comes from.',
      'Click “Start load test” and watch the live numbers.'
    ],
    faq: [
      ['How many people should I test?', 'The number who will work at the same time on a busy day — not your total number of accounts.'],
      ['Will the site slow down for others during the test?', 'It can. That is why PerfProof only tests non-production sites.']
    ]
  },
  4: {
    how: [
      'Read the verdict at the top — it says whether you are ready.',
      '“Key numbers” explains how fast the site was, in plain words.',
      '“Recommended fixes” lists improvements, most important first.',
      'Download the PDF certificate to share with your team or client.'
    ],
    faq: [
      ['What do Measured, Calculated and Verified mean?', GLOSSARY.tags.d],
      ['The test passed. Do I still need the fixes?', 'They are not blocking go-live, but they keep the site fast as your data grows. Apply them before go-live if you can.']
    ]
  }
}

export const NODES_DEF = [
  { k: 'mumbai', cc: 'IN', name: 'Mumbai, India', role: 'Main node — runs and coordinates the test', ping: 2, fixed: true },
  { k: 'virginia', cc: 'US', name: 'N. Virginia, USA', role: 'Extra traffic source', ping: 184 },
  { k: 'frankfurt', cc: 'DE', name: 'Frankfurt, Germany', role: 'Extra traffic source', ping: 126 },
  { k: 'singapore', cc: 'SG', name: 'Singapore', role: 'Standby — off unless you need it', ping: 68 },
]

/* ================= CENTRAL STORE STATE ================= */
export const store = reactive({
  // Theme & Brand Variant System
  themeMode: 'light', // 'light' | 'dark'
  themeAccent: 'indigo', // 'indigo' | 'emerald' | 'violet' | 'amber'

  // Global Navigation & UI
  step: 1,
  welcomeVisible: true,
  helpDrawerOpen: false,
  helpDrawerTab: 'step', // 'step' | 'glossary'
  howModalOpen: false,
  mobileNavOpen: false,
  toasts: [],

  // Active Site Switcher State
  activeConnectionName: '',
  connectionsList: [],

  // Step 1: Connection State
  url: 'http://pp.localhost:8004',
  siteName: 'pp.localhost',
  connectionName: 'Local Bench (pp.localhost)',
  environment: 'Local — on this computer',
  apiKey: '1449495e8b946cc',
  apiSecret: '••••••••',
  codeSource: 'bench', // 'bench' | 'git'
  benchFolder: '/home/kesav/perfproof-bench',
  gitRepo: '',
  isConnected: true,
  isTestingConnection: false,
  frappeVersion: 'v16.54.0',
  signedInUser: 'Administrator',
  installedApps: [
    ['frappe', 'The framework everything runs on'],
    ['erpnext', 'Your ERP — Sales, Stock, Accounts…'],
    ['perfproof', 'This testing tool']
  ],
  capabilities: [
    ['Send test requests to your site', 'REST API testing'],
    ['Create, read, update & delete test records', 'DocType CRUD'],
    ['Simulate many people at the same time', 'Concurrent load testing'],
    ['Read your custom Python code for risky patterns', 'Static Python AST scan'],
    ['Find automations that run when documents are saved', 'Doc events & hooks discovery'],
    ['Highlight custom code that could slow things down', 'Custom code risk map']
  ],

  // Step 2: Prerequisites & Test Data
  preparedUsers: 100,
  totalUsersOnSite: 121,
  preparedCustomers: 30,
  preparedItems: 5,
  sampleCustomers: Array.from({ length: 30 }, (_, i) => {
    const n = i + 1
    return {
      name: `PerfProof Customer ${String(n).padStart(2, '0')}`,
      addr: `${12 * n} Commercial Trade Complex, Tower B, Mumbai`,
      phone: `+91 98200 ${String(111 * n).padStart(5, '0')}`
    }
  }),
  isCheckingPrereqs: false,
  isProvisioningPrereqs: false,
  prereqsLastChecked: null,

  // Step 3: Load Test Execution
  users: 100,
  duration: 5, // in minutes
  sla: 1.0, // in seconds
  scenario: 'Sales Order',
  nodes: {
    mumbai: true,
    virginia: true,
    frankfurt: true,
    singapore: false
  },
  running: false,
  ran: true,
  justRan: false,
  runProgress: 0,
  currentPhaseIndex: 0,
  liveMetrics: {
    activeUsers: 0,
    requestsDone: 0,
    p50Ms: '—',
    errors: 0
  },

  // Step 4: Executive Report & Optimizations
  report: {
    req: 12500,
    p50: 112,
    p95: 248.5,
    p99: 410.2,
    rps: 142.8,
    err: 0,
    sla: 1000,
    cert: 'CERT-PP-6164-CA10-B693',
    when: '12 Nov 2026, 18:43',
    pdfUrl: '/api/method/perfproof.api.load_test.download_executive_pdf',
    byNode: [
      ['IN', 'Mumbai', 40, 57.1, 248.8],
      ['US', 'N. Virginia', 30, 42.8, 276.1],
      ['DE', 'Frankfurt', 30, 42.8, 267.4]
    ]
  },
  fixes: [
    {
      id: 'q-so',
      pri: 'high',
      where: 'Sales Order',
      now: 780,
      speedup: 14.2,
      idx: 'idx_so_customer_delivery',
      title: 'Looking up a customer’s submitted Sales Orders is slow',
      affects: 'At busy order-entry times, other people may have to wait while orders are being submitted.',
      fix: 'Add a database index on Sales Order (customer, status, delivery date) so the lookup no longer sorts by hand.',
      root: 'Filesort on `tabSales Order` because `customer` and `delivery_date` lack a composite B-Tree index.',
      sql: "SELECT name, customer, delivery_date, grand_total, docstatus\nFROM `tabSales Order`\nWHERE customer = 'PerfProof Customer 01' AND docstatus = 1\nORDER BY delivery_date DESC LIMIT 50;",
      ddl: "ALTER TABLE `tabSales Order`\n  ADD INDEX `idx_so_customer_delivery` (`customer`, `docstatus`, `delivery_date`);",
      ex: ['ref', 'customer', '563', 'const', '1']
    },
    {
      id: 'q-gl',
      pri: 'high',
      where: 'GL Entry',
      now: 1250,
      speedup: 22.5,
      idx: 'idx_gl_company_posting',
      title: 'Searching the accounting ledger for reconciliation is slow',
      affects: 'Sales invoices can be held up while the ledger is being reconciled at the same time.',
      fix: 'Add a database index on GL Entry (company, cancelled flag, posting date) so date-range searches stay quick.',
      root: 'Large range scan in `tabGL Entry` without a covering index on (company, is_cancelled, posting_date).',
      sql: "SELECT name, account, posting_date, debit, credit, voucher_no\nFROM `tabGL Entry`\nWHERE company = 'Pre production Setup' AND is_cancelled = 0\n  AND posting_date BETWEEN '2026-01-01' AND '2026-12-31'\nORDER BY posting_date DESC;",
      ddl: "ALTER TABLE `tabGL Entry`\n  ADD INDEX `idx_gl_company_posting` (`company`, `is_cancelled`, `posting_date`);",
      ex: ['ref', 'company', '563', 'const', '1']
    },
    {
      id: 'q-sle',
      pri: 'medium',
      where: 'Stock Ledger Entry',
      now: 620,
      speedup: 18.0,
      idx: 'idx_sle_item_wh_posting',
      title: 'Checking stock history for an item in a warehouse is slow',
      affects: 'Delivery notes and stock reconciliation slow down when many people work at once.',
      fix: 'Add a database index on Stock Ledger Entry (item, warehouse, posting date & time).',
      root: 'Filesort from sorting on (posting_date, posting_time) while filtering on a non-composite index.',
      sql: "SELECT name, item_code, warehouse, posting_date, actual_qty, stock_value_difference\nFROM `tabStock Ledger Entry`\nWHERE item_code = 'PERF-ITEM-001' AND warehouse = 'Stores - PPTC'\nORDER BY posting_date DESC, posting_time DESC LIMIT 20;",
      ddl: "ALTER TABLE `tabStock Ledger Entry`\n  ADD INDEX `idx_sle_item_wh_posting` (`item_code`, `warehouse`, `posting_date`, `posting_time`);",
      ex: ['ref', 'item_code_warehouse_posting…', '1126', 'const,const', '1']
    }
  ],
  appliedFixes: {},
  confirmingFixes: {},
  showingTech: {},
})

/* ================= COMPUTED HELPERS ================= */
export const hostName = computed(() => {
  return (store.url || '').replace(/^https?:\/\//, '').replace(/\/+$/, '')
})

export const sharesMap = computed(() => {
  const on = NODES_DEF.filter(n => store.nodes[n.k])
  if (on.length === 0) return { mumbai: 100 }
  if (on.length === 1) return { [on[0].k]: 100 }
  const rest = on.filter(n => n.k !== 'mumbai')
  const o = { mumbai: 40 }
  rest.forEach(n => {
    o[n.k] = Math.round((60 / rest.length) * 10) / 10
  })
  return o
})

export const stepStatuses = computed(() => {
  return [
    {
      n: 1,
      title: 'Target Connection',
      sub: 'Connect & verify ERPNext site',
      lede: 'Configure ERPNext instance and benchmark parameters.',
      state: store.isConnected ? 'done' : 'todo',
      chip: store.isConnected ? 'Connected' : 'Pending',
    },
    {
      n: 2,
      title: 'Prerequisites',
      sub: 'Validate test data & logins',
      lede: 'Validate test users, customer masters, and items before running load tests.',
      state: store.users > store.preparedUsers ? 'warn' : 'done',
      chip: store.users > store.preparedUsers ? 'Missing Data' : 'Ready',
    },
    {
      n: 3,
      title: 'Load Testing',
      sub: 'Execute concurrent load test',
      lede: 'Configure concurrency, workload scenario, and distributed worker nodes.',
      state: store.running ? 'run' : store.ran ? 'done' : 'todo',
      chip: store.running ? 'Running' : store.ran ? 'Passed' : 'Pending',
    },
    {
      n: 4,
      title: 'Go-Live Report',
      sub: 'Executive sign-off & optimizations',
      lede: 'Executive sign-off report, MariaDB slow query plans, and go-live certification.',
      state: store.ran ? 'done' : 'todo',
      chip: store.ran ? 'Certified' : 'Available',
    },
  ]
})

export const completedStepsCount = computed(() => {
  return stepStatuses.value.filter(s => s.state === 'done').length
})

/* ================= ACTIONS ================= */
export function addToast(kind, title, sub = '') {
  const id = Date.now() + Math.random()
  store.toasts.push({ id, kind, title, sub })
  setTimeout(() => {
    dismissToast(id)
  }, 4800)
}

export function dismissToast(id) {
  store.toasts = store.toasts.filter(t => t.id !== id)
}

export function formatMs(ms) {
  if (ms >= 100) return (ms / 1000).toFixed(2) + ' s'
  return Math.round(ms) + ' ms'
}

/* ================= THEME SYSTEM ================= */
export const ACCENTS = [
  { id: 'indigo', name: 'Royal Indigo', hex: '#2563EB' },
  { id: 'emerald', name: 'Emerald', hex: '#059669' },
  { id: 'violet', name: 'Violet', hex: '#7C3AED' },
  { id: 'amber', name: 'Amber', hex: '#D97706' }
]

export function initTheme() {
  const mode = localStorage.getItem('pp_theme_mode') || 'light'
  const accent = localStorage.getItem('pp_theme_accent') || 'indigo'
  store.themeMode = mode
  store.themeAccent = accent
  applyTheme(mode, accent)
}

export function toggleThemeMode() {
  const next = store.themeMode === 'dark' ? 'light' : 'dark'
  setThemeMode(next)
}

export function setThemeMode(mode) {
  store.themeMode = mode
  localStorage.setItem('pp_theme_mode', mode)
  applyTheme(mode, store.themeAccent)
}

export function setThemeAccent(accent) {
  store.themeAccent = accent
  localStorage.setItem('pp_theme_accent', accent)
  applyTheme(store.themeMode, accent)
}

function applyTheme(mode, accent) {
  if (typeof document !== 'undefined') {
    document.documentElement.setAttribute('data-theme', mode)
    document.documentElement.setAttribute('data-accent', accent)
  }
}

