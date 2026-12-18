'use client';

import type { PointerEvent, ReactNode } from 'react';
import styles from './auth-background.module.css';

export default function AuthBackground({ children }: { children: ReactNode }) {
  function move(event: PointerEvent<HTMLDivElement>) {
    if (event.pointerType !== 'mouse' || !window.matchMedia('(hover: hover) and (pointer: fine)').matches || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    const bounds = event.currentTarget.getBoundingClientRect();
    const x = ((event.clientX - bounds.left) / bounds.width - 0.5) * 18;
    const y = ((event.clientY - bounds.top) / bounds.height - 0.5) * 18;
    event.currentTarget.style.setProperty('--auth-shift-x', `${x}px`);
    event.currentTarget.style.setProperty('--auth-shift-y', `${y}px`);
  }

  function reset(event: PointerEvent<HTMLDivElement>) {
    event.currentTarget.style.setProperty('--auth-shift-x', '0px');
    event.currentTarget.style.setProperty('--auth-shift-y', '0px');
  }

  return <div className={`auth-page ${styles.screen}`} onPointerMove={move} onPointerLeave={reset}>
    <div className={styles.backdrop} aria-hidden="true" />
    {children}
  </div>;
}
