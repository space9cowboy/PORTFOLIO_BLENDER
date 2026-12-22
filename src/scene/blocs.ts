import { Box3, Matrix4, Mesh, type Object3D, Ray, Vector3 } from 'three';

/** Triangles par bloc. */
const TAILLE_BLOC = 64;

/**
 * Accélère le lancer de rayons sur la pièce. Le décor regroupé (règle 32) forme de grands
 * maillages, que leur boîte englobante n'écarte jamais : chaque survol testerait tous leurs
 * triangles. Les triangles sont rangés par blocs de 64, dans leur ordre, et seuls les blocs
 * dont la boîte est traversée sont testés. Le résultat est le même, dans un autre ordre.
 */
export function accelererRayons(racine: Object3D): void {
  racine.traverse((o) => {
    const mesh = o as Mesh;
    if (!mesh.isMesh || Array.isArray(mesh.material)) return;
    const { index, attributes } = mesh.geometry;
    const positions = attributes.position;
    if (!index || !positions || index.count <= TAILLE_BLOC * 3) return;

    const boites: Box3[] = [];
    const p = new Vector3();
    for (let i = 0; i < index.count; i++) {
      const bloc = Math.floor(i / (TAILLE_BLOC * 3));
      const boite = (boites[bloc] ??= new Box3());
      boite.expandByPoint(p.fromBufferAttribute(positions, index.getX(i)));
    }
    // Les boîtes plates (un mur, un tapis) gardent une petite épaisseur.
    for (const b of boites) b.expandByScalar(1e-5);

    const inverse = new Matrix4();
    const rayon = new Ray();
    mesh.raycast = (lanceur, touches) => {
      inverse.copy(mesh.matrixWorld).invert();
      rayon.copy(lanceur.ray).applyMatrix4(inverse);
      const { start, count } = mesh.geometry.drawRange;
      boites.forEach((boite, bloc) => {
        if (!rayon.intersectsBox(boite)) return;
        mesh.geometry.setDrawRange(bloc * TAILLE_BLOC * 3, TAILLE_BLOC * 3);
        Mesh.prototype.raycast.call(mesh, lanceur, touches);
      });
      mesh.geometry.setDrawRange(start, count);
    };
  });
}
