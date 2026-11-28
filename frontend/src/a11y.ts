export interface SkipLinkEvent {
  preventDefault(): void;
}

/**
 * Move keyboard focus to <main> without changing the hash route.
 * Hash-based routing would otherwise interpret `#main-content` as a workspace.
 */
export function activateSkipLink(
  event: SkipLinkEvent,
  main: HTMLElement | null,
): void {
  if (!main) return;
  event.preventDefault();
  main.focus();
  main.scrollIntoView?.({ block: "start" });
}
