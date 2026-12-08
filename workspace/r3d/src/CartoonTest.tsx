import React, { useMemo, useEffect, useState } from "react";
import { useThree } from "@react-three/fiber";
import { ThreeCanvas } from "@remotion/three";
import { AbsoluteFill, useCurrentFrame, useVideoConfig, interpolate, spring, delayRender, continueRender } from "remotion";
import * as THREE from "three";
import RAPIER from "@dimforge/rapier3d-compat";
import { BatchedRenderer, ParticleSystem, ConeEmitter, ConstantValue, IntervalValue, ConstantColor, RenderMode, Vector4 } from "three.quarks";

// --- Rapier: precompute a deterministic ball drop (physics baked per frame) ---
function useBakedPhysics(frames: number) {
  const [track, setTrack] = useState<number[] | null>(null);
  const [handle] = useState(() => delayRender("rapier"));
  useEffect(() => {
    RAPIER.init().then(() => {
      const world = new RAPIER.World({ x: 0, y: -9.81, z: 0 });
      world.timestep = 1 / 30;
      world.createCollider(RAPIER.ColliderDesc.cuboid(10, 0.1, 10));
      const body = world.createRigidBody(RAPIER.RigidBodyDesc.dynamic().setTranslation(1.6, 5, 0));
      world.createCollider(RAPIER.ColliderDesc.ball(0.35).setRestitution(0.7), body);
      const ys: number[] = [];
      for (let i = 0; i < frames; i++) { world.step(); ys.push(body.translation().y); }
      setTrack(ys); continueRender(handle);
    });
  }, []);
  return track;
}

// --- three.quarks: sparkle burst, re-simulated from t=0 each frame (deterministic) ---
const Sparkles: React.FC<{ frame: number; fps: number }> = ({ frame, fps }) => {
  const { batch, group } = useMemo(() => {
    const batch = new BatchedRenderer();
    const mat = new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true });
    const ps = new ParticleSystem({
      duration: 3, looping: true, worldSpace: false,
      startLife: new IntervalValue(0.6, 1.2), startSpeed: new IntervalValue(1, 2.5), startSize: new IntervalValue(0.15, 0.3),
      startColor: new ConstantColor(new Vector4(1, 0.2, 0.6, 1)), emissionOverTime: new ConstantValue(40),
      shape: new ConeEmitter({ radius: 0.1, angle: Math.PI / 5 }), material: mat, renderMode: RenderMode.BillBoard,
    });
    ps.emitter.position.set(0, 2.6, 0); ps.emitter.rotation.x = -Math.PI / 2;
    batch.addSystem(ps);
    const group = new THREE.Scene(); group.add(ps.emitter); group.add(batch); // three.quarks disposes systems whose root is not a Scene
    return { batch, group, ps };
  }, [frame]); // rebuild per frame => frame-accurate
  for (let i = 0; i < frame; i++) batch.update(1 / fps);
  group.traverse((o) => { o.frustumCulled = false; });
  return <primitive object={group} />;
};

const Cam: React.FC<{ x: number }> = ({ x }) => {
  const { camera } = useThree();
  camera.position.set(x, 2.5, 8); camera.lookAt(0, 1.2, 0); camera.updateMatrixWorld();
  return null;
};

const Toon: React.FC<{ color: string; children?: React.ReactNode } & JSX.IntrinsicElements["mesh"]> = ({ color, children, ...p }) => (
  <mesh {...p} castShadow>{children}<meshToonMaterial color={color} /></mesh>
);

export const CartoonTest: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps, width, height, durationInFrames } = useVideoConfig();
  const ys = useBakedPhysics(durationInFrames);
  const hop = spring({ frame: frame % 30, fps, config: { damping: 8 } });
  const bounce = Math.abs(Math.sin((frame / 30) * Math.PI)) * 0.4;
  const blink = frame % 45 < 3 ? 0.1 : 1;
  const camX = interpolate(frame, [0, 90], [-1.5, 1.5]);
  return (
    <AbsoluteFill style={{ background: "linear-gradient(#8fd3ff,#ffe9c4)" }}>
      <ThreeCanvas width={width} height={height} shadows camera={{ fov: 40, position: [camX, 2.5, 8] }}>
        <Cam x={camX} />
        <ambientLight intensity={0.6} />
        <directionalLight position={[3, 6, 4]} intensity={2} castShadow />
        <mesh rotation-x={-Math.PI / 2} receiveShadow><circleGeometry args={[6, 48]} /><meshToonMaterial color="#7ccf6a" /></mesh>
        {/* cartoon character */}
        <group position={[0, bounce, 0]} scale={[1 + 0.08 * (1 - hop), 1 - 0.08 * (1 - hop), 1]}>
          <Toon color="#ff8a3d" position={[0, 0.8, 0]}><capsuleGeometry args={[0.55, 0.6, 8, 24]} /></Toon>
          <Toon color="#ffd7b0" position={[0, 1.85, 0]}><sphereGeometry args={[0.55, 32, 32]} /></Toon>
          {[-0.2, 0.2].map((x) => (
            <group key={x}>
              <Toon color="white" position={[x, 1.95, 0.45]} scale={[1, blink, 1]}><sphereGeometry args={[0.13, 16, 16]} /></Toon>
              <Toon color="#222" position={[x, 1.95, 0.56]} scale={[1, blink, 1]}><sphereGeometry args={[0.06, 12, 12]} /></Toon>
            </group>
          ))}
          <Toon color="#c0392b" position={[0, 1.68, 0.5]} rotation-x={Math.PI / 2}><torusGeometry args={[0.12, 0.03, 8, 16, Math.PI]} /></Toon>
        </group>
        {/* rapier-driven ball */}
        {ys && <Toon color="#e84393" position={[1.6, ys[frame], 0]}><sphereGeometry args={[0.35, 24, 24]} /></Toon>}
        <Sparkles frame={frame} fps={fps} />
      </ThreeCanvas>
    </AbsoluteFill>
  );
};
