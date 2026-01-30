import { useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import api from '../lib/api'
import { useAuthStore } from '../stores/authStore'
import {
  Bell,
  Shield,
  Sliders,
  Download,
  Trash2,
  AlertTriangle,
  Save,
} from 'lucide-react'
import toast from 'react-hot-toast'
import clsx from 'clsx'

export default function Settings() {
  const queryClient = useQueryClient()
  const { user, logout } = useAuthStore()
  
  const [settings, setSettings] = useState({
    // Automation settings
    confidenceThreshold: 85,
    pauseOnSensitiveFields: true,
    autoSubmit: false,
    maxRetries: 3,
    
    // Notifications
    emailOnApplication: true,
    emailOnIntervention: true,
    emailOnFailure: true,
    
    // Privacy
    saveAnswersForLearning: true,
    shareAnonymousData: false,
  })

  const updateSettingsMutation = useMutation({
    mutationFn: (data: typeof settings) =>
      api.patch('/users/settings/', data),
    onSuccess: () => {
      toast.success('Settings saved!')
    },
    onError: () => {
      toast.error('Failed to save settings')
    },
  })

  const handleSave = () => {
    updateSettingsMutation.mutate(settings)
  }

  const handleExportData = async () => {
    try {
      const response = await api.get('/users/export/', { responseType: 'blob' })
      const url = window.URL.createObjectURL(new Blob([response.data]))
      const link = document.createElement('a')
      link.href = url
      link.setAttribute('download', 'ai-smart-apply-data.json')
      document.body.appendChild(link)
      link.click()
      link.remove()
      toast.success('Data exported successfully!')
    } catch {
      toast.error('Failed to export data')
    }
  }

  const handleDeleteAccount = () => {
    if (confirm('Are you sure you want to delete your account? This action cannot be undone.')) {
      // TODO: Implement delete account
      toast.error('Account deletion not implemented')
    }
  }

  return (
    <div className="max-w-3xl space-y-6 animate-fade-in">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Settings</h1>
        <p className="text-gray-500 mt-1">
          Configure your automation preferences and account settings
        </p>
      </div>

      {/* Automation Settings */}
      <section className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
        <div className="flex items-center gap-3 mb-6">
          <div className="p-2 bg-primary-50 rounded-lg">
            <Sliders className="w-5 h-5 text-primary-600" />
          </div>
          <h2 className="text-lg font-semibold text-gray-900">Automation</h2>
        </div>

        <div className="space-y-6">
          {/* Confidence threshold */}
          <div>
            <div className="flex items-center justify-between mb-2">
              <label className="text-sm font-medium text-gray-700">
                Confidence Threshold
              </label>
              <span className="text-sm font-medium text-primary-600">
                {settings.confidenceThreshold}%
              </span>
            </div>
            <input
              type="range"
              min="50"
              max="100"
              value={settings.confidenceThreshold}
              onChange={(e) =>
                setSettings({ ...settings, confidenceThreshold: parseInt(e.target.value) })
              }
              className="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer"
            />
            <div className="flex justify-between text-xs text-gray-500 mt-1">
              <span>More automation</span>
              <span>More manual review</span>
            </div>
          </div>

          {/* Toggle settings */}
          <ToggleSetting
            label="Pause on sensitive fields"
            description="Require manual approval for salary, work authorization, etc."
            checked={settings.pauseOnSensitiveFields}
            onChange={(checked) =>
              setSettings({ ...settings, pauseOnSensitiveFields: checked })
            }
          />

          <ToggleSetting
            label="Auto-submit applications"
            description="Automatically submit applications when all fields are confident"
            checked={settings.autoSubmit}
            onChange={(checked) =>
              setSettings({ ...settings, autoSubmit: checked })
            }
          />

          {/* Max retries */}
          <div>
            <label className="text-sm font-medium text-gray-700">
              Max retries on failure
            </label>
            <select
              value={settings.maxRetries}
              onChange={(e) =>
                setSettings({ ...settings, maxRetries: parseInt(e.target.value) })
              }
              className="mt-1 block w-full px-3 py-2 border border-gray-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500"
            >
              <option value={1}>1 retry</option>
              <option value={2}>2 retries</option>
              <option value={3}>3 retries</option>
              <option value={5}>5 retries</option>
            </select>
          </div>
        </div>
      </section>

      {/* Notification Settings */}
      <section className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
        <div className="flex items-center gap-3 mb-6">
          <div className="p-2 bg-blue-50 rounded-lg">
            <Bell className="w-5 h-5 text-blue-600" />
          </div>
          <h2 className="text-lg font-semibold text-gray-900">Notifications</h2>
        </div>

        <div className="space-y-4">
          <ToggleSetting
            label="Application submitted"
            description="Get notified when an application is successfully submitted"
            checked={settings.emailOnApplication}
            onChange={(checked) =>
              setSettings({ ...settings, emailOnApplication: checked })
            }
          />

          <ToggleSetting
            label="Intervention required"
            description="Get notified when manual review is needed"
            checked={settings.emailOnIntervention}
            onChange={(checked) =>
              setSettings({ ...settings, emailOnIntervention: checked })
            }
          />

          <ToggleSetting
            label="Application failed"
            description="Get notified when an application fails"
            checked={settings.emailOnFailure}
            onChange={(checked) =>
              setSettings({ ...settings, emailOnFailure: checked })
            }
          />
        </div>
      </section>

      {/* Privacy Settings */}
      <section className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
        <div className="flex items-center gap-3 mb-6">
          <div className="p-2 bg-green-50 rounded-lg">
            <Shield className="w-5 h-5 text-green-600" />
          </div>
          <h2 className="text-lg font-semibold text-gray-900">Privacy & Data</h2>
        </div>

        <div className="space-y-4">
          <ToggleSetting
            label="Save answers for learning"
            description="Use your responses to improve future auto-fill accuracy"
            checked={settings.saveAnswersForLearning}
            onChange={(checked) =>
              setSettings({ ...settings, saveAnswersForLearning: checked })
            }
          />

          <ToggleSetting
            label="Share anonymous usage data"
            description="Help improve the service by sharing anonymized usage patterns"
            checked={settings.shareAnonymousData}
            onChange={(checked) =>
              setSettings({ ...settings, shareAnonymousData: checked })
            }
          />
        </div>

        <div className="mt-6 pt-6 border-t border-gray-100 space-y-3">
          <button
            onClick={handleExportData}
            className="flex items-center gap-2 text-sm text-gray-600 hover:text-gray-900"
          >
            <Download className="w-4 h-4" />
            Export all my data
          </button>
          <button
            onClick={handleDeleteAccount}
            className="flex items-center gap-2 text-sm text-red-600 hover:text-red-700"
          >
            <Trash2 className="w-4 h-4" />
            Delete my account
          </button>
        </div>
      </section>

      {/* Save button */}
      <div className="flex justify-end">
        <button
          onClick={handleSave}
          disabled={updateSettingsMutation.isPending}
          className="inline-flex items-center gap-2 px-6 py-3 bg-gradient-to-r from-primary-500 to-secondary-500 text-white font-medium rounded-lg hover:opacity-90 transition-opacity disabled:opacity-70"
        >
          <Save className="w-4 h-4" />
          {updateSettingsMutation.isPending ? 'Saving...' : 'Save Settings'}
        </button>
      </div>
    </div>
  )
}

function ToggleSetting({
  label,
  description,
  checked,
  onChange,
}: {
  label: string
  description: string
  checked: boolean
  onChange: (checked: boolean) => void
}) {
  return (
    <div className="flex items-center justify-between">
      <div>
        <p className="text-sm font-medium text-gray-900">{label}</p>
        <p className="text-sm text-gray-500">{description}</p>
      </div>
      <button
        type="button"
        onClick={() => onChange(!checked)}
        className={clsx(
          'relative inline-flex h-6 w-11 items-center rounded-full transition-colors',
          checked ? 'bg-primary-600' : 'bg-gray-200'
        )}
      >
        <span
          className={clsx(
            'inline-block h-4 w-4 transform rounded-full bg-white transition-transform',
            checked ? 'translate-x-6' : 'translate-x-1'
          )}
        />
      </button>
    </div>
  )
}
