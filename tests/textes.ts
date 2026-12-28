/** Toutes les chaînes d'un contenu, dans l'ordre où il les déclare. */
export function chaines(valeur: unknown): string[] {
  if (typeof valeur === 'string') return [valeur];
  if (valeur && typeof valeur === 'object') return Object.values(valeur).flatMap(chaines);
  return [];
}
