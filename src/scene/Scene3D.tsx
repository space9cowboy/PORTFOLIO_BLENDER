import { Canvas } from '@react-three/fiber';
import { useEffect, useState } from 'react';
import { NeutralToneMapping, type Object3D } from 'three';
import urlPiece from '../../assets-3d/export/room.glb?url';
import { useEtat, useStudio } from '../contexte';
import { estEtroit } from '../mise-en-page';
import { chargerPiece } from './chargement';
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
  const [racine, setRacine] = useState<Object3D | null>(null);
  const [densite] = useState(densiteMax);

  useEffect(() => {
    const arret = new AbortController();
    chargerPiece(
      urlPiece,
      (p) => etat.getState().definirChargement('attente', p),
      arret.signal,
    ).then(
      (scene) => {
        setRacine(scene);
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
      {racine && (
        <Canvas
          frameloop="demand"
          dpr={[1, densite]}
          shadows="percentage"
          camera={{ manual: true, fov: 10, near: 0.1, far: 200, position: [10, 10, 10] }}
          gl={{ antialias: true, toneMapping: NeutralToneMapping }}
        >
          <Studio racine={racine} />
        </Canvas>
      )}
    </div>
  );
}
