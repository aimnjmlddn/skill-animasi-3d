import React, { useMemo } from "react";
import { ThreeCanvas } from "@remotion/three";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import * as THREE from "three";
import { BatchedRenderer, ParticleSystem, ConeEmitter, ConstantValue, IntervalValue, ConstantColor, RenderMode, Vector4 } from "three.quarks";

function buildBurst(frame: number, fps: number) {
  const batch = new BatchedRenderer();
  const ps = new ParticleSystem({
    duration: 3, looping: true, worldSpace: false,
    startLife: new IntervalValue(0.8, 1.4), startSpeed: new IntervalValue(1.5, 3), startSize: new IntervalValue(0.2, 0.4),
    startColor: new ConstantColor(new Vector4(1, 0.2, 0.6, 1)), emissionOverTime: new ConstantValue(40),
    shape: new ConeEmitter({ radius: 0.2, angle: Math.PI / 6 }),
    material: new THREE.MeshBasicMaterial({ color: 0xffffff, side: THREE.DoubleSide }), renderMode: RenderMode.BillBoard,
  });
  ps.emitter.rotation.x = -Math.PI / 2;
  batch.addSystem(ps);
  const group = new THREE.Scene(); group.add(ps.emitter); group.add(batch); // three.quarks disposes systems whose root is not a Scene
  group.updateMatrixWorld(true);
  for (let i = 0; i < frame; i++) batch.update(1 / fps);
  group.traverse((o) => { o.frustumCulled = false; });
  return { group, count: ps.particleNum };
}

export const QuarksTest: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const { group, count } = useMemo(() => buildBurst(frame, fps), [frame, fps]);
  return (
    <AbsoluteFill style={{ background: "#123" }}>
      <ThreeCanvas width={width} height={height} camera={{ fov: 50, position: [0, 1.5, 6] }}>
        <primitive object={group} />
      </ThreeCanvas>
      <div style={{ position: "absolute", top: 20, left: 20, color: "white", fontSize: 40 }}>particles: {count}</div>
    </AbsoluteFill>
  );
};
