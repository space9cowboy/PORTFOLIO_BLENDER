import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { type Object3D, Texture } from 'three';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';

export const DOSSIER_EXPORT = join(import.meta.dirname, '..', '..', 'assets-3d', 'export');
export const FICHIER_PIECE = join(DOSSIER_EXPORT, 'room.glb');

/**
 * Lit room.glb avec le chargeur du site. Node ne décode pas les images : celle des affiches
 * est remplacée par une texture vide.
 */
export async function chargerScene(): Promise<Object3D> {
  const octets = readFileSync(FICHIER_PIECE);
  const tampon = octets.buffer.slice(octets.byteOffset, octets.byteOffset + octets.byteLength);
  const chargeur = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).register(() => ({
    name: 'sans_image',
    loadTexture: () => Promise.resolve(new Texture()),
  }));
  const gltf = await chargeur.parseAsync(tampon, '');
  return gltf.scene;
}
