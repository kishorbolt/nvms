import React from 'react';
import { SCHOOL_INFO } from '../../constants/schoolInfo';

interface SchoolEmblemProps {
  className?: string;
  alt?: string;
}

export const SchoolEmblem: React.FC<SchoolEmblemProps> = ({
  className = 'h-10 w-10',
  alt = 'V. Nalini Vidyalaya Official Logo',
}) => (
  <img
    src={SCHOOL_INFO.logoPath}
    alt={alt}
    className={`${className} object-contain shrink-0 select-none`}
    decoding="async"
  />
);
