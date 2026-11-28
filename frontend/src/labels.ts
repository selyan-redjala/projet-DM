/** Keep provenance labels readable after repeated controlled experiments. */
export function compactAssessmentLabel(label: string): string {
  const segments = label
    .split(" from ")
    .map((segment) => segment.trim())
    .filter(Boolean);
  const deduplicated = segments.filter(
    (segment, index) => index === 0 || segment !== segments[index - 1],
  );
  return deduplicated.join(" from ");
}

/** Derive a new label without repeating an identical provenance prefix. */
export function deriveAssessmentLabel(prefix: string, source: string): string {
  const cleanedSource = compactAssessmentLabel(source);
  return cleanedSource ? compactAssessmentLabel(`${prefix} from ${cleanedSource}`) : prefix;
}
