// CB6-JARTIC-SPEC-20261205: synchronize existing MapLibre map, no grouping.
import type { Map } from 'maplibre-gl';
export function syncCamera(map: Map, sample: number[], devicePixelRatio: number): void {
  const [lat, lon, dx, dy] = sample;
  const step = Math.hypot(dx, dy) * devicePixelRatio;
  if (!Number.isFinite(step) || step <= 0 || !Number.isFinite(lat) || !Number.isFinite(lon)) return;
  const zoom = Math.log2(360 / (512 * step));
  const bearing = Math.atan2(dy, dx) * 180 / Math.PI;
  map.jumpTo({center: [lon, lat], zoom, bearing, pitch: 0});
}
