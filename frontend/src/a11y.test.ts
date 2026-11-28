import { describe, expect, it, vi } from "vitest";
import { activateSkipLink } from "./a11y";

describe("skip link", () => {
  it("prevents the hash navigation and focuses main content", () => {
    const preventDefault = vi.fn();
    const focus = vi.fn();
    const scrollIntoView = vi.fn();
    const main = { focus, scrollIntoView } as unknown as HTMLElement;

    activateSkipLink({ preventDefault }, main);

    expect(preventDefault).toHaveBeenCalledOnce();
    expect(focus).toHaveBeenCalledOnce();
    expect(scrollIntoView).toHaveBeenCalledWith({ block: "start" });
  });

  it("does nothing when the target is missing", () => {
    const preventDefault = vi.fn();
    activateSkipLink({ preventDefault }, null);
    expect(preventDefault).not.toHaveBeenCalled();
  });
});
