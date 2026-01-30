import React, { useState } from 'react'
import { motion } from 'framer-motion'
import { 
  FileText, Copy, Check, Download, Sparkles, 
  Send, Edit3, RefreshCw
} from 'lucide-react'
import { useMutation, useQuery } from '@tanstack/react-query'
import toast from 'react-hot-toast'

import { Button, Card, CardHeader, CardTitle, CardContent, Input, Textarea, Select, Badge } from '../components/ui'
import api from '../lib/api'
import { cn, copyToClipboard, downloadBlob } from '../lib/utils'

interface CoverLetterData {
  recipient_name: string
  recipient_title: string
  company_name: string
  company_address: string
  date: string
  greeting: string
  opening_paragraph: string
  body_paragraphs: string[]
  closing_paragraph: string
  signature: string
  sender_name: string
}

const CoverLetterBuilder: React.FC = () => {
  const [selectedJob, setSelectedJob] = useState<number | null>(null)
  const [template, setTemplate] = useState<string>('professional')
  const [customPoints, setCustomPoints] = useState<string>('')
  const [coverLetter, setCoverLetter] = useState<CoverLetterData | null>(null)
  const [plainText, setPlainText] = useState<string>('')
  const [isEditing, setIsEditing] = useState(false)
  const [editedText, setEditedText] = useState('')
  const [copied, setCopied] = useState(false)
  
  // Fetch saved jobs
  const { data: jobs } = useQuery({
    queryKey: ['saved-jobs'],
    queryFn: async () => {
      const res = await api.get('/api/jobs/?saved=true&limit=20')
      return res.data.results || []
    }
  })
  
  // Generate cover letter mutation
  const generateMutation = useMutation({
    mutationFn: async () => {
      const res = await api.post('/api/cover-letters/generate/', {
        job_id: selectedJob,
        template: template,
        custom_points: customPoints.split('\n').filter(p => p.trim())
      })
      return res.data
    },
    onSuccess: (data) => {
      setCoverLetter(data.cover_letter)
      setPlainText(data.plain_text)
      setEditedText(data.plain_text)
      toast.success('Cover letter generated!')
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.error || 'Failed to generate cover letter')
    }
  })
  
  const handleCopy = async () => {
    const textToCopy = isEditing ? editedText : plainText
    await copyToClipboard(textToCopy)
    setCopied(true)
    toast.success('Copied to clipboard!')
    setTimeout(() => setCopied(false), 2000)
  }
  
  const handleDownloadDocx = async () => {
    try {
      const res = await api.get('/api/cover-letters/latest/download_docx/', {
        responseType: 'blob'
      })
      downloadBlob(res.data, 'cover_letter.docx')
      toast.success('Cover letter downloaded!')
    } catch (error) {
      toast.error('Failed to download cover letter')
    }
  }
  
  const templateOptions = [
    { value: 'professional', label: '💼 Professional' },
    { value: 'modern', label: '✨ Modern' },
    { value: 'creative', label: '🎨 Creative' },
    { value: 'technical', label: '⚙️ Technical' }
  ]
  
  return (
    <div className="max-w-7xl mx-auto p-6 space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-gray-900 dark:text-white">
            AI Cover Letter Builder
          </h1>
          <p className="text-gray-500 dark:text-gray-400 mt-1">
            Generate personalized cover letters tailored to each job
          </p>
        </div>
        
        <Badge variant="info">
          <Sparkles className="w-3 h-3 mr-1" />
          AI-Powered
        </Badge>
      </div>
      
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Column - Options */}
        <div className="space-y-6">
          {/* Job Selection */}
          <Card>
            <CardHeader>
              <CardTitle>Select Job</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-2 max-h-48 overflow-y-auto">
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
                    <p className="font-medium text-gray-900 dark:text-white text-sm">{job.title}</p>
                    <p className="text-xs text-gray-500 dark:text-gray-400">{job.company_name}</p>
                  </button>
                ))}
              </div>
            </CardContent>
          </Card>
          
          {/* Template Selection */}
          <Card>
            <CardHeader>
              <CardTitle>Template Style</CardTitle>
            </CardHeader>
            <CardContent>
              <Select
                options={templateOptions}
                value={template}
                onChange={(e) => setTemplate(e.target.value)}
              />
              
              <div className="mt-4">
                <Textarea
                  label="Custom Points (optional)"
                  placeholder="Add specific points you want to include, one per line..."
                  rows={4}
                  value={customPoints}
                  onChange={(e) => setCustomPoints(e.target.value)}
                  helperText="These will be naturally woven into your cover letter"
                />
              </div>
            </CardContent>
          </Card>
          
          {/* Generate Button */}
          <Button
            className="w-full"
            size="lg"
            disabled={!selectedJob}
            loading={generateMutation.isPending}
            onClick={() => generateMutation.mutate()}
            leftIcon={<Sparkles className="w-5 h-5" />}
          >
            Generate Cover Letter
          </Button>
        </div>
        
        {/* Right Column - Preview */}
        <div className="lg:col-span-2 space-y-4">
          <Card className="min-h-[500px]">
            <CardHeader>
              <div className="flex items-center justify-between w-full">
                <CardTitle className="flex items-center gap-2">
                  <FileText className="w-5 h-5 text-indigo-500" />
                  Preview
                </CardTitle>
                
                {coverLetter && (
                  <div className="flex items-center gap-2">
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => setIsEditing(!isEditing)}
                      leftIcon={<Edit3 className="w-4 h-4" />}
                    >
                      {isEditing ? 'Preview' : 'Edit'}
                    </Button>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => generateMutation.mutate()}
                      leftIcon={<RefreshCw className="w-4 h-4" />}
                    >
                      Regenerate
                    </Button>
                  </div>
                )}
              </div>
            </CardHeader>
            
            <CardContent>
              {coverLetter ? (
                <motion.div
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  className="prose dark:prose-invert max-w-none"
                >
                  {isEditing ? (
                    <Textarea
                      className="w-full min-h-[400px] font-mono text-sm"
                      value={editedText}
                      onChange={(e) => setEditedText(e.target.value)}
                    />
                  ) : (
                    <div className="bg-gray-50 dark:bg-gray-900 p-6 rounded-lg border">
                      {/* Header */}
                      <div className="text-right mb-6">
                        <p className="text-sm text-gray-600 dark:text-gray-400">{coverLetter.date}</p>
                      </div>
                      
                      {/* Recipient */}
                      <div className="mb-6">
                        {coverLetter.recipient_name !== 'Hiring Manager' && (
                          <p className="font-medium">{coverLetter.recipient_name}</p>
                        )}
                        {coverLetter.recipient_title && (
                          <p className="text-gray-600 dark:text-gray-400">{coverLetter.recipient_title}</p>
                        )}
                        <p className="font-medium">{coverLetter.company_name}</p>
                        {coverLetter.company_address && (
                          <p className="text-gray-600 dark:text-gray-400">{coverLetter.company_address}</p>
                        )}
                      </div>
                      
                      {/* Greeting */}
                      <p className="mb-4">{coverLetter.greeting}</p>
                      
                      {/* Opening */}
                      <p className="mb-4">{coverLetter.opening_paragraph}</p>
                      
                      {/* Body */}
                      {coverLetter.body_paragraphs.map((para, i) => (
                        <p key={i} className="mb-4">{para}</p>
                      ))}
                      
                      {/* Closing */}
                      <p className="mb-6">{coverLetter.closing_paragraph}</p>
                      
                      {/* Signature */}
                      <div>
                        <p className="mb-4">{coverLetter.signature}</p>
                        <p className="font-medium">{coverLetter.sender_name}</p>
                      </div>
                    </div>
                  )}
                </motion.div>
              ) : (
                <div className="flex flex-col items-center justify-center h-80 text-gray-500 dark:text-gray-400">
                  <FileText className="w-16 h-16 mb-4 opacity-50" />
                  <p className="font-medium">Your cover letter will appear here</p>
                  <p className="text-sm">Select a job and click generate to get started</p>
                </div>
              )}
            </CardContent>
          </Card>
          
          {/* Actions */}
          {coverLetter && (
            <div className="flex gap-3">
              <Button
                onClick={handleCopy}
                leftIcon={copied ? <Check className="w-4 h-4" /> : <Copy className="w-4 h-4" />}
              >
                {copied ? 'Copied!' : 'Copy Text'}
              </Button>
              <Button
                variant="secondary"
                onClick={handleDownloadDocx}
                leftIcon={<Download className="w-4 h-4" />}
              >
                Download DOCX
              </Button>
              <Button
                variant="outline"
                leftIcon={<Send className="w-4 h-4" />}
              >
                Open in Gmail
              </Button>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

export default CoverLetterBuilder
