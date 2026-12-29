import { decouper } from '../musique/duree';
import type { Textes } from './types';

const minutes = (secondes: number) => {
  const { min, s } = decouper(secondes);
  return `${min} min ${s}`;
};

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
  panneau: { retour: 'Back to the room' },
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
  musique: {
    onglets: 'Music and instruments',
    lecteur: 'Music player',
    lecture: 'Play',
    pause: 'Pause',
    stop: 'Stop',
    precedent: 'Previous track',
    suivant: 'Next track',
    progression: 'Position in the track',
    position: (temps, duree) => `${minutes(temps)} of ${minutes(duree)}`,
    morceaux: 'Tracks',
    credit: (auteur, licence) => `Music by ${auteur}, ${licence} licence.`,
    page: 'Page of the tracks',
    erreur: 'The track could not be loaded. Press Play to try again.',
    couper: 'Pause the music',
    relancer: 'Resume the music',
  },
  sections: {
    about: {
      titre: 'About',
      ancre: 'about',
      contenu: {
        accroche: 'Junior QA Engineer, drawn to front-end development.',
        texte:
          'Recent graduate with a Master’s degree in Artificial Intelligence Architecture, I developed a genuine passion for software quality and front-end development through two QA work-study positions. Detail-oriented and curious, I am looking for a permanent QA or front-end developer position. I am available immediately.',
      },
    },
    skills: {
      titre: 'Skills',
      ancre: 'skills',
      contenu: {
        qa: {
          titre: 'QA / Testing',
          elements: ['Playwright', 'Testim', 'Cucumber', 'Nightwatch', 'Qase', 'Gherkin'],
        },
        front: {
          titre: 'Front-end',
          elements: ['React', 'Next.js', 'TypeScript', 'JavaScript', 'Tailwind CSS'],
        },
        back: {
          titre: 'Back-end',
          elements: ['Node.js', 'Express', 'Symfony (PHP)', 'Python', 'REST APIs'],
        },
        data: {
          titre: 'Data / ML',
          elements: ['Machine Learning', 'Spark', 'Kafka', 'Redis', 'data pipelines'],
        },
        outils: {
          titre: 'Tools and methods',
          elements: ['Git', 'GitHub', 'Jira', 'CI/CD', 'Agile', 'Scrum'],
        },
      },
    },
    experience: {
      titre: 'Experience',
      ancre: 'experience',
      contenu: {
        idecsi: {
          poste: 'QA Engineer (work-study)',
          lieu: 'IDECSI, Paris',
          dates: 'Oct. 2025 – Sept. 2026',
          points: [
            'Increased test coverage from 20% to 50% by automating end-to-end user flows with Testim.',
            'Added 60+ automated scenarios to secure key features.',
            'Wrote and structured test cases.',
            'Validated around 15 releases through manual testing campaigns.',
          ],
        },
        lemonway: {
          poste: 'QA Engineer (work-study)',
          lieu: 'Lemonway, Paris',
          dates: 'Sept. 2024 – Oct. 2025',
          points: [
            'Cut regression testing time by 50% (Cucumber, Nightwatch).',
            'Raised test coverage of a new product from 0% to 50%.',
            'Integrated 60+ automated tests into the CI/CD pipeline and validated around 15 releases.',
            'Wrote test plans (Gherkin, Qase), tracked defects and defined acceptance criteria with Product and Development teams.',
          ],
        },
      },
    },
    projects: {
      titre: 'Projects',
      ancre: 'projects',
      contenu: {
        soundlab: {
          nom: 'SoundLab Analytics',
          precision: 'final-year project (fictional company)',
          paragraphes: [
            'Estimates, for independent record labels, the probability that a track reaches the top quartile of streams in its catalogue. The score applies to a track, never to a person; streams are only used for per-track aggregate indicators.',
            'Public data (Kaggle, ListenBrainz, MusicBrainz), pseudonymized with a project-specific salt before any persistent storage. Non-commercial use, due to the Kaggle licences and MusicBrainz tags.',
          ],
        },
        portfolio: {
          nom: 'This portfolio',
          paragraphes: [
            'A bedroom-office modelled in Blender with scripts, rendered with React Three Fiber and tested with Playwright. Five bugs are hiding in it: go catch them.',
          ],
        },
      },
    },
    education: {
      titre: 'Education',
      ancre: 'education',
      contenu: {
        diplomes: {
          ia: {
            nom: 'Master’s in Artificial Intelligence Architecture',
            lieu: 'L’École Multimédia, Paris',
            dates: '2024 – 2026',
          },
          applications: {
            nom: 'Bachelor’s in Application Design and Development',
            lieu: 'L’École Multimédia, Paris',
            dates: '2023 – 2024',
          },
          web: {
            nom: 'Web Developer and Integrator',
            lieu: 'OpenClassrooms',
            dates: '2022 – 2023',
          },
          commerce: {
            nom: 'Master’s in International Management and Trade',
            lieu: 'Université Paris-Est Créteil',
            dates: '2017 – 2022',
          },
        },
        langues: {
          titre: 'Languages',
          elements: ['French (native)', 'Malagasy (native)', 'English (C1)', 'German (B2)'],
        },
      },
    },
    cv: {
      titre: 'Résumé',
      ancre: 'resume',
      contenu: {
        accroche: 'This seat is yours to fill.',
        texte:
          'I am looking for a permanent QA or front-end developer position, available immediately.',
        telecharger: { fr: 'Download the CV (French)', en: 'Download the CV (English)' },
      },
    },
    music: {
      titre: 'Music',
      ancre: 'music',
      contenu: {
        paragraphes: [
          'Guitar, bass and live shows. I have been playing since 2009, often on stage with various artists.',
        ],
      },
    },
    guitares: {
      titre: 'Guitar and bass',
      ancre: 'guitars',
      contenu: {
        paragraphes: [
          'I have played guitar and bass since 2009. I often take part in concerts, playing live with different artists.',
        ],
      },
    },
    tennis: {
      titre: 'Tennis',
      ancre: 'tennis',
      contenu: { paragraphes: ['I have been playing tennis since 2022.'] },
    },
    basket: {
      titre: 'Basketball',
      ancre: 'basketball',
      contenu: { paragraphes: ['I have been playing basketball since middle school.'] },
    },
    drawing: {
      titre: 'Drawing and 3D',
      ancre: 'drawing',
      contenu: {
        paragraphes: [
          'I have been drawing since middle school, in black and white: portraits, among other things.',
          'This room, on the other hand, was modelled in 3D in Blender, using scripts.',
        ],
      },
    },
    contact: {
      titre: 'Contact',
      ancre: 'contact',
      contenu: {
        accroche: 'Shall we talk over a coffee?',
        courriel: 'E-mail',
        linkedin: 'LinkedIn',
        github: 'GitHub',
      },
    },
  },
};
