import { useMemo } from 'react'
import { useParams } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import toast from 'react-hot-toast'
import clsx from 'clsx'
import api from '../lib/api'
import { Job } from '../types'
import {
  AlertTriangle,
  Building2,
  CheckCircle,
  Clock,
  DollarSign,
  ExternalLink,
  Loader2,
  MapPin,
  Play,
  XCircle,
} from 'lucide-react'

type LogEntry = {
  id: number
  step: string
  message?: string
  timestamp: string
  status: 'completed' | 'failed' | 'pending'
  error_message?: string
  confidence_score?: number
  human_intervention_required?: boolean
}

const STATUS_LABELS: Record<string, string> = {
  discovered: 'Discovered',
  analyzing: 'Analyzing',
  ready: 'Ready to Apply',
  applying: 'Applying',
  manual_review: 'Manual Review',
  applied: 'Applied',
  failed: 'Failed',
  rejected: 'Rejected',
  interview: 'Interview',
  offer: 'Offer',
  skipped: 'Skipped',
  archived: 'Archived',
}

export default function JobDetail() {
  const { id } = useParams()
  const jobId = id ? Number(id) : undefined

  const {
    data: job,
    isLoading,
  } = useQuery<Job>({
    queryKey: ['job', id],
    queryFn: () => api.get(`/jobs/${id}/`).then((res) => res.data),
    enabled: Boolean(id),
  })

  const { data: rawLogs } = useQuery({
    queryKey: ['jobLogs', id],
    queryFn: () =>
      api.get(`/jobs/${id}/logs/`).then((res) => res.data.results),
    enabled: Boolean(id),
  })

  const queryClient = useQueryClient()
  const automationMutation = useMutation({
    mutationFn: () =>
      api.post('/automation/sessions/start/', { job_id: jobId }),
    onSuccess: () => {
      toast.success('Automation started for this job')
      queryClient.invalidateQueries({ queryKey: ['automationSessions'] })
    },
    onError: () => {
      toast.error('Unable to start automation')
    },
  })

  const timeline: LogEntry[] = useMemo(() => {
    if (!rawLogs) return []
    return rawLogs.map((entry: any) => {
      const details = entry.details || {}
      const status: LogEntry['status'] =
        entry.level === 'success'
          ? 'completed'
          : entry.level === 'error'
          ? 'failed'
          : 'pending'

      return {
        id: entry.id,
        step: entry.step,
        message: entry.message,
        timestamp: entry.timestamp,
        status,
        error_message: details.error_message,
        confidence_score: details.confidence_score,
        human_intervention_required: details.human_intervention_required,
      }
    })
  }, [rawLogs])

  if (isLoading) {
    return (
      <div className="animate-pulse space-y-6">
        <div className="h-8 bg-gray-200 rounded w-1/3" />
        <div className="h-4 bg-gray-200 rounded w-1/4" />
        <div className="bg-white rounded-xl p-6 space-y-4">
          <div className="h-4 bg-gray-200 rounded w-full" />
          <div className="h-4 bg-gray-200 rounded w-5/6" />
          <div className="h-4 bg-gray-200 rounded w-4/6" />
        </div>
      </div>
    )
  }

  if (!job) {
    return (
      <div className="text-center py-12">
        <h2 className="text-xl font-semibold text-gray-900">Job not found</h2>
      </div>
    )
  }

  const relevanceScore =
    typeof job.relevance_score === 'number' ? job.relevance_score : undefined
  const matchedSkills = job.match_analysis?.matched_skills ?? []
  const missingSkills = job.match_analysis?.missing_skills ?? []

  return (
    <div className="max-w-4xl space-y-6 animate-fade-in">
      <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
        <div className="flex gap-6">
          <div className="w-20 h-20 rounded-xl bg-gray-100 flex items-center justify-center flex-shrink-0">
            {job.company?.logo_url ? (
              <img
                src={job.company.logo_url}
                alt={job.company.name}
                className="w-14 h-14 object-contain"
              />
            ) : (
              <Building2 className="w-8 h-8 text-gray-400" />
            )}
          </div>

          <div className="flex-1">
            <div className="flex items-start justify-between">
              <div>
                <h1 className="text-2xl font-bold text-gray-900">{job.title}</h1>
                <div className="flex items-center gap-4 mt-2 text-gray-500">
                  <span className="flex items-center gap-1">
                    <Building2 className="w-4 h-4" />
                    {job.company?.name ?? job.company_name}
                  </span>
                  {job.location && (
                    <span className="flex items-center gap-1">
                      <MapPin className="w-4 h-4" />
                      {job.location}
                    </span>
                  )}
                </div>
              </div>

              <span
                className={`px-3 py-1.5 text-sm font-medium rounded-full status-${job.status}`}
              >
                {STATUS_LABELS[job.status] ?? job.status}
              </span>
            </div>

            <div className="flex flex-wrap gap-2 mt-4">
              {job.employment_type && (
                <span className="px-3 py-1 text-sm bg-gray-100 text-gray-700 rounded-full">
                  {job.employment_type}
                </span>
              )}
              {job.seniority_level && (
                <span className="px-3 py-1 text-sm bg-gray-100 text-gray-700 rounded-full">
                  {job.seniority_level}
                </span>
              )}
              {(job.salary_min || job.salary_max) && (
                <span className="px-3 py-1 text-sm bg-green-100 text-green-700 rounded-full flex items-center gap-1">
                  <DollarSign className="w-3 h-3" />
                  {job.salary_min && job.salary_max
                    ? `${job.salary_min.toLocaleString()} - ${job.salary_max.toLocaleString()}`
                    : job.salary_min
                    ? `From ${job.salary_min.toLocaleString()}`
                    : `Up to ${job.salary_max?.toLocaleString()}`}
                </span>
              )}
            </div>

            <div className="flex gap-3 mt-6">
              <button
                onClick={() => automationMutation.mutate()}
                disabled={!jobId || automationMutation.isPending}
                className="inline-flex items-center gap-2 px-5 py-2.5 bg-gradient-to-r from-primary-500 to-secondary-500 text-white font-medium rounded-lg hover:opacity-90 transition-opacity disabled:opacity-70"
              >
                {automationMutation.isPending ? (
                  <Loader2 className="w-4 h-4 animate-spin" />
                ) : (
                  <Play className="w-4 h-4" />
                )}
                Start Auto-Apply
              </button>
              <a
                href={job.source_url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-2 px-5 py-2.5 border border-gray-200 text-gray-700 font-medium rounded-lg hover:bg-gray-50 transition-colors"
              >
                <ExternalLink className="w-4 h-4" />
                View Original
              </a>
            </div>
          </div>
        </div>
      </div>

      {typeof relevanceScore === 'number' && (
        <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
          <h2 className="text-lg font-semibold text-gray-900 mb-4">Match Analysis</h2>

          <div className="mb-6">
            <div className="flex items-center justify-between mb-2">
              <span className="text-sm font-medium text-gray-700">Overall Match</span>
              <span
                className={clsx(
                  'text-lg font-bold',
                  relevanceScore >= 0.8
                    ? 'text-green-600'
                    : relevanceScore >= 0.6
                    ? 'text-yellow-600'
                    : 'text-red-600'
                )}
              >
                {Math.round(relevanceScore * 100)}%
              </span>
            </div>
            <div className="h-3 bg-gray-100 rounded-full overflow-hidden">
              <div
                className={clsx(
                  'h-full rounded-full transition-all',
                  relevanceScore >= 0.8
                    ? 'bg-green-500'
                    : relevanceScore >= 0.6
                    ? 'bg-yellow-500'
                    : 'bg-red-500'
                )}
                style={{ width: `${relevanceScore * 100}%` }}
              />
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {matchedSkills.length > 0 && (
              <div>
                <h3 className="text-sm font-medium text-gray-700 mb-3 flex items-center gap-2">
                  <CheckCircle className="w-4 h-4 text-green-500" />
                  Matching Qualifications
                </h3>
                <ul className="space-y-2">
                  {matchedSkills.map((skill, index) => (
                    <li
                      key={index}
                      className="flex items-center gap-2 text-sm text-gray-600"
                    >
                      <span className="w-1.5 h-1.5 bg-green-500 rounded-full" />
                      {skill}
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {missingSkills.length > 0 && (
              <div>
                <h3 className="text-sm font-medium text-gray-700 mb-3 flex items-center gap-2">
                  <AlertTriangle className="w-4 h-4 text-yellow-500" />
                  Skills to Highlight
                </h3>
                <ul className="space-y-2">
                  {missingSkills.map((skill, index) => (
                    <li
                      key={index}
                      className="flex items-center gap-2 text-sm text-gray-600"
                    >
                      <span className="w-1.5 h-1.5 bg-yellow-500 rounded-full" />
                      {skill}
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        </div>
      )}

      <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
        <h2 className="text-lg font-semibold text-gray-900 mb-4">Job Description</h2>
        <div className="prose prose-gray max-w-none">
          <p className="text-gray-600 whitespace-pre-wrap">{job.description}</p>
        </div>
      </div>

      {timeline.length > 0 && (
        <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
          <h2 className="text-lg font-semibold text-gray-900 mb-4">
            Application Timeline
          </h2>
          <div className="space-y-4">
            {timeline.map((log, index) => (
              <div key={log.id} className="flex gap-4">
                <div className="relative">
                  <div
                    className={clsx(
                      'w-8 h-8 rounded-full flex items-center justify-center',
                      log.status === 'completed'
                        ? 'bg-green-100 text-green-600'
                        : log.status === 'failed'
                        ? 'bg-red-100 text-red-600'
                        : 'bg-gray-100 text-gray-500'
                    )}
                  >
                    {log.status === 'completed' ? (
                      <CheckCircle className="w-4 h-4" />
                    ) : log.status === 'failed' ? (
                      <XCircle className="w-4 h-4" />
                    ) : (
                      <Clock className="w-4 h-4" />
                    )}
                  </div>
                  {index < timeline.length - 1 && (
                    <div className="absolute top-8 left-1/2 -translate-x-1/2 w-0.5 h-8 bg-gray-200" />
                  )}
                </div>
                <div className="flex-1 pb-4">
                  <div className="flex items-center justify-between">
                    <p className="font-medium text-gray-900">{log.step}</p>
                    <span className="text-xs text-gray-500">
                      {new Date(log.timestamp).toLocaleString()}
                    </span>
                  </div>
                  {log.message && (
                    <p className="text-sm text-gray-600 mt-1">{log.message}</p>
                  )}
                  {log.error_message && (
                    <p className="text-sm text-red-600 mt-1">{log.error_message}</p>
                  )}
                  {typeof log.confidence_score === 'number' && (
                    <p className="text-sm text-gray-500 mt-1">
                      Confidence: {Math.round(log.confidence_score * 100)}%
                    </p>
                  )}
                  {log.human_intervention_required && (
                    <p className="text-sm text-amber-600 mt-1">
                      Human review required at this step
                    </p>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
