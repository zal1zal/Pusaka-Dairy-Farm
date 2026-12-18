import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import test from "node:test";

function checkOrigin(value) {
  return spawnSync(process.execPath, ["scripts/check-api-origin.mjs"], {
    cwd: new URL("../", import.meta.url),
    env: value === undefined ? {} : { NEXT_PUBLIC_API_URL: value },
    encoding: "utf8",
  });
}

test("hosted builds accept a public HTTPS API origin", () => {
  for (const url of ["https://api.example.org", "https://pusaka-api.onrender.com/"]) {
    const result = checkOrigin(url);
    assert.equal(result.status, 0, result.stderr);
  }
});

test("hosted builds reject missing, local and malformed API origins without logging inputs", () => {
  for (const value of [
    undefined, "", "invalid", "http://api.example.org", "https://localhost:8000",
    "https://api.localhost", "https://127.0.0.1", "https://[::1]", "https://api.local",
    "https://api.example.org/api/v1", "https://api.example.org/../",
    "https://user:secret-marker@api.example.org", "https://api.example.org?secret-marker",
    "https://api.example.org#secret-marker", "https://*.example.org",
  ]) {
    const result = checkOrigin(value);
    assert.equal(result.status, 1, value);
    assert.match(result.stderr, /NEXT_PUBLIC_API_URL/);
    assert.doesNotMatch(result.stdout + result.stderr, /secret-marker/);
  }
});
