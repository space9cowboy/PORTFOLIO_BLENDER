import { Canvas } from '@react-three/fiber';
import { useEffect, useState } from 'react';
import { NoToneMapping, type Object3D, type Texture } from 'three';
import urlPiece from '../../assets-3d/export/room.glb?url';
import { useEtat, useStudio } from '../contexte';
import { estEtroit } from '../mise-en-page';
import { chargerPiece } from './chargement';
import { chargerCarte } from './eclairage';
import { Studio } from './Studio';

/** Densité de pixels : 2 au plus sur ordinateur, 1,5 au plus sur téléphone. */
function densiteMax(): number {
  const telephone = window.matchMedia('(pointer: coarse)').matches || estEtroit(window.innerWidth);
  return telephone ? 1.5 : 2;
}

export function Scene3D() {
  const { etat } = useStudio();
  const essai = useEtat((e) => e.essai);
  const description = useEtat((e) => e.langue);
  const [piece, setPiece] = useState<{ racine: Object3D; carteJour: Texture } | null>(null);
  const [densite] = useState(densiteMax);

  useEffect(() => {
    const arret = new AbortController();
    // La pièce et sa lumière de jour arrivent ensemble ; celle de nuit suit l'affichage.
    Promise.all([
      chargerPiece(urlPiece, (p) => etat.getState().definirChargement('attente', p), arret.signal),
      chargerCarte('jour'),
    ]).then(
      ([racine, carteJour]) => {
        if (arret.signal.aborted) return;
        setPiece({ racine, carteJour });
        etat.getState().definirChargement('pret', 1);
      },
      (erreur: unknown) => {
        if (arret.signal.aborted) return;
        console.warn('Pièce non chargée :', erreur);
        etat.getState().definirChargement('erreur');
      },
    );
    return () => arret.abort();
  }, [essai, etat]);

  return (
    <div className="scene" data-langue={description}>
      {piece && (
        <Canvas
          frameloop="demand"
          dpr={[1, densite]}
          camera={{ manual: true, fov: 10, near: 0.1, far: 200, position: [10, 10, 10] }}
          // Aucune courbe de ton : la couleur affichée est couleur × carte, comme dans Blender.
          gl={{ antialias: true, toneMapping: NoToneMapping }}
        >
          <Studio racine={piece.racine} carteJour={piece.carteJour} />
        </Canvas>
      )}
    </div>
  );
}
