export function getRiskLevel(prob) {
  const p = Number(prob ?? 0);
  if (p >= 0.7) return 'HIGH';
  if (p >= 0.4) return 'MEDIUM';
  return 'LOW';
}
