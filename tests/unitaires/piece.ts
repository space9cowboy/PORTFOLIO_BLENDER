import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import type { Object3D } from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';

export const DOSSIER_EXPORT = join(import.meta.dirname, '..', '..', 'assets-3d', 'export');
export const FICHIER_PIECE = join(DOSSIER_EXPORT, 'room.glb');

/** Lit room.glb avec le chargeur du site. */
export async function chargerScene(): Promise<Object3D> {
  const octets = readFileSync(FICHIER_PIECE);
  const tampon = octets.buffer.slice(octets.byteOffset, octets.byteOffset + octets.byteLength);
  const gltf = await new GLTFLoader().parseAsync(tampon, '');
  return gltf.scene;
}
