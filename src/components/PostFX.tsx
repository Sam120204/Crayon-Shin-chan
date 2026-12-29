import { EffectComposer, Bloom, Vignette, Noise, ToneMapping } from '@react-three/postprocessing';
import { BlendFunction, ToneMappingMode } from 'postprocessing';
import type { TimeOfDay } from '../types/world';

interface PostFXProps {
  timeOfDay: TimeOfDay;
}

/**
 * Lightweight, cinema-grade post-processing stack (smooth 60 FPS even on integrated/software GPUs):
 * - Bloom: soft optical halation on glowing windows, Action Kamen TV, headlights & Action Beam
 * - Vignette: subtle dark-edge photographic lens framing
 * - Noise: fine 35mm organic film grain
 * - ACES Filmic Tone Mapping: rich highlight roll-off and deep shadow contrast
 */
export function PostFX({ timeOfDay }: PostFXProps) {
  return (
    <EffectComposer multisampling={0}>
      <Bloom
        mipmapBlur
        luminanceThreshold={1.05}
        luminanceSmoothing={0.25}
        intensity={timeOfDay === 'night' ? 0.58 : 0.28}
      />
      <Vignette offset={0.28} darkness={timeOfDay === 'night' ? 0.52 : 0.42} />
      <Noise opacity={0.026} blendFunction={BlendFunction.SOFT_LIGHT} />
      <ToneMapping mode={ToneMappingMode.ACES_FILMIC} />
    </EffectComposer>
  );
}
