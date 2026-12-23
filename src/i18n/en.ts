import type { Textes } from './types';

export const en: Textes = {
  langue: 'en',
  page: {
    titre: 'Loïc Rabearivony · The Studio',
    description:
      '3D portfolio of Loïc Rabearivony, junior QA engineer: a bedroom studio to explore, one object at a time.',
  },
  nom: 'Loïc Rabearivony',
  menu: { titre: 'Sections', ouvrir: 'Menu', passions: 'Interests' },
  jourNuit: {
    jour: 'Day',
    nuit: 'Night',
    passerJour: 'Switch to day mode',
    passerNuit: 'Switch to night mode',
  },
  langues: {
    choisir: 'Language',
    fr: 'FR',
    en: 'EN',
    frLong: 'Français',
    enLong: 'English',
  },
  panneau: { retour: 'Back to the room', contenu: 'Content coming soon.' },
  chargement: {
    texte: 'Loading the room',
    erreur: 'The room could not be loaded.',
    reessayer: 'Try again',
  },
  sansWebgl: {
    image: 'The Studio bedroom office, three-quarter view',
    message: 'Your browser cannot display 3D: here is a picture of the room.',
  },
  scene: {
    description: '3D bedroom office. Click an object to open its section, or use the menu.',
  },
  bugs: {
    compteur: (attrapes, total) => `Bugs fixed: ${attrapes}/${total}`,
    tous: 'All bugs fixed. Nice catch!',
  },
  sections: {
    about: { titre: 'About', ancre: 'about' },
    skills: { titre: 'Skills', ancre: 'skills' },
    experience: { titre: 'Experience', ancre: 'experience' },
    projects: { titre: 'Projects', ancre: 'projects' },
    education: { titre: 'Education', ancre: 'education' },
    cv: { titre: 'Résumé', ancre: 'resume' },
    music: { titre: 'Music', ancre: 'music' },
    guitares: { titre: 'Guitar and bass', ancre: 'guitars' },
    tennis: { titre: 'Tennis', ancre: 'tennis' },
    basket: { titre: 'Basketball', ancre: 'basketball' },
    drawing: { titre: 'Drawing and 3D', ancre: 'drawing' },
    contact: { titre: 'Contact', ancre: 'contact' },
  },
};
