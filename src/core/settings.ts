export type QName = 'low' | 'medium' | 'high' | 'ultra';
export interface Quality {
  name: QName; ao: boolean; aoScale: number; ssr: boolean; ssrScale: number; taa: boolean; bloom: boolean; bloomScale: number; haze: boolean;
  scale: number; cascades: number; shadowMap: number; shadowFar: number; near: number; mid: number; peds: number; cars: number; probe: number; /** Eget förpass med normaler (behövs bara för speglingar i skärmbilden). Kostar en extra ritning av allt. */ pre: boolean; lights: number; trees: number;
}
export const QUALITY: Record<QName, Quality> = {
  low: { name: 'low', pre: false, ao: false, aoScale: .5, ssr: false, ssrScale: .5, taa: false, bloom: true, bloomScale: .25, haze: false, scale: .75, cascades: 2, shadowMap: 1024, shadowFar: 160, near: 380, mid: 1300, peds: 28, cars: 26, probe: 0, lights: 2, trees: .5 },
  medium: { name: 'medium', pre: false, ao: true, aoScale: .5, ssr: false, ssrScale: .5, taa: true, bloom: true, bloomScale: .5, haze: true, scale: .85, cascades: 3, shadowMap: 1536, shadowFar: 260, near: 520, mid: 2000, peds: 55, cars: 42, probe: 64, lights: 4, trees: .8 },
  high: { name: 'high', pre: true, ao: true, aoScale: .5, ssr: true, ssrScale: .5, taa: true, bloom: true, bloomScale: .5, haze: true, scale: 1, cascades: 3, shadowMap: 2048, shadowFar: 380, near: 650, mid: 2600, peds: 90, cars: 60, probe: 96, lights: 6, trees: 1 },
  ultra: { name: 'ultra', pre: true, ao: true, aoScale: 1, ssr: true, ssrScale: 1, taa: true, bloom: true, bloomScale: 1, haze: true, scale: 1, cascades: 4, shadowMap: 4096, shadowFar: 600, near: 850, mid: 3500, peds: 140, cars: 90, probe: 128, lights: 8, trees: 1 },
};
