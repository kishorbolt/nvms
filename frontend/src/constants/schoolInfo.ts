export const SCHOOL_INFO = {
  name: 'V. Nalini Vidyalaya Matric Hr. Sec. School',
  shortName: 'V. Nalini Vidyalaya',
  subtitle: 'Matriculation Higher Secondary School • Ambur',
  location: 'Ambur, Tamil Nadu',
  address:
    'Ramachandrapuram, Nariyambut Post, Ambur – 635808, Tirupattur District, Tamil Nadu, India',
  email: 'principalvnvms@gmail.com',
  logoPath: '/nalinilogonew.png',
  mapsDirectionsUrl: 'https://share.google/2GUQbmr7Udfiv7ITY',
  mapsEmbedUrl:
    'https://maps.google.com/maps?q=V+Nalini+Vidyalaya+Matriculation+School,+Ramachandrapuram,+Nariyambut+Post,+Ambur+635808,+Tamil+Nadu&t=&z=15&ie=UTF8&iwloc=&output=embed',
} as const;

export interface CampusPhoto {
  src: string;
  title: string;
  alt: string;
}

export const CAMPUS_PHOTOS: Record<
  'hero' | 'mainBuilding' | 'apjBlock' | 'entranceGate',
  CampusPhoto
> = {
  hero: {
    src: '/unnamed.webp',
    title: 'Scenic Campus & Main Academic Building',
    alt: 'V. Nalini Vidyalaya Matric Hr. Sec. School scenic campus and main building framed by palm trees and hills in Ambur',
  },
  mainBuilding: {
    src: '/nalinividiyalaiyapagebg.png',
    title: 'Main Academic Building',
    alt: 'Three-storey main academic block of V. Nalini Vidyalaya Matric Hr. Sec. School',
  },
  apjBlock: {
    src: '/unnamed (2).webp',
    title: 'A.P.J. Block Classroom Wing',
    alt: 'A.P.J. Block classroom wing and open grounds at V. Nalini Vidyalaya Matric Hr. Sec. School',
  },
  entranceGate: {
    src: '/unnamed (3).webp',
    title: 'School Entrance Archway',
    alt: 'Main entrance archway of V. Nalini Vidyalaya Matric Hr. Sec. School in Ambur',
  },
};

const PLACEHOLDER_TERMS = ['demo', 'placeholder', 'example.', '000 000', '635802'] as const;

export function isPlaceholderText(val?: string | null): boolean {
  if (!val) return false;
  const normalized = val.toLowerCase();
  return PLACEHOLDER_TERMS.some((term) => normalized.includes(term));
}
