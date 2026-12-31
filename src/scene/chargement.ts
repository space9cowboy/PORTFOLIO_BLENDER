import type { Object3D } from 'three';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';

/**
 * Télécharge la pièce en suivant la progression, puis la lit.
 * La progression vaut null quand la taille totale est inconnue.
 */
export async function chargerPiece(
  url: string,
  surProgression: (part: number | null) => void,
  signal: AbortSignal,
): Promise<Object3D> {
  const reponse = await fetch(url, { signal });
  if (!reponse.ok || !reponse.body) throw new Error(`HTTP ${reponse.status}`);
  const total = Number(reponse.headers.get('content-length')) || 0;
  const lecteur = reponse.body.getReader();
  const morceaux: Uint8Array[] = [];
  let recu = 0;
  for (;;) {
    const { done, value } = await lecteur.read();
    if (done) break;
    morceaux.push(value);
    recu += value.byteLength;
    surProgression(total > 0 ? Math.min(0.99, recu / total) : null);
  }
  const octets = new Uint8Array(recu);
  let decalage = 0;
  for (const m of morceaux) {
    octets.set(m, decalage);
    decalage += m.byteLength;
  }
  const chargeur = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  const gltf = await chargeur.parseAsync(octets.buffer, '');
  return gltf.scene;
}
