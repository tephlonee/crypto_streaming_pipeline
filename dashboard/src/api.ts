const defaultBaseUrl = "http://localhost:8000";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || defaultBaseUrl;

export type SummaryResponse = {
  product_id: string;
  current_price: number | null;
  spread: number | null;
  volatility: number | null;
  volume_24h: number | null;
};

export type MlSignal = {
  product_id: string;
  time: string;
  prediction: number;
};

export async function fetchSummary(productId: string): Promise<SummaryResponse> {
  const url = `${API_BASE_URL}/summary?product_id=${encodeURIComponent(productId)}`;
  const res = await fetch(url);
  if (!res.ok) {
    throw new Error("Failed to fetch summary");
  }
  return res.json();
}

export async function fetchMlSignals(): Promise<MlSignal[]> {
  const url = `${API_BASE_URL}/ml/signals`;
  const res = await fetch(url);
  if (!res.ok) {
    throw new Error("Failed to fetch ML signals");
  }
  return res.json();
}

export function createMlSignalsWebSocket(): WebSocket {
  const wsBase = API_BASE_URL.replace(/^http/, "ws");
  return new WebSocket(`${wsBase}/ws/ml-signals`);
}

