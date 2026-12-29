import type { MouseEvent } from 'react';

/** Un clic simple est pris en charge par l'application ; un clic avec modificateur reste un lien. */
export function clicSimple(ev: MouseEvent): boolean {
  return !(ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey || ev.button !== 0);
}
