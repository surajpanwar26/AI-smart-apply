import { useQuery } from '@tanstack/react-query'
import api from '../lib/api'
import { ApplicationLog } from '../types'
import {
  CheckCircle,
  XCircle,
  Clock,
  AlertTriangle,
  Filter,
  ChevronDown,
  ExternalLink,
} from 'lucide-react'
import clsx from 'clsx'
import { useState } from 'react'
import { Link } from 'react-router-dom'

export default function History() {
  const [statusFilter, setStatusFilter] = useState<string>('all')

  const { data: logs, isLoading } = useQuery({
    queryKey: ['applicationLogs', statusFilter],
    queryFn: () =>
      api
        .get('/jobs/logs/', {
          params: { status: statusFilter !== 'all' ? statusFilter : undefined },
        })
        .then((res) => res.data.results),
  })

  const { data: stats } = useQuery({
    queryKey: ['logStats'],
    queryFn: () => api.get('/jobs/logs/stats/').then((res) => res.data),
  })

  const groupedLogs = groupByDate(logs || [])

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Application History</h1>
        <p className="text-gray-500 mt-1">
          Track all your job application activities
        </p>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-4 gap-4">
        <StatCard
          icon={CheckCircle}
          label="Completed"
          value={stats?.completed || 0}
          color="green"
        />
        <StatCard
          icon={AlertTriangle}
          label="Needs Review"
          value={stats?.needs_review || 0}
          color="orange"
        />
        <StatCard
          icon={XCircle}
          label="Failed"
          value={stats?.failed || 0}
          color="red"
        />
        <StatCard
          icon={Clock}
          label="In Progress"
          value={stats?.in_progress || 0}
          color="blue"
        />
      </div>

      {/* Filters */}
      <div className="flex items-center gap-4">
        <div className="relative">
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="appearance-none pl-4 pr-10 py-2 border border-gray-200 rounded-lg bg-white focus:outline-none focus:ring-2 focus:ring-primary-500"
          >
            <option value="all">All Activities</option>
            <option value="completed">Completed</option>
            <option value="pending">Pending Review</option>
            <option value="failed">Failed</option>
          </select>
          <ChevronDown className="absolute right-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400 pointer-events-none" />
        </div>
      </div>

      {/* Timeline */}
      <div className="space-y-8">
        {isLoading ? (
          <div className="animate-pulse space-y-4">
            {[1, 2, 3].map((i) => (
              <div key={i} className="bg-white rounded-xl p-6 h-24" />
            ))}
          </div>
        ) : Object.keys(groupedLogs).length === 0 ? (
          <div className="bg-white rounded-xl p-12 text-center shadow-sm border border-gray-100">
            <Clock className="w-12 h-12 text-gray-300 mx-auto mb-4" />
            <h3 className="text-lg font-medium text-gray-900 mb-2">No activity yet</h3>
            <p className="text-gray-500">
              Start applying to jobs to see your application history here
            </p>
          </div>
        ) : (
          Object.entries(groupedLogs).map(([date, dayLogs]) => (
            <div key={date}>
              <h3 className="text-sm font-medium text-gray-500 mb-4">{date}</h3>
              <div className="space-y-3">
                {dayLogs.map((log: any) => (
                  <LogEntry key={log.id} log={log} />
                ))}
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  )
}

function StatCard({
  icon: Icon,
  label,
  value,
  color,
}: {
  icon: React.ElementType
  label: string
  value: number
  color: 'green' | 'orange' | 'red' | 'blue'
}) {
  const colors = {
    green: 'bg-green-50 text-green-600',
    orange: 'bg-orange-50 text-orange-600',
    red: 'bg-red-50 text-red-600',
    blue: 'bg-blue-50 text-blue-600',
  }

  return (
    <div className="bg-white rounded-xl p-4 shadow-sm border border-gray-100">
      <div className="flex items-center gap-3">
        <div className={`p-2 rounded-lg ${colors[color]}`}>
          <Icon className="w-5 h-5" />
        </div>
        <div>
          <p className="text-2xl font-bold text-gray-900">{value}</p>
          <p className="text-sm text-gray-500">{label}</p>
        </div>
      </div>
    </div>
  )
}

function LogEntry({ log }: { log: any }) {
  const statusIcons = {
    completed: CheckCircle,
    failed: XCircle,
    pending: Clock,
    skipped: AlertTriangle,
  }

  const statusColors = {
    completed: 'text-green-500 bg-green-50',
    failed: 'text-red-500 bg-red-50',
    pending: 'text-orange-500 bg-orange-50',
    skipped: 'text-gray-500 bg-gray-50',
  }

  const Icon = statusIcons[log.status as keyof typeof statusIcons] || Clock
  const colorClass = statusColors[log.status as keyof typeof statusColors] || statusColors.pending

  return (
    <div className="bg-white rounded-xl p-4 shadow-sm border border-gray-100 flex items-center gap-4">
      <div className={`p-2 rounded-lg ${colorClass}`}>
        <Icon className="w-5 h-5" />
      </div>
      
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2">
          <p className="font-medium text-gray-900">{log.step_name}</p>
          {log.confidence_score && (
            <span
              className={clsx(
                'px-2 py-0.5 text-xs rounded-full',
                log.confidence_score >= 0.8
                  ? 'bg-green-100 text-green-700'
                  : log.confidence_score >= 0.6
                  ? 'bg-yellow-100 text-yellow-700'
                  : 'bg-red-100 text-red-700'
              )}
            >
              {Math.round(log.confidence_score * 100)}%
            </span>
          )}
        </div>
        <div className="flex items-center gap-2 mt-1">
          <Link
            to={`/jobs/${log.job?.id}`}
            className="text-sm text-primary-600 hover:text-primary-700"
          >
            {log.job?.title}
          </Link>
          <span className="text-gray-300">•</span>
          <span className="text-sm text-gray-500">{log.job?.company?.name}</span>
        </div>
        {log.error_message && (
          <p className="text-sm text-red-600 mt-1">{log.error_message}</p>
        )}
      </div>
      
      <div className="text-right">
        <p className="text-sm text-gray-500">
          {new Date(log.timestamp).toLocaleTimeString()}
        </p>
        {log.human_intervention_required && (
          <span className="inline-flex items-center gap-1 px-2 py-1 text-xs bg-orange-100 text-orange-700 rounded-full mt-1">
            <AlertTriangle className="w-3 h-3" />
            Review needed
          </span>
        )}
      </div>
    </div>
  )
}

function groupByDate(logs: any[]): Record<string, any[]> {
  const groups: Record<string, any[]> = {}
  
  logs.forEach((log) => {
    const date = new Date(log.timestamp).toLocaleDateString('en-US', {
      weekday: 'long',
      month: 'long',
      day: 'numeric',
    })
    
    if (!groups[date]) {
      groups[date] = []
    }
    groups[date].push(log)
  })
  
  return groups
}
