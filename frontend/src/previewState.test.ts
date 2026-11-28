import { describe, expect, it } from "vitest";
import { invalidatePreview, shouldApplyPreview } from "./previewState";

describe("preprocessing preview invalidation", () => {
  it("clears the old preview and bumps the generation when inputs change", () => {
    const stale = { generation: 0, preview: { input_count: 1 } };
    const current = invalidatePreview(stale);

    expect(current.preview).toBeNull();
    expect(current.generation).toBe(1);
    expect(shouldApplyPreview(0, current.generation)).toBe(false);
    expect(shouldApplyPreview(1, current.generation)).toBe(true);
  });

  it("keeps the same generation when nothing changed", () => {
    expect(shouldApplyPreview(4, 4)).toBe(true);
  });
});
