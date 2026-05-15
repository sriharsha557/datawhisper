import React, { useCallback, useState } from 'react';
import { useDropzone } from 'react-dropzone';
import { CloudArrowUpIcon, DocumentIcon, ExclamationTriangleIcon } from '@heroicons/react/24/outline';
import { dataSourcesApi, handleApiError } from '../../services/api';
import { useWorkflow, WorkflowStep } from '../../contexts/WorkflowContext';
import DataPreview from './DataPreview';
import { DataSource } from '../../types';

const FileUpload: React.FC = () => {
  const { setDataSource, setError, clearError, completeStep, setStep } = useWorkflow();
  const [uploadedFile, setUploadedFile] = useState<File | null>(null);
  const [uploadedDataSource, setUploadedDataSource] = useState<DataSource | null>(null);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [localError, setLocalError] = useState<string>('');

  const onDrop = useCallback(async (acceptedFiles: File[]) => {
    if (acceptedFiles.length === 0) return;

    const file = acceptedFiles[0];
    console.log('🔍 Starting upload for file:', file.name, 'Size:', file.size);
    
    setIsUploading(true);
    setUploadProgress(0);
    setLocalError('');
    clearError();
    setUploadedFile(file);

    try {
      // Simulate upload progress
      const progressInterval = setInterval(() => {
        setUploadProgress(prev => {
          if (prev >= 90) {
            clearInterval(progressInterval);
            return 90;
          }
          return prev + 10;
        });
      }, 200);

      console.log('🔍 Calling uploadFile API...');
      const dataSource = await dataSourcesApi.uploadFile(file);
      
      clearInterval(progressInterval);
      setUploadProgress(100);

      // Debug logging
      console.log('🔍 Upload Response:', dataSource);
      console.log('🔍 Sheets found:', dataSource.sheets);
      console.log('🔍 Active sheet:', dataSource.active_sheet);
      console.log('🔍 Preview data length:', dataSource.preview_data?.length);

      // Store the uploaded data source to show preview
      setUploadedDataSource(dataSource);

      // Update workflow state
      setDataSource(dataSource);
      
      // Don't complete the step yet - wait for user to review the preview
      // The step will be completed when they click Continue after reviewing the data

    } catch (error: any) {
      console.error('🔍 Upload error:', error);
      const errorMessage = handleApiError(error);
      setLocalError(`Failed to upload file: ${errorMessage}`);
      setError(`Failed to upload file: ${errorMessage}`);
      setUploadedFile(null);
      setUploadedDataSource(null);
    } finally {
      setIsUploading(false);
      if (uploadProgress !== 100) {
        setUploadProgress(0);
      }
    }
  }, [setDataSource, setError, clearError, completeStep]);

  const { getRootProps, getInputProps, isDragActive, fileRejections } = useDropzone({
    onDrop,
    accept: {
      'text/csv': ['.csv'],
      'application/vnd.ms-excel': ['.xls'],
      'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': ['.xlsx']
    },
    maxFiles: 1,
    maxSize: 100 * 1024 * 1024, // 100MB
    disabled: isUploading
  });

  const formatFileSize = (bytes: number) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  const removeFile = () => {
    setUploadedFile(null);
    setUploadedDataSource(null);
    setUploadProgress(0);
    setLocalError('');
    clearError();
  };

  const handleSheetChange = (updatedDataSource: DataSource) => {
    setUploadedDataSource(updatedDataSource);
    setDataSource(updatedDataSource);
  };

  const handleContinue = () => {
    completeStep(WorkflowStep.DATA_CONNECTION);
    setStep(WorkflowStep.DATA_PROFILING);
  };

  return (
    <div className="w-full">
      <div
        {...getRootProps()}
        className={`
          border-2 border-dashed rounded-lg p-8 text-center cursor-pointer transition-colors
          ${isDragActive ? 'border-blue-400 bg-blue-50' : 'border-gray-300 hover:border-gray-400'}
          ${isUploading ? 'opacity-50 cursor-not-allowed' : ''}
          ${localError ? 'border-red-300 bg-red-50' : ''}
        `}
      >
        <input {...getInputProps()} />
        
        <div className="flex flex-col items-center space-y-4">
          {isUploading ? (
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
          ) : (
            <CloudArrowUpIcon className="h-12 w-12 text-gray-400" />
          )}
          
          <div>
            <p className="text-lg font-medium text-gray-900">
              {isDragActive ? 'Drop the file here' : 'Upload your data file'}
            </p>
            <p className="text-sm text-gray-500 mt-1">
              Drag and drop a CSV or Excel file, or click to browse
            </p>
            <p className="text-xs text-gray-400 mt-2">
              Supported formats: .csv, .xls, .xlsx (max 100MB)
            </p>
          </div>

          {isUploading && uploadProgress > 0 && (
            <div className="w-full max-w-xs">
              <div className="flex justify-between text-sm text-gray-600 mb-1">
                <span>Uploading...</span>
                <span>{uploadProgress}%</span>
              </div>
              <div className="w-full bg-gray-200 rounded-full h-2">
                <div
                  className="bg-blue-600 h-2 rounded-full transition-all duration-300"
                  style={{ width: `${uploadProgress}%` }}
                />
              </div>
            </div>
          )}
        </div>
      </div>

      {/* File rejection errors */}
      {fileRejections.length > 0 && (
        <div className="mt-4 p-3 bg-red-50 border border-red-200 rounded-md">
          <div className="flex">
            <ExclamationTriangleIcon className="h-5 w-5 text-red-400" />
            <div className="ml-3">
              <h3 className="text-sm font-medium text-red-800">File upload error</h3>
              <div className="mt-2 text-sm text-red-700">
                {fileRejections.map(({ file, errors }) => (
                  <div key={file.name}>
                    <p className="font-medium">{file.name}</p>
                    <ul className="list-disc list-inside">
                      {errors.map(error => (
                        <li key={error.code}>{error.message}</li>
                      ))}
                    </ul>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Upload error */}
      {localError && (
        <div className="mt-4 p-3 bg-red-50 border border-red-200 rounded-md">
          <div className="flex">
            <ExclamationTriangleIcon className="h-5 w-5 text-red-400" />
            <div className="ml-3">
              <h3 className="text-sm font-medium text-red-800">Upload failed</h3>
              <p className="mt-1 text-sm text-red-700">{localError}</p>
              <button
                onClick={() => setLocalError('')}
                className="mt-2 text-sm text-red-600 hover:text-red-800 underline"
              >
                Try again
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Uploaded file info - Show immediately after upload completes */}
      {uploadedFile && !localError && uploadProgress === 100 && (
        <div className="mt-4 p-4 bg-green-50 border border-green-200 rounded-lg">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <div className="flex-shrink-0">
                <DocumentIcon className="h-6 w-6 text-green-500" />
              </div>
              <div className="flex-1">
                <p className="text-sm font-semibold text-green-900">File Uploaded Successfully</p>
                <p className="text-sm text-green-700 mt-1">{uploadedFile.name}</p>
                <p className="text-xs text-green-600 mt-0.5">{formatFileSize(uploadedFile.size)}</p>
              </div>
            </div>
            <button
              onClick={removeFile}
              className="text-red-600 hover:text-red-800 transition-colors text-sm font-medium"
              title="Remove file"
            >
              Remove
            </button>
          </div>
        </div>
      )}

      {/* Data Preview - Show after filename confirmation */}
      {(() => {
        console.log('🔍 DataPreview Render Check:', {
          uploadedDataSource: !!uploadedDataSource,
          uploadProgress,
          localError,
          condition: uploadedDataSource && uploadProgress === 100 && !localError
        });
        if (uploadedDataSource) {
          console.log('🔍 DataSource details:', uploadedDataSource);
        }
        return uploadedDataSource && uploadProgress === 100 && !localError;
      })() && (
        <div className="mt-6 space-y-4">
          <div className="p-4 bg-blue-50 border border-blue-200 rounded-lg">
            <div className="flex items-start gap-3">
              <span className="text-2xl">📊</span>
              <div className="flex-1">
                <h3 className="text-lg font-semibold text-blue-900 mb-1">Data Preview</h3>
                <p className="text-sm text-blue-700">
                  Review your data below to ensure everything looks correct before proceeding to profiling.
                </p>
              </div>
            </div>
          </div>

          <DataPreview
            dataSource={uploadedDataSource!}
            onSheetChange={handleSheetChange}
          />

          <div className="flex justify-end pt-4">
            <button
              onClick={handleContinue}
              className="inline-flex items-center px-6 py-2 bg-blue-600 text-white font-medium rounded-lg hover:bg-blue-700 transition-colors"
            >
              Continue to Data Profiling
              <svg className="ml-2 h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
              </svg>
            </button>
          </div>
        </div>
      )}
    </div>
  );
};

export default FileUpload;