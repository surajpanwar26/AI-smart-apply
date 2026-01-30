import { useEffect, useMemo, useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import toast from 'react-hot-toast'
import clsx from 'clsx'
import {
  AlertCircle,
  Bot,
  Briefcase,
  CheckCircle,
  CheckCircle2,
  ChevronRight,
  Clock,
  Cpu,
  Database,
  Download,
  ExternalLink,
  FileText,
  Globe,
  Key,
  Layers,
  Loader2,
  MessageSquare,
  Play,
  RefreshCcw,
  Search,
  Server,
  Sparkles,
  Target,
  TrendingUp,
  Upload,
  Zap,
  X,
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
  PointElement,
  LineElement,
  Filler,
} from 'chart.js'
import { Bar } from 'react-chartjs-2'
import api from '../lib/api'
import { nativeBridge, type ApiProviderId, type StoredApiKey } from '../lib/nativeBridge'
import { JobStats, Job, DashboardContext, DashboardProfile, MasterResumeSummary } from '../types'

ChartJS.register(
  CategoryScale,
  LinearScale,
  BarElement,
  Title,
  Tooltip,
  Legend,
  ArcElement,
  PointElement,
  LineElement,
  Filler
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
  icon: React.ReactNode
  color: string
  freeLabel?: string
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
    description: 'GPT-4o, GPT-4 Turbo, GPT-3.5',
    fieldLabel: 'API Key',
    placeholder: 'sk-...',
    docsUrl: 'https://platform.openai.com/api-keys',
    inputType: 'apiKey',
    icon: <Sparkles className="w-5 h-5" />,
    color: 'from-green-500 to-emerald-600',
  },
  {
    id: 'anthropic',
    name: 'Anthropic',
    description: 'Claude 3.5, Claude 3 Opus',
    fieldLabel: 'API Key',
    placeholder: 'sk-ant-...',
    docsUrl: 'https://console.anthropic.com/settings/keys',
    inputType: 'apiKey',
    icon: <MessageSquare className="w-5 h-5" />,
    color: 'from-orange-500 to-amber-600',
  },
  {
    id: 'groq',
    name: 'Groq',
    description: 'Llama 3.3, Mixtral - Blazing fast',
    fieldLabel: 'API Key',
    placeholder: 'gsk_...',
    docsUrl: 'https://console.groq.com/keys',
    inputType: 'apiKey',
    icon: <Zap className="w-5 h-5" />,
    color: 'from-purple-500 to-violet-600',
    freeLabel: 'Free Tier',
  },
  {
    id: 'gemini',
    name: 'Google Gemini',
    description: 'Gemini 2.0 Flash, Gemini Pro',
    fieldLabel: 'API Key',
    placeholder: 'AIza...',
    docsUrl: 'https://aistudio.google.com/apikey',
    inputType: 'apiKey',
    icon: <Globe className="w-5 h-5" />,
    color: 'from-blue-500 to-cyan-600',
    freeLabel: 'Free Tier',
  },
  {
    id: 'ollama',
    name: 'Ollama (Local)',
    description: 'Run models locally - Private & Free',
    fieldLabel: 'Base URL',
    placeholder: 'http://localhost:11434',
    docsUrl: 'https://ollama.ai/',
    inputType: 'baseUrl',
    defaultValue: 'http://localhost:11434',
    icon: <Server className="w-5 h-5" />,
    color: 'from-slate-600 to-gray-700',
    freeLabel: 'Local',
    secondaryField: {
      key: 'model',
      label: 'Model Name',
      placeholder: 'llama3.2, mistral, codellama...',
      helper: 'Enter the model you have pulled in Ollama',
    },
  },
  {
    id: 'custom',
    name: 'Custom Endpoint',
    description: 'OpenAI-compatible API endpoint',
    fieldLabel: 'Endpoint URL / API Key',
    placeholder: 'https://your-api.com or key',
    docsUrl: '#',
    inputType: 'apiKey',
    icon: <Cpu className="w-5 h-5" />,
    color: 'from-gray-500 to-slate-600',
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

interface JobScrapingConfig {
  enabled: boolean
  useJobSpy: boolean
  platforms: string[]
  apiProvider: string
  apiKey: string
  searchTerm: string
  location: string
}

const initialApiState = (): Record<ApiProviderId, StoredApiKey> => ({
  openai: { provider: 'openai', value: '', status: 'unknown', metadata: null, message: '', updatedAt: null, lastValidated: null, fingerprint: null },
  anthropic: { provider: 'anthropic', value: '', status: 'unknown', metadata: null, message: '', updatedAt: null, lastValidated: null, fingerprint: null },
  groq: { provider: 'groq', value: '', status: 'unknown', metadata: null, message: '', updatedAt: null, lastValidated: null, fingerprint: null },
  gemini: { provider: 'gemini', value: '', status: 'unknown', metadata: null, message: '', updatedAt: null, lastValidated: null, fingerprint: null },
  ollama: { provider: 'ollama', value: 'http://localhost:11434', status: 'unknown', metadata: { model: '' }, message: '', updatedAt: null, lastValidated: null, fingerprint: null },
  custom: { provider: 'custom', value: '', status: 'unknown', metadata: null, message: '', updatedAt: null, lastValidated: null, fingerprint: null },
})

// Helper function to get status badge class
function getStatusBadgeClass(jobStatus: string): string {
  const statusClasses: Record<string, string> = {
    applied: 'bg-green-100 text-green-700',
    interview: 'bg-blue-100 text-blue-700',
    offer: 'bg-purple-100 text-purple-700',
    rejected: 'bg-red-100 text-red-700',
    discovered: 'bg-gray-100 text-gray-700',
  }
  return statusClasses[jobStatus] || 'bg-orange-100 text-orange-700'
}

// Recent Jobs List Component Props
interface RecentJobsListProps {
  readonly jobs: Job[] | undefined
  readonly loading: boolean
  readonly onGoToScraping: () => void 
}

function RecentJobsList({ 
  jobs, 
  loading, 
  onGoToScraping 
}: RecentJobsListProps) {
  if (loading) {
    return (
      <div className="flex justify-center py-8">
        <Loader2 className="w-6 h-6 animate-spin text-indigo-500" />
      </div>
    )
  }

  if (!jobs || jobs.length === 0) {
    return (
      <div className="text-center py-8">
        <Database className="w-12 h-12 text-gray-300 mx-auto mb-3" />
        <p className="text-gray-500 mb-4">No jobs tracked yet</p>
        <button
          onClick={onGoToScraping}
          className="inline-flex items-center gap-2 px-4 py-2 bg-indigo-600 text-white rounded-xl hover:bg-indigo-700 transition-colors"
        >
          <Search className="w-4 h-4" />
          Start Scraping Jobs
        </button>
      </div>
    )
  }

  return (
    <div className="space-y-3">
      {jobs.slice(0, 5).map((job) => (
        <Link
          key={job.id}
          to={`/jobs/${job.id}`}
          className="flex items-center justify-between p-4 rounded-xl bg-gray-50 hover:bg-gray-100 transition-colors"
        >
          <div className="flex items-center gap-4">
            <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-indigo-500 to-purple-500 flex items-center justify-center text-white font-semibold">
              {job.company_name?.[0] || 'J'}
            </div>
            <div>
              <p className="font-medium text-gray-900">{job.title}</p>
              <p className="text-sm text-gray-500">{job.company_name}</p>
            </div>
          </div>
          <span className={clsx('px-3 py-1 rounded-full text-xs font-medium', getStatusBadgeClass(job.status))}>
            {statusLabels[job.status] || job.status}
          </span>
        </Link>
      ))}
    </div>
  )
}

export default function Dashboard() {
  const queryClient = useQueryClient()
  const [apiKeys, setApiKeys] = useState<Record<ApiProviderId, StoredApiKey>>(initialApiState)
  const [selectedProvider, setSelectedProvider] = useState<ApiProviderId>('openai')
  const [apiValue, setApiValue] = useState('')
  const [ollamaModel, setOllamaModel] = useState('')
  const [isSaving, setIsSaving] = useState(false)
  const [isTesting, setIsTesting] = useState(false)
  const [activeTab, setActiveTab] = useState<'overview' | 'ai' | 'scraping' | 'resume'>('overview')
  const [isCheckingUpdates, setIsCheckingUpdates] = useState(false)
  const [updateStatus, setUpdateStatus] = useState<'idle' | 'checking' | 'available' | 'error'>('idle')
  const [isScrapingJobs, setIsScrapingJobs] = useState(false)
  
  // User profile from config
  const [userProfile, setUserProfile] = useState<DashboardProfile>({})
  const [masterResumeSummary, setMasterResumeSummary] = useState<MasterResumeSummary | null>(null)
  
  // Job scraping config
  const [scrapingConfig, setScrapingConfig] = useState<JobScrapingConfig>({
    enabled: true,
    useJobSpy: true,
    platforms: ['linkedin', 'indeed', 'glassdoor'],
    apiProvider: 'themuse',
    apiKey: '',
    searchTerm: '',
    location: ''
  })
  
  // Master resume
  const [masterResume, setMasterResume] = useState<File | null>(null)
  const [resumeUploading, setResumeUploading] = useState(false)
  const [resumeUploaded, setResumeUploaded] = useState(false)

  const providerMap = useMemo(() => {
    const map: Record<ApiProviderId, ProviderConfig> = {} as Record<ApiProviderId, ProviderConfig>
    PROVIDER_CONFIGS.forEach(config => {
      map[config.id] = config
    })
    return map
  }, [])

  const selectedConfig = providerMap[selectedProvider]

  const { data: stats, isLoading: statsLoading, refetch: refetchStats } = useQuery<JobStats>({
    queryKey: ['jobStats'],
    queryFn: () => api.get('/jobs/stats/').then((res) => res.data),
    refetchInterval: 30000, // Refresh every 30 seconds
  })

  const { data: recentJobs, isLoading: jobsLoading, refetch: refetchJobs } = useQuery<Job[]>({
    queryKey: ['recentJobs'],
    queryFn: () =>
      api
        .get('/jobs/', { params: { limit: 5, ordering: '-created_at' } })
        .then((res) => res.data.results || []),
  })

  // Fetch dashboard context (profile, preferences, master resume)
  const { data: dashboardContext, isLoading: contextLoading, refetch: refetchContext } = useQuery<DashboardContext>({
    queryKey: ['dashboardContext'],
    queryFn: () => api.get('/jobs/dashboard/context/').then((res) => res.data),
    retry: 1,
    staleTime: 60000,
  })

  // Sync dashboard context into local state
  useEffect(() => {
    if (dashboardContext) {
      // Update profile
      if (dashboardContext.profile) {
        setUserProfile(dashboardContext.profile)
      }

      // Update master resume summary
      if (dashboardContext.master_resume) {
        setMasterResumeSummary(dashboardContext.master_resume)
        setResumeUploaded(true)
      }

      // Pre-fill scraping config from preferences
      if (dashboardContext.preferences) {
        const prefs = dashboardContext.preferences
        setScrapingConfig(prev => ({
          ...prev,
          searchTerm: prefs.search_keywords?.[0] || prev.searchTerm,
          location: prefs.search_locations?.[0] || prev.location,
        }))
      }
    }
  }, [dashboardContext])

  // Job scraping mutation
  const scrapeJobsMutation = useMutation({
    mutationFn: async (config: JobScrapingConfig) => {
      const response = await api.post('/jobs/scrape/', {
        search_term: config.searchTerm,
        location: config.location,
        use_jobspy: config.useJobSpy,
        platforms: config.platforms,
        api_provider: config.apiProvider,
        api_key: config.apiKey,
        results_wanted: 25
      })
      return response.data
    },
    onSuccess: (data) => {
      const jobCount = data.jobs_found || data.count || 0
      toast.success(`Found ${jobCount} new jobs!`)
      queryClient.invalidateQueries({ queryKey: ['recentJobs'] })
      queryClient.invalidateQueries({ queryKey: ['jobStats'] })
      refetchStats()
      refetchJobs()
    },
    onError: (error: Error) => {
      toast.error(error.message || 'Failed to scrape jobs')
    }
  })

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
    const defaultValue = selectedConfig?.defaultValue ?? ''
    setApiValue(entry?.value ?? defaultValue)
    if (selectedProvider === 'ollama') {
      const model = typeof entry?.metadata?.model === 'string' ? entry.metadata.model : ''
      setOllamaModel(model)
    } else {
      setOllamaModel('')
    }
  }, [selectedProvider, apiKeys, selectedConfig])

  const quickStats = useMemo(() => [
    {
      icon: Briefcase,
      label: 'Total Jobs',
      value: stats?.total ?? 0,
      change: stats?.total ? `+${Math.min(stats.total, 100)}` : '0',
      trend: 'up' as const,
      color: 'blue',
    },
    {
      icon: CheckCircle2,
      label: 'Applied',
      value: stats?.by_status?.applied ?? 0,
      change: stats?.applied_this_week ? `+${stats.applied_this_week} this week` : '0',
      trend: 'up' as const,
      color: 'green',
    },
    {
      icon: Clock,
      label: 'Pending Review',
      value: (stats?.by_status?.manual_review ?? 0) + (stats?.by_status?.ready ?? 0),
      change: 'Needs action',
      trend: 'neutral' as const,
      color: 'orange',
    },
    {
      icon: TrendingUp,
      label: 'Success Rate',
      value: `${Math.round((stats?.success_rate ?? 0) * 100)}%`,
      change: stats?.by_status?.interview ? `${stats.by_status.interview} interviews` : 'Keep applying!',
      trend: 'up' as const,
      color: 'purple',
    },
  ], [stats])

  const weeklyChart = useMemo(() => {
    const values = stats?.weekly_applications
    if (!values?.length) {
      return {
        labels: ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
        datasets: [{
          label: 'Applications',
          data: [0, 0, 0, 0, 0, 0, 0],
          backgroundColor: 'rgba(99, 102, 241, 0.8)',
          borderRadius: 8,
        }],
      }
    }
    const labels =
      stats?.weekly_labels && stats.weekly_labels.length === values.length
        ? stats.weekly_labels
        : ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'].slice(0, values.length)

    return {
      labels,
      datasets: [{
        label: 'Applications',
        data: values,
        backgroundColor: 'rgba(99, 102, 241, 0.8)',
        borderRadius: 8,
      }],
    }
  }, [stats])

  const handleSave = async () => {
    try {
      setIsSaving(true)
      const payload = selectedProvider === 'ollama' ? { model: ollamaModel.trim() } : undefined
      const entry = await nativeBridge.saveApiKey(selectedProvider, apiValue.trim(), payload)
      setApiKeys((prev) => ({ ...prev, [selectedProvider]: entry }))
      toast.success(`${selectedConfig.name} saved successfully`)
      return entry
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Unable to save'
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
        toast.success(`✓ ${selectedConfig.name} is working!`)
      } else {
        toast.error(result.message)
      }
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Test failed'
      toast.error(message)
    } finally {
      setIsTesting(false)
    }
  }

  const handleResumeUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return

    setMasterResume(file)
    setResumeUploading(true)

    try {
      const formData = new FormData()
      formData.append('file', file)
      formData.append('is_master', 'true')
      
      await api.post('/resumes/upload/', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      })
      
      setResumeUploaded(true)
      toast.success('Master resume uploaded successfully!')
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'Failed to upload resume'
      toast.error(errorMessage)
      setMasterResume(null)
    } finally {
      setResumeUploading(false)
    }
  }

  // Handle job scraping
  const handleScrapeJobs = async () => {
    if (!scrapingConfig.searchTerm) {
      toast.error('Please enter a job title or keywords to search')
      return
    }
    if (!scrapingConfig.location) {
      toast.error('Please enter a location')
      return
    }
    
    setIsScrapingJobs(true)
    try {
      await scrapeJobsMutation.mutateAsync(scrapingConfig)
    } finally {
      setIsScrapingJobs(false)
    }
  }

  // Handle update check
  const handleCheckUpdates = async () => {
    setIsCheckingUpdates(true)
    setUpdateStatus('checking')
    
    try {
      // Check if we're in Electron environment
      type ElectronAPI = { checkUpdates?: () => Promise<void> }
      const electronAPI = (globalThis as typeof globalThis & { electronAPI?: ElectronAPI }).electronAPI
      if (electronAPI?.checkUpdates) {
        await electronAPI.checkUpdates()
        setUpdateStatus('idle')
        toast.success('Checking for updates...')
      } else {
        // Web environment - check backend for updates
        try {
          const response = await api.get('/system/version/')
          const { current_version, latest_version, update_available } = response.data
          if (update_available) {
            setUpdateStatus('available')
            toast.success(`Update available: v${latest_version} (current: v${current_version})`)
          } else {
            setUpdateStatus('idle')
            toast.success('You are running the latest version!')
          }
        } catch {
          setUpdateStatus('idle')
          toast.success('You are running the latest version!')
        }
      }
    } catch (err) {
      console.error('Update check failed:', err)
      setUpdateStatus('error')
      toast.error('Unable to check for updates')
    } finally {
      setIsCheckingUpdates(false)
    }
  }

  // Handle refresh data
  const handleRefreshData = () => {
    refetchStats()
    refetchJobs()
    refetchContext()
    toast.success('Data refreshed!')
  }

  // Handle clear API key
  const handleClearApiKey = async () => {
    try {
      await nativeBridge.deleteApiKey(selectedProvider)
      setApiKeys((prev) => ({
        ...prev,
        [selectedProvider]: initialApiState()[selectedProvider]
      }))
      setApiValue('')
      if (selectedProvider === 'ollama') setOllamaModel('')
      toast.success(`${selectedConfig.name} configuration cleared`)
    } catch {
      toast.error('Failed to clear configuration')
    }
  }

  const getStatusIcon = (status: ProviderStatus) => {
    switch (status) {
      case 'valid':
        return <CheckCircle2 className="w-4 h-4 text-green-500" />
      case 'invalid':
        return <AlertCircle className="w-4 h-4 text-red-500" />
      default:
        return <Clock className="w-4 h-4 text-gray-400" />
    }
  }

  const configuredProviders = useMemo(() => 
    Object.values(apiKeys).filter(k => k.value && k.status === 'valid').length,
  [apiKeys])

  // Helper function to toggle platform selection
  const togglePlatform = (platform: string) => {
    setScrapingConfig(prev => {
      const isSelected = prev.platforms.includes(platform)
      const newPlatforms = isSelected
        ? prev.platforms.filter(p => p !== platform)
        : [...prev.platforms, platform]
      return { ...prev, platforms: newPlatforms }
    })
  }

  // Helper function to get API option button class
  const getApiOptionClass = (apiOptionId: string) => {
    if (scrapingConfig.useJobSpy) {
      return 'bg-gray-100 opacity-50 cursor-not-allowed'
    }
    if (scrapingConfig.apiProvider === apiOptionId) {
      return 'bg-indigo-50 border-2 border-indigo-500'
    }
    return 'bg-gray-50 hover:bg-gray-100 border-2 border-transparent'
  }

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Welcome Header */}
      <div className="relative overflow-hidden rounded-2xl bg-gradient-to-br from-indigo-600 via-purple-600 to-pink-500 p-8 text-white">
        <div className="absolute inset-0 bg-[url('data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iNjAiIGhlaWdodD0iNjAiIHZpZXdCb3g9IjAgMCA2MCA2MCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48ZyBmaWxsPSJub25lIiBmaWxsLXJ1bGU9ImV2ZW5vZGQiPjxnIGZpbGw9IiNmZmYiIGZpbGwtb3BhY2l0eT0iMC4xIj48cGF0aCBkPSJNMzYgMzRjMC0yIDItNCAyLTRzLTItMi00LTJjLTIgMC00IDItNCAyczItNCAyLTQgNC0yIDQtMi00IDItNCAyLTIgNC0yIDR6Ii8+PC9nPjwvZz48L3N2Zz4=')] opacity-30" />
        <div className="relative z-10">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold mb-2">
                {userProfile.first_name 
                  ? `Welcome back, ${userProfile.first_name}! 👋` 
                  : 'Welcome back! 👋'}
              </h1>
              <p className="text-white/80 text-lg">
                {userProfile.headline || 'Your AI-powered job search assistant is ready to help'}
              </p>
              {userProfile.city && (
                <p className="text-white/60 text-sm mt-1">
                  📍 {[userProfile.city, userProfile.state, userProfile.country].filter(Boolean).join(', ')}
                </p>
              )}
            </div>
            <div className="hidden md:flex items-center gap-4">
              <div className="bg-white/20 backdrop-blur-sm rounded-xl p-4 text-center">
                <p className="text-3xl font-bold">{statsLoading ? '...' : stats?.total ?? 0}</p>
                <p className="text-sm text-white/80">Jobs Tracked</p>
              </div>
              <div className="bg-white/20 backdrop-blur-sm rounded-xl p-4 text-center">
                <p className="text-3xl font-bold">{configuredProviders}</p>
                <p className="text-sm text-white/80">AI Providers</p>
              </div>
            </div>
          </div>
          
          {/* Action buttons */}
          <div className="flex flex-wrap gap-3 mt-6">
            <button
              onClick={handleRefreshData}
              className="flex items-center gap-2 px-4 py-2 bg-white/20 hover:bg-white/30 rounded-xl transition-colors"
            >
              <RefreshCcw className="w-4 h-4" />
              Refresh Data
            </button>
            <button
              onClick={handleCheckUpdates}
              disabled={isCheckingUpdates}
              className="flex items-center gap-2 px-4 py-2 bg-white/20 hover:bg-white/30 rounded-xl transition-colors disabled:opacity-50"
            >
              {isCheckingUpdates ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <Download className="w-4 h-4" />
              )}
              {updateStatus === 'available' ? 'Update Available!' : 'Check for Updates'}
            </button>
          </div>
        </div>
      </div>

      {/* Tab Navigation */}
      <div className="flex gap-2 p-1 bg-gray-100 rounded-xl w-fit">
        {[
          { id: 'overview', label: 'Overview', icon: Layers },
          { id: 'ai', label: 'AI Providers', icon: Bot },
          { id: 'scraping', label: 'Job Scraping', icon: Search },
          { id: 'resume', label: 'Master Resume', icon: FileText },
        ].map(tab => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id as any)}
            className={clsx(
              'flex items-center gap-2 px-4 py-2.5 rounded-lg text-sm font-medium transition-all',
              activeTab === tab.id
                ? 'bg-white text-gray-900 shadow-sm'
                : 'text-gray-600 hover:text-gray-900'
            )}
          >
            <tab.icon className="w-4 h-4" />
            {tab.label}
          </button>
        ))}
      </div>

      {/* Overview Tab */}
      {activeTab === 'overview' && (
        <>
          {/* Profile Summary Card */}
          {userProfile.first_name && (
            <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
              <div className="flex items-start gap-6">
                <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center text-white text-2xl font-bold">
                  {userProfile.first_name?.[0]}{userProfile.last_name?.[0]}
                </div>
                <div className="flex-1">
                  <h3 className="text-xl font-semibold text-gray-900">
                    {userProfile.first_name} {userProfile.last_name}
                  </h3>
                  {userProfile.headline && (
                    <p className="text-indigo-600 font-medium">{userProfile.headline}</p>
                  )}
                  <div className="flex flex-wrap gap-4 mt-2 text-sm text-gray-500">
                    {userProfile.email && (
                      <span className="flex items-center gap-1">📧 {userProfile.email}</span>
                    )}
                    {userProfile.phone && (
                      <span className="flex items-center gap-1">📱 {userProfile.phone}</span>
                    )}
                    {userProfile.city && (
                      <span className="flex items-center gap-1">
                        📍 {[userProfile.city, userProfile.state].filter(Boolean).join(', ')}
                      </span>
                    )}
                  </div>
                  {userProfile.summary && (
                    <p className="mt-3 text-gray-600 text-sm line-clamp-2">{userProfile.summary}</p>
                  )}
                </div>
                {dashboardContext?.preferences && (
                  <div className="hidden lg:block bg-gray-50 rounded-xl p-4 min-w-[200px]">
                    <h4 className="text-sm font-medium text-gray-700 mb-2">Search Preferences</h4>
                    <div className="space-y-1 text-xs text-gray-600">
                      {dashboardContext.preferences.search_keywords?.slice(0, 3).map((kw, i) => (
                        <span key={i} className="inline-block mr-1 px-2 py-0.5 bg-indigo-100 text-indigo-700 rounded-full">{kw}</span>
                      ))}
                    </div>
                    {dashboardContext.preferences.desired_salary && (
                      <p className="mt-2 text-xs text-gray-500">
                        💰 Target: ${Number(dashboardContext.preferences.desired_salary).toLocaleString()}
                      </p>
                    )}
                  </div>
                )}
              </div>
            </div>
          )}

          {/* Quick Stats */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            {quickStats.map((stat) => {
              const trendClass = stat.trend === 'up' ? 'bg-green-50 text-green-600' : 'bg-gray-50 text-gray-600'
              return (
                <div
                  key={stat.label}
                  className="bg-white rounded-xl p-5 shadow-sm border border-gray-100 hover:shadow-md transition-shadow"
                >
                  <div className="flex items-center justify-between mb-3">
                    <div className={clsx(
                      'p-2.5 rounded-xl',
                      stat.color === 'blue' && 'bg-blue-50 text-blue-600',
                      stat.color === 'green' && 'bg-green-50 text-green-600',
                      stat.color === 'orange' && 'bg-orange-50 text-orange-600',
                      stat.color === 'purple' && 'bg-purple-50 text-purple-600',
                    )}>
                      <stat.icon className="w-5 h-5" />
                    </div>
                    <span className={clsx('text-xs font-medium px-2 py-1 rounded-full', trendClass)}>
                      {stat.change}
                    </span>
                  </div>
                  <p className="text-2xl font-bold text-gray-900">{statsLoading ? '...' : stat.value}</p>
                  <p className="text-sm text-gray-500 mt-1">{stat.label}</p>
                </div>
              )
            })}
          </div>

          {/* Charts Row */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Weekly Activity */}
            <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">Weekly Applications</h3>
              <Bar
                data={weeklyChart}
                options={{
                  responsive: true,
                  plugins: { legend: { display: false } },
                  scales: {
                    y: { beginAtZero: true, grid: { color: '#f3f4f6' } },
                    x: { grid: { display: false } },
                  },
                }}
              />
            </div>

            {/* Quick Actions */}
            <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">Quick Actions</h3>
              <div className="grid grid-cols-2 gap-3">
                {[
                  { to: '/jobs', icon: Search, label: 'Browse Jobs', color: 'blue' },
                  { to: '/resume-builder', icon: Sparkles, label: 'AI Resume', color: 'purple' },
                  { to: '/cover-letter', icon: FileText, label: 'Cover Letter', color: 'green' },
                  { to: '/tracker', icon: Target, label: 'Job Tracker', color: 'orange' },
                ].map((action) => (
                  <Link
                    key={action.to}
                    to={action.to}
                    className={clsx(
                      'flex items-center gap-3 p-4 rounded-xl transition-all hover:scale-[1.02]',
                      action.color === 'blue' && 'bg-blue-50 hover:bg-blue-100 text-blue-700',
                      action.color === 'purple' && 'bg-purple-50 hover:bg-purple-100 text-purple-700',
                      action.color === 'green' && 'bg-green-50 hover:bg-green-100 text-green-700',
                      action.color === 'orange' && 'bg-orange-50 hover:bg-orange-100 text-orange-700',
                    )}
                  >
                    <action.icon className="w-5 h-5" />
                    <span className="font-medium">{action.label}</span>
                  </Link>
                ))}
              </div>
            </div>
          </div>

          {/* Recent Jobs */}
          <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-semibold text-gray-900">Recent Jobs</h3>
              <Link to="/jobs" className="text-sm text-indigo-600 hover:text-indigo-700 font-medium flex items-center gap-1">
                View all <ChevronRight className="w-4 h-4" />
              </Link>
            </div>
            <RecentJobsList 
              jobs={recentJobs}
              loading={jobsLoading}
              onGoToScraping={() => setActiveTab('scraping')}
            />
          </div>
        </>
      )}

      {/* AI Providers Tab */}
      {activeTab === 'ai' && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Provider List */}
          <div className="lg:col-span-1 space-y-3">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Select AI Provider</h3>
            {PROVIDER_CONFIGS.map(config => {
              const entry = apiKeys[config.id]
              return (
                <button
                  key={config.id}
                  onClick={() => setSelectedProvider(config.id)}
                  className={clsx(
                    'w-full flex items-center gap-4 p-4 rounded-xl transition-all text-left',
                    selectedProvider === config.id
                      ? 'bg-indigo-50 border-2 border-indigo-500'
                      : 'bg-white border border-gray-200 hover:border-gray-300'
                  )}
                >
                  <div className={clsx(
                    'w-10 h-10 rounded-xl bg-gradient-to-br flex items-center justify-center text-white',
                    config.color
                  )}>
                    {config.icon}
                  </div>
                  <div className="flex-1">
                    <div className="flex items-center gap-2">
                      <span className="font-medium text-gray-900">{config.name}</span>
                      {config.freeLabel && (
                        <span className="px-2 py-0.5 bg-green-100 text-green-700 text-xs rounded-full font-medium">
                          {config.freeLabel}
                        </span>
                      )}
                    </div>
                    <p className="text-xs text-gray-500">{config.description}</p>
                  </div>
                  {getStatusIcon(entry?.status || 'unknown')}
                </button>
              )
            })}
          </div>

          {/* Configuration Panel */}
          <div className="lg:col-span-2 bg-white rounded-xl p-6 shadow-sm border border-gray-100">
            <div className="flex items-center gap-4 mb-6">
              <div className={clsx(
                'w-12 h-12 rounded-xl bg-gradient-to-br flex items-center justify-center text-white',
                selectedConfig?.color
              )}>
                {selectedConfig?.icon}
              </div>
              <div>
                <h3 className="text-xl font-semibold text-gray-900">{selectedConfig?.name}</h3>
                <p className="text-sm text-gray-500">{selectedConfig?.description}</p>
              </div>
            </div>

            <div className="space-y-4">
              <div>
                <label htmlFor="api-value-input" className="block text-sm font-medium text-gray-700 mb-2">
                  {selectedConfig?.fieldLabel}
                </label>
                <input
                  id="api-value-input"
                  type={selectedConfig?.inputType === 'apiKey' ? 'password' : 'text'}
                  value={apiValue}
                  onChange={(e) => setApiValue(e.target.value)}
                  placeholder={selectedConfig?.placeholder}
                  className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:ring-2 focus:ring-indigo-500 focus:border-transparent transition-all"
                />
              </div>

              {selectedProvider === 'ollama' && (
                <div>
                  <label htmlFor="ollama-model-input" className="block text-sm font-medium text-gray-700 mb-2">
                    Model Name
                  </label>
                  <input
                    id="ollama-model-input"
                    type="text"
                    value={ollamaModel}
                    onChange={(e) => setOllamaModel(e.target.value)}
                    placeholder="llama3.2, mistral, codellama..."
                    className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:ring-2 focus:ring-indigo-500 focus:border-transparent transition-all"
                  />
                  <p className="text-xs text-gray-500 mt-1">Make sure you have this model pulled in Ollama</p>
                </div>
              )}

              <div className="flex items-center gap-3 pt-4">
                <button
                  onClick={handleSave}
                  disabled={isSaving}
                  className="flex-1 flex items-center justify-center gap-2 px-4 py-3 bg-gray-900 text-white rounded-xl hover:bg-gray-800 transition-colors disabled:opacity-50"
                >
                  {isSaving ? <Loader2 className="w-4 h-4 animate-spin" /> : <Key className="w-4 h-4" />}
                  Save
                </button>
                <button
                  onClick={handleTest}
                  disabled={isTesting || !apiValue}
                  className="flex-1 flex items-center justify-center gap-2 px-4 py-3 bg-indigo-600 text-white rounded-xl hover:bg-indigo-700 transition-colors disabled:opacity-50"
                >
                  {isTesting ? <Loader2 className="w-4 h-4 animate-spin" /> : <Zap className="w-4 h-4" />}
                  Test Connection
                </button>
                {apiValue && (
                  <button
                    onClick={handleClearApiKey}
                    className="px-4 py-3 text-red-600 hover:bg-red-50 rounded-xl transition-colors"
                    title="Clear configuration"
                  >
                    <X className="w-4 h-4" />
                  </button>
                )}
              </div>

              {apiKeys[selectedProvider]?.status === 'valid' && (
                <div className="flex items-center gap-2 p-3 bg-green-50 rounded-xl text-green-700">
                  <CheckCircle2 className="w-5 h-5" />
                  <span className="text-sm font-medium">API key verified and working!</span>
                </div>
              )}

              {apiKeys[selectedProvider]?.status === 'invalid' && (
                <div className="flex items-center gap-2 p-3 bg-red-50 rounded-xl text-red-700">
                  <AlertCircle className="w-5 h-5" />
                  <span className="text-sm font-medium">{apiKeys[selectedProvider]?.message || 'Invalid API key'}</span>
                </div>
              )}

              <a
                href={selectedConfig?.docsUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="flex items-center gap-2 text-sm text-indigo-600 hover:text-indigo-700"
              >
                <ExternalLink className="w-4 h-4" />
                Get your API key from {selectedConfig?.name}
              </a>
            </div>
          </div>
        </div>
      )}

      {/* Job Scraping Tab */}
      {activeTab === 'scraping' && (
        <div className="space-y-6">
          {/* Search Form */}
          <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Search for Jobs</h3>
            
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-6">
              <div>
                <label htmlFor="search-term-input" className="block text-sm font-medium text-gray-700 mb-2">
                  Job Title / Keywords
                </label>
                <input
                  id="search-term-input"
                  type="text"
                  value={scrapingConfig.searchTerm}
                  onChange={(e) => setScrapingConfig(prev => ({ ...prev, searchTerm: e.target.value }))}
                  placeholder="Software Engineer, Data Scientist..."
                  className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
                />
              </div>
              <div>
                <label htmlFor="location-input" className="block text-sm font-medium text-gray-700 mb-2">
                  Location
                </label>
                <input
                  id="location-input"
                  type="text"
                  value={scrapingConfig.location}
                  onChange={(e) => setScrapingConfig(prev => ({ ...prev, location: e.target.value }))}
                  placeholder="New York, Remote, USA..."
                  className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
                />
              </div>
            </div>

            <button
              onClick={handleScrapeJobs}
              disabled={isScrapingJobs || !scrapingConfig.searchTerm || !scrapingConfig.location}
              className="w-full flex items-center justify-center gap-2 px-6 py-4 bg-gradient-to-r from-indigo-600 to-purple-600 text-white rounded-xl hover:from-indigo-700 hover:to-purple-700 transition-all disabled:opacity-50 disabled:cursor-not-allowed font-medium"
            >
              {isScrapingJobs ? (
                <>
                  <Loader2 className="w-5 h-5 animate-spin" />
                  Searching for jobs...
                </>
              ) : (
                <>
                  <Play className="w-5 h-5" />
                  Start Job Search
                </>
              )}
            </button>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Scraping Method */}
            <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">Scraping Method</h3>
            
              <div className="space-y-4">
                {/* JobSpy Toggle */}
                <div className="flex items-center justify-between p-4 bg-gray-50 rounded-xl">
                  <div className="flex items-center gap-4">
                    <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-blue-500 to-cyan-500 flex items-center justify-center text-white">
                      <Globe className="w-5 h-5" />
                    </div>
                    <div>
                      <p className="font-medium text-gray-900">Use JobSpy (Recommended)</p>
                      <p className="text-sm text-gray-500">Scrape LinkedIn, Indeed, Glassdoor directly</p>
                    </div>
                  </div>
                  <button
                    type="button"
                    role="switch"
                    aria-checked={scrapingConfig.useJobSpy}
                    onClick={() => setScrapingConfig(prev => ({ ...prev, useJobSpy: !prev.useJobSpy }))}
                    className={clsx(
                      'relative w-12 h-6 rounded-full transition-colors focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:ring-offset-2',
                      scrapingConfig.useJobSpy ? 'bg-indigo-600' : 'bg-gray-300'
                    )}
                  >
                    <span className={clsx(
                      'absolute w-5 h-5 bg-white rounded-full top-0.5 transition-all shadow-sm',
                      scrapingConfig.useJobSpy ? 'left-6' : 'left-0.5'
                    )} />
                  </button>
                </div>

                {/* Platforms */}
                {scrapingConfig.useJobSpy && (
                  <div>
                    <p className="block text-sm font-medium text-gray-700 mb-3">Select Platforms</p>
                    <div className="grid grid-cols-2 gap-2">
                      {['linkedin', 'indeed', 'glassdoor', 'zip_recruiter'].map(platform => (
                        <button
                          key={platform}
                          type="button"
                          onClick={() => togglePlatform(platform)}
                          className={clsx(
                            'px-4 py-3 rounded-xl text-sm font-medium transition-all capitalize',
                            scrapingConfig.platforms.includes(platform)
                              ? 'bg-indigo-100 text-indigo-700 border-2 border-indigo-500'
                              : 'bg-gray-100 text-gray-600 border-2 border-transparent hover:border-gray-300'
                          )}
                        >
                          {platform.replace('_', ' ')}
                        </button>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>

            {/* API Alternative */}
            <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">API Alternative</h3>
              <p className="text-sm text-gray-500 mb-4">
                Use job APIs instead of scraping. Some are free!
              </p>

              <div className="space-y-3">
                {[
                  { id: 'themuse', name: 'The Muse', free: true },
                  { id: 'remotive', name: 'Remotive', free: true },
                  { id: 'rapidapi_jsearch', name: 'JSearch (RapidAPI)', free: false },
                  { id: 'adzuna', name: 'Adzuna', free: false },
                ].map(apiOption => (
                  <button
                    key={apiOption.id}
                    type="button"
                    onClick={() => setScrapingConfig(prev => ({ ...prev, apiProvider: apiOption.id }))}
                    disabled={scrapingConfig.useJobSpy}
                    className={clsx(
                      'w-full flex items-center justify-between p-4 rounded-xl transition-all',
                      getApiOptionClass(apiOption.id)
                    )}
                  >
                    <span className="font-medium text-gray-900">{apiOption.name}</span>
                    {apiOption.free && (
                      <span className="px-2 py-1 bg-green-100 text-green-700 text-xs rounded-full font-medium">
                        Free
                      </span>
                    )}
                  </button>
                ))}
              </div>

              {!scrapingConfig.useJobSpy && ['rapidapi_jsearch', 'adzuna'].includes(scrapingConfig.apiProvider) && (
                <div className="mt-4">
                  <label htmlFor="api-key-input" className="block text-sm font-medium text-gray-700 mb-2">API Key</label>
                  <input
                    id="api-key-input"
                    type="password"
                    value={scrapingConfig.apiKey}
                    onChange={(e) => setScrapingConfig(prev => ({ ...prev, apiKey: e.target.value }))}
                    placeholder="Enter your API key..."
                    className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:ring-2 focus:ring-indigo-500"
                  />
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Master Resume Tab */}
      {activeTab === 'resume' && (
        <div className="max-w-4xl mx-auto space-y-6">
          <div className="bg-white rounded-xl p-8 shadow-sm border border-gray-100">
            <div className="text-center mb-8">
              <div className="w-16 h-16 bg-gradient-to-br from-indigo-500 to-purple-500 rounded-2xl flex items-center justify-center mx-auto mb-4">
                <FileText className="w-8 h-8 text-white" />
              </div>
              <h3 className="text-xl font-semibold text-gray-900 mb-2">Master Resume</h3>
              <p className="text-gray-500">
                {masterResumeSummary 
                  ? 'Your master resume has been loaded from your config'
                  : 'Upload your master resume to enable AI-powered tailoring for each job application'}
              </p>
            </div>

            {(resumeUploaded || masterResumeSummary) ? (
              <div className="space-y-4">
                <div className="flex items-center gap-4 p-4 bg-green-50 rounded-xl">
                  <CheckCircle2 className="w-8 h-8 text-green-500" />
                  <div className="flex-1">
                    <p className="font-medium text-gray-900">
                      {masterResume?.name || masterResumeSummary?.file_path?.split(/[\\/]/).pop() || 'Resume loaded'}
                    </p>
                    <p className="text-sm text-green-600">
                      {masterResumeSummary?.word_count 
                        ? `${masterResumeSummary.word_count} words • Parsed successfully` 
                        : 'Successfully uploaded'}
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => {
                      setMasterResume(null)
                      setResumeUploaded(false)
                      setMasterResumeSummary(null)
                    }}
                    className="p-2 hover:bg-green-100 rounded-lg transition-colors"
                  >
                    <X className="w-5 h-5 text-gray-500" />
                  </button>
                </div>

                {/* Show parsed resume details */}
                {masterResumeSummary && (
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mt-6">
                    {/* Contact Info */}
                    {masterResumeSummary.contact && Object.keys(masterResumeSummary.contact).length > 0 && (
                      <div className="bg-gray-50 rounded-xl p-4">
                        <h4 className="font-medium text-gray-900 mb-3 flex items-center gap-2">
                          <Database className="w-4 h-4 text-indigo-500" /> Contact Info
                        </h4>
                        <dl className="space-y-2 text-sm">
                          {masterResumeSummary.contact.name && (
                            <div><dt className="text-gray-500 inline">Name:</dt> <dd className="inline text-gray-900">{masterResumeSummary.contact.name}</dd></div>
                          )}
                          {masterResumeSummary.contact.email && (
                            <div><dt className="text-gray-500 inline">Email:</dt> <dd className="inline text-gray-900">{masterResumeSummary.contact.email}</dd></div>
                          )}
                          {masterResumeSummary.contact.phone && (
                            <div><dt className="text-gray-500 inline">Phone:</dt> <dd className="inline text-gray-900">{masterResumeSummary.contact.phone}</dd></div>
                          )}
                        </dl>
                      </div>
                    )}

                    {/* Skills */}
                    {masterResumeSummary.skills && (
                      <div className="bg-gray-50 rounded-xl p-4">
                        <h4 className="font-medium text-gray-900 mb-3 flex items-center gap-2">
                          <Sparkles className="w-4 h-4 text-purple-500" /> Skills
                        </h4>
                        <div className="flex flex-wrap gap-2">
                          {(Array.isArray(masterResumeSummary.skills) 
                            ? masterResumeSummary.skills 
                            : Object.values(masterResumeSummary.skills).flat()
                          ).slice(0, 12).map((skill, idx) => (
                            <span key={idx} className="px-2 py-1 bg-indigo-100 text-indigo-700 rounded-full text-xs font-medium">
                              {String(skill)}
                            </span>
                          ))}
                        </div>
                      </div>
                    )}

                    {/* Experience */}
                    {masterResumeSummary.experience && masterResumeSummary.experience.length > 0 && (
                      <div className="bg-gray-50 rounded-xl p-4 md:col-span-2">
                        <h4 className="font-medium text-gray-900 mb-3 flex items-center gap-2">
                          <Briefcase className="w-4 h-4 text-blue-500" /> Experience ({masterResumeSummary.experience.length} roles)
                        </h4>
                        <ul className="space-y-2 text-sm text-gray-700">
                          {masterResumeSummary.experience.slice(0, 3).map((exp, idx) => (
                            <li key={idx} className="flex items-start gap-2">
                              <ChevronRight className="w-4 h-4 text-gray-400 mt-0.5 flex-shrink-0" />
                              <span>{String(exp.title_line || exp.company_line || JSON.stringify(exp).slice(0, 80))}</span>
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}

                    {/* Education */}
                    {masterResumeSummary.education && masterResumeSummary.education.length > 0 && (
                      <div className="bg-gray-50 rounded-xl p-4">
                        <h4 className="font-medium text-gray-900 mb-3 flex items-center gap-2">
                          <Target className="w-4 h-4 text-green-500" /> Education
                        </h4>
                        <ul className="space-y-1 text-sm text-gray-700">
                          {masterResumeSummary.education.slice(0, 2).map((edu, idx) => (
                            <li key={idx}>{String(edu.degree_line || edu.institution || JSON.stringify(edu).slice(0, 60))}</li>
                          ))}
                        </ul>
                      </div>
                    )}

                    {/* Summary */}
                    {masterResumeSummary.summary && (
                      <div className="bg-gray-50 rounded-xl p-4">
                        <h4 className="font-medium text-gray-900 mb-2 flex items-center gap-2">
                          <FileText className="w-4 h-4 text-orange-500" /> Summary
                        </h4>
                        <p className="text-sm text-gray-600 line-clamp-4">{masterResumeSummary.summary}</p>
                      </div>
                    )}
                  </div>
                )}

                <div className="bg-gray-50 rounded-xl p-4 mt-4">
                  <h4 className="font-medium text-gray-900 mb-2">What happens next?</h4>
                  <ul className="space-y-2 text-sm text-gray-600">
                    <li className="flex items-center gap-2">
                      <CheckCircle className="w-4 h-4 text-green-500" />
                      AI analyzes your skills and experience
                    </li>
                    <li className="flex items-center gap-2">
                      <CheckCircle className="w-4 h-4 text-green-500" />
                      Tailored resumes generated for each job
                    </li>
                    <li className="flex items-center gap-2">
                      <CheckCircle className="w-4 h-4 text-green-500" />
                      Smart form auto-fill using your data
                    </li>
                  </ul>
                </div>

                <Link
                  to="/resume-builder"
                  className="flex items-center justify-center gap-2 w-full px-4 py-3 bg-indigo-600 text-white rounded-xl hover:bg-indigo-700 transition-colors"
                >
                  <Sparkles className="w-5 h-5" />
                  Create Tailored Resume
                </Link>
              </div>
            ) : (
              <label className="block cursor-pointer">
                <div className="border-2 border-dashed border-gray-300 rounded-xl p-8 text-center hover:border-indigo-500 hover:bg-indigo-50/50 transition-all">
                  {resumeUploading ? (
                    <div className="flex flex-col items-center">
                      <Loader2 className="w-12 h-12 text-indigo-500 animate-spin mb-4" />
                      <p className="text-gray-600">Uploading...</p>
                    </div>
                  ) : (
                    <>
                      <Upload className="w-12 h-12 text-gray-400 mx-auto mb-4" />
                      <p className="text-gray-600 mb-2">
                        <span className="text-indigo-600 font-medium">Click to upload</span> or drag and drop
                      </p>
                      <p className="text-sm text-gray-500">PDF, DOCX, or TXT (max 10MB)</p>
                    </>
                  )}
                </div>
                <input
                  type="file"
                  accept=".pdf,.docx,.doc,.txt"
                  onChange={handleResumeUpload}
                  className="hidden"
                />
              </label>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
