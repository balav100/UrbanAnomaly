import {useEffect, useRef} from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import type {Station} from './api';

export function StationMap({stations, selected, onSelect}: {
  stations: Station[]; selected: string; onSelect: (station: string) => void;
}) {
  const container = useRef<HTMLDivElement>(null);
  const map = useRef<L.Map | null>(null);
  const markers = useRef<L.LayerGroup | null>(null);
  const select = useRef(onSelect);
  select.current = onSelect;

  useEffect(() => {
    if (!container.current) return;
    const instance = L.map(container.current, {scrollWheelZoom: false}).setView([39.93, 116.39], 9);
    map.current = instance;
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 19, attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
    }).addTo(instance);
    markers.current = L.layerGroup().addTo(instance);
    const resize = new ResizeObserver(() => instance.invalidateSize());
    resize.observe(container.current);
    return () => { resize.disconnect(); instance.remove(); map.current = null; };
  }, []);

  useEffect(() => {
    if (!map.current || !markers.current) return;
    const points = stations.flatMap(({latitude, longitude}) =>
      latitude === null || longitude === null ? [] : [L.latLng(latitude, longitude)]);
    if (points.length) map.current.fitBounds(L.latLngBounds(points), {padding: [40, 40], maxZoom: 12, animate: false});
  }, [stations]);

  useEffect(() => {
    if (!markers.current) return;
    markers.current.clearLayers();
    for (const station of stations) {
      if (station.latitude === null || station.longitude === null) continue;
      const point = document.createElement('button');
      point.textContent = String(station.alerts);
      point.className = `map-pin ${station.alerts ? 'map-pin-alert' : ''} ${selected === station.name ? 'map-pin-selected' : ''}`;
      point.title = `${station.name} · ${station.alerts} flagged`;
      point.setAttribute('aria-label', point.title);
      point.onclick = () => select.current(station.name);
      L.marker([station.latitude, station.longitude], {
        keyboard: false, icon: L.divIcon({html: point, className: 'map-marker', iconSize: [34, 34]}),
      }).addTo(markers.current);
    }
  }, [stations, selected]);

  if (!stations.some(station => station.latitude !== null && station.longitude !== null)) {
    return <div className="map-empty">Add latitude and longitude to plot monitoring locations.</div>;
  }
  return <div ref={container} className="station-map" aria-label="Interactive map of monitoring locations" />;
}
