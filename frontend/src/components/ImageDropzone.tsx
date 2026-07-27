"use client";

import { useMemo, useRef, useState } from "react";

interface ImageDropzoneProps {
  label: string;
  hint?: string;
  existingUrl?: string | null;
  localFile?: File | null;
  uploading?: boolean;
  onSelect: (file: File) => void;
  required?: boolean;
}

export default function ImageDropzone({
  label,
  hint,
  existingUrl,
  localFile,
  uploading,
  onSelect,
  required,
}: ImageDropzoneProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [isDragging, setIsDragging] = useState(false);

  const localPreview = useMemo(
    () => (localFile ? URL.createObjectURL(localFile) : null),
    [localFile]
  );
  const previewUrl = localPreview || existingUrl || null;
  const hasImage = !!previewUrl;

  function handleFiles(files: FileList | null) {
    if (files && files[0]) {
      onSelect(files[0]);
    }
  }

  return (
    <div className="flex flex-col gap-2">
      <div className="flex items-baseline justify-between">
        <label className="text-sm font-medium text-slate-700">
          {label}
          {required && <span className="ml-1 text-rose-500">*</span>}
        </label>
        {hasImage && !uploading && (
          <button
            type="button"
            onClick={() => inputRef.current?.click()}
            className="text-xs font-medium text-slate-400 hover:text-emerald-600"
          >
            Replace
          </button>
        )}
      </div>
      {hint && <p className="text-xs text-slate-500">{hint}</p>}

      <div
        onClick={() => inputRef.current?.click()}
        onDragOver={(e) => {
          e.preventDefault();
          setIsDragging(true);
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setIsDragging(false);
          handleFiles(e.dataTransfer.files);
        }}
        className={`group relative flex h-40 cursor-pointer flex-col items-center justify-center overflow-hidden rounded-xl border-2 border-dashed transition-colors ${
          isDragging
            ? "border-emerald-500 bg-emerald-50"
            : "border-slate-200 bg-slate-50 hover:border-slate-300 hover:bg-slate-100"
        }`}
      >
        {previewUrl ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={previewUrl}
            alt={label}
            className="h-full w-full object-cover"
          />
        ) : (
          <div className="flex flex-col items-center gap-1 px-4 text-center">
            <svg
              className="h-8 w-8 text-slate-400"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
              strokeWidth={1.5}
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                d="M3 16.5v2.25A2.25 2.25 0 005.25 21h13.5A2.25 2.25 0 0021 18.75V16.5M16.5 8.25L12 3.75m0 0L7.5 8.25M12 3.75v12"
              />
            </svg>
            <p className="text-sm text-slate-500">
              <span className="font-medium text-slate-700">
                Click to upload
              </span>{" "}
              or drag and drop
            </p>
            <p className="text-xs text-slate-400">PNG, JPG up to 10MB</p>
          </div>
        )}

        {uploading && (
          <div className="absolute inset-0 flex items-center justify-center bg-white/70">
            <span className="h-6 w-6 animate-spin rounded-full border-2 border-emerald-500 border-t-transparent" />
          </div>
        )}

        <input
          ref={inputRef}
          type="file"
          accept="image/*"
          className="hidden"
          onChange={(e) => handleFiles(e.target.files)}
        />
      </div>
    </div>
  );
}
