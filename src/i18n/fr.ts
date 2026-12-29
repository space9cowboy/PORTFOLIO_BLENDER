import { decouper } from '../musique/duree';
import type { Textes } from './types';

const minutes = (secondes: number) => {
  const { min, s } = decouper(secondes);
  return `${min} min ${s}`;
};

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
  panneau: { retour: 'Retour à la pièce' },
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
  musique: {
    onglets: 'Musique et instruments',
    lecteur: 'Lecteur de musique',
    lecture: 'Lecture',
    pause: 'Pause',
    stop: 'Stop',
    precedent: 'Morceau précédent',
    suivant: 'Morceau suivant',
    progression: 'Position dans le morceau',
    position: (temps, duree) => `${minutes(temps)} sur ${minutes(duree)}`,
    morceaux: 'Morceaux',
    credit: (auteur, licence) => `Musique de ${auteur}, licence ${licence}.`,
    page: 'Page des morceaux',
    erreur: 'Le morceau n’a pas pu être chargé. Lecture pour réessayer.',
    couper: 'Mettre la musique en pause',
    relancer: 'Relancer la musique',
  },
  sections: {
    about: {
      titre: 'À propos',
      ancre: 'a-propos',
      contenu: {
        accroche: 'QA Engineer junior, attiré par le développement front.',
        texte:
          'Fraîchement diplômé d’un Master Architecte en Intelligence Artificielle, j’ai développé au fil de deux expériences en QA une véritable passion pour la qualité logicielle et le développement front-end. Rigoureux et curieux, je cherche un CDI de QA ou de développeur front. Je suis disponible immédiatement.',
      },
    },
    skills: {
      titre: 'Compétences',
      ancre: 'competences',
      contenu: {
        qa: {
          titre: 'QA / Test',
          elements: ['Playwright', 'Testim', 'Cucumber', 'Nightwatch', 'Qase', 'Gherkin'],
        },
        front: {
          titre: 'Front-end',
          elements: ['React', 'Next.js', 'TypeScript', 'JavaScript', 'Tailwind CSS'],
        },
        back: {
          titre: 'Back-end',
          elements: ['Node.js', 'Express', 'Symfony (PHP)', 'Python', 'API REST'],
        },
        data: {
          titre: 'Data / ML',
          elements: ['Machine Learning', 'Spark', 'Kafka', 'Redis', 'pipelines de données'],
        },
        outils: {
          titre: 'Outils et méthodes',
          elements: ['Git', 'GitHub', 'Jira', 'CI/CD', 'Agile', 'Scrum'],
        },
      },
    },
    experience: {
      titre: 'Expériences',
      ancre: 'experiences',
      contenu: {
        idecsi: {
          poste: 'QA Engineer (alternance)',
          lieu: 'IDECSI, Paris',
          dates: 'oct. 2025 – sept. 2026',
          points: [
            'Couverture de tests portée de 20\u00a0% à 50\u00a0% en automatisant les parcours de bout en bout avec Testim.',
            'Plus de 60 nouveaux scénarios automatisés pour sécuriser les fonctionnalités clés.',
            'Cas de test rédigés et structurés.',
            'Une quinzaine de releases validées par des campagnes de tests manuels.',
          ],
        },
        lemonway: {
          poste: 'QA Engineer (alternance)',
          lieu: 'Lemonway, Paris',
          dates: 'sept. 2024 – oct. 2025',
          points: [
            'Temps des campagnes de non-régression réduit de 50\u00a0% (Cucumber, Nightwatch).',
            'Couverture de tests d’un nouveau produit portée de 0\u00a0% à 50\u00a0%.',
            'Plus de 60 tests automatisés intégrés au pipeline CI/CD, une quinzaine de releases validées.',
            'Plans de tests (Gherkin, Qase), suivi des anomalies, critères d’acceptation avec les équipes Produit et Développement.',
          ],
        },
      },
    },
    projects: {
      titre: 'Projets',
      ancre: 'projets',
      contenu: {
        soundlab: {
          nom: 'SoundLab Analytics',
          precision: 'projet de fin d’études (société fictive)',
          paragraphes: [
            'Estime, pour des labels indépendants, la probabilité qu’un titre atteigne le quartile supérieur des écoutes de son catalogue. Le score porte sur un titre, jamais sur une personne\u00a0; les écoutes ne servent qu’à des indicateurs agrégés par titre.',
            'Données publiques (Kaggle, ListenBrainz, MusicBrainz), pseudonymisées avec un sel propre au projet avant tout stockage durable. Usage non commercial, du fait des licences de Kaggle et des étiquettes MusicBrainz.',
          ],
        },
        portfolio: {
          nom: 'Ce portfolio',
          paragraphes: [
            'Une chambre-bureau modélisée dans Blender par des scripts, affichée avec React Three Fiber et testée avec Playwright. Cinq bugs s’y cachent\u00a0: à vous de les attraper.',
          ],
        },
      },
    },
    education: {
      titre: 'Formation',
      ancre: 'formation',
      contenu: {
        diplomes: {
          ia: {
            nom: 'Master Architecte en Intelligence Artificielle',
            lieu: 'L’École Multimédia, Paris',
            dates: '2024 – 2026',
          },
          applications: {
            nom: 'Bachelor Concepteur et Développeur d’Applications',
            lieu: 'L’École Multimédia, Paris',
            dates: '2023 – 2024',
          },
          web: {
            nom: 'Développeur et Intégrateur Web',
            lieu: 'OpenClassrooms',
            dates: '2022 – 2023',
          },
          commerce: {
            nom: 'Master Management et Commerce International',
            lieu: 'Université Paris-Est Créteil',
            dates: '2017 – 2022',
          },
        },
        langues: {
          titre: 'Langues',
          elements: ['français (natif)', 'malgache (natif)', 'anglais (C1)', 'allemand (B2)'],
        },
      },
    },
    cv: {
      titre: 'CV',
      ancre: 'cv',
      contenu: {
        accroche: 'Cette place vous attend.',
        texte: 'Je cherche un CDI de QA ou de développeur front, disponible immédiatement.',
        telecharger: { fr: 'Télécharger le CV (français)', en: 'Télécharger le CV (anglais)' },
      },
    },
    music: {
      titre: 'Musique',
      ancre: 'musique',
      contenu: {
        paragraphes: [
          'Guitare, basse et concerts. Je joue depuis 2009, souvent sur scène avec différents artistes.',
        ],
      },
    },
    guitares: {
      titre: 'Guitare et basse',
      ancre: 'guitares',
      contenu: {
        paragraphes: [
          'Je joue de la guitare et de la basse depuis 2009. Je participe souvent à des concerts pour jouer en live avec différents artistes.',
        ],
      },
    },
    tennis: {
      titre: 'Tennis',
      ancre: 'tennis',
      contenu: { paragraphes: ['Je joue au tennis depuis 2022.'] },
    },
    basket: {
      titre: 'Basket',
      ancre: 'basket',
      contenu: { paragraphes: ['Je joue au basket depuis le collège.'] },
    },
    drawing: {
      titre: 'Dessin et 3D',
      ancre: 'dessin',
      contenu: {
        paragraphes: [
          'Je dessine depuis le collège, en noir et blanc\u00a0: des portraits, entre autres.',
          'Cette pièce, elle, a été modélisée en 3D dans Blender, par des scripts.',
        ],
      },
    },
    contact: {
      titre: 'Contact',
      ancre: 'contact',
      contenu: {
        accroche: 'On en parle autour d’un café\u00a0?',
        courriel: 'E-mail',
        linkedin: 'LinkedIn',
        github: 'GitHub',
      },
    },
  },
};
