import { useStore } from 'zustand';
import { mesures } from '../debug';

/** Mesures du mode de contrôle (`?debug=1`). */
export function Controle() {
  const m = useStore(mesures);
  return (
    <div className="controle" aria-hidden="true">
      <div>images/s {m.ips}</div>
      <div>images {m.images}</div>
      <div>appels {m.appels}</div>
      <div>triangles {m.triangles}</div>
      <div>vue {m.vue}</div>
    </div>
  );
}
