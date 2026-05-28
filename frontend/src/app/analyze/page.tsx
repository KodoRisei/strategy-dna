"use client";

import { useCallback, useState } from "react";
import { useDropzone } from "react-dropzone";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { apiClient } from "@/lib/api-client";
import { useUpload } from "@/hooks/useUpload";
import { cn } from "@/lib/utils";

export default function AnalyzePage() {
  const router = useRouter();
  const { files, addFiles, removeFile, uploadAll, isUploading } = useUpload();
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const onDrop = useCallback(
    (accepted: File[]) => {
      addFiles(accepted);
      setError(null);
    },
    [addFiles]
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      "image/*": [".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp"],
      "text/csv": [".csv"],
      "text/html": [".html", ".htm"],
    },
    maxSize: 50 * 1024 * 1024,
  });

  const handleSubmit = async () => {
    if (files.length === 0) {
      setError("Please add at least one file");
      return;
    }

    setIsSubmitting(true);
    setError(null);

    try {
      // Step 1: Create analysis record to get the ID
      const analysis = await apiClient.post<{ analysis_id: string }>("/v1/analyses", {});
      const analysisId = analysis.analysis_id;

      // Step 2: Upload all files linked to this analysis
      await uploadAll(analysisId);

      // Step 3: Start the pipeline (after uploads complete)
      await apiClient.post(`/v1/analyses/${analysisId}/start`, {});

      router.push(`/analyze/${analysisId}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to start analysis");
      setIsSubmitting(false);
    }
  };

  return (
    <main className="min-h-screen">
      <nav className="border-b border-gray-800 px-6 py-4 flex items-center justify-between">
        <Link href="/" className="font-mono font-bold text-lg text-brand-500 tracking-tight">
          StrategyDNA
        </Link>
      </nav>

      <div className="max-w-2xl mx-auto px-6 py-12">
        <h1 className="text-2xl font-bold text-white mb-2">New Analysis</h1>
        <p className="text-gray-400 text-sm mb-8">
          Upload equity curve images, backtest screenshots, or CSV data files.
        </p>

        {/* Drop zone */}
        <div
          {...getRootProps()}
          className={cn(
            "border-2 border-dashed rounded-xl p-12 text-center cursor-pointer transition-colors",
            isDragActive
              ? "border-brand-500 bg-brand-500/5"
              : "border-gray-700 hover:border-gray-500"
          )}
        >
          <input {...getInputProps()} />
          <div className="text-4xl mb-4">📂</div>
          <p className="text-white font-medium mb-1">
            {isDragActive ? "Drop files here" : "Drag & drop files"}
          </p>
          <p className="text-gray-500 text-sm">
            PNG, JPG, WebP, CSV, HTML — up to 50MB each
          </p>
        </div>

        {/* File list */}
        {files.length > 0 && (
          <div className="mt-4 space-y-2">
            {files.map((f, i) => (
              <div
                key={i}
                className="panel px-4 py-3 flex items-center justify-between text-sm"
              >
                <div className="flex items-center gap-3">
                  <span className="text-lg">{getFileIcon(f.file.type)}</span>
                  <div>
                    <div className="text-white font-medium truncate max-w-[280px]">
                      {f.file.name}
                    </div>
                    <div className="text-gray-500 text-xs">
                      {(f.file.size / 1024).toFixed(0)} KB
                    </div>
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  {f.status === "done" && <span className="text-green-500 text-xs">✓ Uploaded</span>}
                  {f.status === "error" && (
                    <span className="text-red-400 text-xs">{f.error}</span>
                  )}
                  <button
                    onClick={() => removeFile(i)}
                    className="text-gray-500 hover:text-red-400 transition-colors"
                  >
                    ✕
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}

        {error && (
          <div className="mt-4 bg-red-900/30 border border-red-700 rounded-lg px-4 py-3 text-red-300 text-sm">
            {error}
          </div>
        )}

        <button
          onClick={handleSubmit}
          disabled={files.length === 0 || isSubmitting || isUploading}
          className={cn(
            "mt-6 w-full py-3 rounded-lg font-medium transition-colors",
            files.length === 0 || isSubmitting || isUploading
              ? "bg-gray-800 text-gray-500 cursor-not-allowed"
              : "bg-brand-600 hover:bg-brand-700 text-white"
          )}
        >
          {isSubmitting || isUploading ? "Starting analysis…" : "Start Analysis →"}
        </button>

        <p className="mt-4 text-center text-xs text-gray-600">
          Analysis typically takes 15–45 seconds depending on file type.
        </p>
      </div>
    </main>
  );
}

function getFileIcon(mime: string): string {
  if (mime.startsWith("image/")) return "🖼️";
  if (mime.includes("csv")) return "📊";
  if (mime.includes("html")) return "📄";
  return "📁";
}
