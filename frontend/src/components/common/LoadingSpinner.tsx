import React from 'react';
import { Loader2 } from 'lucide-react';

export const LoadingSpinner: React.FC<{ label?: string }> = ({ label = 'Loading...' }) => {
  return (
    <div className="flex flex-col items-center justify-center gap-3 py-12 text-slate-600">
      <Loader2 className="h-7 w-7 animate-spin text-orange-600" />
      <span className="text-sm font-medium">{label}</span>
    </div>
  );
};
