import React, { useMemo, useRef, useState } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';
import { OrbitControls, Float, Text } from '@react-three/drei';
import * as THREE from 'three';
import { RotateCcw } from 'lucide-react';
import { useReducedMotion } from 'motion/react';

function createExtrude(shape: THREE.Shape, depth = 0.24) {
  return new THREE.ExtrudeGeometry(shape, {
    depth,
    bevelEnabled: true,
    bevelThickness: 0.04,
    bevelSize: 0.035,
    bevelSegments: 3,
  });
}

const NullForceMesh: React.FC<{
  autoRotate: boolean;
  resetSignal: number;
}> = ({ autoRotate, resetSignal }) => {
  const groupRef = useRef<THREE.Group>(null);
  const prefersReduced = useReducedMotion();

  // Outer-top-left Obsidian shield frame
  const topFrameGeo = useMemo(() => {
    const s = new THREE.Shape();
    s.moveTo(-1.15, -0.38);
    s.lineTo(-1.15, 0.58);
    s.lineTo(0, 1.25);
    s.lineTo(0.85, 0.76);
    s.lineTo(0.68, 0.64);
    s.lineTo(0, 1.04);
    s.lineTo(-0.96, 0.48);
    s.lineTo(-0.96, -0.22);
    s.closePath();
    return createExtrude(s, 0.22);
  }, []);

  // Outer-bottom-right Robotic Yellow shield frame
  const bottomFrameGeo = useMemo(() => {
    const s = new THREE.Shape();
    s.moveTo(1.15, 0.42);
    s.lineTo(1.15, -0.58);
    s.lineTo(0, -1.25);
    s.lineTo(-0.82, -0.78);
    s.lineTo(-0.65, -0.65);
    s.lineTo(0, -1.04);
    s.lineTo(0.96, -0.48);
    s.lineTo(0.96, 0.28);
    s.closePath();
    return createExtrude(s, 0.22);
  }, []);

  // Stylized 'N' monogram in Obsidian Black
  const nMonogramGeo = useMemo(() => {
    const s = new THREE.Shape();
    s.moveTo(-0.88, -0.56);
    s.lineTo(-0.42, 0.62);
    s.lineTo(-0.12, 0.62);
    s.lineTo(-0.22, 0.04);
    s.lineTo(0.22, 0.62);
    s.lineTo(0.46, 0.62);
    s.lineTo(-0.04, -0.48);
    s.lineTo(-0.30, -0.48);
    s.lineTo(-0.18, 0.12);
    s.lineTo(-0.62, -0.56);
    s.closePath();
    return createExtrude(s, 0.26);
  }, []);

  // Top bar of 'F' in Robotic Yellow (non-overlapping with N)
  const fTopBarGeo = useMemo(() => {
    const s = new THREE.Shape();
    s.moveTo(0.28, 0.62);
    s.lineTo(1.06, 0.62);
    s.lineTo(0.90, 0.36);
    s.lineTo(0.34, 0.36);
    s.closePath();
    return createExtrude(s, 0.26);
  }, []);

  // Stem & middle bar of 'F' in Obsidian Black
  const fBodyGeo = useMemo(() => {
    const s = new THREE.Shape();
    s.moveTo(0.08, 0.18);
    s.lineTo(0.78, 0.18);
    s.lineTo(0.66, -0.04);
    s.lineTo(0.20, -0.04);
    s.lineTo(0.04, -0.48);
    s.lineTo(-0.22, -0.48);
    s.closePath();
    return createExtrude(s, 0.26);
  }, []);

  useFrame((_, delta) => {
    if (!groupRef.current) return;
    if (resetSignal > 0) {
      groupRef.current.rotation.x = THREE.MathUtils.lerp(groupRef.current.rotation.x, 0.08, 0.12);
      groupRef.current.rotation.y = THREE.MathUtils.lerp(groupRef.current.rotation.y, -0.18, 0.12);
    } else if (autoRotate && !prefersReduced) {
      groupRef.current.rotation.y += delta * 0.28;
    }
  });

  return (
    <group>
      {/* Rotating & Floating 3D Emblem */}
      <Float speed={prefersReduced ? 0 : 1.2} rotationIntensity={0.08} floatIntensity={0.18}>
        <group ref={groupRef} rotation={[0.08, -0.18, 0]} position={[0, 0.3, 0]}>
          <mesh geometry={topFrameGeo} position={[0, 0, -0.11]} castShadow receiveShadow>
            <meshStandardMaterial color="#1C1F23" roughness={0.36} metalness={0.35} />
          </mesh>
          <mesh geometry={bottomFrameGeo} position={[0, 0, -0.11]} castShadow receiveShadow>
            <meshStandardMaterial color="#D8B83F" roughness={0.28} metalness={0.4} />
          </mesh>
          <mesh geometry={nMonogramGeo} position={[0, 0, -0.13]} castShadow receiveShadow>
            <meshStandardMaterial color="#1C1F23" roughness={0.34} metalness={0.38} />
          </mesh>
          <mesh geometry={fTopBarGeo} position={[0, 0, -0.11]} castShadow receiveShadow>
            <meshStandardMaterial color="#D8B83F" roughness={0.28} metalness={0.4} />
          </mesh>
          <mesh geometry={fBodyGeo} position={[0, 0, -0.13]} castShadow receiveShadow>
            <meshStandardMaterial color="#1C1F23" roughness={0.34} metalness={0.38} />
          </mesh>
        </group>
      </Float>

      {/* Static, Flicker-Free 3D Wordmark */}
      <group position={[0, -1.35, 0.2]}>
        <Text
          position={[-0.58, 0, 0]}
          fontSize={0.32}
          letterSpacing={0.12}
          color="#C5C8C4"
          anchorX="center"
          anchorY="middle"
          fontWeight={800}
        >
          NULL
        </Text>
        <Text
          position={[0.62, 0, 0]}
          fontSize={0.32}
          letterSpacing={0.12}
          color="#B51F3A"
          anchorX="center"
          anchorY="middle"
          fontWeight={800}
        >
          FORCE
        </Text>
      </group>
    </group>
  );
};

function isWebGLAvailable(): boolean {
  if (typeof document === 'undefined') return false;
  try {
    const canvas = document.createElement('canvas');
    return !!(
      window.WebGLRenderingContext &&
      (canvas.getContext('webgl2') || canvas.getContext('webgl'))
    );
  } catch {
    return false;
  }
}

class WebGLErrorBoundary extends React.Component<
  { fallback: React.ReactNode; children: React.ReactNode },
  { hasError: boolean }
> {
  constructor(props: { fallback: React.ReactNode; children: React.ReactNode }) {
    super(props);
    this.state = { hasError: false };
  }

  static getDerivedStateFromError(): { hasError: boolean } {
    return { hasError: true };
  }

  render() {
    if (this.state.hasError) {
      return this.props.fallback;
    }
    return this.props.children;
  }
}

const NullForceFallback: React.FC = () => (
  <div className="flex h-80 w-full items-center justify-center rounded-2xl border border-[#3A4147] bg-[#252B30] p-8 text-center">
    <div className="flex flex-col items-center gap-3">
      <svg
        width="56"
        height="56"
        viewBox="0 0 56 56"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        aria-hidden="true"
      >
        <rect x="4" y="4" width="48" height="48" rx="12" stroke="#D8B83F" strokeWidth="2.5" />
        <path d="M18 38V18L38 38V18" stroke="#F1F3F2" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
      <div>
        <p className="text-sm font-semibold tracking-wider text-[#F1F3F2]">NULL FORCE</p>
        <p className="mt-1 text-xs text-[#C5C8C4]">Lightweight mode active (WebGL unavailable).</p>
      </div>
    </div>
  </div>
);

export const NullForce3DLogo: React.FC = () => {
  const [autoRotate, setAutoRotate] = useState(true);
  const [resetSignal, setResetSignal] = useState(0);
  const [webglError, setWebglError] = useState(() => !isWebGLAvailable());

  if (webglError) {
    return <NullForceFallback />;
  }

  return (
    <WebGLErrorBoundary fallback={<NullForceFallback />}>
      <div className="relative h-80 w-full sm:h-96 rounded-2xl border border-[#3A4147] bg-[#252B30] shadow-lg overflow-hidden cursor-grab active:cursor-grabbing">
        <Canvas
          camera={{ position: [0, 0, 5.4], fov: 40 }}
          dpr={[1, 2]}
          onCreated={({ gl }) => {
            if (!gl.getContext()) setWebglError(true);
          }}
        >
        <ambientLight intensity={0.95} />
        <directionalLight position={[4, 6, 5]} intensity={1.4} color="#F1F3F2" />
        <directionalLight position={[-4, -3, 3]} intensity={0.65} color="#D8B83F" />
        <NullForceMesh autoRotate={autoRotate} resetSignal={resetSignal} />
        <OrbitControls
          enableZoom={false}
          enablePan={false}
          enableDamping
          dampingFactor={0.07}
          onStart={() => setAutoRotate(false)}
        />
      </Canvas>

      {/* Minimal Secondary Reset Icon Button */}
      <button
        type="button"
        onClick={() => {
          setResetSignal((s) => s + 1);
          setAutoRotate(true);
        }}
        className="absolute bottom-3 right-3 inline-flex h-8 w-8 items-center justify-center rounded-lg border border-[#3A4147] bg-[#17191C] text-[#C5C8C4] hover:border-[#D8B83F] hover:text-[#D8B83F] transition-colors"
        aria-label="Reset 3D logo orientation"
        title="Reset orientation"
      >
        <RotateCcw className="h-3.5 w-3.5" />
      </button>
      </div>
    </WebGLErrorBoundary>
  );
};
