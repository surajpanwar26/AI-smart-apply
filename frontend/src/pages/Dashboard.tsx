import { useEffect, useMemo, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import toast from 'react-hot-toast'
import clsx from 'clsx'
import {
  Activity,
  AlertCircle,
  ArrowRight,
  Briefcase,
  CheckCircle,
  Clock,
  ExternalLink,
  Key,
  Loader2,
  PlugZap,
  Puzzle,
  ShieldCheck,
  Sparkles,
  Target,
  TrendingUp,
} from 'lucide-react'
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  BarElement,
  Title,
  Tooltip,
  Legend,
  ArcElement,
} from 'chart.js'
import { Bar, Doughnut } from 'react-chartjs-2'
import api from '../lib/api'
import { nativeBridge, type ApiProviderId, type StoredApiKey } from '../lib/nativeBridge'
import { JobStats, Job, AutomationSession } from '../types'

ChartJS.register(
  CategoryScale,
  LinearScale,
  BarElement,
  Title,
  Tooltip,
  Legend,
  ArcElement
)

type ProviderStatus = StoredApiKey['status']

interface ProviderConfig {
  id: ApiProviderId
  name: string
  description: string
  fieldLabel: string
  placeholder: string
  docsUrl: string
  inputType: 'apiKey' | 'baseUrl'
  helper?: string
  defaultValue?: string
  secondaryField?: {
    key: 'model'
    label: string
    placeholder: string
    helper: string
  }
}

const PROVIDER_CONFIGS: ProviderConfig[] = [
  {
    id: 'openai',
    name: 'OpenAI',
    description: 'Power the assistant with OpenAI GPT models.',
    fieldLabel: 'API Key',
    placeholder: 'sk-...',
    docsUrl: 'https://platform.openai.com/api-keys',
    inputType: 'apiKey',
  },
  {
    id: 'anthropic',
    name: 'Anthropic Claude',
    description: 'Use Claude models for high quality responses.',
    fieldLabel: 'API Key',
    placeholder: 'sk-ant-...',
    docsUrl: 'https://console.anthropic.com/settings/keys',
    inputType: 'apiKey',
  },
  {
    id: 'groq',
    name: 'Groq',
    description: 'Access blazing-fast inference through Groq LPU.',
    fieldLabel: 'API Key',
    placeholder: 'gsk_...',
    docsUrl: 'https://console.groq.com/keys',
    inputType: 'apiKey',
  },
  {
    id: 'ollama',
    name: 'Ollama (Local)',
    description: 'Connect to your local Ollama runtime for private inference.',
    fieldLabel: 'Base URL',
    placeholder: 'http://localhost:11434',
    docsUrl: 'https://ollama.ai/',
    inputType: 'baseUrl',
    defaultValue: 'http://localhost:11434',
    secondaryField: {
      key: 'model',
      label: 'Default Model (optional)',
      placeholder: 'llama3',
      helper: 'Used when preselecting a model for resume and cover letter generation.',
    },
  },
  {
    id: 'custom',
    name: 'Custom Endpoint',
    description: 'Bring your own API-compatible model endpoint.',
    fieldLabel: 'Endpoint or API Key',
    placeholder: 'https://your-endpoint or key',
    docsUrl: 'https://docs.ai-smart-apply.local/custom-llm',
    inputType: 'apiKey',
  },
]

const statusLabels: Record<string, string> = {
  discovered: 'Discovered',
  analyzing: 'Analyzing',
  ready: 'Ready',
  applying: 'Applying',
  manual_review: 'Manual Review',
  applied: 'Applied',
  failed: 'Failed',
  rejected: 'Rejected',
  interview: 'Interview',
  offer: 'Offer',
  skipped: 'Skipped',
}

const statusColors: Record<string, string> = {
  discovered: '#3b82f6',
  analyzing: '#8b5cf6',
  ready: '#10b981',
  applying: '#f59e0b',
  manual_review: '#f97316',
  applied: '#22c55e',
  failed: '#ef4444',
  rejected: '#6b7280',
  interview: '#6366f1',
  offer: '#14b8a6',
  skipped: '#64748b',
}

const quickActions = [
  {
    title: 'Discover Jobs',
    description: 'Review new matches and scorecards.',
    to: '/jobs',
    icon: Target,
  },
  {
    title: 'Generate Tailored Resume',
    description: 'Create a resume aligned with a job post.',
    to: '/resume-builder',
    icon: Sparkles,
  },
  {
    title: 'Manage Resume Library',
    description: 'Track versions and upload new resumes.',
    to: '/resumes',
    icon: Briefcase,
  },
  {
    title: 'Cover Letter Studio',
    description: 'Draft personalized cover letters with AI.',
    to: '/cover-letter',
    icon: CheckCircle,
  },
]

const initialApiState = (): Record<ApiProviderId, StoredApiKey> => ({
  openai: { provider: 'openai', value: '', status: 'unknown', metadata: null, message: '', updatedAt: null, lastValidated: null, fingerprint: null },
  anthropic: { provider: 'anthropic', value: '', status: 'unknown', metadata: null, message: '', updatedAt: null, lastValidated: null, fingerprint: null },
  groq: { provider: 'groq', value: '', status: 'unknown', metadata: null, message: '', updatedAt: null, lastValidated: null, fingerprint: null },
  gemini: { provider: 'gemini', value: '', status: 'unknown', metadata: null, message: '', updatedAt: null, lastValidated: null, fingerprint: null },
  ollama: { provider: 'ollama', value: 'http://localhost:11434', status: 'unknown', metadata: { model: '' }, message: '', updatedAt: null, lastValidated: null, fingerprint: null },
  custom: { provider: 'custom', value: '', status: 'unknown', metadata: null, message: '', updatedAt: null, lastValidated: null, fingerprint: null },
})

export default function Dashboard() {
  const [apiKeys, setApiKeys] = useState<Record<ApiProviderId, StoredApiKey>>(initialApiState)
  const [selectedProvider, setSelectedProvider] = useState<ApiProviderId>('openai')
  const [apiValue, setApiValue] = useState('')
  const [ollamaModel, setOllamaModel] = useState('')
  const [isSaving, setIsSaving] = useState(false)
  const [isTesting, setIsTesting] = useState(false)
  const [extensionMessage, setExtensionMessage] = useState<string | null>(null)
  const [extensionLoading, setExtensionLoading] = useState(false)

  const providerMap = useMemo(() => {
    const map: Record<ApiProviderId, ProviderConfig> = {
      openai: PROVIDER_CONFIGS[0],
      anthropic: PROVIDER_CONFIGS[1],
      groq: PROVIDER_CONFIGS[2],
      gemini: PROVIDER_CONFIGS[2], // Use groq config as fallback for gemini
      ollama: PROVIDER_CONFIGS[3],
      custom: PROVIDER_CONFIGS[4],
    }
    return map
  }, [])

  const selectedConfig = providerMap[selectedProvider]

  const { data: stats } = useQuery<JobStats>({
    queryKey: ['jobStats'],
    queryFn: () => api.get('/jobs/stats/').then((res) => res.data),
  })

  const { data: recentJobs } = useQuery<Job[]>(Object.assign({
    queryKey: ['recentJobs'],
    queryFn: () =>
      api
        .get('/jobs/', { params: { limit: 5, ordering: '-created_at' } })
        .then((res) => res.data.results),
  }))

  const { data: activeSessions } = useQuery<AutomationSession[]>(Object.assign({
    queryKey: ['activeSessions'],
    queryFn: () =>
      api
        .get('/automation/sessions/', { params: { status: 'in_progress' } })
        .then((res) => res.data.results),
  }))

  useEffect(() => {
    let cancelled = false
    nativeBridge
      .getApiKeys()
      .then((map) => {
        if (cancelled) return
        setApiKeys(map)
      })
      .catch((error) => {
        console.warn('Unable to load stored API keys', error)
      })
    return () => {
      cancelled = true
    }
  }, [])

  useEffect(() => {
    const entry = apiKeys[selectedProvider]
    const defaultValue = selectedConfig.defaultValue ?? ''
    setApiValue(entry?.value ?? defaultValue)
    if (selectedProvider === 'ollama') {
      const model = typeof entry?.metadata?.model === 'string' ? entry.metadata.model : ''
      setOllamaModel(model)
    } else {
      setOllamaModel('')
    }
  }, [selectedProvider, apiKeys, selectedConfig])

  const pipelineData = useMemo(() => {
    if (!stats?.by_status) return null
    const entries = Object.entries(stats.by_status).filter(([, value]) => value > 0)
    if (!entries.length) return null

    return {
      labels: entries.map(([key]) => statusLabels[key] || key),
      datasets: [
        {
          data: entries.map(([, value]) => value),
          backgroundColor: entries.map(([key]) => statusColors[key] || '#94a3b8'),
          borderWidth: 0,
        },
      ],
    }
  }, [stats])

  const weeklyChart = useMemo(() => {
    const values = stats?.weekly_applications
    if (!values || !values.length) return null
    const labels =
      stats?.weekly_labels && stats.weekly_labels.length === values.length
        ? stats.weekly_labels
        : ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'].slice(0, values.length)

    return {
      labels,
      datasets: [
        {
          label: 'Applications per day',
          data: values,
          backgroundColor: 'rgba(102, 126, 234, 0.85)',
          borderRadius: 6,
          maxBarThickness: 36,
        },
      ],
    }
  }, [stats])

  const quickStats: Array<{
    icon: React.ElementType
    label: string
    value: string | number
    tone: 'blue' | 'green' | 'orange' | 'purple'
  }> = [
    {
      icon: Briefcase,
      label: 'Tracked Jobs',
      value: stats?.total ?? 0,
      tone: 'blue',
    },
    {
      icon: CheckCircle,
      label: 'Submitted',
      value: stats?.by_status?.applied ?? 0,
      tone: 'green',
    },
    {
      icon: Clock,
      label: 'Manual Review',
      value: stats?.by_status?.manual_review ?? 0,
      tone: 'orange',
    },
    {
      icon: TrendingUp,
      label: 'Success Rate',
      value: `${Math.round((stats?.success_rate ?? 0) * 100)}%`,
      tone: 'purple',
    },
  ]

  const handleSave = async () => {
    try {
      setIsSaving(true)
      const payload = selectedProvider === 'ollama' ? { model: ollamaModel.trim() } : undefined
      const entry = await nativeBridge.saveApiKey(selectedProvider, apiValue.trim(), payload)
      setApiKeys((prev) => ({ ...prev, [selectedProvider]: entry }))
      toast.success(`${selectedConfig.name} configuration saved`)
      return entry
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Unable to save configuration'
      toast.error(message)
      throw error
    } finally {
      setIsSaving(false)
    }
  }

  const handleTest = async () => {
    try {
      await handleSave()
    } catch {
      return
    }

    try {
      setIsTesting(true)
      const result = await nativeBridge.testApiKey(selectedProvider)
      setApiKeys((prev) => ({
        ...prev,
        [selectedProvider]: {
          ...prev[selectedProvider],
          status: result.status,
          message: result.message,
          lastValidated: result.timestamp ?? new Date().toISOString(),
        },
      }))
      if (result.status === 'valid') {
        toast.success(result.message)
      } else {
        toast.error(result.message)
      }
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Validation failed'
      toast.error(message)
    } finally {
      setIsTesting(false)
    }
  }

  const handleClear = async () => {
    await nativeBridge.deleteApiKey(selectedProvider)
    setApiKeys((prev) => ({
      ...prev,
      [selectedProvider]: initialApiState()[selectedProvider],
    }))
    const defaultValue = selectedConfig.defaultValue ?? ''
    setApiValue(defaultValue)
    setOllamaModel('')
    toast.success(`${selectedConfig.name} configuration cleared`)
  }

  const handleOpenExtensionFolder = async () => {
    setExtensionLoading(true)
    const result = await nativeBridge.openExtensionFolder()
    if (result.success) {
      setExtensionMessage(`Opened extension directory${result.path ? ` at ${result.path}` : ''}.`)
      toast.success('Extension folder opened')
    } else {
      setExtensionMessage(result.error || 'Unable to open the extension folder in this environment.')
      toast.error(result.error || 'Unable to open extension folder')
    }
    setExtensionLoading(false)
  }

  const handleInstallBundledExtension = async () => {
    setExtensionLoading(true)
    const result = await nativeBridge.installBundledExtension()
    if (result.success) {
      const name = result.extension?.name ?? 'Browser extension'
      setExtensionMessage(`${name} loaded into the desktop session.`)
      toast.success('Extension loaded for this desktop session')
    } else {
      const error = result.error || 'Unable to install the bundled extension in this environment.'
      setExtensionMessage(error)
      toast.error(error)
    }
    setExtensionLoading(false)
  }

  const providerEntry = apiKeys[selectedProvider]
  const providerStatus = providerEntry?.status ?? 'unknown'

  return (
    <div className="space-y-8 pb-10 animate-fade-in">
      <header className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
        <div>
          <h1 className="text-3xl font-semibold text-gray-900">Command Center</h1>
          <p className="text-gray-500 mt-1">
            Monitor your pipeline, connect AI providers, and keep the automation stack healthy.
          </p>
        </div>
        <div className="flex flex-wrap gap-3">
          <Link
            to="/jobs"
            className="inline-flex items-center gap-2 px-4 py-2 text-sm font-medium text-primary-600 bg-primary-50 rounded-lg hover:bg-primary-100"
          >
            View Job Matches
            <ArrowRight className="w-4 h-4" />
          </Link>
          <Link
            to="/tracker"
            className="inline-flex items-center gap-2 px-4 py-2 text-sm font-medium text-white bg-gradient-to-r from-primary-500 to-secondary-500 rounded-lg shadow-sm hover:opacity-90"
          >
            Launch Auto Apply
            <Sparkles className="w-4 h-4" />
          </Link>
        </div>
      </header>

      <div className="grid gap-6 xl:grid-cols-[2fr,1fr]">
        <div className="space-y-6">
          <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {quickStats.map((item) => (
              <StatCard key={item.label} {...item} />
            ))}
          </section>

          <section className="grid gap-6 xl:grid-cols-2">
            <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
              <div className="flex items-center justify-between mb-4">
                <h3 className="font-semibold text-gray-900">Application Pipeline</h3>
                <ShieldCheck className="w-5 h-5 text-primary-500" />
              </div>
              <div className="h-64">
                {pipelineData ? (
                  <Doughnut
                    data={pipelineData}
                    options={{
                      responsive: true,
                      maintainAspectRatio: false,
                      plugins: {
                        legend: {
                          position: 'bottom',
                          labels: { boxWidth: 12, padding: 16 },
                        },
                      },
                      cutout: '65%',
                    }}
                  />
                ) : (
                  <EmptyState message="No application data yet. Run the job discovery workflow to see trends." />
                )}
              </div>
            </div>
            <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
              <div className="flex items-center justify-between mb-4">
                <h3 className="font-semibold text-gray-900">Weekly Activity</h3>
                <Activity className="w-5 h-5 text-secondary-500" />
              </div>
              <div className="h-64">
                {weeklyChart ? (
                  <Bar
                    data={weeklyChart}
                    options={{
                      responsive: true,
                      maintainAspectRatio: false,
                      plugins: { legend: { display: false } },
                      scales: {
                        y: {
                          beginAtZero: true,
                          grid: { color: '#f1f5f9' },
                        },
                        x: {
                          grid: { display: false },
                        },
                      },
                    }}
                  />
                ) : (
                  <EmptyState message="Once applications are submitted, daily activity will appear here." />
                )}
              </div>
            </div>
          </section>

          <section className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div>
                <h3 className="text-lg font-semibold text-gray-900">AI Providers & API Keys</h3>
                <p className="text-sm text-gray-500">Securely store and validate the services powering resume generation, cover letters, and chat automation.</p>
              </div>
              <StatusBadge status={providerStatus} />
            </div>

            <div className="mt-6 grid gap-6 lg:grid-cols-[220px,1fr]">
              <div className="space-y-2">
                {PROVIDER_CONFIGS.map((provider) => (
                  <button
                    key={provider.id}
                    onClick={() => setSelectedProvider(provider.id)}
                    className={clsx(
                      'w-full text-left px-4 py-3 rounded-lg border transition-colors',
                      selectedProvider === provider.id
                        ? 'border-primary-500 bg-primary-50 text-primary-600'
                        : 'border-gray-200 hover:border-primary-200 hover:bg-primary-50/40'
                    )}
                  >
                    <div className="font-medium text-sm flex items-center gap-2">
                      <Key className="w-4 h-4" />
                      {provider.name}
                    </div>
                    <p className="text-xs text-gray-500 mt-1 leading-snug">{provider.description}</p>
                  </button>
                ))}
              </div>

              <div className="space-y-5">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    {selectedConfig.fieldLabel}
                  </label>
                  <input
                    value={apiValue}
                    onChange={(event) => setApiValue(event.target.value)}
                    placeholder={selectedConfig.placeholder}
                    className="w-full px-3 py-2 border border-gray-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500"
                    type={selectedConfig.inputType === 'apiKey' ? 'password' : 'text'}
                  />
                  <p className="text-xs text-gray-400 mt-2">
                    Stored locally inside your encrypted Electron user data folder.
                  </p>
                </div>

                {selectedConfig.secondaryField && (
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                      {selectedConfig.secondaryField.label}
                    </label>
                    <input
                      value={ollamaModel}
                      onChange={(event) => setOllamaModel(event.target.value)}
                      placeholder={selectedConfig.secondaryField.placeholder}
                      className="w-full px-3 py-2 border border-gray-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500"
                    />
                    <p className="text-xs text-gray-400 mt-2">{selectedConfig.secondaryField.helper}</p>
                  </div>
                )}

                <div className="flex flex-wrap gap-3">
                  <button
                    onClick={handleSave}
                    disabled={isSaving}
                    className="inline-flex items-center gap-2 px-4 py-2 text-sm font-medium text-white bg-primary-600 rounded-lg hover:bg-primary-700 disabled:opacity-70"
                  >
                    {isSaving ? <Loader2 className="w-4 h-4 animate-spin" /> : <PlugZap className="w-4 h-4" />}
                    Save
                  </button>
                  <button
                    onClick={handleTest}
                    disabled={isTesting}
                    className="inline-flex items-center gap-2 px-4 py-2 text-sm font-medium text-primary-600 border border-primary-200 rounded-lg hover:bg-primary-50 disabled:opacity-70"
                  >
                    {isTesting ? <Loader2 className="w-4 h-4 animate-spin" /> : <ShieldCheck className="w-4 h-4" />}
                    Validate
                  </button>
                  <button
                    onClick={handleClear}
                    className="inline-flex items-center gap-2 px-4 py-2 text-sm font-medium text-gray-500 border border-gray-200 rounded-lg hover:bg-gray-50"
                  >
                    Reset
                  </button>
                  <a
                    href={selectedConfig.docsUrl}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-2 px-4 py-2 text-sm font-medium text-gray-500 border border-gray-200 rounded-lg hover:bg-gray-50"
                  >
                    Docs
                    <ExternalLink className="w-4 h-4" />
                  </a>
                </div>

                <ProviderMeta entry={providerEntry} />
              </div>
            </div>
          </section>

          <section className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
            <div className="flex items-center justify-between mb-4">
              <h3 className="font-semibold text-gray-900">Recent Job Leads</h3>
              <Link to="/jobs" className="text-sm text-primary-600 hover:text-primary-700 flex items-center gap-1">
                View all
                <ArrowRight className="w-4 h-4" />
              </Link>
            </div>
            <div className="space-y-3">
              {recentJobs?.length ? (
                recentJobs.map((job) => (
                  <Link
                    key={job.id}
                    to={`/jobs/${job.id}`}
                    className="flex items-center gap-4 p-3 rounded-lg border border-transparent hover:border-primary-200 hover:bg-primary-50/40 transition-colors"
                  >
                    <div className="w-10 h-10 rounded-lg bg-primary-50 flex items-center justify-center">
                      <Briefcase className="w-5 h-5 text-primary-500" />
                    </div>
                    <div className="flex-1 min-w-0">
                      <p className="font-medium text-gray-900 truncate">{job.title}</p>
                      <p className="text-sm text-gray-500 truncate">{job.company?.name ?? job.company_name}</p>
                    </div>
                    <span className="px-2.5 py-1 text-xs font-medium rounded-full bg-gray-100 text-gray-700">
                      {statusLabels[job.status] ?? 'Tracked'}
                    </span>
                  </Link>
                ))
              ) : (
                <EmptyState message="Install the browser extension and run a job discovery to populate this list." />
              )}
            </div>
          </section>
        </div>

        <div className="space-y-6">
          <section className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
            <div className="flex items-center gap-3 mb-4">
              <PlugZap className="w-5 h-5 text-primary-600" />
              <h3 className="font-semibold text-gray-900">Quick Actions</h3>
            </div>
            <div className="space-y-3">
              {quickActions.map((action) => (
                <Link
                  key={action.title}
                  to={action.to}
                  className="flex items-center justify-between gap-3 px-4 py-3 border border-gray-200 rounded-lg hover:border-primary-200 hover:bg-primary-50/40 transition-colors"
                >
                  <div>
                    <p className="text-sm font-medium text-gray-900 flex items-center gap-2">
                      <action.icon className="w-4 h-4 text-primary-500" />
                      {action.title}
                    </p>
                    <p className="text-xs text-gray-500 mt-1">{action.description}</p>
                  </div>
                  <ArrowRight className="w-4 h-4 text-gray-400" />
                </Link>
              ))}
            </div>
          </section>

          <section className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
            <div className="flex items-center justify-between mb-4">
              <h3 className="font-semibold text-gray-900">Active Automations</h3>
              <span className="px-2 py-0.5 bg-emerald-50 text-emerald-600 text-xs font-medium rounded-full">
                {activeSessions?.length || 0} running
              </span>
            </div>
            <div className="space-y-3">
              {activeSessions?.length ? (
                activeSessions.map((session) => (
                  <div key={session.id} className="p-4 border border-gray-200 rounded-lg">
                    <div className="flex items-center justify-between mb-2">
                      <p className="font-medium text-gray-900 truncate">{session.job?.title ?? 'Automation Session'}</p>
                      <Activity className="w-4 h-4 text-primary-500 animate-pulse" />
                    </div>
                    <p className="text-xs text-gray-500">
                      Step {session.current_step} of {session.total_steps ?? '??'} • {session.job?.company?.name ?? 'Unknown company'}
                    </p>
                    <div className="mt-3 h-1.5 bg-gray-200 rounded-full overflow-hidden">
                      <div
                        className="h-full bg-gradient-to-r from-primary-500 to-secondary-500 rounded-full transition-all"
                        style={{ width: `${Math.min(100, Math.round(((session.current_step || 0) / (session.total_steps || 1)) * 100))}%` }}
                      />
                    </div>
                  </div>
                ))
              ) : (
                <EmptyState message="When automations are running they will appear here with live progress." />
              )}
            </div>
          </section>

          <section className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
            <div className="flex items-center gap-3 mb-4">
              <Puzzle className="w-5 h-5 text-secondary-500" />
              <h3 className="font-semibold text-gray-900">Activate the Browser Extension</h3>
            </div>
            <p className="text-sm text-gray-500">
              The extension captures job details directly from career pages. Install it once and keep Developer Mode enabled to allow updates from the desktop app.
            </p>
            <ol className="mt-4 space-y-2 text-sm text-gray-600 list-decimal list-inside">
              <li>Click <strong>Open Extension Folder</strong> to reveal the bundled build.</li>
              <li>In Chrome or Edge, open <code className="px-2 py-1 bg-gray-100 rounded">chrome://extensions</code> and enable Developer Mode.</li>
              <li>Choose <em>Load unpacked</em>, select the extension folder, then pin the icon for quick access.</li>
            </ol>
            <div className="mt-6 flex flex-wrap gap-3">
              <button
                onClick={handleOpenExtensionFolder}
                disabled={extensionLoading}
                className="inline-flex items-center gap-2 px-4 py-2 text-sm font-medium text-primary-600 border border-primary-200 rounded-lg hover:bg-primary-50 disabled:opacity-70"
              >
                {extensionLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Briefcase className="w-4 h-4" />}
                Open Extension Folder
              </button>
              <button
                onClick={handleInstallBundledExtension}
                disabled={extensionLoading}
                className="inline-flex items-center gap-2 px-4 py-2 text-sm font-medium text-white bg-secondary-500 rounded-lg hover:bg-secondary-600 disabled:opacity-70"
              >
                {extensionLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : <PlugZap className="w-4 h-4" />}
                Load in Desktop Session
              </button>
            </div>
            <p className="mt-4 text-xs text-gray-500 flex items-center gap-2">
              <AlertCircle className="w-4 h-4" />
              Need help? Watch the quick tour inside the Jobs page to see the extension in action.
            </p>
            {extensionMessage && (
              <div className="mt-4 rounded-lg bg-gray-50 border border-gray-200 px-3 py-2 text-xs text-gray-600">
                {extensionMessage}
              </div>
            )}
          </section>
        </div>
      </div>
    </div>
  )
}

function StatCard({
  icon: Icon,
  label,
  value,
  tone,
}: {
  icon: React.ElementType
  label: string
  value: string | number
  tone: 'blue' | 'green' | 'orange' | 'purple'
}) {
  const toneStyles: Record<typeof tone, string> = {
    blue: 'bg-blue-50 text-blue-600',
    green: 'bg-emerald-50 text-emerald-600',
    orange: 'bg-amber-50 text-amber-600',
    purple: 'bg-purple-50 text-purple-600',
  }

  return (
    <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
      <div className="flex items-center gap-4">
        <div className={clsx('p-3 rounded-xl', toneStyles[tone])}>
          <Icon className="w-6 h-6" />
        </div>
        <div>
          <p className="text-2xl font-semibold text-gray-900">{value}</p>
          <p className="text-sm text-gray-500">{label}</p>
        </div>
      </div>
    </div>
  )
}

function StatusBadge({ status }: { status: ProviderStatus }) {
  const styles: Record<ProviderStatus, { text: string; className: string }> = {
    valid: { text: 'Connected', className: 'bg-emerald-50 text-emerald-600 border border-emerald-100' },
    invalid: { text: 'Needs attention', className: 'bg-rose-50 text-rose-600 border border-rose-100' },
    unknown: { text: 'Not validated', className: 'bg-gray-100 text-gray-600 border border-gray-200' },
  }
  const config = styles[status] ?? styles.unknown
  return <span className={clsx('px-3 py-1 text-xs font-medium rounded-full', config.className)}>{config.text}</span>
}

function ProviderMeta({ entry }: { entry: StoredApiKey | undefined }) {
  if (!entry?.value) {
    return (
      <div className="rounded-lg bg-gray-50 border border-gray-200 px-4 py-3 text-xs text-gray-600">
        Save a key or endpoint to enable AI-powered features across resume creation, cover letters, and smart suggestions.
      </div>
    )
  }

  const lastValidated = entry.lastValidated ? new Date(entry.lastValidated).toLocaleString() : 'Not validated yet'
  const fingerprint = entry.fingerprint ? `•••${entry.fingerprint}` : 'Generated on save'

  return (
    <div className="rounded-lg bg-gray-50 border border-gray-200 px-4 py-3 text-xs text-gray-600 space-y-1">
      <p>Status: <strong className={entry.status === 'valid' ? 'text-emerald-600' : entry.status === 'invalid' ? 'text-rose-600' : 'text-gray-700'}>{entry.status === 'valid' ? 'Validated' : entry.status === 'invalid' ? 'Failed' : 'Pending validation'}</strong></p>
      <p>Fingerprint: {fingerprint}</p>
      <p>Last check: {lastValidated}</p>
      {entry.message && <p className="mt-2 text-gray-500">{entry.message}</p>}
    </div>
  )
}

function EmptyState({ message }: { message: string }) {
  return (
    <div className="h-full flex flex-col items-center justify-center text-center text-sm text-gray-500 border border-dashed border-gray-200 rounded-lg bg-gray-50 px-4">
      <AlertCircle className="w-6 h-6 mb-2 text-gray-400" />
      <p>{message}</p>
    </div>
  )
}
