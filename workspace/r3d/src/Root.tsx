import React from "react";
import { Composition } from "remotion";
import { CartoonTest } from "./CartoonTest";
import { QuarksTest } from "./QuarksTest";
import { BridgeShort as RailShort, BRIDGE_FRAMES as RAIL_FRAMES } from "./videos/rail/Bridge";
export const Root: React.FC = () => (
  <>
  <Composition id="QuarksTest" component={QuarksTest} durationInFrames={60} fps={30} width={540} height={540} />
  <Composition id="CartoonTest" component={CartoonTest} durationInFrames={90} fps={30} width={540} height={960} />
  <Composition id="RailShort" component={RailShort} durationInFrames={RAIL_FRAMES} fps={30} width={1080} height={1920} />
  </>
);
