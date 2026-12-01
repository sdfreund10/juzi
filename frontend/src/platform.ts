type StandaloneNavigator = { standalone?: boolean }

/**
True for iPhone/iPad/iPod, including iPadOS that reports as Mac.
*/
export function isIosDevice (
  nav: Pick<Navigator, 'userAgent' | 'platform' | 'maxTouchPoints'> = navigator
): boolean {
  return /iPad|iPhone|iPod/.test(nav.userAgent) ||
    (nav.platform === 'MacIntel' && nav.maxTouchPoints > 1)
}

/**
True when running as an installed Home Screen / PWA window.
*/
export function isStandaloneDisplay (
  nav: StandaloneNavigator = navigator as StandaloneNavigator,
  media: Pick<MediaQueryList, 'matches'> | null = typeof matchMedia === 'function'
    ? matchMedia('(display-mode: standalone)')
    : null
): boolean {
  return nav.standalone === true || media?.matches === true
}
