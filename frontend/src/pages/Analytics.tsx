import React, { useState } from 'react'
import { motion } from 'framer-motion'
import {
  BarChart3, TrendingUp, Briefcase, CheckCircle, 
  Target, Calendar, Award, Clock, ArrowUpRight, ArrowDownRight
} from 'lucide-react'
import { useQuery } from '@tanstack/react-query'
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  ArcElement,
  Title,
  Tooltip,
  Legend,
  Filler
} from 'chart.js'
import { Line, Bar, Doughnut } from 'react-chartjs-2'

import { Card, CardHeader, CardTitle, CardContent, Badge, StatCard, ProgressBar } from '../components/ui'
import api from '../lib/api'
import { cn, formatDate } from '../lib/utils'

// Register ChartJS components
ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  ArcElement,
  Title,
  Tooltip,
  Legend,
  Filler
)

const Analytics: React.FC = () => {
  const [dateRange, setDateRange] = useState<'week' | 'month' | 'year'>('month')
  
  // Fetch dashboard analytics
  const { data: dashboardStats } = useQuery({
    queryKey: ['analytics', 'dashboard'],
    queryFn: async () => {
      const res = await api.get('/api/analytics/dashboard/')
      return res.data
    }
  })
  
  // Fetch timeline data
  const { data: timelineData } = useQuery({
    queryKey: ['analytics', 'timeline', dateRange],
    queryFn: async () => {
      const days = dateRange === 'week' ? 7 : dateRange === 'month' ? 30 : 365
      const res = await api.get(`/api/analytics/timeline/?days=${days}`)
      return res.data
    }
  })
  
  // Fetch skills analysis
  const { data: skillsData } = useQuery({
    queryKey: ['analytics', 'skills'],
    queryFn: async () => {
      const res = await api.get('/api/analytics/skills/')
      return res.data
    }
  })
  
  // Fetch ATS score trends
  const { data: atsTrends } = useQuery({
    queryKey: ['analytics', 'ats-trends'],
    queryFn: async () => {
      const res = await api.get('/api/analytics/ats-trends/')
      return res.data
    }
  })
  
  // Chart configurations
  const applicationChartData = {
    labels: timelineData?.labels || [],
    datasets: [
      {
        label: 'Applications',
        data: timelineData?.applications || [],
        borderColor: 'rgb(99, 102, 241)',
        backgroundColor: 'rgba(99, 102, 241, 0.1)',
        fill: true,
        tension: 0.4
      },
      {
        label: 'Responses',
        data: timelineData?.responses || [],
        borderColor: 'rgb(34, 197, 94)',
        backgroundColor: 'rgba(34, 197, 94, 0.1)',
        fill: true,
        tension: 0.4
      }
    ]
  }
  
  const statusChartData = {
    labels: ['Saved', 'Applied', 'Interviewing', 'Offer', 'Rejected'],
    datasets: [
      {
        data: [
          dashboardStats?.status_breakdown?.saved || 0,
          dashboardStats?.status_breakdown?.applied || 0,
          dashboardStats?.status_breakdown?.interviewing || 0,
          dashboardStats?.status_breakdown?.offer || 0,
          dashboardStats?.status_breakdown?.rejected || 0
        ],
        backgroundColor: [
          'rgb(107, 114, 128)',
          'rgb(59, 130, 246)',
          'rgb(245, 158, 11)',
          'rgb(34, 197, 94)',
          'rgb(239, 68, 68)'
        ],
        borderWidth: 0
      }
    ]
  }
  
  const atsChartData = {
    labels: atsTrends?.labels || [],
    datasets: [
      {
        label: 'Average ATS Score',
        data: atsTrends?.scores || [],
        borderColor: 'rgb(168, 85, 247)',
        backgroundColor: 'rgba(168, 85, 247, 0.5)',
        borderWidth: 2
      }
    ]
  }
  
  const chartOptions = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        display: false
      }
    },
    scales: {
      y: {
        beginAtZero: true,
        grid: {
          color: 'rgba(0, 0, 0, 0.05)'
        }
      },
      x: {
        grid: {
          display: false
        }
      }
    }
  }
  
  const stats = [
    {
      title: 'Total Applications',
      value: dashboardStats?.total_applications || 0,
      icon: Briefcase,
      trend: dashboardStats?.trends?.applications,
      color: 'bg-blue-500'
    },
    {
      title: 'Response Rate',
      value: `${dashboardStats?.response_rate || 0}%`,
      icon: TrendingUp,
      trend: dashboardStats?.trends?.response_rate,
      color: 'bg-green-500'
    },
    {
      title: 'Interviews',
      value: dashboardStats?.interviews || 0,
      icon: Calendar,
      trend: dashboardStats?.trends?.interviews,
      color: 'bg-yellow-500'
    },
    {
      title: 'Avg ATS Score',
      value: dashboardStats?.avg_ats_score || 0,
      icon: Target,
      trend: dashboardStats?.trends?.ats_score,
      color: 'bg-purple-500'
    }
  ]
  
  return (
    <div className="max-w-7xl mx-auto p-6 space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-gray-900 dark:text-white">
            Analytics Dashboard
          </h1>
          <p className="text-gray-500 dark:text-gray-400 mt-1">
            Track your job search progress and insights
          </p>
        </div>
        
        <div className="flex gap-2">
          {(['week', 'month', 'year'] as const).map((range) => (
            <button
              key={range}
              onClick={() => setDateRange(range)}
              className={cn(
                'px-4 py-2 rounded-lg text-sm font-medium transition-colors',
                dateRange === range
                  ? 'bg-indigo-100 text-indigo-700 dark:bg-indigo-900/30 dark:text-indigo-400'
                  : 'text-gray-500 hover:bg-gray-100 dark:hover:bg-gray-800'
              )}
            >
              {range.charAt(0).toUpperCase() + range.slice(1)}
            </button>
          ))}
        </div>
      </div>
      
      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {stats.map((stat) => {
          const Icon = stat.icon
          const isPositive = stat.trend && stat.trend > 0
          
          return (
            <Card key={stat.title}>
              <CardContent className="p-6">
                <div className="flex items-center justify-between">
                  <div className={cn('p-2 rounded-lg', stat.color, 'bg-opacity-10')}>
                    <Icon className={cn('w-6 h-6', stat.color.replace('bg-', 'text-'))} />
                  </div>
                  {stat.trend !== undefined && (
                    <div className={cn(
                      'flex items-center gap-1 text-sm font-medium',
                      isPositive ? 'text-green-600' : 'text-red-600'
                    )}>
                      {isPositive ? (
                        <ArrowUpRight className="w-4 h-4" />
                      ) : (
                        <ArrowDownRight className="w-4 h-4" />
                      )}
                      {Math.abs(stat.trend)}%
                    </div>
                  )}
                </div>
                <div className="mt-4">
                  <p className="text-2xl font-bold text-gray-900 dark:text-white">
                    {stat.value}
                  </p>
                  <p className="text-sm text-gray-500 dark:text-gray-400">
                    {stat.title}
                  </p>
                </div>
              </CardContent>
            </Card>
          )
        })}
      </div>
      
      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Application Timeline */}
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>Application Activity</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="h-64">
              <Line data={applicationChartData} options={chartOptions} />
            </div>
          </CardContent>
        </Card>
        
        {/* Status Breakdown */}
        <Card>
          <CardHeader>
            <CardTitle>Status Breakdown</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="h-64 flex items-center justify-center">
              <Doughnut 
                data={statusChartData} 
                options={{ 
                  ...chartOptions, 
                  cutout: '60%',
                  plugins: { legend: { display: true, position: 'bottom' } }
                }} 
              />
            </div>
          </CardContent>
        </Card>
      </div>
      
      {/* Skills & ATS Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Top Skills */}
        <Card>
          <CardHeader>
            <CardTitle>Top Skills in Demand</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              {(skillsData?.top_skills || []).slice(0, 8).map((skill: any, index: number) => (
                <div key={skill.name} className="space-y-1">
                  <div className="flex justify-between text-sm">
                    <span className="font-medium text-gray-700 dark:text-gray-300">
                      {skill.name}
                    </span>
                    <span className="text-gray-500">{skill.count} jobs</span>
                  </div>
                  <ProgressBar 
                    value={skill.percentage} 
                    color={index < 3 ? 'green' : 'indigo'}
                  />
                </div>
              ))}
              
              {(!skillsData?.top_skills || skillsData.top_skills.length === 0) && (
                <p className="text-center text-gray-500 py-8">
                  Not enough data yet. Apply to more jobs to see skill insights.
                </p>
              )}
            </div>
          </CardContent>
        </Card>
        
        {/* ATS Score Trends */}
        <Card>
          <CardHeader>
            <CardTitle>ATS Score Improvement</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="h-64">
              <Bar data={atsChartData} options={chartOptions} />
            </div>
            
            {dashboardStats?.avg_ats_score && (
              <div className="mt-4 p-4 bg-purple-50 dark:bg-purple-900/20 rounded-lg">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-purple-600 dark:text-purple-400 font-medium">
                      Current Average Score
                    </p>
                    <p className="text-2xl font-bold text-purple-700 dark:text-purple-300">
                      {dashboardStats.avg_ats_score}%
                    </p>
                  </div>
                  <Target className="w-10 h-10 text-purple-400" />
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
      
      {/* Recent Activity */}
      <Card>
        <CardHeader>
          <CardTitle>Recent Activity</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            {(dashboardStats?.recent_activity || []).slice(0, 10).map((activity: any, index: number) => (
              <div 
                key={index}
                className="flex items-center gap-4 p-3 bg-gray-50 dark:bg-gray-900 rounded-lg"
              >
                <div className={cn(
                  'p-2 rounded-full',
                  activity.type === 'application' ? 'bg-blue-100 text-blue-600' :
                  activity.type === 'interview' ? 'bg-yellow-100 text-yellow-600' :
                  activity.type === 'offer' ? 'bg-green-100 text-green-600' :
                  'bg-gray-100 text-gray-600'
                )}>
                  {activity.type === 'application' ? <Briefcase className="w-4 h-4" /> :
                   activity.type === 'interview' ? <Calendar className="w-4 h-4" /> :
                   activity.type === 'offer' ? <Award className="w-4 h-4" /> :
                   <Clock className="w-4 h-4" />}
                </div>
                <div className="flex-1">
                  <p className="font-medium text-gray-900 dark:text-white">
                    {activity.title}
                  </p>
                  <p className="text-sm text-gray-500 dark:text-gray-400">
                    {activity.description}
                  </p>
                </div>
                <span className="text-xs text-gray-400">
                  {formatDate(activity.date)}
                </span>
              </div>
            ))}
            
            {(!dashboardStats?.recent_activity || dashboardStats.recent_activity.length === 0) && (
              <p className="text-center text-gray-500 py-8">
                No recent activity. Start applying to jobs to see your progress!
              </p>
            )}
          </div>
        </CardContent>
      </Card>
    </div>
  )
}

export default Analytics
