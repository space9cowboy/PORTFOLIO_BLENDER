import { Material, Mesh, MeshLambertMaterial, MeshStandardMaterial, Object3D } from 'three';
import { maillages } from './lecture';

/**
 * Surbrillance au survol : les matériaux sont partagés entre objets, on n'éclaircit
 * donc jamais le matériau d'origine, mais une copie, échangée le temps du survol.
 */
let copies = new WeakMap<Material, Material>();
const origines = new Map<Mesh, Material | Material[]>();

function eclairci(m: Material): Material {
  let c = copies.get(m);
  if (!c) {
    c = m.clone();
    if (c instanceof MeshLambertMaterial || c instanceof MeshStandardMaterial) {
      c.emissive = c.emissive
        .clone()
        .multiplyScalar(c.emissiveIntensity)
        .add(c.color.clone().multiplyScalar(0.28));
      c.emissiveIntensity = 1;
      // Pochettes : on éclaircit leur image, pas le blanc qui la porte.
      c.emissiveMap = c.map;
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

/** Refait les copies après un changement des matériaux d'origine (jour ou nuit). */
export function rafraichir(): void {
  copies = new WeakMap();
  for (const [mesh, m] of origines) {
    mesh.material = Array.isArray(m) ? m.map(eclairci) : eclairci(m);
  }
}

export function eteindre(): void {
  for (const [mesh, m] of origines) mesh.material = m;
  origines.clear();
}
