import createGlobe from 'cobe'
import { useEffect, useRef, useState } from 'react'

// Cobe's phi axis is the horizontal longitude axis.
// Negative values produce the requested right-to-left visual rotation.
const LANDING_ROTATION_SPEED = -0.003
const SEARCH_ROTATION_SPEED = -0.008

export function MarketGlobe({ pin, mode, label, size = 1000, className = '' }) {
  const ref = useRef(null)
  const pinRingRef = useRef(null)
  const pinLabelRef = useRef(null)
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
    cv.width = S
    cv.height = S
    let isLocked = false
    let frameId
    const syncPinOverlay = () => {
      if (!pin || live.current.mode !== 'focused') return
      const canvas = ref.current
      const host = canvas?.closest('.market-globe')
      const marker = host && Array.from(host.querySelectorAll('[style]')).find((element) => element.style.cssText.includes('cobe-market-pin'))
      if (!host || !marker) return
      const hostBox = host.getBoundingClientRect()
      const markerBox = marker.getBoundingClientRect()
      const x = markerBox.left + markerBox.width / 2 - hostBox.left
      const y = markerBox.top + markerBox.height / 2 - hostBox.top
      if (pinRingRef.current) {
        pinRingRef.current.style.left = `${x}px`
        pinRingRef.current.style.top = `${y}px`
        pinRingRef.current.style.opacity = '1'
      }
      if (pinLabelRef.current) {
        pinLabelRef.current.style.left = `${x + 22}px`
        pinLabelRef.current.style.top = `${y - 40}px`
        pinLabelRef.current.style.opacity = '1'
      }
    }
    const globe = createGlobe(cv, {
      devicePixelRatio: S / Math.max(cv.clientWidth, 1),
      width: S,
      height: S,
      opacity: 1,
      mapBaseBrightness: 0,
      phi: rot.current.phi,
      theta: rot.current.theta,
      dark: 0,
      diffuse: 1.3,
      mapSamples: 16000,
      mapBrightness: 6,
      baseColor: [0.93, 0.95, 1],
      markerColor: [1, 0.42, 0.12],
      glowColor: [0.82, 0.88, 1],
      markers: pin ? [{ location: [pin.lat, pin.lng], size: 0.14, id: 'market-pin' }] : [],
      onRender: (state) => {
        const current = rot.current
        const { pin: point, mode: phase } = live.current
        if (phase === 'focused' && point) {
          // Cobe's marker coordinates use a longitude offset of -PI/2.
          // This target centers the searched longitude in the viewport.
          const targetPhi = -(point.lng * Math.PI) / 180
          const dPhi = Math.atan2(Math.sin(targetPhi - current.phi), Math.cos(targetPhi - current.phi))
          const dTheta = (point.lat * Math.PI) / 180 - current.theta
          current.phi += dPhi * 0.16
          current.theta += dTheta * 0.16
          const nextLocked = Math.abs(dPhi) < 0.015 && Math.abs(dTheta) < 0.015
          if (nextLocked) {
            current.phi = targetPhi
            current.theta = (point.lat * Math.PI) / 180
          }
          if (nextLocked !== isLocked) {
            isLocked = nextLocked
            setLocked(nextLocked)
          }
        } else {
          if (isLocked) {
            isLocked = false
            setLocked(false)
          }
          // Cobe rotates the globe on its longitude axis, keeping the sphere
          // dimensional instead of applying a flat CSS transform to the canvas.
          // Horizontal right-to-left rotation: phi is Cobe's longitude axis.
          // Keep theta fixed so the globe does not tilt while it turns.
          // The explicit animation loop below advances phi/theta.
          // This callback only copies the current values into Cobe's frame.
        }
        state.phi = current.phi
        state.theta = current.theta
        state.width = cv.width
        state.height = cv.height
        syncPinOverlay()
      },
    })
    // Keep the rotation explicit. This also works when React does not
    // re-render between Cobe frames.
    const animate = () => {
      const { mode: phase } = live.current
      if (phase !== 'focused') {
        const speed = phase === 'searching' ? SEARCH_ROTATION_SPEED : LANDING_ROTATION_SPEED
        rot.current.phi += speed
        rot.current.theta += (0.3 - rot.current.theta) * 0.03
        globe.update({ phi: rot.current.phi, theta: rot.current.theta })
      }
      syncPinOverlay()
      frameId = requestAnimationFrame(animate)
    }
    frameId = requestAnimationFrame(animate)
    return () => {
      cancelAnimationFrame(frameId)
      globe.destroy()
    }
  }, [pin?.lat, pin?.lng, size])

  return (
    <div className={`cobe-wrap market-globe globe-${mode} ${className}`} role="img" aria-label={label ? `Globe pinned to ${label}` : 'Animated globe'}>
      <canvas ref={ref} aria-hidden="true" className={`globe-canvas ${mode === 'idle' ? 'globe-canvas-idle' : ''}`} />
      {mode === 'searching' && <><span className="globe-orbit orbit-one" /><span className="globe-orbit orbit-two" /><span className="globe-orbit-dot" /></>}
      {mode === 'focused' && pin && <><span ref={pinRingRef} aria-hidden className={`globe-pin-ring ${locked ? 'is-locked' : ''}`} />{label && <span ref={pinLabelRef} className={`globe-pin-label ${locked ? 'is-locked' : ''}`}>{label}</span>}</>}
    </div>
  )
}
