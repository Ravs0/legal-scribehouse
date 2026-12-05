import { cn } from '@/lib/utils';

/** The Obiters mark (same drawing as public/favicon.svg): a cream ring and the teal full stop on the orange pill finish. */
export const BrandMark = ({ className }: { className?: string }) => (
  <span aria-hidden="true" className={cn('btn-filled flex shrink-0 items-center justify-center', className)}>
    <svg viewBox="0 0 64 64" className="h-full w-full">
      <circle cx="29" cy="32" r="14.5" fill="none" stroke="#FFF6EC" strokeWidth="8" />
      <circle cx="50" cy="45.5" r="5.5" fill="#0F4C52" />
    </svg>
  </span>
);
