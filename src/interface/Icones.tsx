const FORMES = {
  lecture: 'M7 4.5v15l12.5-7.5Z',
  pause: 'M6.5 4.5h4v15h-4ZM13.5 4.5h4v15h-4Z',
  stop: 'M5.5 5.5h13v13h-13Z',
  precedent: 'M5 5h2.6v14H5ZM19 5v14L8.6 12Z',
  suivant: 'M16.4 5H19v14h-2.6ZM5 5v14l10.4-7Z',
};

function icone(forme: string) {
  return function Icone({ taille = 20 }: { taille?: number }) {
    return (
      <svg viewBox="0 0 24 24" width={taille} height={taille} aria-hidden="true" focusable="false">
        <path d={forme} fill="currentColor" />
      </svg>
    );
  };
}

export const IconeLecture = icone(FORMES.lecture);
export const IconePause = icone(FORMES.pause);
export const IconeStop = icone(FORMES.stop);
export const IconePrecedent = icone(FORMES.precedent);
export const IconeSuivant = icone(FORMES.suivant);
