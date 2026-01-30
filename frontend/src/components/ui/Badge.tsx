import React from 'react'
import { cn } from '../../lib/utils'
import { motion } from 'framer-motion'

interface BadgeProps {
  children: React.ReactNode
  variant?: 'default' | 'success' | 'warning' | 'danger' | 'info' | 'error'
  size?: 'sm' | 'md'
  className?: string
}

export const Badge: React.FC<BadgeProps> = ({
  children,
  variant = 'default',
  size = 'md',
  className
}) => {
  const variants = {
    default: 'bg-gray-100 text-gray-700 dark:bg-gray-800 dark:text-gray-300',
    success: 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400',
    warning: 'bg-yellow-100 text-yellow-700 dark:bg-yellow-900/30 dark:text-yellow-400',
    danger: 'bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-400',
    error: 'bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-400',
    info: 'bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-400'
  }
  
  const sizes = {
    sm: 'px-2 py-0.5 text-xs',
    md: 'px-2.5 py-1 text-sm'
  }
  
  return (
    <span className={cn(
      'inline-flex items-center font-medium rounded-full',
      variants[variant],
      sizes[size],
      className
    )}>
      {children}
    </span>
  )
}

interface StatusBadgeProps {
  status: string
  animated?: boolean
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({ status, animated = false }) => {
  const getVariant = (): BadgeProps['variant'] => {
    switch (status.toLowerCase()) {
      case 'pending':
      case 'submitted':
        return 'warning'
      case 'in_review':
      case 'screening':
        return 'info'
      case 'interview':
      case 'interviewing':
        return 'info'
      case 'offer':
        return 'success'
      case 'rejected':
        return 'danger'
      case 'withdrawn':
        return 'default'
      default:
        return 'default'
    }
  }
  
  const formatStatus = (s: string): string => {
    return s.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase())
  }
  
  const badge = (
    <Badge variant={getVariant()}>
      {formatStatus(status)}
    </Badge>
  )
  
  if (animated) {
    return (
      <motion.div
        initial={{ scale: 0.8, opacity: 0 }}
        animate={{ scale: 1, opacity: 1 }}
        transition={{ type: 'spring', stiffness: 500, damping: 30 }}
      >
        {badge}
      </motion.div>
    )
  }
  
  return badge
}

interface TagProps {
  children: React.ReactNode
  onRemove?: () => void
  color?: string
}

export const Tag: React.FC<TagProps> = ({ children, onRemove, color }) => {
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1 px-2 py-1 text-xs font-medium rounded-md',
        color || 'bg-indigo-100 text-indigo-700 dark:bg-indigo-900/30 dark:text-indigo-400'
      )}
    >
      {children}
      {onRemove && (
        <button
          onClick={onRemove}
          className="ml-1 hover:bg-black/10 rounded-full p-0.5"
        >
          <svg className="w-3 h-3" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M18 6L6 18M6 6l12 12" />
          </svg>
        </button>
      )}
    </span>
  )
}

interface SkillTagsProps {
  skills: string[]
  maxDisplay?: number
  matched?: string[]
  missing?: string[]
}

export const SkillTags: React.FC<SkillTagsProps> = ({
  skills,
  maxDisplay = 10,
  matched = [],
  missing = []
}) => {
  const displaySkills = skills.slice(0, maxDisplay)
  const remaining = skills.length - maxDisplay
  
  const getTagColor = (skill: string): string => {
    const skillLower = skill.toLowerCase()
    if (matched.map(s => s.toLowerCase()).includes(skillLower)) {
      return 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400'
    }
    if (missing.map(s => s.toLowerCase()).includes(skillLower)) {
      return 'bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-400'
    }
    return 'bg-gray-100 text-gray-700 dark:bg-gray-800 dark:text-gray-300'
  }
  
  return (
    <div className="flex flex-wrap gap-2">
      {displaySkills.map((skill, index) => (
        <Tag key={index} color={getTagColor(skill)}>
          {skill}
        </Tag>
      ))}
      {remaining > 0 && (
        <span className="inline-flex items-center px-2 py-1 text-xs font-medium text-gray-500 dark:text-gray-400">
          +{remaining} more
        </span>
      )}
    </div>
  )
}
