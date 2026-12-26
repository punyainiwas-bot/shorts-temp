import React from "react";
import { Composition } from "remotion";
import { MolassesShort, MOLASSES_FRAMES } from "./videos/molasses/Molasses";
import { EmuWarShort, EMUWAR_FRAMES } from "./videos/emuwar/EmuWar";

export const Root: React.FC = () => (
  <>
    <Composition id="Molasses" component={MolassesShort} durationInFrames={MOLASSES_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="EmuWar" component={EmuWarShort} durationInFrames={EMUWAR_FRAMES} fps={30} width={1080} height={1920} />
  </>
);
