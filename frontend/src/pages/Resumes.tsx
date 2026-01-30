import { useQuery } from '@tanstack/react-query'
import api from '../lib/api'
import { FileText, Download, Plus, Sparkles, Trash2, Eye } from 'lucide-react'
import clsx from 'clsx'

export default function Resumes() {
  const { data: masterResumes } = useQuery({
    queryKey: ['masterResumes'],
    queryFn: () => api.get('/resumes/master/').then((res) => res.data.results),
  })

  const { data: generatedResumes } = useQuery({
    queryKey: ['generatedResumes'],
    queryFn: () => api.get('/resumes/generated/').then((res) => res.data.results),
  })

  const { data: coverLetters } = useQuery({
    queryKey: ['coverLetters'],
    queryFn: () => api.get('/resumes/cover-letters/').then((res) => res.data.results),
  })

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Resumes & Cover Letters</h1>
        <p className="text-gray-500 mt-1">
          Manage your master resumes and view AI-generated documents
        </p>
      </div>

      {/* Master Resumes */}
      <section>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold text-gray-900">Master Resumes</h2>
          <button className="flex items-center gap-2 px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition-colors">
            <Plus className="w-4 h-4" />
            Upload Resume
          </button>
        </div>

        <div className="grid grid-cols-3 gap-4">
          {masterResumes?.length ? (
            masterResumes.map((resume: any) => (
              <ResumeCard key={resume.id} resume={resume} type="master" />
            ))
          ) : (
            <div className="col-span-3 bg-white rounded-xl p-8 text-center border border-dashed border-gray-300">
              <FileText className="w-12 h-12 text-gray-300 mx-auto mb-3" />
              <h3 className="font-medium text-gray-900 mb-1">No master resume</h3>
              <p className="text-sm text-gray-500 mb-4">
                Upload your resume to start auto-generating tailored versions
              </p>
              <button className="inline-flex items-center gap-2 px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700">
                <Plus className="w-4 h-4" />
                Upload Resume
              </button>
            </div>
          )}
        </div>
      </section>

      {/* Generated Resumes */}
      <section>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold text-gray-900 flex items-center gap-2">
            <Sparkles className="w-5 h-5 text-primary-500" />
            AI-Generated Resumes
          </h2>
          <span className="text-sm text-gray-500">
            {generatedResumes?.length || 0} resumes generated
          </span>
        </div>

        <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
          {generatedResumes?.length ? (
            <table className="w-full">
              <thead className="bg-gray-50 border-b border-gray-100">
                <tr>
                  <th className="text-left px-6 py-3 text-xs font-medium text-gray-500 uppercase">
                    Job Title
                  </th>
                  <th className="text-left px-6 py-3 text-xs font-medium text-gray-500 uppercase">
                    Match Score
                  </th>
                  <th className="text-left px-6 py-3 text-xs font-medium text-gray-500 uppercase">
                    Format
                  </th>
                  <th className="text-left px-6 py-3 text-xs font-medium text-gray-500 uppercase">
                    Created
                  </th>
                  <th className="text-right px-6 py-3 text-xs font-medium text-gray-500 uppercase">
                    Actions
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {generatedResumes.map((resume: any) => (
                  <tr key={resume.id} className="hover:bg-gray-50">
                    <td className="px-6 py-4">
                      <p className="font-medium text-gray-900">{resume.job_title}</p>
                    </td>
                    <td className="px-6 py-4">
                      <span
                        className={clsx(
                          'inline-flex px-2 py-1 text-xs font-medium rounded-full',
                          resume.match_score >= 80
                            ? 'bg-green-100 text-green-700'
                            : resume.match_score >= 60
                            ? 'bg-yellow-100 text-yellow-700'
                            : 'bg-red-100 text-red-700'
                        )}
                      >
                        {resume.match_score}% Match
                      </span>
                    </td>
                    <td className="px-6 py-4">
                      <span className="text-sm text-gray-500 uppercase">
                        {resume.format}
                      </span>
                    </td>
                    <td className="px-6 py-4">
                      <span className="text-sm text-gray-500">
                        {new Date(resume.created_at).toLocaleDateString()}
                      </span>
                    </td>
                    <td className="px-6 py-4 text-right">
                      <div className="flex items-center justify-end gap-2">
                        <button className="p-2 text-gray-400 hover:text-primary-600 rounded-lg hover:bg-gray-100">
                          <Eye className="w-4 h-4" />
                        </button>
                        <a
                          href={resume.file_url}
                          download
                          className="p-2 text-gray-400 hover:text-primary-600 rounded-lg hover:bg-gray-100"
                        >
                          <Download className="w-4 h-4" />
                        </a>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          ) : (
            <div className="p-8 text-center">
              <Sparkles className="w-12 h-12 text-gray-300 mx-auto mb-3" />
              <p className="text-gray-500">
                No AI-generated resumes yet. Apply to jobs to generate tailored resumes.
              </p>
            </div>
          )}
        </div>
      </section>

      {/* Cover Letters */}
      <section>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold text-gray-900 flex items-center gap-2">
            <Sparkles className="w-5 h-5 text-primary-500" />
            AI-Generated Cover Letters
          </h2>
          <span className="text-sm text-gray-500">
            {coverLetters?.length || 0} cover letters generated
          </span>
        </div>

        <div className="grid grid-cols-2 gap-4">
          {coverLetters?.length ? (
            coverLetters.map((letter: any) => (
              <CoverLetterCard key={letter.id} letter={letter} />
            ))
          ) : (
            <div className="col-span-2 bg-white rounded-xl p-8 text-center shadow-sm border border-gray-100">
              <Sparkles className="w-12 h-12 text-gray-300 mx-auto mb-3" />
              <p className="text-gray-500">
                No cover letters generated yet. Apply to jobs to generate personalized cover letters.
              </p>
            </div>
          )}
        </div>
      </section>
    </div>
  )
}

function ResumeCard({ resume, type }: { resume: any; type: 'master' | 'generated' }) {
  return (
    <div className="bg-white rounded-xl p-5 shadow-sm border border-gray-100 card-hover">
      <div className="flex items-start gap-4">
        <div className="w-12 h-12 rounded-lg bg-primary-50 flex items-center justify-center">
          <FileText className="w-6 h-6 text-primary-600" />
        </div>
        <div className="flex-1">
          <h3 className="font-medium text-gray-900">{resume.name}</h3>
          <p className="text-sm text-gray-500">
            {new Date(resume.created_at).toLocaleDateString()}
          </p>
        </div>
      </div>
      <div className="flex items-center gap-2 mt-4">
        <button className="flex-1 flex items-center justify-center gap-2 py-2 text-sm text-gray-600 hover:text-gray-900 border border-gray-200 rounded-lg hover:bg-gray-50 transition-colors">
          <Eye className="w-4 h-4" />
          Preview
        </button>
        <a
          href={resume.file_url}
          download
          className="flex-1 flex items-center justify-center gap-2 py-2 text-sm text-primary-600 hover:text-primary-700 border border-primary-200 rounded-lg hover:bg-primary-50 transition-colors"
        >
          <Download className="w-4 h-4" />
          Download
        </a>
      </div>
    </div>
  )
}

function CoverLetterCard({ letter }: { letter: any }) {
  const styleLabels: Record<string, string> = {
    formal: 'Formal',
    conversational: 'Conversational',
    short: 'Short & Direct',
    story: 'Story-based',
    referral: 'Referral',
  }

  return (
    <div className="bg-white rounded-xl p-5 shadow-sm border border-gray-100">
      <div className="flex items-start justify-between mb-3">
        <div>
          <h3 className="font-medium text-gray-900">{letter.job_title}</h3>
          <p className="text-sm text-gray-500">
            {new Date(letter.created_at).toLocaleDateString()}
          </p>
        </div>
        <span className="px-2.5 py-1 text-xs font-medium bg-primary-50 text-primary-700 rounded-full">
          {styleLabels[letter.style] || letter.style}
        </span>
      </div>
      <p className="text-sm text-gray-600 line-clamp-3 mb-4">{letter.content}</p>
      <div className="flex items-center gap-2">
        <button className="flex-1 py-2 text-sm text-gray-600 hover:text-gray-900 border border-gray-200 rounded-lg hover:bg-gray-50 transition-colors">
          View Full
        </button>
        <button className="p-2 text-gray-400 hover:text-red-600 rounded-lg hover:bg-gray-100">
          <Trash2 className="w-4 h-4" />
        </button>
      </div>
    </div>
  )
}
