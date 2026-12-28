// Shared handling of backend failures. Services answer errors as
// { detail: { code, message } }.

export const isProbability = (v) =>
  typeof v === "number" && Number.isFinite(v) && v >= 0 && v <= 1;

export function apiErrorMessage(status, body) {
  let data = body;
  if (typeof body === "string") {
    try {
      data = JSON.parse(body);
    } catch {
      data = null;
    }
  }
  const detail = data?.detail;
  if (detail?.code === "model_unavailable") return `Model unavailable. ${detail.message}`;
  if (detail?.message) return detail.message;
  if (typeof detail === "string") return detail;
  return `The server returned an error (${status}). No result was produced.`;
}

export function networkErrorMessage(err, apiUrl) {
  // fetch() rejects with a TypeError when the service cannot be reached
  if (err instanceof TypeError) return `Could not reach the analysis service at ${apiUrl}. Is it running?`;
  return err?.message || "Analysis failed. No result was produced.";
}
