const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

class ApiError extends Error {
  constructor(
    public status: number,
    message: string
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const url = `${API_BASE}${path}`;
  const response = await fetch(url, {
    headers: { "Content-Type": "application/json", ...init?.headers },
    ...init,
  });

  if (!response.ok) {
    const text = await response.text().catch(() => "Unknown error");
    let message = text;
    try {
      const json = JSON.parse(text);
      message = json.detail || text;
    } catch {}
    throw new ApiError(response.status, message);
  }

  return response.json() as Promise<T>;
}

export const apiClient = {
  get: <T>(path: string) => request<T>(path, { method: "GET" }),
  post: <T>(path: string, body?: unknown) =>
    request<T>(path, {
      method: "POST",
      body: body !== undefined ? JSON.stringify(body) : undefined,
    }),

  uploadArtifact: async (file: File, analysisId: string) => {
    const url = `${API_BASE}/v1/artifacts/upload?analysis_id=${analysisId}`;
    const formData = new FormData();
    formData.append("file", file);

    const response = await fetch(url, { method: "POST", body: formData });
    if (!response.ok) {
      const text = await response.text().catch(() => "Upload failed");
      throw new ApiError(response.status, text);
    }
    return response.json();
  },
};

export { ApiError };
