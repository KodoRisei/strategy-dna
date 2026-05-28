"use client";

import { useState, useCallback } from "react";
import { apiClient, ApiError } from "@/lib/api-client";

interface FileUploadState {
  file: File;
  progress: number;
  status: "pending" | "uploading" | "done" | "error";
  artifactId?: string;
  error?: string;
}

export function useUpload() {
  const [files, setFiles] = useState<FileUploadState[]>([]);
  const [isUploading, setIsUploading] = useState(false);

  const addFiles = useCallback((newFiles: File[]) => {
    setFiles((prev) => [
      ...prev,
      ...newFiles.map((f) => ({ file: f, progress: 0, status: "pending" as const })),
    ]);
  }, []);

  const removeFile = useCallback((index: number) => {
    setFiles((prev) => prev.filter((_, i) => i !== index));
  }, []);

  const uploadAll = useCallback(
    async (analysisId: string): Promise<string[]> => {
      setIsUploading(true);
      const artifactIds: string[] = [];

      for (let i = 0; i < files.length; i++) {
        const fileState = files[i];
        if (fileState.status === "done" && fileState.artifactId) {
          artifactIds.push(fileState.artifactId);
          continue;
        }

        setFiles((prev) =>
          prev.map((f, idx) => (idx === i ? { ...f, status: "uploading", progress: 10 } : f))
        );

        try {
          const result = await apiClient.uploadArtifact(fileState.file, analysisId);
          setFiles((prev) =>
            prev.map((f, idx) =>
              idx === i
                ? { ...f, status: "done", progress: 100, artifactId: result.artifact_id }
                : f
            )
          );
          artifactIds.push(result.artifact_id);
        } catch (err) {
          const message = err instanceof ApiError ? err.message : "Upload failed";
          setFiles((prev) =>
            prev.map((f, idx) =>
              idx === i ? { ...f, status: "error", error: message } : f
            )
          );
        }
      }

      setIsUploading(false);
      return artifactIds;
    },
    [files]
  );

  const reset = useCallback(() => setFiles([]), []);

  return { files, addFiles, removeFile, uploadAll, isUploading, reset };
}
