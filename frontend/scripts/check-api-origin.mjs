// Next.js embeds this value in the browser bundle at build time.
const value = process.env.NEXT_PUBLIC_API_URL;
const url = URL.parse(value ?? "");
const labels = url?.hostname.split(".") ?? [];
const suffix = labels.at(-1);
const validHost = labels.length >= 2 &&
  labels.every(label => /^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/.test(label)) &&
  /^[a-z]{2,63}$/.test(suffix) && !["localhost", "local", "internal"].includes(suffix);

if (!validHost || url.protocol !== "https:" ||
    (value !== url.origin && value !== `${url.origin}/`)) {
  console.error("Set NEXT_PUBLIC_API_URL to the public HTTPS API origin, e.g. https://api.example.org");
  process.exitCode = 1;
}
