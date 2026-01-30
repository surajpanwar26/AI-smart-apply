import React, { useState, useCallback } from 'react'
import { motion, AnimatePresence, Reorder } from 'framer-motion'
import { 
  Briefcase, MapPin, DollarSign, Clock, ExternalLink, 
  MoreVertical, Edit2, Trash2, Eye, CheckCircle,
  XCircle, AlertCircle, Plus, Search, Filter, GripVertical
} from 'lucide-react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import toast from 'react-hot-toast'

import { Button, Card, CardHeader, CardTitle, CardContent, Input, Badge, StatusBadge } from '../components/ui'
import api from '../lib/api'
import { cn, formatRelativeDate } from '../lib/utils'

interface Job {
  id: number
  title: string
  company_name: string
  location: string
  salary_min?: number
  salary_max?: number
  job_type: string
  status: string
  applied_at?: string
  created_at: string
  job_url?: string
  ats_score?: number
  notes?: string
}

interface Column {
  id: string
  title: string
  color: string
  icon: React.ElementType
  jobs: Job[]
}

const statusColumns: { id: string; title: string; color: string; icon: React.ElementType }[] = [
  { id: 'saved', title: 'Saved', color: 'bg-gray-100 dark:bg-gray-800', icon: Briefcase },
  { id: 'applied', title: 'Applied', color: 'bg-blue-50 dark:bg-blue-900/20', icon: CheckCircle },
  { id: 'interviewing', title: 'Interviewing', color: 'bg-yellow-50 dark:bg-yellow-900/20', icon: Clock },
  { id: 'offer', title: 'Offer', color: 'bg-green-50 dark:bg-green-900/20', icon: CheckCircle },
  { id: 'rejected', title: 'Rejected', color: 'bg-red-50 dark:bg-red-900/20', icon: XCircle }
]

const JobCard: React.FC<{ job: Job; onStatusChange: (id: number, status: string) => void; onDelete: (id: number) => void }> = ({ 
  job, 
  onStatusChange,
  onDelete 
}) => {
  const [showMenu, setShowMenu] = useState(false)
  
  return (
    <motion.div
      layout
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, scale: 0.95 }}
      className="bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 p-4 shadow-sm hover:shadow-md transition-shadow cursor-grab active:cursor-grabbing"
    >
      <div className="flex items-start justify-between">
        <div className="flex-1 min-w-0">
          <h4 className="font-medium text-gray-900 dark:text-white truncate">
            {job.title}
          </h4>
          <p className="text-sm text-gray-500 dark:text-gray-400 truncate">
            {job.company_name}
          </p>
        </div>
        
        <div className="relative">
          <button
            onClick={(e) => {
              e.stopPropagation()
              setShowMenu(!showMenu)
            }}
            className="p-1 rounded hover:bg-gray-100 dark:hover:bg-gray-700"
          >
            <MoreVertical className="w-4 h-4 text-gray-400" />
          </button>
          
          <AnimatePresence>
            {showMenu && (
              <motion.div
                initial={{ opacity: 0, scale: 0.95 }}
                animate={{ opacity: 1, scale: 1 }}
                exit={{ opacity: 0, scale: 0.95 }}
                className="absolute right-0 top-full mt-1 w-40 bg-white dark:bg-gray-800 rounded-lg shadow-lg border border-gray-200 dark:border-gray-700 py-1 z-10"
              >
                {job.job_url && (
                  <a
                    href={job.job_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="flex items-center gap-2 px-3 py-2 text-sm hover:bg-gray-100 dark:hover:bg-gray-700"
                  >
                    <ExternalLink className="w-4 h-4" />
                    View Job
                  </a>
                )}
                <button
                  onClick={(e) => {
                    e.stopPropagation()
                    // Open edit modal
                    setShowMenu(false)
                  }}
                  className="flex items-center gap-2 px-3 py-2 text-sm hover:bg-gray-100 dark:hover:bg-gray-700 w-full text-left"
                >
                  <Edit2 className="w-4 h-4" />
                  Edit
                </button>
                <button
                  onClick={(e) => {
                    e.stopPropagation()
                    onDelete(job.id)
                    setShowMenu(false)
                  }}
                  className="flex items-center gap-2 px-3 py-2 text-sm text-red-600 hover:bg-red-50 dark:hover:bg-red-900/20 w-full text-left"
                >
                  <Trash2 className="w-4 h-4" />
                  Delete
                </button>
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      </div>
      
      <div className="mt-3 flex flex-wrap gap-2">
        {job.location && (
          <span className="inline-flex items-center gap-1 text-xs text-gray-500 dark:text-gray-400">
            <MapPin className="w-3 h-3" />
            {job.location}
          </span>
        )}
        {(job.salary_min || job.salary_max) && (
          <span className="inline-flex items-center gap-1 text-xs text-gray-500 dark:text-gray-400">
            <DollarSign className="w-3 h-3" />
            {job.salary_min && job.salary_max 
              ? `${job.salary_min / 1000}k - ${job.salary_max / 1000}k`
              : job.salary_min || job.salary_max
            }
          </span>
        )}
      </div>
      
      <div className="mt-3 flex items-center justify-between">
        {job.ats_score !== undefined && (
          <Badge variant={job.ats_score >= 70 ? 'success' : job.ats_score >= 50 ? 'warning' : 'error'}>
            ATS: {job.ats_score}%
          </Badge>
        )}
        
        <span className="text-xs text-gray-400">
          {formatRelativeDate(job.created_at)}
        </span>
      </div>
      
      {/* Quick status buttons */}
      <div className="mt-3 pt-3 border-t border-gray-100 dark:border-gray-700 flex flex-wrap gap-1">
        {statusColumns.map((col) => (
          col.id !== job.status && (
            <button
              key={col.id}
              onClick={(e) => {
                e.stopPropagation()
                onStatusChange(job.id, col.id)
              }}
              className={cn(
                'px-2 py-1 text-xs rounded transition-colors',
                'hover:bg-gray-100 dark:hover:bg-gray-700',
                'text-gray-500 dark:text-gray-400'
              )}
            >
              Move to {col.title}
            </button>
          )
        ))}
      </div>
    </motion.div>
  )
}

const JobTracker: React.FC = () => {
  const queryClient = useQueryClient()
  const [searchQuery, setSearchQuery] = useState('')
  const [showFilters, setShowFilters] = useState(false)
  
  // Fetch all jobs
  const { data: jobs = [], isLoading } = useQuery({
    queryKey: ['jobs'],
    queryFn: async () => {
      const res = await api.get('/api/jobs/?limit=100')
      return res.data.results || []
    }
  })
  
  // Update job status mutation
  const updateStatusMutation = useMutation({
    mutationFn: async ({ id, status }: { id: number; status: string }) => {
      const res = await api.patch(`/api/jobs/${id}/`, { status })
      return res.data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['jobs'] })
      toast.success('Job status updated!')
    },
    onError: () => {
      toast.error('Failed to update status')
    }
  })
  
  // Delete job mutation
  const deleteJobMutation = useMutation({
    mutationFn: async (id: number) => {
      await api.delete(`/api/jobs/${id}/`)
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['jobs'] })
      toast.success('Job deleted!')
    },
    onError: () => {
      toast.error('Failed to delete job')
    }
  })
  
  // Filter jobs by status
  const getJobsByStatus = useCallback((status: string) => {
    return jobs.filter((job: Job) => {
      const matchesStatus = job.status === status
      const matchesSearch = !searchQuery || 
        job.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
        job.company_name.toLowerCase().includes(searchQuery.toLowerCase())
      return matchesStatus && matchesSearch
    })
  }, [jobs, searchQuery])
  
  const handleStatusChange = (jobId: number, newStatus: string) => {
    updateStatusMutation.mutate({ id: jobId, status: newStatus })
  }
  
  const handleDelete = (jobId: number) => {
    if (confirm('Are you sure you want to delete this job?')) {
      deleteJobMutation.mutate(jobId)
    }
  }
  
  // Stats
  const stats = {
    total: jobs.length,
    applied: jobs.filter((j: Job) => j.status === 'applied').length,
    interviewing: jobs.filter((j: Job) => j.status === 'interviewing').length,
    offers: jobs.filter((j: Job) => j.status === 'offer').length
  }
  
  return (
    <div className="max-w-full mx-auto p-6 space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-gray-900 dark:text-white">
            Job Tracker
          </h1>
          <p className="text-gray-500 dark:text-gray-400 mt-1">
            Track your applications with a visual Kanban board
          </p>
        </div>
        
        <Button leftIcon={<Plus className="w-4 h-4" />}>
          Add Job
        </Button>
      </div>
      
      {/* Stats */}
      <div className="grid grid-cols-4 gap-4">
        {[
          { label: 'Total Jobs', value: stats.total, color: 'text-gray-900' },
          { label: 'Applied', value: stats.applied, color: 'text-blue-600' },
          { label: 'Interviewing', value: stats.interviewing, color: 'text-yellow-600' },
          { label: 'Offers', value: stats.offers, color: 'text-green-600' }
        ].map((stat) => (
          <Card key={stat.label}>
            <CardContent className="p-4">
              <p className="text-sm text-gray-500 dark:text-gray-400">{stat.label}</p>
              <p className={cn('text-2xl font-bold', stat.color)}>{stat.value}</p>
            </CardContent>
          </Card>
        ))}
      </div>
      
      {/* Search & Filters */}
      <div className="flex gap-4">
        <div className="flex-1">
          <Input
            placeholder="Search jobs..."
            leftIcon={<Search className="w-4 h-4" />}
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
          />
        </div>
        <Button
          variant="outline"
          onClick={() => setShowFilters(!showFilters)}
          leftIcon={<Filter className="w-4 h-4" />}
        >
          Filters
        </Button>
      </div>
      
      {/* Kanban Board */}
      <div className="overflow-x-auto pb-4">
        <div className="flex gap-4 min-w-max">
          {statusColumns.map((column) => {
            const columnJobs = getJobsByStatus(column.id)
            const Icon = column.icon
            
            return (
              <div
                key={column.id}
                className={cn(
                  'w-80 rounded-xl p-4 min-h-[600px]',
                  column.color
                )}
              >
                {/* Column Header */}
                <div className="flex items-center justify-between mb-4">
                  <div className="flex items-center gap-2">
                    <Icon className="w-5 h-5 text-gray-600 dark:text-gray-400" />
                    <h3 className="font-semibold text-gray-900 dark:text-white">
                      {column.title}
                    </h3>
                    <span className="bg-gray-200 dark:bg-gray-700 text-gray-600 dark:text-gray-400 text-xs font-medium px-2 py-0.5 rounded-full">
                      {columnJobs.length}
                    </span>
                  </div>
                </div>
                
                {/* Jobs List */}
                <div className="space-y-3">
                  <AnimatePresence mode="popLayout">
                    {columnJobs.map((job: Job) => (
                      <JobCard
                        key={job.id}
                        job={job}
                        onStatusChange={handleStatusChange}
                        onDelete={handleDelete}
                      />
                    ))}
                  </AnimatePresence>
                  
                  {columnJobs.length === 0 && (
                    <div className="text-center py-8 text-gray-400 dark:text-gray-500">
                      <Briefcase className="w-8 h-8 mx-auto mb-2 opacity-50" />
                      <p className="text-sm">No jobs here</p>
                    </div>
                  )}
                </div>
              </div>
            )
          })}
        </div>
      </div>
    </div>
  )
}

export default JobTracker
