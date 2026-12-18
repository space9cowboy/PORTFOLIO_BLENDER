import { Color, Material, Mesh, MeshStandardMaterial, Object3D } from 'three';
import { maillages } from './lecture';

/**
 * Surbrillance au survol : les matériaux sont partagés entre objets, on n'éclaircit
 * donc jamais le matériau d'origine, mais une copie, échangée le temps du survol.
 */
const copies = new WeakMap<Material, Material>();
const origines = new Map<Mesh, Material | Material[]>();

function eclairci(m: Material): Material {
  let c = copies.get(m);
  if (!c) {
    c = m.clone();
    if (c instanceof MeshStandardMaterial) {
      c.emissive = c.emissive.clone().add(new Color().copy(c.color).multiplyScalar(0.28));
    }
    copies.set(m, c);
  }
  return c;
}

export function allumer(racine: Object3D): void {
  for (const mesh of maillages(racine)) {
    if (origines.has(mesh)) continue;
    origines.set(mesh, mesh.material);
    mesh.material = Array.isArray(mesh.material)
      ? mesh.material.map(eclairci)
      : eclairci(mesh.material);
  }
}

export function eteindre(): void {
  for (const [mesh, m] of origines) mesh.material = m;
  origines.clear();
}
