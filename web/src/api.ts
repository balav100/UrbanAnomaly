export type Station = {
  name: string; latitude: number | null; longitude: number | null;
  observations: number; alerts: number; scored: number;
};
export type Signal = {
  station: string; timestamp: string; score: number; profile: string;
  drivers: {metric: string; value: number; baseline: number; deviation: number}[];
};
export type Result = {
  quality: {input_rows: number; aligned_rows: number; merged_rows: number; coverage: Record<string, number>};
  baseline_end: string; observed_from: string; observed_to: string;
  baseline_rows: number; scored_rows: number; excluded_later: number; threshold: number;
  alert_count: number; stations: Station[]; events: Signal[];
  correlations: {left: string; right: string; rho: number; n: number}[];
  timeline: {timestamp: string; scored: number; alerts: number}[];
};

export const labels: Record<string, string> = {
  pm25: 'PM₂.₅', temperature: 'Temperature', wind: 'Wind speed', rain: 'Rainfall',
  traffic: 'Traffic', mobility: 'Mobility',
};
export const number = new Intl.NumberFormat('en');
export function date(iso: string, time = false) {
  return new Intl.DateTimeFormat('en-GB', {
    day: 'numeric', month: 'short', ...(time ? {hour: '2-digit', minute: '2-digit'} : {year: 'numeric'}),
    timeZone: 'UTC',
  }).format(new Date(iso));
}

export async function run(rate: string, files: File[], signal: AbortSignal): Promise<Result> {
  if (files.length > 4 || files.reduce((bytes, file) => bytes + file.size, 0) + Math.max(files.length - 1, 0) > 2_000_000) {
    throw new Error('Select up to four CSV files with a combined size of at most 2 MB.');
  }
  if (files.some(file => !file.name.toLowerCase().endsWith('.csv'))) throw new Error('Select CSV files.');
  const feeds = await Promise.all(files.map(file => file.text()));
  if (feeds.some(feed => feed.includes('\x1e'))) throw new Error('CSV files contain an unsupported control character.');
  const options = files.length ? {
    method: 'POST', headers: {'Content-Type': 'text/csv'}, body: feeds.join('\x1e'),
  } : {};
  const response = await fetch(`/api/${files.length ? 'analyze' : 'sample'}?sensitivity=${rate}`, {...options, signal});
  if (!response.ok) {
    const payload = await response.json().catch(() => ({}));
    throw new Error(typeof payload.detail === 'string' ? payload.detail : `Analysis failed (HTTP ${response.status}).`);
  }
  return response.json();
}
