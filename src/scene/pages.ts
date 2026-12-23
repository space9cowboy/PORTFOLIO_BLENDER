import { BufferAttribute, type Mesh, type Object3D, Triangle, Vector2, Vector3 } from 'three';
import { maillages } from './lecture';

/**
 * Lumière des pages qui tournent. Au repos, le dos d'une page et ce qu'elle couvre sont
 * cachés : la carte de lumière y est noire, et la page tournée découvrirait deux pages
 * noires. Ces faces lisent donc la lumière du dessus de la page, au même endroit. Seule la
 * carte UV de lumière change, une fois, au chargement : ni objet ni appel de dessin en plus.
 */
export function eclairerSousLesPages(racine: Object3D): void {
  racine.traverse((page) => {
    if (page.userData.pf_anim !== 'page' || !page.parent) return;
    const dessus = lireDessus(page);
    if (!dessus) return;
    const deLaPage = maillages(page);
    for (const m of deLaPage) reporter(m, dessus, new Vector3(), -1);
    for (const m of maillages(page.parent)) {
      if (!deLaPage.includes(m)) reporter(m, dessus, page.position, 1);
    }
  });
}

interface Dessus {
  /** Plus grand triangle du dessus de la page, et sa place dans la carte de lumière. */
  triangle: Triangle;
  uv: [Vector2, Vector2, Vector2];
  min: Vector3;
  max: Vector3;
}

function lireDessus(page: Object3D): Dessus | null {
  let meilleur: Dessus | null = null;
  let aire = 0;
  const normale = new Vector3();
  for (const { geometry } of maillages(page)) {
    const { position, uv1 } = geometry.attributes;
    const { index } = geometry;
    if (!position || !uv1 || !index) continue;
    geometry.computeBoundingBox();
    for (let i = 0; i < index.count; i += 3) {
      const [a, b, c] = [index.getX(i), index.getX(i + 1), index.getX(i + 2)];
      const triangle = new Triangle(
        new Vector3().fromBufferAttribute(position, a),
        new Vector3().fromBufferAttribute(position, b),
        new Vector3().fromBufferAttribute(position, c),
      );
      if (triangle.getNormal(normale).y < 0.9 || triangle.getArea() <= aire) continue;
      aire = triangle.getArea();
      const lire = (k: number) => new Vector2(uv1.getX(k), uv1.getY(k));
      meilleur = {
        triangle,
        uv: [lire(a), lire(b), lire(c)],
        min: geometry.boundingBox?.min.clone() ?? new Vector3(),
        max: geometry.boundingBox?.max.clone() ?? new Vector3(),
      };
    }
  }
  return meilleur;
}

/** Donne aux faces tournées vers `sens` (+1 : haut, −1 : bas), sous la page, sa lumière. */
function reporter(mesh: Mesh, dessus: Dessus, origine: Vector3, sens: 1 | -1): void {
  const { position, normal, uv1 } = mesh.geometry.attributes;
  if (!position || !normal || !uv1) return;
  const { triangle, uv, min, max } = dessus;
  const neuf = new Float32Array(uv1.count * 2);
  const p = new Vector3();
  const poids = new Vector3();
  /** Bord toléré : la page couverte dépasse un peu de celle qui tourne. */
  const bord = 0.005;
  /** Distance sous la page au-delà de laquelle une face n'est plus la page du dessous. */
  const profondeur = 0.005;
  for (let i = 0; i < uv1.count; i++) {
    neuf.set([uv1.getX(i), uv1.getY(i)], 2 * i);
    if (normal.getY(i) * sens < 0.9) continue;
    p.fromBufferAttribute(position, i).sub(origine);
    if (p.y < triangle.a.y - profondeur) continue;
    if (p.x < min.x - bord || p.x > max.x + bord) continue;
    if (p.z < min.z - bord || p.z > max.z + 0.001) continue;
    p.set(
      Math.min(max.x, Math.max(min.x, p.x)),
      triangle.a.y,
      Math.min(max.z, Math.max(min.z, p.z)),
    );
    if (!triangle.getBarycoord(p, poids)) continue;
    const place = new Vector2()
      .addScaledVector(uv[0], poids.x)
      .addScaledVector(uv[1], poids.y)
      .addScaledVector(uv[2], poids.z);
    neuf.set([place.x, place.y], 2 * i);
  }
  mesh.geometry.setAttribute('uv1', new BufferAttribute(neuf, 2));
}
