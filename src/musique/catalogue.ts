import catCaffe from '../sons/cat-caffe.mp3?url';
import countryside from '../sons/countryside.mp3?url';
import morningRain from '../sons/morning-rain.mp3?url';
import oceanside from '../sons/oceanside.mp3?url';
import rainyForest from '../sons/rainy-forest.mp3?url';

/** Un morceau du lecteur. En ajouter un : son fichier dans `src/sons`, et une entrée ici. */
export interface Morceau {
  /** Identifiant stable : il ne change plus, même si le titre change. */
  id: string;
  titre: string;
  auteur: string;
  licence: string;
  /** Page d'où vient le morceau. */
  page: string;
  /** Adresse du fichier, téléchargé seulement quand le morceau est lancé. */
  fichier: string;
  /** Durée mesurée sur le fichier, en secondes. */
  duree: number;
}

const LOFI_COMPILATION = {
  auteur: 'TAD',
  licence: 'CC0',
  page: 'https://opengameart.org/content/lofi-compilation',
};

export const CATALOGUE: readonly [Morceau, ...Morceau[]] = [
  {
    id: 'countryside',
    titre: 'Countryside',
    fichier: countryside,
    duree: 92.1,
    ...LOFI_COMPILATION,
  },
  { id: 'oceanside', titre: 'Oceanside', fichier: oceanside, duree: 102.5, ...LOFI_COMPILATION },
  {
    id: 'rainy-forest',
    titre: 'Rainy Forest',
    fichier: rainyForest,
    duree: 99.5,
    ...LOFI_COMPILATION,
  },
  { id: 'cat-caffe', titre: 'Cat caffe', fichier: catCaffe, duree: 132.9, ...LOFI_COMPILATION },
  {
    id: 'morning-rain',
    titre: 'Morning rain',
    fichier: morningRain,
    duree: 64,
    ...LOFI_COMPILATION,
  },
];

/** Morceau d'un identifiant ; le premier s'il est inconnu. */
export function morceauDe(id: string): Morceau {
  return CATALOGUE.find((m) => m.id === id) ?? CATALOGUE[0];
}

/** Morceau suivant (`pas` = 1) ou précédent (−1), en boucle. */
export function voisin(id: string, pas: 1 | -1): Morceau {
  const rang = CATALOGUE.indexOf(morceauDe(id)) + pas;
  return CATALOGUE[(rang + CATALOGUE.length) % CATALOGUE.length] ?? CATALOGUE[0];
}
