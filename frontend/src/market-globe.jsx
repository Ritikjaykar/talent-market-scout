import createGlobe from 'cobe'
import { useEffect, useRef, useState } from 'react'

export function MarketGlobe({ pin, mode, theme, label, size = 1000, className = '' }) {
  const ref = useRef(null)
  const live = useRef({ pin, mode })
  live.current = { pin, mode }
  // Match the reference HTML: advance the globe longitude once per Cobe
  // frame. Negative phi makes the surface travel right-to-left.
  const rot = useRef({ phi: 0, theta: 0.3, v: -0.006 })
  const [locked, setLocked] = useState(false)

  useEffect(() => {
    const cv = ref.current
    if (!cv) return undefined
    const S = typeof window !== 'undefined' && window.innerWidth < 700 ? Math.min(size, 760) : size
    const dark = theme === 'dark'
    cv.width = S
    cv.height = S
    let isLocked = false
    const globe = createGlobe(cv, {
      devicePixelRatio: S / Math.max(cv.clientWidth, 1),
      width: S,
      height: S,
      opacity: 1,
      mapBaseBrightness: 0,
      phi: rot.current.phi,
      theta: rot.current.theta,
      dark: dark ? 1 : 0,
      diffuse: 1.3,
      mapSamples: 16000,
      mapBrightness: dark ? 5 : 6,
      baseColor: dark ? [0.16, 0.22, 0.42] : [0.93, 0.95, 1],
      markerColor: [1, 0.42, 0.12],
      glowColor: dark ? [0.2, 0.3, 0.6] : [0.82, 0.88, 1],
      markers: pin ? [{ location: [pin.lat, pin.lng], size: 0.14 }] : [],
      onRender: (state) => {
        const current = rot.current
        const { pin: point, mode: phase } = live.current
        if (phase === 'focused' && point) {
          const targetPhi = Math.PI - ((point.lng * Math.PI) / 180 - Math.PI / 2)
          const dPhi = Math.atan2(Math.sin(targetPhi - current.phi), Math.cos(targetPhi - current.phi))
          const dTheta = (point.lat * Math.PI) / 180 - current.theta
          current.phi += dPhi * 0.05
          current.theta += dTheta * 0.05
          const nextLocked = Math.abs(dPhi) < 0.03 && Math.abs(dTheta) < 0.03
          if (nextLocked !== isLocked) {
            isLocked = nextLocked
            setLocked(nextLocked)
          }
        } else {
          if (isLocked) {
            isLocked = false
            setLocked(false)
          }
          current.v = phase === 'searching' ? -0.012 : -0.006
          current.phi += current.v
          current.theta += (0.3 - current.theta) * 0.03
        }
        state.phi = current.phi
        state.theta = current.theta
        state.width = cv.width
        state.height = cv.height
      },
    })
    return () => globe.destroy()
  }, [pin?.lat, pin?.lng, theme, size])

  return (
    <div className={`cobe-wrap market-globe globe-${mode} ${className}`} role="img" aria-label={label ? `Globe pinned to ${label}` : 'Animated globe'}>
      <canvas ref={ref} aria-hidden="true" className="globe-canvas" />
      {mode === 'searching' && <><span className="globe-orbit orbit-one" /><span className="globe-orbit orbit-two" /><span className="globe-orbit-dot" /></>}
      {mode === 'focused' && pin && <><span aria-hidden className={`globe-pin-ring ${locked ? 'is-locked' : ''}`} />{label && <span className={`globe-pin-label ${locked ? 'is-locked' : ''}`}>{label}</span>}</>}
    </div>
  )
}
