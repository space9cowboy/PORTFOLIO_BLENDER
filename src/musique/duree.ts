/** Un temps en secondes, coupé en minutes et secondes sur deux chiffres. */
export function decouper(secondes: number): { min: number; s: string } {
  const total = Math.max(0, Math.floor(secondes));
  return { min: Math.floor(total / 60), s: String(total % 60).padStart(2, '0') };
}

/** « 1:12 » */
export function horloge(secondes: number): string {
  const { min, s } = decouper(secondes);
  return `${min}:${s}`;
}
