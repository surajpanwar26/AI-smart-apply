import React, { useCallback } from 'react'
import { useDropzone } from 'react-dropzone'
import { Upload, File, X, FileText, CheckCircle } from 'lucide-react'
import { cn } from '../../lib/utils'
import { Button } from './Button'

interface FileUploadProps {
  accept?: Record<string, string[]>
  maxSize?: number
  multiple?: boolean
  onUpload: (files: File[]) => void
  uploading?: boolean
  uploadedFile?: { name: string; size: number } | null
  onRemove?: () => void
  label?: string
  description?: string
}

export const FileUpload: React.FC<FileUploadProps> = ({
  accept = {
    'application/pdf': ['.pdf'],
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'],
    'text/plain': ['.txt']
  },
  maxSize = 10 * 1024 * 1024, // 10MB
  multiple = false,
  onUpload,
  uploading = false,
  uploadedFile = null,
  onRemove,
  label = 'Upload your resume',
  description = 'Drag and drop your file here, or click to browse'
}) => {
  const onDrop = useCallback((acceptedFiles: File[]) => {
    if (acceptedFiles.length > 0) {
      onUpload(acceptedFiles)
    }
  }, [onUpload])
  
  const { getRootProps, getInputProps, isDragActive, isDragReject } = useDropzone({
    onDrop,
    accept,
    maxSize,
    multiple
  })
  
  const formatFileSize = (bytes: number): string => {
    if (bytes < 1024) return `${bytes} B`
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
  }
  
  if (uploadedFile) {
    return (
      <div className="w-full p-4 bg-green-50 dark:bg-green-900/20 border-2 border-green-200 dark:border-green-800 rounded-xl">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 bg-green-100 dark:bg-green-800 rounded-lg">
              <CheckCircle className="w-5 h-5 text-green-600 dark:text-green-400" />
            </div>
            <div>
              <p className="font-medium text-gray-900 dark:text-white">{uploadedFile.name}</p>
              <p className="text-sm text-gray-500 dark:text-gray-400">
                {formatFileSize(uploadedFile.size)}
              </p>
            </div>
          </div>
          {onRemove && (
            <Button
              variant="ghost"
              size="sm"
              onClick={onRemove}
              className="text-gray-500 hover:text-red-500"
            >
              <X className="w-4 h-4" />
            </Button>
          )}
        </div>
      </div>
    )
  }
  
  return (
    <div
      {...getRootProps()}
      className={cn(
        'w-full p-8 border-2 border-dashed rounded-xl cursor-pointer transition-all duration-200',
        'flex flex-col items-center justify-center gap-4',
        isDragActive && !isDragReject && 'border-indigo-500 bg-indigo-50 dark:bg-indigo-900/20',
        isDragReject && 'border-red-500 bg-red-50 dark:bg-red-900/20',
        !isDragActive && 'border-gray-300 dark:border-gray-600 hover:border-indigo-500 hover:bg-gray-50 dark:hover:bg-gray-800'
      )}
    >
      <input {...getInputProps()} />
      
      <div className={cn(
        'p-4 rounded-full',
        isDragActive && !isDragReject && 'bg-indigo-100 dark:bg-indigo-900/50',
        isDragReject && 'bg-red-100 dark:bg-red-900/50',
        !isDragActive && 'bg-gray-100 dark:bg-gray-800'
      )}>
        {uploading ? (
          <div className="w-8 h-8 border-2 border-indigo-500 border-t-transparent rounded-full animate-spin" />
        ) : isDragReject ? (
          <X className="w-8 h-8 text-red-500" />
        ) : (
          <Upload className={cn(
            'w-8 h-8',
            isDragActive ? 'text-indigo-600' : 'text-gray-400'
          )} />
        )}
      </div>
      
      <div className="text-center">
        <p className="font-medium text-gray-900 dark:text-white">
          {uploading ? 'Uploading...' : isDragActive ? 'Drop your file here' : label}
        </p>
        <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">
          {description}
        </p>
        <p className="text-xs text-gray-400 dark:text-gray-500 mt-2">
          Supported: PDF, DOCX, TXT • Max {formatFileSize(maxSize)}
        </p>
      </div>
    </div>
  )
}

interface FileListProps {
  files: Array<{ id: string; name: string; size: number; status: 'uploading' | 'complete' | 'error' }>
  onRemove: (id: string) => void
}

export const FileList: React.FC<FileListProps> = ({ files, onRemove }) => {
  const getFileIcon = (name: string) => {
    if (name.endsWith('.pdf')) return <File className="w-5 h-5 text-red-500" />
    if (name.endsWith('.docx')) return <FileText className="w-5 h-5 text-blue-500" />
    return <FileText className="w-5 h-5 text-gray-500" />
  }
  
  const formatFileSize = (bytes: number): string => {
    if (bytes < 1024) return `${bytes} B`
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
  }
  
  return (
    <div className="space-y-2">
      {files.map((file) => (
        <div
          key={file.id}
          className="flex items-center justify-between p-3 bg-gray-50 dark:bg-gray-800 rounded-lg"
        >
          <div className="flex items-center gap-3">
            {getFileIcon(file.name)}
            <div>
              <p className="text-sm font-medium text-gray-900 dark:text-white">{file.name}</p>
              <p className="text-xs text-gray-500">{formatFileSize(file.size)}</p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            {file.status === 'uploading' && (
              <div className="w-4 h-4 border-2 border-indigo-500 border-t-transparent rounded-full animate-spin" />
            )}
            {file.status === 'complete' && (
              <CheckCircle className="w-4 h-4 text-green-500" />
            )}
            <button
              onClick={() => onRemove(file.id)}
              className="p-1 hover:bg-gray-200 dark:hover:bg-gray-700 rounded"
            >
              <X className="w-4 h-4 text-gray-500" />
            </button>
          </div>
        </div>
      ))}
    </div>
  )
}
