import { useState } from 'react';
import type { ReactNode } from 'react';

import { cn } from '@/lib/utils';

interface CollapsiblePanelProps {
  title: string;
  defaultOpen?: boolean;
  open?: boolean;
  onOpenChange?: (nextOpen: boolean) => void;
  subtitle?: string;
  children: ReactNode;
}

export function CollapsiblePanel({
  title,
  defaultOpen = false,
  open,
  onOpenChange,
  subtitle,
  children,
}: CollapsiblePanelProps) {
  const [internalOpen, setInternalOpen] = useState(defaultOpen);
  const isControlled = open !== undefined;
  const isOpen = isControlled ? open : internalOpen;

  function toggleOpen() {
    const nextOpen = !isOpen;
    if (isControlled) {
      onOpenChange?.(nextOpen);
      return;
    }

    setInternalOpen(nextOpen);
  }

  return (
    <section className={cn('panel collapsible-panel', isOpen && 'collapsible-panel-open')}>
      <button
        type="button"
        className="collapsible-header"
        onClick={toggleOpen}
        aria-expanded={isOpen}
      >
        <div>
          <h2>{title}</h2>
          {subtitle ? <p className="collapsible-subtitle">{subtitle}</p> : null}
        </div>
        <span className="collapsible-chevron" aria-hidden="true">
          {isOpen ? '▾' : '▸'}
        </span>
      </button>
      {isOpen ? <div className="collapsible-body">{children}</div> : null}
    </section>
  );
}
