export interface HealthResponse {
  status: string;
}

export async function fetchHealth(baseUrl: string): Promise<HealthResponse> {
  const response = await fetch(`${baseUrl}/health`);
  return response.json() as Promise<HealthResponse>;
}
