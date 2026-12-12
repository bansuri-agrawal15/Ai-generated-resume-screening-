import { useRef, useState } from 'react';
import { UploadCloud, FileText, Trash2, AlertCircle } from 'lucide-react';

const ACCEPTED_EXTENSIONS = ['.pdf', '.docx', '.doc'];
const MAX_FILE_BYTES = 5 * 1024 * 1024; // 5 MB

function formatBytes(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export default function ResumeUpload({ files, onFilesChange, disabled = false }) {
  const inputRef = useRef(null);
  const [isDragging, setIsDragging] = useState(false);
  const [uploadError, setUploadError] = useState('');

  const validateAndAddFiles = (incomingList) => {
    setUploadError('');
    const incoming = Array.from(incomingList || []);
    if (!incoming.length) return;

    const validFiles = [];
    const errors = [];

    incoming.forEach((file) => {
      const lower = file.name.toLowerCase();
      const hasValidExt = ACCEPTED_EXTENSIONS.some((ext) => lower.endsWith(ext));
      if (!hasValidExt) {
        errors.push(`"${file.name}" is not a PDF or DOCX file.`);
        return;
      }
      if (file.size > MAX_FILE_BYTES) {
        errors.push(`"${file.name}" exceeds the 5 MB file limit.`);
        return;
      }
      const alreadyExists = files.some(
        (existing) =>
          existing.name === file.name && existing.size === file.size
      );
      if (!alreadyExists) {
        validFiles.push(file);
      }
    });

    if (errors.length) {
      setUploadError(errors[0]);
    }

    if (validFiles.length) {
      onFilesChange([...files, ...validFiles]);
    }
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    if (!disabled) setIsDragging(true);
  };

  const handleDragLeave = (e) => {
    e.preventDefault();
    setIsDragging(false);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setIsDragging(false);
    if (disabled) return;
    validateAndAddFiles(e.dataTransfer.files);
  };

  const handleRemoveFile = (indexToRemove) => {
    setUploadError('');
    onFilesChange(files.filter((_, idx) => idx !== indexToRemove));
  };

  return (
    <div className="space-y-5">
      <div
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
        className={`rounded-2xl border-2 border-dashed p-8 text-center transition-colors ${
          isDragging
            ? 'border-[#0B3B2C] bg-[#EFF5F1]'
            : 'border-[rgba(16,32,25,0.18)] bg-[#F7F9F7] hover:border-[#52B788]'
        } ${disabled ? 'opacity-60 pointer-events-none' : ''}`}
      >
        <input
          ref={inputRef}
          type="file"
          multiple
          accept=".pdf,.doc,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
          onChange={(e) => {
            validateAndAddFiles(e.target.files);
            e.target.value = '';
          }}
          className="hidden"
        />

        <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-[#D8F3DC] text-[#0B3B2C]">
          <UploadCloud size={22} />
        </div>

        <h3 className="mt-4 font-display text-base font-semibold text-[#102019]">
          Drag and drop candidate resumes here
        </h3>
        <p className="mt-1.5 text-sm text-[#43574D]">
          Supports PDF and DOCX files up to 5 MB per resume.
        </p>

        <div className="mt-5">
          <button
            type="button"
            disabled={disabled}
            onClick={() => inputRef.current?.click()}
            className="inline-flex items-center justify-center rounded-xl px-5 py-2.5 text-sm font-medium HireNexus-btn-secondary"
          >
            Browse Files
          </button>
        </div>
      </div>

      {uploadError && (
        <div
          role="alert"
          className="flex items-start gap-2.5 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800"
        >
          <AlertCircle size={17} className="mt-0.5 shrink-0" />
          <span>{uploadError}</span>
        </div>
      )}

      {files.length > 0 && (
        <div className="rounded-2xl border border-[rgba(16,32,25,0.09)] bg-white overflow-hidden">
          <div className="flex items-center justify-between border-b border-[rgba(16,32,25,0.08)] bg-[#F7F9F7] px-5 py-3">
            <span className="text-xs font-semibold text-[#0B3B2C] tabular-nums">
              Uploaded Files ({files.length})
            </span>
            <button
              type="button"
              disabled={disabled}
              onClick={() => onFilesChange([])}
              className="text-xs font-medium text-[#6C7F75] hover:text-red-700"
            >
              Clear All
            </button>
          </div>

          <ul className="divide-y divide-[rgba(16,32,25,0.07)]">
            {files.map((file, idx) => {
              const ext = file.name.split('.').pop()?.toUpperCase() || 'FILE';
              return (
                <li
                  key={`${file.name}-${file.size}`}
                  className="flex items-center justify-between gap-4 px-5 py-3.5"
                >
                  <div className="flex items-center gap-3 min-w-0">
                    <span className="inline-flex h-9 w-9 items-center justify-center rounded-xl bg-[#EFF5F1] text-[#0B3B2C] shrink-0">
                      <FileText size={17} />
                    </span>
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium text-[#102019]">
                        {file.name}
                      </p>
                      <p className="text-xs text-[#6C7F75] font-mono-tabular">
                        {ext} · {formatBytes(file.size)}
                      </p>
                    </div>
                  </div>

                  <button
                    type="button"
                    disabled={disabled}
                    onClick={() => handleRemoveFile(idx)}
                    aria-label={`Remove ${file.name}`}
                    className="inline-flex h-8 w-8 items-center justify-center rounded-lg text-[#6C7F75] hover:bg-red-50 hover:text-red-700 transition-colors shrink-0"
                  >
                    <Trash2 size={16} />
                  </button>
                </li>
              );
            })}
          </ul>
        </div>
      )}
    </div>
  );
}
