import React, { useEffect, useRef, useState } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import DataBadge from './DataBadge';

function createPinIcon(color, label, isSelected) {
  const size = isSelected ? 34 : 28;
  return L.divIcon({
    className: 'custom-tm-pin',
    html: `<div style="
      width:${size}px;
      height:${size}px;
      border-radius:9999px;
      background:${color};
      color:#fff;
      font-weight:700;
      font-size:12px;
      display:flex;
      align-items:center;
      justify-content:center;
      border:${isSelected ? '3px solid #102A43' : '2px solid #ffffff'};
      box-shadow:0 3px 10px rgba(0,0,0,0.35);
    ">${label}</div>`,
    iconSize: [size, size],
    iconAnchor: [size / 2, size / 2],
  });
}

export default function MapView({
  places = [],
  selectedPlace = null,
  onSelectPlace,
  routePolyline = null,
  userLocation = null,
  heightPx = 520,
}) {
  const containerRef = useRef(null);
  const mapRef = useRef(null);
  const [satellite, setSatellite] = useState(false);
  const browserKey = import.meta.env.VITE_GOOGLE_MAPS_BROWSER_KEY;

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;

    if (mapRef.current) {
      mapRef.current.remove();
      mapRef.current = null;
    }

    const center = selectedPlace || places[0] || userLocation || { lat: 1.2897, lng: 103.8501 };
    const map = L.map(el, {
      center: [center.lat, center.lng],
      zoom: 13,
      zoomControl: true,
      scrollWheelZoom: true,
    });
    mapRef.current = map;

    const tileUrl = satellite
      ? 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}'
      : 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png';

    L.tileLayer(tileUrl, {
      maxZoom: 19,
      attribution: '&copy; OpenStreetMap contributors',
    }).addTo(map);

    const bounds = [];

    places.forEach((p, idx) => {
      if (typeof p.lat !== 'number' || typeof p.lng !== 'number') return;
      bounds.push([p.lat, p.lng]);
      const isSelected = selectedPlace?.id === p.id;
      const color =
        p.category === 'hotel'
          ? '#8b5cf6'
          : p.category === 'restaurant' || p.category === 'food'
          ? '#f59e0b'
          : p.category === 'transit' || p.category === 'medical'
          ? '#0284c7'
          : '#12B8A6';

      const marker = L.marker([p.lat, p.lng], {
        icon: createPinIcon(color, idx + 1, isSelected),
      }).addTo(map);

      marker.bindPopup(
        `<div style="min-width:160px">
          <strong>${idx + 1}. ${p.name}</strong><br/>
          <span style="color:#64748b;text-transform:capitalize">${p.category || 'attraction'}</span>
          ${p.rating ? `<br/>★ ${p.rating}` : ''}
        </div>`
      );
      marker.on('click', () => onSelectPlace?.(p));
      if (isSelected) {
        marker.openPopup();
      }
    });

    if (userLocation?.lat && userLocation?.lng) {
      bounds.push([userLocation.lat, userLocation.lng]);
      L.marker([userLocation.lat, userLocation.lng], {
        icon: createPinIcon('#2563eb', 'You', false),
      })
        .addTo(map)
        .bindPopup('<strong>Your Current Location</strong>');
    }

    if (routePolyline && routePolyline.length >= 2) {
      L.polyline(routePolyline, { color: '#12B8A6', weight: 4, opacity: 0.9 }).addTo(map);
      routePolyline.forEach((pt) => bounds.push(pt));
    }

    if (bounds.length > 1 && !selectedPlace) {
      map.fitBounds(bounds, { padding: [40, 40] });
    } else if (selectedPlace) {
      map.setView([selectedPlace.lat, selectedPlace.lng], 14);
    }

    // Ensure Leaflet measures the container accurately after layout paint
    const timer = setTimeout(() => {
      map.invalidateSize();
    }, 150);

    return () => {
      clearTimeout(timer);
      if (mapRef.current) {
        mapRef.current.remove();
        mapRef.current = null;
      }
    };
  }, [places, selectedPlace, routePolyline, userLocation, satellite]);

  return (
    <div className="rounded-2xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-[#1F2937] overflow-hidden shadow-sm">
      <div className="px-4 py-2.5 bg-slate-50 dark:bg-slate-800/70 border-b border-slate-200 dark:border-slate-700 flex flex-wrap items-center justify-between gap-2 text-xs">
        <div className="flex items-center gap-2">
          <span className="font-semibold">
            {browserKey ? 'Interactive Map (Google Maps Key Ready · Leaflet Renderer)' : 'Interactive Map (OpenStreetMap Fallback)'}
          </span>
          <DataBadge label={browserKey ? 'Live' : 'Demo'} />
        </div>
        <div className="flex items-center gap-3">
          <span className="hidden sm:inline text-[11px] text-slate-500 dark:text-slate-400">
            <span className="text-[#12B8A6]">●</span> Attractions &nbsp;
            <span className="text-amber-500">●</span> Food &nbsp;
            <span className="text-violet-500">●</span> Hotels &nbsp;
            <span className="text-sky-600">●</span> Facilities
          </span>
          <button
            type="button"
            onClick={() => setSatellite(!satellite)}
            className="px-2.5 py-1 rounded-lg border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700 font-medium hover:bg-slate-100"
          >
            {satellite ? 'Street View' : 'Satellite View'}
          </button>
        </div>
      </div>
      <div
        ref={containerRef}
        style={{ height: `${heightPx}px`, minHeight: `${heightPx}px`, width: '100%' }}
      />
    </div>
  );
}
