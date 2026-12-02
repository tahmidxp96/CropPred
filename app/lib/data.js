// Every data file URL carries the build id, so a new deploy fetches fresh JSON while
// repeat visits within one deploy are served from the browser and CDN cache.
const basePath = process.env.NEXT_PUBLIC_BASE_PATH || "";
const buildId = process.env.NEXT_PUBLIC_BUILD_ID || "dev";

export function dataUrl(name) {
  return `${basePath}/data/${name}?v=${buildId}`;
}

export async function fetchData(name) {
  const res = await fetch(dataUrl(name));
  if (!res.ok) throw new Error(`${name} could not be loaded (HTTP ${res.status}).`);
  return res.json();
}

export const KIND_LABELS = {
  fitted: "Fitted (year used in training)",
  out_of_sample: "Held-out prediction",
  nowcast: "Nowcast from that year's weather",
  forecast: "Scenario forecast",
};
