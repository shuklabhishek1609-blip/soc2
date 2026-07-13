import { useState, useCallback } from 'react'
import { useDropzone } from 'react-dropzone'
import { useNavigate } from 'react-router-dom'
import { Upload, FileText, AlertCircle, CheckCircle } from 'lucide-react'
import { reportsApi } from '../api/reports'

export default function UploadPage() {
  const [file, setFile] = useState<File | null>(null)
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState('')
  const navigate = useNavigate()

  const onDrop = useCallback((accepted: File[], rejected: any[]) => {
    setError('')
    if (rejected.length > 0) {
      setError('Only PDF files under 50MB are accepted.')
      return
    }
    if (accepted[0]) setFile(accepted[0])
  }, [])

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { 'application/pdf': ['.pdf'] },
    maxSize: 500 * 1024 * 1024,
    multiple: false,
  })

  const handleUpload = async () => {
    if (!file) return
    setUploading(true)
    setError('')
    try {
      const { data } = await reportsApi.upload(file)
      navigate(`/reports/${data.report_id}`)
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Upload failed')
      setUploading(false)
    }
  }

  return (
    <div className="p-8 max-w-2xl">
      <h1 className="text-2xl font-bold text-gray-900 mb-1">Upload SOC2 Report</h1>
      <p className="text-gray-500 text-sm mb-6">Upload a PDF and our AI will extract all key compliance data automatically.</p>

      <div
        {...getRootProps()}
        className={`border-2 border-dashed rounded-2xl p-12 text-center cursor-pointer transition-all ${
          isDragActive
            ? 'border-blue-500 bg-blue-50'
            : file
            ? 'border-green-400 bg-green-50'
            : 'border-gray-300 hover:border-blue-400 hover:bg-gray-50'
        }`}
      >
        <input {...getInputProps()} />
        {file ? (
          <>
            <CheckCircle className="mx-auto text-green-500 mb-3" size={40} />
            <p className="font-semibold text-green-700">{file.name}</p>
            <p className="text-sm text-green-600 mt-1">{(file.size / 1024 / 1024).toFixed(2)} MB — Ready to analyze</p>
          </>
        ) : (
          <>
            <Upload className={`mx-auto mb-3 ${isDragActive ? 'text-blue-500' : 'text-gray-400'}`} size={40} />
            <p className="font-semibold text-gray-700">
              {isDragActive ? 'Drop the PDF here' : 'Drag & drop your SOC2 PDF'}
            </p>
            <p className="text-sm text-gray-400 mt-1">or click to browse — PDF files up to 500MB</p>
          </>
        )}
      </div>

      {error && (
        <div className="mt-4 flex items-center gap-2 p-3 bg-red-50 border border-red-200 rounded-lg text-red-700 text-sm">
          <AlertCircle size={16} />
          {error}
        </div>
      )}

      <div className="mt-6 flex gap-3">
        <button
          onClick={handleUpload}
          disabled={!file || uploading}
          className="px-6 py-2.5 bg-[#0d1f3c] text-white rounded-lg font-medium text-sm hover:bg-[#1e3a6e] transition-colors disabled:opacity-50"
        >
          {uploading ? 'Uploading...' : 'Analyze Report'}
        </button>
        {file && !uploading && (
          <button
            onClick={() => setFile(null)}
            className="px-4 py-2.5 border border-gray-300 text-gray-600 rounded-lg text-sm hover:bg-gray-50 transition-colors"
          >
            Clear
          </button>
        )}
      </div>

      <div className="mt-8 p-4 bg-blue-50 rounded-xl border border-blue-100">
        <p className="text-sm font-semibold text-blue-800 mb-2">What gets extracted</p>
        <ul className="text-sm text-blue-700 space-y-1">
          <li>• Report type, audit period, and organization details</li>
          <li>• All controls tested with pass/fail/exception status</li>
          <li>• Exceptions and deviations with severity ratings</li>
          <li>• Complementary User Entity Controls (CUECs)</li>
          <li>• Subservice organizations and carve-out details</li>
          <li>• Risk areas and executive findings summary</li>
        </ul>
      </div>
    </div>
  )
}
