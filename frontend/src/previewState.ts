/** Pure generation guards for in-flight preprocessing previews. */

export interface PreviewState<T> {
  generation: number;
  preview: T | null;
}

export function invalidatePreview<T>(state: PreviewState<T>): PreviewState<T> {
  return { generation: state.generation + 1, preview: null };
}

export function shouldApplyPreview(generation: number, currentGeneration: number): boolean {
  return generation === currentGeneration;
}
