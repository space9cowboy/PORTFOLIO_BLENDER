import type { Textes } from './types';

export const fr: Textes = {
  langue: 'fr',
  page: {
    titre: 'Loïc Rabearivony · Le Studio',
    description:
      'Portfolio en 3D de Loïc Rabearivony, QA Engineer junior : une chambre-bureau à explorer, objet par objet.',
  },
  nom: 'Loïc Rabearivony',
  menu: { titre: 'Sections', ouvrir: 'Menu', passions: 'Passions' },
  jourNuit: {
    jour: 'Jour',
    nuit: 'Nuit',
    passerJour: 'Passer en mode jour',
    passerNuit: 'Passer en mode nuit',
  },
  langues: {
    choisir: 'Langue',
    fr: 'FR',
    en: 'EN',
    frLong: 'Français',
    enLong: 'English',
  },
  panneau: { retour: 'Retour à la pièce', contenu: 'Contenu à venir.' },
  chargement: {
    texte: 'Chargement de la pièce',
    erreur: 'La pièce n’a pas pu être chargée.',
    reessayer: 'Réessayer',
  },
  sansWebgl: {
    image: 'La chambre-bureau du Studio, vue de trois quarts',
    message: 'Votre navigateur n’affiche pas la 3D : voici une image de la pièce.',
  },
  scene: {
    description:
      'Chambre-bureau en 3D. Cliquez sur un objet pour ouvrir sa section, ou utilisez le menu.',
  },
  bugs: {
    compteur: (attrapes, total) => `Bugs corrigés : ${attrapes}/${total}`,
    tous: 'Tous les bugs sont corrigés. Bien vu !',
  },
  sections: {
    about: { titre: 'À propos', ancre: 'a-propos' },
    skills: { titre: 'Compétences', ancre: 'competences' },
    experience: { titre: 'Expériences', ancre: 'experiences' },
    projects: { titre: 'Projets', ancre: 'projets' },
    education: { titre: 'Formation', ancre: 'formation' },
    cv: { titre: 'CV', ancre: 'cv' },
    music: { titre: 'Musique', ancre: 'musique' },
    guitares: { titre: 'Guitare et basse', ancre: 'guitares' },
    tennis: { titre: 'Tennis', ancre: 'tennis' },
    basket: { titre: 'Basket', ancre: 'basket' },
    drawing: { titre: 'Dessin et 3D', ancre: 'dessin' },
    contact: { titre: 'Contact', ancre: 'contact' },
  },
};
