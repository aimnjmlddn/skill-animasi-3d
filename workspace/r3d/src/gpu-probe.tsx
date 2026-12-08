// Probe GPU: baca renderer WebGL sebenar dalam browser yang Remotion guna untuk render.
// Guna oleh setup-windows.ps1 (langkah 7) kerana chrome-headless-shell tak buka chrome://gpu.
//   npx remotion still src/gpu-probe.tsx GpuProbe out/gpu-probe.png --log=verbose
import React from "react";
import { Composition, registerRoot } from "remotion";

const probe = (): string => {
  const canvas = document.createElement("canvas");
  const gl = (canvas.getContext("webgl2") || canvas.getContext("webgl")) as WebGLRenderingContext | null;
  if (!gl) return "GPU-PROBE webgl=none";
  const ext = gl.getExtension("WEBGL_debug_renderer_info");
  const vendor = ext ? gl.getParameter(ext.UNMASKED_VENDOR_WEBGL) : gl.getParameter(gl.VENDOR);
  const renderer = ext ? gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER);
  const software = /swiftshader|llvmpipe|software|microsoft basic render/i.test(String(renderer));
  return `GPU-PROBE webgl=${software ? "software" : "hardware"} vendor=${vendor} renderer=${renderer}`;
};

const GpuProbe: React.FC = () => {
  const info = React.useMemo(probe, []);
  console.log(info);
  return (
    <div style={{ background: "#111", color: "#0f0", fontSize: 20, padding: 20, width: "100%", height: "100%" }}>
      {info}
    </div>
  );
};

registerRoot(() => (
  <Composition id="GpuProbe" component={GpuProbe} durationInFrames={1} fps={30} width={960} height={120} />
));
