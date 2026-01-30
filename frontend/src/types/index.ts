export interface Job {
  id: string
  title: string
  company?: {
    id: string
    name: string
    website?: string
    logo_url?: string
  }
  company_name: string
  description: string
  location: string
  salary_min?: number
  salary_max?: number
  employment_type?: string
  seniority_level?: string
  source_url: string
  source_platform: string
  status: JobStatus
  relevance_score?: number
  match_analysis?: {
    matched_skills?: string[]
    missing_skills?: string[]
  }
  is_bookmarked?: boolean
  created_at: string
  updated_at: string
}

export type JobStatus = 
  | 'discovered'
  | 'analyzing'
  | 'ready'
  | 'applying'
  | 'manual_review'
  | 'applied'
  | 'failed'
  | 'rejected'
  | 'interview'
  | 'offer'
  | 'skipped'

export interface JobStats {
  total: number
  by_status: Record<JobStatus, number>
  applied_this_week: number
  success_rate: number
  weekly_applications?: number[]
  weekly_labels?: string[]
  last_updated?: string
  applied_this_month: number
  avg_relevance_score: number | null
}

export interface User {
  id: string
  email: string
  first_name: string
  last_name: string
  phone?: string
  location?: string
  linkedin_url?: string
  github_url?: string
  portfolio_url?: string
  professional_summary?: string
}

export interface WorkExperience {
  id: string
  company: string
  title: string
  start_date: string
  end_date?: string
  is_current: boolean
  description: string
  achievements: string[]
  skills_used: string[]
}

export interface Education {
  id: string
  institution: string
  degree: string
  field_of_study: string
  start_date: string
  end_date?: string
  gpa?: number
  achievements: string[]
}

export interface Skill {
  id: string
  name: string
  category: string
  proficiency_level: number
  years_of_experience?: number
}

export interface Resume {
  id: string
  name: string
  is_master: boolean
  file_url?: string
  template?: string
  created_at: string
}

export interface GeneratedResume {
  id: string
  job: string
  job_title: string
  file_url: string
  format: 'pdf' | 'docx'
  match_score: number
  created_at: string
}

export interface CoverLetter {
  id: string
  job: string
  job_title: string
  style: string
  content: string
  created_at: string
}

export interface ApplicationLog {
  id: string
  job: Job
  step_name: string
  step_number: number
  status: 'pending' | 'completed' | 'failed' | 'skipped'
  confidence_score?: number
  human_intervention_required: boolean
  error_message?: string
  timestamp: string
}

export interface AutomationSession {
  id: string
  job: Job
  status: 'pending' | 'running' | 'paused' | 'completed' | 'failed' | 'cancelled'
  current_step: number
  total_steps: number
  start_time: string
  end_time?: string
  error_message?: string
}

export interface HumanInterventionRequest {
  id: string
  session: string
  field_label: string
  field_type: string
  suggested_value?: string
  confidence_score: number
  reason: string
  status: 'pending' | 'approved' | 'rejected' | 'modified'
  user_value?: string
  created_at: string
}

export interface DashboardProfile {
  first_name?: string
  last_name?: string
  email?: string
  phone?: string
  city?: string
  state?: string
  country?: string
  address?: string
  zipcode?: string
  headline?: string
  summary?: string
  linkedin_url?: string
  github_url?: string
}

export interface DashboardPreferences {
  search_keywords?: string[]
  search_locations?: string[]
  max_daily_applications?: number
  auto_apply_threshold?: number
  desired_salary?: string
  notice_period?: string
}

export interface MasterResumeSummary {
  file_path?: string
  parsed_at?: string
  word_count?: number
  contact?: Record<string, string>
  summary?: string
  experience?: Array<Record<string, unknown>>
  education?: Array<Record<string, unknown>>
  skills?: Record<string, string[]> | string[]
  certifications?: Array<Record<string, unknown>>
  projects?: Array<Record<string, unknown>>
}

export interface DashboardContext {
  profile: DashboardProfile
  preferences: DashboardPreferences
  master_resume: MasterResumeSummary | null
  jobs: Job[]
}
