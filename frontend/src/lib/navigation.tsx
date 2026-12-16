"use client";

import { useSyncExternalStore, type AnchorHTMLAttributes, type MouseEvent } from "react";
import { usePathname } from "next/navigation";

const listeners = new Set<() => void>();
function notify() { listeners.forEach((listener) => listener()); }
function subscribe(listener: () => void) {
  listeners.add(listener);
  window.addEventListener("popstate", listener);
  return () => { listeners.delete(listener); window.removeEventListener("popstate", listener); };
}

/**
 * The current path, updated in the same event as the click. usePathname alone lags behind:
 * Next applies pushState as a low-priority transition, which delays the screen by a few frames.
 */
export function useCurrentPath(): string {
  const routerPath = usePathname();
  return useSyncExternalStore(subscribe, () => window.location.pathname, () => routerPath);
}

/**
 * Every section is drawn by the same client app, so switching sections needs no server
 * round-trip: push the URL (Next keeps its router in sync with the native History API) and
 * tell useCurrentPath, which swaps the screen right away. Back/forward work as usual.
 */
export function navigate(href: string): void {
  if (`${window.location.pathname}${window.location.search}` === href) return;
  window.history.pushState(null, "", href);
  notify();
  window.scrollTo({ top: 0 });
}

/** A plain link that switches sections in place; modified clicks (new tab etc.) behave normally. */
export function AppLink({ href, onClick, ...props }: AnchorHTMLAttributes<HTMLAnchorElement> & { href: string }) {
  function handle(event: MouseEvent<HTMLAnchorElement>) {
    onClick?.(event);
    if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    navigate(href);
  }
  return <a href={href} onClick={handle} {...props} />;
}
