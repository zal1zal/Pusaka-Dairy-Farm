import { defineConfig } from "@neon/config/v1";

export default defineConfig({
  // Declare your Neon services here
  auth: false,
  // Branch policy: per-branch tuning
  branch: (branch) => {
    if (branch.isDefault || branch.name === "development") {
      // Keep the shared development branch as long as the default branch.
      return {};
    }
    if (!branch.exists) {
      // Only new, temporary branches should expire.
      return { ttl: "7d" };
    }
    // Existing branch: no changes
    return {};
  },
});
