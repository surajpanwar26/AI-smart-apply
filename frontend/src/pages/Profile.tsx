import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import api from '../lib/api'
import { useAuthStore } from '../stores/authStore'
import {
  User,
  Mail,
  Phone,
  MapPin,
  Linkedin,
  Github,
  Globe,
  Plus,
  Pencil,
  Trash2,
  Briefcase,
  GraduationCap,
  Award,
  Code,
} from 'lucide-react'
import { useState } from 'react'
import toast from 'react-hot-toast'

export default function Profile() {
  const queryClient = useQueryClient()
  const { user } = useAuthStore()

  const { data: profile, isLoading } = useQuery({
    queryKey: ['profile'],
    queryFn: () => api.get('/users/profile/').then((res) => res.data),
  })

  const { data: experiences } = useQuery({
    queryKey: ['experiences'],
    queryFn: () => api.get('/users/experience/').then((res) => res.data.results),
  })

  const { data: education } = useQuery({
    queryKey: ['education'],
    queryFn: () => api.get('/users/education/').then((res) => res.data.results),
  })

  const { data: skills } = useQuery({
    queryKey: ['skills'],
    queryFn: () => api.get('/users/skills/').then((res) => res.data.results),
  })

  const updateProfileMutation = useMutation({
    mutationFn: (data: any) => api.patch('/users/profile/', data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['profile'] })
      toast.success('Profile updated!')
    },
    onError: () => {
      toast.error('Failed to update profile')
    },
  })

  if (isLoading) {
    return (
      <div className="animate-pulse space-y-6">
        <div className="bg-white rounded-xl p-6 h-48" />
        <div className="bg-white rounded-xl p-6 h-64" />
      </div>
    )
  }

  return (
    <div className="max-w-4xl space-y-6 animate-fade-in">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Profile</h1>
        <p className="text-gray-500 mt-1">
          Manage your profile information for auto-filling applications
        </p>
      </div>

      {/* Basic info */}
      <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
        <div className="flex items-start justify-between mb-6">
          <h2 className="text-lg font-semibold text-gray-900">Basic Information</h2>
          <button className="text-sm text-primary-600 hover:text-primary-700 flex items-center gap-1">
            <Pencil className="w-4 h-4" />
            Edit
          </button>
        </div>

        <div className="flex items-start gap-6">
          {/* Avatar */}
          <div className="w-24 h-24 rounded-xl bg-gradient-to-br from-primary-500 to-secondary-500 flex items-center justify-center text-white text-3xl font-bold">
            {profile?.first_name?.[0] || user?.email?.[0]?.toUpperCase() || 'U'}
          </div>

          {/* Info grid */}
          <div className="flex-1 grid grid-cols-2 gap-4">
            <InfoItem
              icon={User}
              label="Full Name"
              value={`${profile?.first_name || ''} ${profile?.last_name || ''}`.trim() || 'Not set'}
            />
            <InfoItem
              icon={Mail}
              label="Email"
              value={profile?.email || 'Not set'}
            />
            <InfoItem
              icon={Phone}
              label="Phone"
              value={profile?.phone || 'Not set'}
            />
            <InfoItem
              icon={MapPin}
              label="Location"
              value={profile?.location || 'Not set'}
            />
            <InfoItem
              icon={Linkedin}
              label="LinkedIn"
              value={profile?.linkedin_url || 'Not set'}
              isLink
            />
            <InfoItem
              icon={Github}
              label="GitHub"
              value={profile?.github_url || 'Not set'}
              isLink
            />
          </div>
        </div>

        {/* Summary */}
        <div className="mt-6 pt-6 border-t border-gray-100">
          <label className="block text-sm font-medium text-gray-700 mb-2">
            Professional Summary
          </label>
          <p className="text-gray-600">
            {profile?.professional_summary || 'No summary added yet. Add a summary to help generate personalized cover letters.'}
          </p>
        </div>
      </div>

      {/* Work Experience */}
      <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
        <div className="flex items-center justify-between mb-6">
          <h2 className="text-lg font-semibold text-gray-900 flex items-center gap-2">
            <Briefcase className="w-5 h-5 text-primary-600" />
            Work Experience
          </h2>
          <button className="text-sm text-primary-600 hover:text-primary-700 flex items-center gap-1">
            <Plus className="w-4 h-4" />
            Add Experience
          </button>
        </div>

        <div className="space-y-6">
          {experiences?.length ? (
            experiences.map((exp: any) => (
              <ExperienceCard key={exp.id} experience={exp} />
            ))
          ) : (
            <EmptyState
              icon={Briefcase}
              message="No work experience added yet"
              action="Add Experience"
            />
          )}
        </div>
      </div>

      {/* Education */}
      <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
        <div className="flex items-center justify-between mb-6">
          <h2 className="text-lg font-semibold text-gray-900 flex items-center gap-2">
            <GraduationCap className="w-5 h-5 text-primary-600" />
            Education
          </h2>
          <button className="text-sm text-primary-600 hover:text-primary-700 flex items-center gap-1">
            <Plus className="w-4 h-4" />
            Add Education
          </button>
        </div>

        <div className="space-y-6">
          {education?.length ? (
            education.map((edu: any) => (
              <EducationCard key={edu.id} education={edu} />
            ))
          ) : (
            <EmptyState
              icon={GraduationCap}
              message="No education added yet"
              action="Add Education"
            />
          )}
        </div>
      </div>

      {/* Skills */}
      <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
        <div className="flex items-center justify-between mb-6">
          <h2 className="text-lg font-semibold text-gray-900 flex items-center gap-2">
            <Code className="w-5 h-5 text-primary-600" />
            Skills
          </h2>
          <button className="text-sm text-primary-600 hover:text-primary-700 flex items-center gap-1">
            <Plus className="w-4 h-4" />
            Add Skill
          </button>
        </div>

        {skills?.length ? (
          <div className="flex flex-wrap gap-2">
            {skills.map((skill: any) => (
              <SkillBadge key={skill.id} skill={skill} />
            ))}
          </div>
        ) : (
          <EmptyState
            icon={Code}
            message="No skills added yet"
            action="Add Skills"
          />
        )}
      </div>
    </div>
  )
}

function InfoItem({
  icon: Icon,
  label,
  value,
  isLink,
}: {
  icon: React.ElementType
  label: string
  value: string
  isLink?: boolean
}) {
  return (
    <div className="flex items-center gap-3">
      <div className="p-2 bg-gray-100 rounded-lg">
        <Icon className="w-4 h-4 text-gray-500" />
      </div>
      <div>
        <p className="text-xs text-gray-500">{label}</p>
        {isLink && value !== 'Not set' ? (
          <a
            href={value}
            target="_blank"
            rel="noopener noreferrer"
            className="text-sm text-primary-600 hover:text-primary-700"
          >
            {value}
          </a>
        ) : (
          <p className="text-sm text-gray-900">{value}</p>
        )}
      </div>
    </div>
  )
}

function ExperienceCard({ experience }: { experience: any }) {
  return (
    <div className="flex gap-4 p-4 bg-gray-50 rounded-lg">
      <div className="w-12 h-12 rounded-lg bg-white border border-gray-200 flex items-center justify-center">
        <Briefcase className="w-5 h-5 text-gray-400" />
      </div>
      <div className="flex-1">
        <div className="flex items-start justify-between">
          <div>
            <h3 className="font-medium text-gray-900">{experience.title}</h3>
            <p className="text-sm text-gray-600">{experience.company}</p>
          </div>
          <div className="flex gap-2">
            <button className="p-1.5 text-gray-400 hover:text-gray-600 rounded">
              <Pencil className="w-4 h-4" />
            </button>
            <button className="p-1.5 text-gray-400 hover:text-red-600 rounded">
              <Trash2 className="w-4 h-4" />
            </button>
          </div>
        </div>
        <p className="text-sm text-gray-500 mt-1">
          {experience.start_date} - {experience.is_current ? 'Present' : experience.end_date}
        </p>
        {experience.description && (
          <p className="text-sm text-gray-600 mt-2">{experience.description}</p>
        )}
      </div>
    </div>
  )
}

function EducationCard({ education }: { education: any }) {
  return (
    <div className="flex gap-4 p-4 bg-gray-50 rounded-lg">
      <div className="w-12 h-12 rounded-lg bg-white border border-gray-200 flex items-center justify-center">
        <GraduationCap className="w-5 h-5 text-gray-400" />
      </div>
      <div className="flex-1">
        <div className="flex items-start justify-between">
          <div>
            <h3 className="font-medium text-gray-900">{education.degree}</h3>
            <p className="text-sm text-gray-600">
              {education.field_of_study} • {education.institution}
            </p>
          </div>
          <div className="flex gap-2">
            <button className="p-1.5 text-gray-400 hover:text-gray-600 rounded">
              <Pencil className="w-4 h-4" />
            </button>
            <button className="p-1.5 text-gray-400 hover:text-red-600 rounded">
              <Trash2 className="w-4 h-4" />
            </button>
          </div>
        </div>
        <p className="text-sm text-gray-500 mt-1">
          {education.start_date} - {education.end_date || 'Present'}
        </p>
      </div>
    </div>
  )
}

function SkillBadge({ skill }: { skill: any }) {
  const colors = {
    technical: 'bg-blue-100 text-blue-700 border-blue-200',
    soft: 'bg-green-100 text-green-700 border-green-200',
    tool: 'bg-purple-100 text-purple-700 border-purple-200',
    language: 'bg-orange-100 text-orange-700 border-orange-200',
  }

  return (
    <span
      className={`inline-flex items-center gap-2 px-3 py-1.5 text-sm font-medium rounded-full border ${
        colors[skill.category as keyof typeof colors] || 'bg-gray-100 text-gray-700 border-gray-200'
      }`}
    >
      {skill.name}
      {skill.proficiency_level && (
        <span className="opacity-60">• {skill.proficiency_level}/5</span>
      )}
    </span>
  )
}

function EmptyState({
  icon: Icon,
  message,
  action,
}: {
  icon: React.ElementType
  message: string
  action: string
}) {
  return (
    <div className="text-center py-8">
      <Icon className="w-12 h-12 text-gray-300 mx-auto mb-3" />
      <p className="text-gray-500 mb-3">{message}</p>
      <button className="text-sm text-primary-600 hover:text-primary-700 font-medium">
        {action}
      </button>
    </div>
  )
}
