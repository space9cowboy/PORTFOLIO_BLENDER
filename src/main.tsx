import '@fontsource/inter/latin-400.css';
import '@fontsource/inter/latin-600.css';
import './styles.css';
import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { App } from './App';
import { langueDuChemin, sectionDeLAncre } from './adresses';
import { ContexteStudio } from './contexte';
import { modeControle } from './debug';
import { creerEtat } from './etat';
import { Navigation } from './navigation';

function webglDisponible(): boolean {
  try {
    const c = document.createElement('canvas');
    return Boolean(c.getContext('webgl2') ?? c.getContext('webgl'));
  } catch {
    return false;
  }
}

const langue = langueDuChemin(location.pathname) ?? 'fr';
const etat = creerEtat(langue, sectionDeLAncre(location.hash, langue));
const webgl = webglDisponible();
if (!webgl) {
  etat.getState().definirChargement('sans-webgl');
  etat.getState().definirNuitPrete(); // aucune carte de lumière à attendre
}
const contexte = { etat, navigation: new Navigation(etat), debug: modeControle(location.search) };

const racine = document.getElementById('app');
if (racine) {
  createRoot(racine).render(
    <StrictMode>
      <ContexteStudio.Provider value={contexte}>
        <App webgl={webgl} />
      </ContexteStudio.Provider>
    </StrictMode>,
  );
}
