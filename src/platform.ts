interface SDK {
  adv?: {
    showFullscreenAdv(options: { callbacks: {
      onClose(wasShown: boolean): void
      onError(error: unknown): void
    } }): void
  }
  environment: { i18n: { lang: string } }
  features: {
    LoadingAPI: { ready(): void }
    GameplayAPI?: { start(): void; stop(): void }
  }
  on(event: string, handler: () => void): void
}
declare global {
  interface Window { YaGames?: { init(): Promise<SDK> } }
}

export async function connect(onPause: (paused: boolean) => void) {
  const local = ['localhost','127.0.0.1','[::1]'].includes(location.hostname)
  if (local && !window.YaGames) return
  if (!window.YaGames) {
    await new Promise<void>((resolve, reject) => {
      const script = document.createElement('script')
      script.src = '/sdk.js'
      script.onload = () => resolve()
      script.onerror = () => reject(Error('Yandex SDK unavailable'))
      document.head.append(script)
    })
  }
  const sdk = await window.YaGames!.init()
  // The supplied story and voices are currently available only in Russian.
  const supported = ['ru']
  const requested = sdk.environment.i18n.lang
  document.documentElement.lang = supported.includes(requested) ? requested : 'ru'
  sdk.on('game_api_pause', () => onPause(true))
  sdk.on('game_api_resume', () => onPause(false))
  return sdk
}

export async function showEndingAd(sdk?: SDK) {
  const adv = sdk?.adv
  if (!adv) return
  try {
    await new Promise<void>((resolve, reject) => {
      adv.showFullscreenAdv({callbacks: {onClose: () => resolve(), onError: reject}})
    })
  } catch (error) {
    console.warn('Ending ad unavailable', error)
  }
}
