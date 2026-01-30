import React, { useState, useCallback } from 'react'
import { motion } from 'framer-motion'
import { 
  Upload, FileText, Eye, Download, Copy, Check, Sparkles, 
  ArrowRight, TrendingUp, AlertCircle, CheckCircle2
} from 'lucide-react'
import { useQuery, useMutation } from '@tanstack/react-query'
import toast from 'react-hot-toast'

import { Button, Card, CardHeader, CardTitle, CardContent, ScoreDisplay, ProgressBar, FileUpload, SkillTags, Badge } from '../components/ui'
import api from '../lib/api'
import { cn, copyToClipboard, downloadBlob } from '../lib/utils'

interface ATSScore {
  overall_score: number
  keyword_match_score: number
  format_score: number
  section_score: number
  length_score: number
  action_verb_score: number
  quantification_score: number
  issues: Array<{ type: string; severity: string; message: string }>
  suggestions: string[]
  matched_keywords: string[]
  missing_keywords: string[]
}

interface ResumeComparison {
  original_score: ATSScore
  tailored_score: ATSScore
  score_improvement: number
  changes: Array<{ type: string; content: string; color: string }>
  highlights: {
    additions: string[]
    removals: string[]
    new_keywords: string[]
  }
}

const ResumeBuilder: React.FC = () => {
  const [masterResume, setMasterResume] = useState<File | null>(null)
  const [uploadedResume, setUploadedResume] = useState<{ name: string; size: number } | null>(null)
  const [selectedJob, setSelectedJob] = useState<number | null>(null)
  const [comparison, setComparison] = useState<ResumeComparison | null>(null)
  const [generatedResume, setGeneratedResume] = useState<any>(null)
  const [activeTab, setActiveTab] = useState<'upload' | 'preview' | 'comparison'>('upload')
  const [copied, setCopied] = useState(false)
  
  // Fetch saved jobs for selection
  const { data: jobs } = useQuery({
    queryKey: ['saved-jobs'],
    queryFn: async () => {
      const res = await api.get('/api/jobs/?saved=true&limit=20')
      return res.data.results || []
    }
  })
  
  // Upload master resume mutation
  const uploadMutation = useMutation({
    mutationFn: async (file: File) => {
      const formData = new FormData()
      formData.append('file', file)
      const res = await api.post('/api/resumes/master/upload/', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      })
      return res.data
    },
    onSuccess: (data) => {
      toast.success('Master resume uploaded and parsed!')
      setUploadedResume({ name: masterResume?.name || 'Resume', size: masterResume?.size || 0 })
      setActiveTab('preview')
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.error || 'Failed to upload resume')
    }
  })
  
  // Generate tailored resume mutation
  const generateMutation = useMutation({
    mutationFn: async (jobId: number) => {
      const res = await api.post('/api/resumes/generate_tailored/', { job_id: jobId })
      return res.data
    },
    onSuccess: (data) => {
      setGeneratedResume(data.resume_data)
      toast.success('Tailored resume generated!')
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.error || 'Failed to generate resume')
    }
  })
  
  // Calculate ATS score mutation
  const scoreMutation = useMutation({
    mutationFn: async ({ resumeText, jobDescription }: { resumeText: string; jobDescription: string }) => {
      const res = await api.post('/api/resumes/calculate_ats_score/', {
        resume_text: resumeText,
        job_description: jobDescription
      })
      return res.data.score as ATSScore
    }
  })
  
  // Compare resumes mutation
  const compareMutation = useMutation({
    mutationFn: async ({ original, tailored, jobDescription }: any) => {
      const res = await api.post('/api/resumes/compare_resumes/', {
        original_text: original,
        tailored_text: tailored,
        job_description: jobDescription
      })
      return res.data.comparison as ResumeComparison
    },
    onSuccess: (data) => {
      setComparison(data)
      setActiveTab('comparison')
    }
  })
  
  const handleFileUpload = useCallback((files: File[]) => {
    if (files.length > 0) {
      setMasterResume(files[0])
      uploadMutation.mutate(files[0])
    }
  }, [uploadMutation])
  
  const handleGenerateResume = () => {
    if (selectedJob) {
      generateMutation.mutate(selectedJob)
    }
  }
  
  const handleCopyResume = async () => {
    if (generatedResume) {
      await copyToClipboard(JSON.stringify(generatedResume, null, 2))
      setCopied(true)
      toast.success('Resume copied to clipboard!')
      setTimeout(() => setCopied(false), 2000)
    }
  }
  
  const handleDownloadDocx = async () => {
    try {
      const res = await api.get('/api/resumes/latest/download_docx/', { responseType: 'blob' })
      downloadBlob(res.data, 'tailored_resume.docx')
      toast.success('Resume downloaded!')
    } catch (error) {
      toast.error('Failed to download resume')
    }
  }
  
  return (
    <div className="max-w-7xl mx-auto p-6 space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-gray-900 dark:text-white">
            AI Resume Builder
          </h1>
          <p className="text-gray-500 dark:text-gray-400 mt-1">
            Upload your master resume and generate ATS-optimized versions for each job
          </p>
        </div>
        
        <div className="flex items-center gap-2">
          <Badge variant="info">
            <Sparkles className="w-3 h-3 mr-1" />
            AI-Powered
          </Badge>
        </div>
      </div>
      
      {/* Tabs */}
      <div className="flex gap-2 border-b border-gray-200 dark:border-gray-700">
        {['upload', 'preview', 'comparison'].map((tab) => (
          <button
            key={tab}
            onClick={() => setActiveTab(tab as any)}
            className={cn(
              'px-4 py-2 text-sm font-medium border-b-2 transition-colors',
              activeTab === tab
                ? 'border-indigo-500 text-indigo-600 dark:text-indigo-400'
                : 'border-transparent text-gray-500 hover:text-gray-700 dark:text-gray-400'
            )}
          >
            {tab.charAt(0).toUpperCase() + tab.slice(1)}
          </button>
        ))}
      </div>
      
      {/* Content */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Column - Upload/Job Selection */}
        <div className="lg:col-span-1 space-y-6">
          {/* Master Resume Upload */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Upload className="w-5 h-5 text-indigo-500" />
                Master Resume
              </CardTitle>
            </CardHeader>
            <CardContent>
              <FileUpload
                onUpload={handleFileUpload}
                uploading={uploadMutation.isPending}
                uploadedFile={uploadedResume}
                onRemove={() => {
                  setUploadedResume(null)
                  setMasterResume(null)
                }}
                label="Upload your master resume"
                description="We'll use this to generate tailored versions"
              />
              
              {uploadedResume && (
                <div className="mt-4 p-3 bg-green-50 dark:bg-green-900/20 rounded-lg">
                  <div className="flex items-center gap-2 text-green-700 dark:text-green-400">
                    <CheckCircle2 className="w-4 h-4" />
                    <span className="text-sm font-medium">Resume parsed successfully</span>
                  </div>
                </div>
              )}
            </CardContent>
          </Card>
          
          {/* Job Selection */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <FileText className="w-5 h-5 text-indigo-500" />
                Select Target Job
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-2 max-h-64 overflow-y-auto">
                {jobs?.map((job: any) => (
                  <button
                    key={job.id}
                    onClick={() => setSelectedJob(job.id)}
                    className={cn(
                      'w-full p-3 rounded-lg border text-left transition-all',
                      selectedJob === job.id
                        ? 'border-indigo-500 bg-indigo-50 dark:bg-indigo-900/20'
                        : 'border-gray-200 dark:border-gray-700 hover:border-indigo-300'
                    )}
                  >
                    <p className="font-medium text-gray-900 dark:text-white">{job.title}</p>
                    <p className="text-sm text-gray-500 dark:text-gray-400">{job.company_name}</p>
                  </button>
                ))}
                
                {!jobs?.length && (
                  <p className="text-sm text-gray-500 dark:text-gray-400 text-center py-4">
                    No saved jobs yet. Save a job to get started.
                  </p>
                )}
              </div>
              
              <Button
                className="w-full mt-4"
                disabled={!uploadedResume || !selectedJob}
                loading={generateMutation.isPending}
                onClick={handleGenerateResume}
                leftIcon={<Sparkles className="w-4 h-4" />}
              >
                Generate Tailored Resume
              </Button>
            </CardContent>
          </Card>
        </div>
        
        {/* Right Column - Preview/Comparison */}
        <div className="lg:col-span-2 space-y-6">
          {activeTab === 'comparison' && comparison && (
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              className="space-y-6"
            >
              {/* Score Comparison */}
              <Card>
                <CardHeader>
                  <CardTitle>ATS Score Comparison</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="flex items-center justify-around">
                    <div className="text-center">
                      <ScoreDisplay
                        score={comparison.original_score.overall_score}
                        label="Original"
                        size="lg"
                      />
                    </div>
                    
                    <div className="flex flex-col items-center gap-2">
                      <div className={cn(
                        'px-4 py-2 rounded-full font-bold text-lg',
                        comparison.score_improvement > 0
                          ? 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400'
                          : 'bg-gray-100 text-gray-700 dark:bg-gray-800 dark:text-gray-300'
                      )}>
                        {comparison.score_improvement > 0 ? '+' : ''}{comparison.score_improvement}
                      </div>
                      <TrendingUp className={cn(
                        'w-6 h-6',
                        comparison.score_improvement > 0 ? 'text-green-500' : 'text-gray-400'
                      )} />
                    </div>
                    
                    <div className="text-center">
                      <ScoreDisplay
                        score={comparison.tailored_score.overall_score}
                        label="Tailored"
                        size="lg"
                      />
                    </div>
                  </div>
                </CardContent>
              </Card>
              
              {/* Detailed Score Breakdown */}
              <Card>
                <CardHeader>
                  <CardTitle>Score Breakdown</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="grid grid-cols-2 gap-4">
                    {[
                      { label: 'Keyword Match', orig: comparison.original_score.keyword_match_score, tail: comparison.tailored_score.keyword_match_score },
                      { label: 'Format', orig: comparison.original_score.format_score, tail: comparison.tailored_score.format_score },
                      { label: 'Sections', orig: comparison.original_score.section_score, tail: comparison.tailored_score.section_score },
                      { label: 'Action Verbs', orig: comparison.original_score.action_verb_score, tail: comparison.tailored_score.action_verb_score },
                      { label: 'Quantification', orig: comparison.original_score.quantification_score, tail: comparison.tailored_score.quantification_score },
                      { label: 'Length', orig: comparison.original_score.length_score, tail: comparison.tailored_score.length_score },
                    ].map((item) => (
                      <div key={item.label} className="space-y-2">
                        <div className="flex justify-between text-sm">
                          <span className="text-gray-600 dark:text-gray-400">{item.label}</span>
                          <span className="font-medium">
                            {item.orig} → <span className="text-green-600">{item.tail}</span>
                          </span>
                        </div>
                        <div className="flex gap-1">
                          <div className="flex-1 h-2 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
                            <div
                              className="h-full bg-gray-400 dark:bg-gray-500"
                              style={{ width: `${item.orig}%` }}
                            />
                          </div>
                          <ArrowRight className="w-4 h-4 text-gray-400" />
                          <div className="flex-1 h-2 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
                            <div
                              className="h-full bg-green-500"
                              style={{ width: `${item.tail}%` }}
                            />
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>
              
              {/* Keywords */}
              <div className="grid grid-cols-2 gap-6">
                <Card>
                  <CardHeader>
                    <CardTitle className="text-green-600 flex items-center gap-2">
                      <CheckCircle2 className="w-5 h-5" />
                      Matched Keywords
                    </CardTitle>
                  </CardHeader>
                  <CardContent>
                    <SkillTags
                      skills={comparison.tailored_score.matched_keywords}
                      matched={comparison.tailored_score.matched_keywords}
                    />
                  </CardContent>
                </Card>
                
                <Card>
                  <CardHeader>
                    <CardTitle className="text-red-600 flex items-center gap-2">
                      <AlertCircle className="w-5 h-5" />
                      Missing Keywords
                    </CardTitle>
                  </CardHeader>
                  <CardContent>
                    <SkillTags
                      skills={comparison.tailored_score.missing_keywords}
                      missing={comparison.tailored_score.missing_keywords}
                    />
                  </CardContent>
                </Card>
              </div>
              
              {/* Changes Highlight */}
              <Card>
                <CardHeader>
                  <CardTitle>Changes Made</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-2 max-h-64 overflow-y-auto">
                    {comparison.changes.slice(0, 20).map((change, index) => (
                      <div
                        key={index}
                        className={cn(
                          'p-2 rounded text-sm font-mono',
                          change.type === 'added'
                            ? 'bg-green-50 text-green-800 dark:bg-green-900/20 dark:text-green-400'
                            : 'bg-red-50 text-red-800 dark:bg-red-900/20 dark:text-red-400'
                        )}
                      >
                        {change.type === 'added' ? '+' : '-'} {change.content}
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>
              
              {/* Actions */}
              <div className="flex gap-3">
                <Button
                  onClick={handleDownloadDocx}
                  leftIcon={<Download className="w-4 h-4" />}
                >
                  Download DOCX
                </Button>
                <Button
                  variant="secondary"
                  onClick={handleCopyResume}
                  leftIcon={copied ? <Check className="w-4 h-4" /> : <Copy className="w-4 h-4" />}
                >
                  {copied ? 'Copied!' : 'Copy Text'}
                </Button>
              </div>
            </motion.div>
          )}
          
          {activeTab !== 'comparison' && (
            <Card className="h-96 flex items-center justify-center">
              <div className="text-center text-gray-500 dark:text-gray-400">
                <Eye className="w-12 h-12 mx-auto mb-4 opacity-50" />
                <p className="font-medium">Preview will appear here</p>
                <p className="text-sm">Upload a resume and select a job to get started</p>
              </div>
            </Card>
          )}
        </div>
      </div>
    </div>
  )
}

export default ResumeBuilder
