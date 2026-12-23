import { useEffect } from 'react';
import { useEtat, useStudio } from './contexte';
import { TEXTES } from './i18n';
import { Chargement } from './interface/Chargement';
import { Compteur } from './interface/Compteur';
import { Controle } from './interface/Controle';
import { Entete } from './interface/Entete';
import { Etiquette } from './interface/Etiquette';
import { ImageRepli } from './interface/ImageRepli';
import { Panneau } from './interface/Panneau';
import { Scene3D } from './scene/Scene3D';

export function App({ webgl }: { webgl: boolean }) {
  const { navigation, debug } = useStudio();
  const langue = useEtat((e) => e.langue);
  const nuit = useEtat((e) => e.nuit);
  const section = useEtat((e) => e.section);

  useEffect(() => navigation.demarrer(), [navigation]);

  return (
    <div className={`studio${nuit ? ' studio-nuit' : ''}${section ? ' avec-panneau' : ''}`}>
      <Entete />
      <main tabIndex={-1} aria-label={TEXTES[langue].scene.description}>
        {webgl ? <Scene3D /> : <ImageRepli />}
        <Chargement />
        <Etiquette />
      </main>
      <Panneau />
      <Compteur />
      {debug && <Controle />}
    </div>
  );
}
