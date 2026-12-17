// The words a person reads when the API cannot answer. One place, so every screen says the same.
// Each message names the problem and what to do next. No setup commands, no environment names:
// those belong in the README, not on a screen a visitor reads.

/** The server did not answer at all: Docker is off, the tunnel is down, or the network dropped. */
export const OFFLINE = "The server is offline right now. Try again later.";

const BY_STATUS: Record<number, string> = {
  401: "Your session is not valid. Reload the page.",
  403: "This action is not allowed here.",
  404: "That conversation does not exist any more. Start a new one.",
  413: "The file is too large. Try a smaller file.",
  415: "Only .xlsx files are accepted.",
  422: "A safety check stopped this request. Rephrase the question and try again.",
  429: "Too many requests, or the model limit is reached. Wait a minute, then try again.",
  502: "The answer model did not respond. Try again in a moment.",
  503: "The answer model is offline right now. Try again later.",
  521: OFFLINE, // the Cloudflare Worker answers 521 when no tunnel to the API is up
};

export function messageFor(status: number): string {
  const known = BY_STATUS[status];
  if (known) return known;
  return status >= 500 ? "The server had a problem. Try again later." : "The request failed. Try again.";
}
