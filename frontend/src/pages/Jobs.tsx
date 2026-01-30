import { useMemo, useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import api from '../lib/api'
import { Job, JobStatus } from '../types'
import {
  Search,
  Filter,
  ChevronDown,
  Bookmark,
  BookmarkCheck,
  ExternalLink,
  Play,
  MoreVertical,
  Building2,
  MapPin,
  DollarSign,
} from 'lucide-react'
import clsx from 'clsx'
import toast from 'react-hot-toast'

const statusOptions: { value: JobStatus | 'all'; label: string }[] = [
  { value: 'all', label: 'All Status' },
  { value: 'discovered', label: 'Discovered' },
  { value: 'analyzing', label: 'Analyzing' },
  { value: 'ready', label: 'Ready' },
  { value: 'applying', label: 'Applying' },
  { value: 'manual_review', label: 'Manual Review' },
  { value: 'applied', label: 'Applied' },
  { value: 'interview', label: 'Interview' },
  { value: 'offer', label: 'Offer' },
  { value: 'failed', label: 'Failed' },
  { value: 'rejected', label: 'Rejected' },
  { value: 'skipped', label: 'Skipped' },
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

const BOOKMARK_STORAGE_KEY = 'ai-smart-apply.bookmarks'

function loadBookmarks(): Set<string> {
  try {
    const raw = window.localStorage.getItem(BOOKMARK_STORAGE_KEY)
    if (!raw) return new Set()
    const parsed = JSON.parse(raw) as string[]
    return new Set(parsed)
  } catch (error) {
    console.warn('Failed to load bookmarks', error)
    return new Set()
  }
}

function persistBookmarks(bookmarks: Set<string>) {
  try {
    window.localStorage.setItem(BOOKMARK_STORAGE_KEY, JSON.stringify(Array.from(bookmarks)))
  } catch (error) {
    console.warn('Failed to persist bookmarks', error)
  }
}

export default function Jobs() {
  const queryClient = useQueryClient()
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState<JobStatus | 'all'>('all')
  const [showFilters, setShowFilters] = useState(false)

  const { data, isLoading } = useQuery({
    queryKey: ['jobs', { search, status: statusFilter }],
    queryFn: () =>
      api
        .get('/jobs/', {
          params: {
            search: search || undefined,
            status: statusFilter !== 'all' ? statusFilter : undefined,
          },
        })
        .then((res) => res.data),
  })

  const [bookmarks, setBookmarks] = useState<Set<string>>(() => loadBookmarks())

  const toggleBookmark = (job: Job) => {
    setBookmarks((prev) => {
      const next = new Set(prev)
      if (next.has(job.id)) {
        next.delete(job.id)
        toast.success('Removed from saved jobs')
      } else {
        next.add(job.id)
        toast.success('Saved for quick access')
      }
      persistBookmarks(next)
      return next
    })
  }

  const startAutomationMutation = useMutation({
    mutationFn: (jobId: string) =>
      api.post('/automation/sessions/start/', { job_id: jobId }),
    onSuccess: () => {
      toast.success('Automation started!')
      queryClient.invalidateQueries({ queryKey: ['jobs'] })
    },
    onError: () => {
      toast.error('Failed to start automation')
    },
  })

  const jobs: Job[] = data?.results || []
  const decoratedJobs = useMemo(
    () =>
      jobs.map((job) => ({
        ...job,
        is_bookmarked: job.is_bookmarked ?? bookmarks.has(job.id),
      })),
    [jobs, bookmarks]
  )

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Jobs</h1>
          <p className="text-gray-500 mt-1">
            Manage discovered jobs and track applications
          </p>
        </div>
      </div>

      {/* Filters */}
      <div className="bg-white rounded-xl p-4 shadow-sm border border-gray-100">
        <div className="flex items-center gap-4">
          {/* Search */}
          <div className="relative flex-1">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search jobs by title, company..."
              className="w-full pl-10 pr-4 py-2.5 border border-gray-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent"
            />
          </div>

          {/* Status filter */}
          <div className="relative">
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value as JobStatus | 'all')}
              className="appearance-none pl-4 pr-10 py-2.5 border border-gray-200 rounded-lg bg-white focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent"
            >
              {statusOptions.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
            <ChevronDown className="absolute right-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400 pointer-events-none" />
          </div>

          {/* More filters */}
          <button
            onClick={() => setShowFilters(!showFilters)}
            className={clsx(
              'flex items-center gap-2 px-4 py-2.5 border rounded-lg transition-colors',
              showFilters
                ? 'border-primary-500 bg-primary-50 text-primary-700'
                : 'border-gray-200 text-gray-600 hover:bg-gray-50'
            )}
          >
            <Filter className="w-4 h-4" />
            Filters
          </button>
        </div>

        {/* Extended filters */}
        {showFilters && (
          <div className="mt-4 pt-4 border-t border-gray-100 grid grid-cols-4 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Job Type
              </label>
              <select className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm">
                <option>Any</option>
                <option>Full-time</option>
                <option>Part-time</option>
                <option>Contract</option>
                <option>Remote</option>
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Experience
              </label>
              <select className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm">
                <option>Any</option>
                <option>Entry Level</option>
                <option>Mid Level</option>
                <option>Senior</option>
                <option>Lead</option>
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Min Relevance
              </label>
              <select className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm">
                <option>Any</option>
                <option>70%+</option>
                <option>80%+</option>
                <option>90%+</option>
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Source
              </label>
              <select className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm">
                <option>Any</option>
                <option>Greenhouse</option>
                <option>Lever</option>
                <option>LinkedIn</option>
                <option>Workday</option>
              </select>
            </div>
          </div>
        )}
      </div>

      {/* Jobs list */}
      <div className="space-y-4">
        {isLoading ? (
          <div className="space-y-4">
            {[1, 2, 3].map((i) => (
              <div
                key={i}
                className="bg-white rounded-xl p-6 shadow-sm border border-gray-100 animate-pulse"
              >
                <div className="flex gap-4">
                  <div className="w-14 h-14 bg-gray-200 rounded-lg" />
                  <div className="flex-1">
                    <div className="h-5 bg-gray-200 rounded w-1/3 mb-2" />
                    <div className="h-4 bg-gray-200 rounded w-1/4" />
                  </div>
                </div>
              </div>
            ))}
          </div>
        ) : jobs.length === 0 ? (
          <div className="bg-white rounded-xl p-12 shadow-sm border border-gray-100 text-center">
            <Search className="w-12 h-12 text-gray-300 mx-auto mb-4" />
            <h3 className="text-lg font-medium text-gray-900 mb-2">No jobs found</h3>
            <p className="text-gray-500">
              {search || statusFilter !== 'all'
                ? 'Try adjusting your filters'
                : 'Install the browser extension and browse job listings to discover jobs'}
            </p>
          </div>
        ) : (
          decoratedJobs.map((job) => (
            <JobCard
              key={job.id}
              job={job}
              bookmarked={bookmarks.has(job.id)}
              onToggleBookmark={() => toggleBookmark(job)}
              onStartAutomation={() => startAutomationMutation.mutate(job.id)}
            />
          ))
        )}
      </div>

      {/* Pagination */}
      {data?.count > 10 && (
        <div className="flex items-center justify-between">
          <p className="text-sm text-gray-500">
            Showing {jobs.length} of {data.count} jobs
          </p>
          <div className="flex gap-2">
            <button className="px-4 py-2 text-sm border border-gray-200 rounded-lg hover:bg-gray-50">
              Previous
            </button>
            <button className="px-4 py-2 text-sm border border-gray-200 rounded-lg hover:bg-gray-50">
              Next
            </button>
          </div>
        </div>
      )}
    </div>
  )
}

function JobCard({
  job,
  bookmarked,
  onToggleBookmark,
  onStartAutomation,
}: {
  job: Job
  bookmarked: boolean
  onToggleBookmark: () => void
  onStartAutomation: () => void
}) {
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

  const canStartAutomation = ['discovered', 'ready'].includes(job.status)
  const matchedSkills = job.match_analysis?.matched_skills ?? []
  const missingSkills = job.match_analysis?.missing_skills ?? []

  return (
    <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100 card-hover">
      <div className="flex gap-4">
        {/* Company logo */}
        <div className="w-14 h-14 rounded-lg bg-gray-100 flex items-center justify-center flex-shrink-0">
          {job.company?.logo_url ? (
            <img
              src={job.company.logo_url}
              alt={job.company.name}
              className="w-10 h-10 object-contain"
            />
          ) : (
            <Building2 className="w-6 h-6 text-gray-400" />
          )}
        </div>

        {/* Content */}
        <div className="flex-1 min-w-0">
          <div className="flex items-start justify-between gap-4">
            <div>
              <Link
                to={`/jobs/${job.id}`}
                className="text-lg font-semibold text-gray-900 hover:text-primary-600"
              >
                {job.title}
              </Link>
              <div className="flex items-center gap-3 mt-1 text-sm text-gray-500">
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
                {(job.salary_min || job.salary_max) && (
                  <span className="flex items-center gap-1">
                    <DollarSign className="w-4 h-4" />
                    {job.salary_min && job.salary_max
                      ? `${job.salary_min.toLocaleString()} - ${job.salary_max.toLocaleString()}`
                      : job.salary_min
                      ? `${job.salary_min.toLocaleString()}+`
                      : `Up to ${job.salary_max?.toLocaleString()}`}
                  </span>
                )}
              </div>
            </div>

            {/* Actions */}
            <div className="flex items-center gap-2">
              <button
                onClick={onToggleBookmark}
                className={clsx(
                  'p-2 rounded-lg transition-colors',
                  bookmarked
                    ? 'text-amber-500 bg-amber-50 hover:bg-amber-100'
                    : 'text-gray-400 hover:text-gray-600 hover:bg-gray-100'
                )}
              >
                {bookmarked ? (
                  <BookmarkCheck className="w-5 h-5" />
                ) : (
                  <Bookmark className="w-5 h-5" />
                )}
              </button>
              <a
                href={job.source_url}
                target="_blank"
                rel="noopener noreferrer"
                className="p-2 text-gray-400 hover:text-gray-600 hover:bg-gray-100 rounded-lg transition-colors"
              >
                <ExternalLink className="w-5 h-5" />
              </a>
              <button className="p-2 text-gray-400 hover:text-gray-600 hover:bg-gray-100 rounded-lg transition-colors">
                <MoreVertical className="w-5 h-5" />
              </button>
            </div>
          </div>

          {/* Tags and score */}
          <div className="flex items-center gap-3 mt-3">
            <span className={`px-2.5 py-1 text-xs font-medium rounded-full status-${job.status}`}>
              {statusLabels[job.status] ?? job.status}
            </span>
            <span className="px-2.5 py-1 text-xs font-medium rounded-full bg-gray-100 text-gray-600">
              {job.source_platform}
            </span>
            {job.relevance_score && (
              <span
                className={clsx(
                  'px-2.5 py-1 text-xs font-medium rounded-full',
                  job.relevance_score >= 0.8
                    ? 'bg-green-100 text-green-700'
                    : job.relevance_score >= 0.6
                    ? 'bg-yellow-100 text-yellow-700'
                    : 'bg-red-100 text-red-700'
                )}
              >
                {Math.round(job.relevance_score * 100)}% Match
              </span>
            )}
          </div>

          {/* Match reasons */}
          {matchedSkills.length > 0 && (
            <div className="mt-3 flex flex-wrap gap-2">
              {matchedSkills.slice(0, 3).map((reason, i) => (
                <span
                  key={i}
                  className="px-2 py-0.5 text-xs bg-primary-50 text-primary-700 rounded"
                >
                  {reason}
                </span>
              ))}
            </div>
          )}

          {missingSkills.length > 0 && (
            <div className="mt-3 flex flex-wrap gap-2">
              {missingSkills.slice(0, 2).map((skill, i) => (
                <span
                  key={i}
                  className="px-2 py-0.5 text-xs bg-amber-50 text-amber-700 rounded"
                >
                  Needs: {skill}
                </span>
              ))}
            </div>
          )}

          {/* Actions */}
          {canStartAutomation && (
            <div className="mt-4 pt-4 border-t border-gray-100">
              <button
                onClick={onStartAutomation}
                className="inline-flex items-center gap-2 px-4 py-2 bg-gradient-to-r from-primary-500 to-secondary-500 text-white text-sm font-medium rounded-lg hover:opacity-90 transition-opacity"
              >
                <Play className="w-4 h-4" />
                Start Auto-Apply
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
