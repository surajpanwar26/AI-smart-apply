import React, { useState } from 'react'
import { motion } from 'framer-motion'
import { 
  Mail, Send, Users, Briefcase, Link2, 
  Copy, Check, ExternalLink, Plus, Sparkles
} from 'lucide-react'
import { useMutation } from '@tanstack/react-query'
import toast from 'react-hot-toast'

import { Button, Card, CardHeader, CardTitle, CardContent, Input, Textarea, Select, Badge } from '../components/ui'
import api from '../lib/api'
import { cn, copyToClipboard } from '../lib/utils'

interface ReferralEmail {
  to: string
  subject: string
  body_html: string
  body_text: string
}

const GmailIntegration: React.FC = () => {
  const [activeTab, setActiveTab] = useState<'referral' | 'follow-up' | 'thank-you'>('referral')
  const [gmailConnected, setGmailConnected] = useState(false)
  const [copied, setCopied] = useState(false)
  
  // Referral form state
  const [referralForm, setReferralForm] = useState({
    referrer_name: '',
    referrer_email: '',
    company_name: '',
    job_title: '',
    job_url: '',
    template: 'professional',
    custom_message: ''
  })
  
  // Follow-up form state
  const [followUpForm, setFollowUpForm] = useState({
    company_name: '',
    job_title: '',
    application_date: '',
    recipient_email: ''
  })
  
  // Thank you form state
  const [thankYouForm, setThankYouForm] = useState({
    interviewer_name: '',
    company_name: '',
    job_title: '',
    recipient_email: '',
    key_points: ''
  })
  
  const [generatedEmail, setGeneratedEmail] = useState<ReferralEmail | null>(null)
  
  // Generate referral email mutation
  const generateReferralMutation = useMutation({
    mutationFn: async () => {
      const res = await api.post('/api/automation/referral-email/generate/', {
        ...referralForm,
        requester_name: 'Your Name' // Will be filled from profile
      })
      return res.data
    },
    onSuccess: (data) => {
      setGeneratedEmail(data.email)
      toast.success('Referral email generated!')
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.error || 'Failed to generate email')
    }
  })
  
  // Generate follow-up email mutation
  const generateFollowUpMutation = useMutation({
    mutationFn: async () => {
      const res = await api.post('/api/automation/follow-up-email/generate/', followUpForm)
      return res.data
    },
    onSuccess: (data) => {
      setGeneratedEmail(data.email)
      toast.success('Follow-up email generated!')
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.error || 'Failed to generate email')
    }
  })
  
  // Generate thank you email mutation
  const generateThankYouMutation = useMutation({
    mutationFn: async () => {
      const res = await api.post('/api/automation/thank-you-email/generate/', {
        ...thankYouForm,
        key_points: thankYouForm.key_points.split('\n').filter(p => p.trim())
      })
      return res.data
    },
    onSuccess: (data) => {
      setGeneratedEmail(data.email)
      toast.success('Thank you email generated!')
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.error || 'Failed to generate email')
    }
  })
  
  // Create draft mutation
  const createDraftMutation = useMutation({
    mutationFn: async () => {
      if (!generatedEmail) return
      const res = await api.post('/api/automation/gmail/create-draft/', generatedEmail)
      return res.data
    },
    onSuccess: (data) => {
      toast.success('Draft created in Gmail!')
      if (data.draft_url) {
        window.open(data.draft_url, '_blank')
      }
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.error || 'Failed to create draft')
    }
  })
  
  // Send email mutation
  const sendEmailMutation = useMutation({
    mutationFn: async () => {
      if (!generatedEmail) return
      const res = await api.post('/api/automation/gmail/send/', generatedEmail)
      return res.data
    },
    onSuccess: () => {
      toast.success('Email sent!')
      setGeneratedEmail(null)
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.error || 'Failed to send email')
    }
  })
  
  const handleCopy = async () => {
    if (generatedEmail) {
      await copyToClipboard(generatedEmail.body_text)
      setCopied(true)
      toast.success('Copied to clipboard!')
      setTimeout(() => setCopied(false), 2000)
    }
  }
  
  const connectGmail = async () => {
    try {
      const res = await api.get('/api/automation/gmail/auth-url/')
      if (res.data.auth_url) {
        window.location.href = res.data.auth_url
      }
    } catch (error) {
      toast.error('Failed to connect Gmail')
    }
  }
  
  const templateOptions = [
    { value: 'professional', label: 'Professional' },
    { value: 'casual', label: 'Casual' },
    { value: 'formal', label: 'Formal' }
  ]
  
  const tabs = [
    { id: 'referral', label: 'Referral Request', icon: Users },
    { id: 'follow-up', label: 'Follow Up', icon: Mail },
    { id: 'thank-you', label: 'Thank You', icon: Briefcase }
  ]
  
  return (
    <div className="max-w-7xl mx-auto p-6 space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-gray-900 dark:text-white">
            Email Automation
          </h1>
          <p className="text-gray-500 dark:text-gray-400 mt-1">
            Generate and send professional emails with one click
          </p>
        </div>
        
        <div className="flex items-center gap-3">
          {gmailConnected ? (
            <Badge variant="success">
              <Check className="w-3 h-3 mr-1" />
              Gmail Connected
            </Badge>
          ) : (
            <Button onClick={connectGmail} variant="outline" size="sm">
              <Mail className="w-4 h-4 mr-2" />
              Connect Gmail
            </Button>
          )}
        </div>
      </div>
      
      {/* Tabs */}
      <div className="flex gap-2 border-b border-gray-200 dark:border-gray-700">
        {tabs.map((tab) => {
          const Icon = tab.icon
          return (
            <button
              key={tab.id}
              onClick={() => {
                setActiveTab(tab.id as any)
                setGeneratedEmail(null)
              }}
              className={cn(
                'flex items-center gap-2 px-4 py-2 text-sm font-medium border-b-2 transition-colors',
                activeTab === tab.id
                  ? 'border-indigo-500 text-indigo-600 dark:text-indigo-400'
                  : 'border-transparent text-gray-500 hover:text-gray-700 dark:text-gray-400'
              )}
            >
              <Icon className="w-4 h-4" />
              {tab.label}
            </button>
          )
        })}
      </div>
      
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Left Column - Form */}
        <Card>
          <CardHeader>
            <CardTitle>
              {activeTab === 'referral' && 'Request a Referral'}
              {activeTab === 'follow-up' && 'Follow Up on Application'}
              {activeTab === 'thank-you' && 'Send Thank You Note'}
            </CardTitle>
          </CardHeader>
          <CardContent>
            {activeTab === 'referral' && (
              <div className="space-y-4">
                <Input
                  label="Referrer's Name"
                  placeholder="John Doe"
                  value={referralForm.referrer_name}
                  onChange={(e) => setReferralForm({ ...referralForm, referrer_name: e.target.value })}
                />
                <Input
                  label="Referrer's Email"
                  type="email"
                  placeholder="john@company.com"
                  value={referralForm.referrer_email}
                  onChange={(e) => setReferralForm({ ...referralForm, referrer_email: e.target.value })}
                />
                <Input
                  label="Company Name"
                  placeholder="Google"
                  value={referralForm.company_name}
                  onChange={(e) => setReferralForm({ ...referralForm, company_name: e.target.value })}
                />
                <Input
                  label="Job Title"
                  placeholder="Software Engineer"
                  value={referralForm.job_title}
                  onChange={(e) => setReferralForm({ ...referralForm, job_title: e.target.value })}
                />
                <Input
                  label="Job URL"
                  placeholder="https://..."
                  leftIcon={<Link2 className="w-4 h-4" />}
                  value={referralForm.job_url}
                  onChange={(e) => setReferralForm({ ...referralForm, job_url: e.target.value })}
                />
                <Select
                  label="Tone"
                  options={templateOptions}
                  value={referralForm.template}
                  onChange={(e) => setReferralForm({ ...referralForm, template: e.target.value })}
                />
                <Textarea
                  label="Custom Message (optional)"
                  placeholder="Add any personal note..."
                  rows={3}
                  value={referralForm.custom_message}
                  onChange={(e) => setReferralForm({ ...referralForm, custom_message: e.target.value })}
                />
                <Button
                  className="w-full"
                  loading={generateReferralMutation.isPending}
                  onClick={() => generateReferralMutation.mutate()}
                  leftIcon={<Sparkles className="w-4 h-4" />}
                >
                  Generate Email
                </Button>
              </div>
            )}
            
            {activeTab === 'follow-up' && (
              <div className="space-y-4">
                <Input
                  label="Company Name"
                  placeholder="Google"
                  value={followUpForm.company_name}
                  onChange={(e) => setFollowUpForm({ ...followUpForm, company_name: e.target.value })}
                />
                <Input
                  label="Job Title"
                  placeholder="Software Engineer"
                  value={followUpForm.job_title}
                  onChange={(e) => setFollowUpForm({ ...followUpForm, job_title: e.target.value })}
                />
                <Input
                  label="Application Date"
                  type="date"
                  value={followUpForm.application_date}
                  onChange={(e) => setFollowUpForm({ ...followUpForm, application_date: e.target.value })}
                />
                <Input
                  label="Recipient Email"
                  type="email"
                  placeholder="recruiter@company.com"
                  value={followUpForm.recipient_email}
                  onChange={(e) => setFollowUpForm({ ...followUpForm, recipient_email: e.target.value })}
                />
                <Button
                  className="w-full"
                  loading={generateFollowUpMutation.isPending}
                  onClick={() => generateFollowUpMutation.mutate()}
                  leftIcon={<Sparkles className="w-4 h-4" />}
                >
                  Generate Email
                </Button>
              </div>
            )}
            
            {activeTab === 'thank-you' && (
              <div className="space-y-4">
                <Input
                  label="Interviewer's Name"
                  placeholder="Jane Smith"
                  value={thankYouForm.interviewer_name}
                  onChange={(e) => setThankYouForm({ ...thankYouForm, interviewer_name: e.target.value })}
                />
                <Input
                  label="Company Name"
                  placeholder="Google"
                  value={thankYouForm.company_name}
                  onChange={(e) => setThankYouForm({ ...thankYouForm, company_name: e.target.value })}
                />
                <Input
                  label="Job Title"
                  placeholder="Software Engineer"
                  value={thankYouForm.job_title}
                  onChange={(e) => setThankYouForm({ ...thankYouForm, job_title: e.target.value })}
                />
                <Input
                  label="Recipient Email"
                  type="email"
                  placeholder="interviewer@company.com"
                  value={thankYouForm.recipient_email}
                  onChange={(e) => setThankYouForm({ ...thankYouForm, recipient_email: e.target.value })}
                />
                <Textarea
                  label="Key Discussion Points (optional)"
                  placeholder="Topics you discussed, one per line..."
                  rows={3}
                  value={thankYouForm.key_points}
                  onChange={(e) => setThankYouForm({ ...thankYouForm, key_points: e.target.value })}
                  helperText="These will be mentioned in your thank you note"
                />
                <Button
                  className="w-full"
                  loading={generateThankYouMutation.isPending}
                  onClick={() => generateThankYouMutation.mutate()}
                  leftIcon={<Sparkles className="w-4 h-4" />}
                >
                  Generate Email
                </Button>
              </div>
            )}
          </CardContent>
        </Card>
        
        {/* Right Column - Preview */}
        <Card>
          <CardHeader>
            <CardTitle>Email Preview</CardTitle>
          </CardHeader>
          <CardContent>
            {generatedEmail ? (
              <motion.div
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                className="space-y-4"
              >
                {/* Email Header */}
                <div className="p-4 bg-gray-50 dark:bg-gray-900 rounded-lg space-y-2">
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-medium text-gray-500">To:</span>
                    <span className="text-sm">{generatedEmail.to}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-medium text-gray-500">Subject:</span>
                    <span className="text-sm font-medium">{generatedEmail.subject}</span>
                  </div>
                </div>
                
                {/* Email Body */}
                <div className="p-4 bg-white dark:bg-gray-800 rounded-lg border min-h-[300px]">
                  <div 
                    className="prose dark:prose-invert prose-sm max-w-none"
                    dangerouslySetInnerHTML={{ __html: generatedEmail.body_html }}
                  />
                </div>
                
                {/* Actions */}
                <div className="flex flex-wrap gap-2">
                  <Button
                    onClick={() => sendEmailMutation.mutate()}
                    loading={sendEmailMutation.isPending}
                    disabled={!gmailConnected}
                    leftIcon={<Send className="w-4 h-4" />}
                  >
                    Send Email
                  </Button>
                  <Button
                    variant="secondary"
                    onClick={() => createDraftMutation.mutate()}
                    loading={createDraftMutation.isPending}
                    disabled={!gmailConnected}
                    leftIcon={<Plus className="w-4 h-4" />}
                  >
                    Save as Draft
                  </Button>
                  <Button
                    variant="outline"
                    onClick={handleCopy}
                    leftIcon={copied ? <Check className="w-4 h-4" /> : <Copy className="w-4 h-4" />}
                  >
                    {copied ? 'Copied!' : 'Copy'}
                  </Button>
                  <Button
                    variant="ghost"
                    onClick={() => {
                      const mailtoUrl = `mailto:${generatedEmail.to}?subject=${encodeURIComponent(generatedEmail.subject)}&body=${encodeURIComponent(generatedEmail.body_text)}`
                      window.open(mailtoUrl)
                    }}
                    leftIcon={<ExternalLink className="w-4 h-4" />}
                  >
                    Open in Mail App
                  </Button>
                </div>
              </motion.div>
            ) : (
              <div className="flex flex-col items-center justify-center h-80 text-gray-500 dark:text-gray-400">
                <Mail className="w-16 h-16 mb-4 opacity-50" />
                <p className="font-medium">Your email will appear here</p>
                <p className="text-sm">Fill in the form and click generate</p>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  )
}

export default GmailIntegration
