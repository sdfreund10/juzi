import { useEffect, useRef } from 'preact/hooks'
import './app.css'
import { AuthProvider, useAuth } from './auth'
import { Brand } from './brand'
import { ConnectionOverlay } from './connectionOverlay'
import { DeckNew } from './deckNew'
import { Decks } from './decks'
import { DifficultyStep } from './difficulty'
import { Install } from './install'
import { Login } from './login'
import { didConsumePendingReplaceNavigation, navigate, type Route } from './routes'
import { SessionFooter } from './sessionFooter'
import { ProficiencyStep } from './proficiency'
import {
  routeKey,
  screenMotion,
  type ScreenMotionKind
} from './screenMotion'
import { Study } from './study'
import { ToastHost } from './toast'
import { useRoute } from './useRoute'

export function App () {
  return (
    <AuthProvider>
      <AppShell />
      <ToastHost />
    </AuthProvider>
  )
}

function screenClass (motion: ScreenMotionKind): string {
  return motion === 'none' ? 'screen' : `screen screen-enter-${motion}`
}

function RoutedScreen ({ route }: { route: Route }) {
  const previousRouteRef = useRef<Route | null>(null)
  const previousKeyRef = useRef<string | null>(null)
  const motionRef = useRef<ScreenMotionKind>('fade')
  const key = routeKey(route)

  if (previousKeyRef.current !== key) {
    const skipStack = didConsumePendingReplaceNavigation()
    const from = previousRouteRef.current
    if (skipStack) {
      motionRef.current = 'none'
    } else if (from === null) {
      motionRef.current = 'fade'
    } else {
      motionRef.current = screenMotion(from, route)
    }
    previousRouteRef.current = route
    previousKeyRef.current = key
  }

  const motion = motionRef.current
  const isStudy = route.name === 'session'
  let body
  if (route.name === 'proficiency') {
    body = <ProficiencyStep />
  } else if (route.name === 'deck-new') {
    body = <DeckNew />
  } else if (route.name === 'session-new') {
    body = <DifficultyStep categoryId={route.categoryId} />
  } else if (isStudy) {
    body = (
      <Study
        categoryId={route.categoryId}
        difficulties={route.difficulties}
      />
    )
  } else if (route.name === 'install') {
    body = <Install />
  } else {
    body = (
      <>
        <Decks />
        <SessionFooter />
      </>
    )
  }

  return (
    <main class={`app${isStudy ? ' study' : ''}`}>
      <div key={routeKey(route)} class={screenClass(motion)}>
        {body}
      </div>
    </main>
  )
}

function AppShell () {
  const {
    ready,
    user,
    bootError,
    offline,
    connectionLost,
    setUser
  } = useAuth()
  const route = useRoute()
  const isStudyRoute = route.name === 'session'
  const showConnectionOverlay = connectionLost && !isStudyRoute

  useEffect(() => {
    if (ready && !user && !connectionLost && route.name !== 'home') {
      navigate({ name: 'home' }, { replace: true })
    }
  }, [ready, user, connectionLost, route.name])

  useEffect(() => {
    if (!ready || !user || connectionLost || offline) return
    if (user.proficiency_level === null && route.name === 'home') {
      navigate({ name: 'proficiency' }, { replace: true })
    }
  }, [ready, user, connectionLost, offline, route.name])

  if (!ready) {
    return (
      <main class='app'>
        <Brand />
        <p class='building-status'>Loading…</p>
      </main>
    )
  }

  let body
  if (!user) {
    body = <Login bootError={bootError} onSuccess={setUser} />
  } else if (!offline && user.proficiency_level === null && route.name === 'home') {
    body = (
      <main class='app'>
        <Brand />
        <p class='building-status'>Loading…</p>
      </main>
    )
  } else {
    body = <RoutedScreen route={route} />
  }

  return (
    <>
      {body}
      {showConnectionOverlay ? <ConnectionOverlay /> : null}
    </>
  )
}
