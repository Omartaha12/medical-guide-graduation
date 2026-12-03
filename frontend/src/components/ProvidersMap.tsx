import React, { useEffect, useRef } from 'react';
import { MapContainer, TileLayer, Marker, Popup, useMap } from 'react-leaflet';
import L from 'leaflet';
import type { HealthcareProviderOut } from '../types';
import { useApp } from '../context/AppContext';
import { t } from '../i18n';
import { translateSpecialty } from '../utils/clinicalTranslations';

// Fix default Leaflet icon paths in Vite
delete (L.Icon.Default.prototype as unknown as Record<string, unknown>)._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon-2x.png',
  iconUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon.png',
  shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-shadow.png',
});

const patientIcon = new L.Icon({
  iconUrl: 'https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-2x-blue.png',
  shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-shadow.png',
  iconSize: [25, 41], iconAnchor: [12, 41], popupAnchor: [1, -34],
});

const emergencyIcon = new L.Icon({
  iconUrl: 'https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-2x-red.png',
  shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-shadow.png',
  iconSize: [25, 41], iconAnchor: [12, 41], popupAnchor: [1, -34],
});

const clinicIcon = new L.Icon({
  iconUrl: 'https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-2x-green.png',
  shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-shadow.png',
  iconSize: [25, 41], iconAnchor: [12, 41], popupAnchor: [1, -34],
});

function FlyToLocation({ lat, lng }: { lat: number; lng: number }) {
  const map = useMap();
  useEffect(() => { map.flyTo([lat, lng], 13); }, [lat, lng, map]);
  return null;
}

interface Props {
  providers: HealthcareProviderOut[];
  patientLat?: number;
  patientLng?: number;
}

export default function ProvidersMap({ providers, patientLat, patientLng }: Props) {
  const { lang } = useApp();
  // Default center: Tanta
  const center: [number, number] = patientLat && patientLng
    ? [patientLat, patientLng]
    : [30.7965, 31.0004];

  return (
    <div className="map-container">
      <MapContainer center={center} zoom={13} style={{ height: '380px', width: '100%', borderRadius: '12px' }}>
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        {patientLat && patientLng && (
          <>
            <FlyToLocation lat={patientLat} lng={patientLng} />
            <Marker position={[patientLat, patientLng]} icon={patientIcon}>
              <Popup><strong>{t(lang, 'your_location')}</strong></Popup>
            </Marker>
          </>
        )}
        {providers.map(p => (
          <Marker
            key={p.id}
            position={[p.latitude, p.longitude]}
            icon={p.is_emergency ? emergencyIcon : clinicIcon}
          >
            <Popup>
              <div style={{ minWidth: 200 }} dir={lang === 'ar' ? 'rtl' : 'ltr'}>
                <strong>{p.facility_name}</strong><br />
                <em>{translateSpecialty(p.specialty, lang)}</em><br />
                <a href={`tel:${p.phone}`} className="font-mono" dir="ltr">{p.phone}</a><br />
                {p.distance_km !== undefined && <span className="font-mono">{p.distance_km.toFixed(1)} {t(lang, 'km_away')}</span>}
                {(p.google_maps_directions_url || p.google_maps_url) && (
                  <><br /><a href={p.google_maps_directions_url || p.google_maps_url} target="_blank" rel="noopener noreferrer">
                    {t(lang, 'directions')}
                  </a></>
                )}
              </div>
            </Popup>
          </Marker>
        ))}
      </MapContainer>
    </div>
  );
}
