import React from 'react'
import { cn, getScoreColor, getScoreBgColor } from '../../lib/utils'
import { TrendingUp, TrendingDown, Minus } from 'lucide-react'

interface ScoreDisplayProps {
  score: number
  previousScore?: number
  label?: string
  size?: 'sm' | 'md' | 'lg'
  showChange?: boolean
}

export const ScoreDisplay: React.FC<ScoreDisplayProps> = ({
  score,
  previousScore,
  label,
  size = 'md',
  showChange = true
}) => {
  const change = previousScore !== undefined ? score - previousScore : 0
  
  const sizes = {
    sm: { circle: 'w-16 h-16', text: 'text-lg', label: 'text-xs' },
    md: { circle: 'w-24 h-24', text: 'text-2xl', label: 'text-sm' },
    lg: { circle: 'w-32 h-32', text: 'text-4xl', label: 'text-base' }
  }
  
  const circumference = 2 * Math.PI * 45
  const strokeDashoffset = circumference - (score / 100) * circumference
  
  return (
    <div className="flex flex-col items-center">
      <div className={cn('relative', sizes[size].circle)}>
        <svg className="w-full h-full transform -rotate-90">
          <circle
            cx="50%"
            cy="50%"
            r="45%"
            stroke="currentColor"
            strokeWidth="8"
            fill="none"
            className="text-gray-200 dark:text-gray-700"
          />
          <circle
            cx="50%"
            cy="50%"
            r="45%"
            stroke="currentColor"
            strokeWidth="8"
            fill="none"
            strokeLinecap="round"
            style={{
              strokeDasharray: circumference,
              strokeDashoffset: strokeDashoffset,
              transition: 'stroke-dashoffset 0.5s ease-in-out'
            }}
            className={getScoreColor(score)}
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className={cn('font-bold', sizes[size].text, getScoreColor(score))}>
            {score}
          </span>
        </div>
      </div>
      
      {label && (
        <span className={cn('mt-2 font-medium text-gray-600 dark:text-gray-400', sizes[size].label)}>
          {label}
        </span>
      )}
      
      {showChange && previousScore !== undefined && (
        <div className={cn(
          'flex items-center gap-1 mt-1',
          change > 0 ? 'text-green-600' : change < 0 ? 'text-red-600' : 'text-gray-500'
        )}>
          {change > 0 ? <TrendingUp className="w-4 h-4" /> : 
           change < 0 ? <TrendingDown className="w-4 h-4" /> : 
           <Minus className="w-4 h-4" />}
          <span className="text-sm font-medium">
            {change > 0 ? '+' : ''}{change}
          </span>
        </div>
      )}
    </div>
  )
}

interface ProgressBarProps {
  value: number
  max?: number
  label?: string
  showValue?: boolean
  size?: 'sm' | 'md' | 'lg'
  animated?: boolean
  color?: string
}

export const ProgressBar: React.FC<ProgressBarProps> = ({
  value,
  max = 100,
  label,
  showValue = true,
  size = 'md',
  animated = true,
  color = 'indigo'
}) => {
  const percentage = Math.min((value / max) * 100, 100)
  
  const heights = {
    sm: 'h-1.5',
    md: 'h-2.5',
    lg: 'h-4'
  }
  
  return (
    <div className="w-full">
      {(label || showValue) && (
        <div className="flex justify-between items-center mb-1">
          {label && (
            <span className="text-sm font-medium text-gray-700 dark:text-gray-300">
              {label}
            </span>
          )}
          {showValue && (
            <span className={cn('text-sm font-semibold', getScoreColor(percentage))}>
              {Math.round(percentage)}%
            </span>
          )}
        </div>
      )}
      <div className={cn(
        'w-full bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden',
        heights[size]
      )}>
        <div
          className={cn(
            'h-full rounded-full transition-all duration-500 ease-out',
            getScoreBgColor(percentage),
            animated && 'animate-pulse'
          )}
          style={{ width: `${percentage}%` }}
        />
      </div>
    </div>
  )
}

interface StatCardProps {
  title: string
  value: string | number
  change?: number
  changeLabel?: string
  icon?: React.ReactNode
  trend?: 'up' | 'down' | 'neutral'
}

export const StatCard: React.FC<StatCardProps> = ({
  title,
  value,
  change,
  changeLabel,
  icon,
  trend
}) => {
  const getTrendColor = () => {
    if (trend === 'up') return 'text-green-600 bg-green-100 dark:bg-green-900/30'
    if (trend === 'down') return 'text-red-600 bg-red-100 dark:bg-red-900/30'
    return 'text-gray-600 bg-gray-100 dark:bg-gray-800'
  }
  
  return (
    <div className="bg-white dark:bg-gray-800 rounded-xl p-5 shadow-sm border border-gray-100 dark:border-gray-700">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm font-medium text-gray-500 dark:text-gray-400">{title}</p>
          <p className="mt-2 text-3xl font-bold text-gray-900 dark:text-white">{value}</p>
        </div>
        {icon && (
          <div className="p-3 bg-indigo-100 dark:bg-indigo-900/30 rounded-xl">
            {icon}
          </div>
        )}
      </div>
      
      {(change !== undefined || changeLabel) && (
        <div className="mt-4 flex items-center gap-2">
          {change !== undefined && (
            <span className={cn(
              'inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium',
              getTrendColor()
            )}>
              {trend === 'up' && <TrendingUp className="w-3 h-3" />}
              {trend === 'down' && <TrendingDown className="w-3 h-3" />}
              {change > 0 ? '+' : ''}{change}%
            </span>
          )}
          {changeLabel && (
            <span className="text-xs text-gray-500 dark:text-gray-400">{changeLabel}</span>
          )}
        </div>
      )}
    </div>
  )
}
