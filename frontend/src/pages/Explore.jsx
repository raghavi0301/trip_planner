import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Search, Navigation, LocateFixed, Plus, Star, CloudSun, Utensils, Loader2 } from 'lucide-react';
import { useTrips } from '../context/TripContext';
import { api } from '../services/api';
import MapView from '../components/MapView';
import DataBadge from '../components/DataBadge';

export default function Explore() {
  const [params] = useSearchParams();
  const { activeTrip, refreshAll } = useTrips();

  const [query, setQuery] = useState(params.get('q') || activeTrip?.destination || 'Singapore');
  const [interest, setInterest] = useState('');
  const [guide, setGuide] = useState(null);
  const [weather, setWeather] = useState(null);
  const [selectedPlace, setSelectedPlace] = useState(null);
  const [route, setRoute] = useState(null);
  const [routeMode, setRouteMode] = useState('WALK');
  const [userLoc, setUserLoc] = useState(null);
  const [loading, setLoading] = useState(false);
  const [addedMsg, setAddedMsg] = useState('');

  const loadExplore = async (dest, intVal = '') => {
    setLoading(true);
    setRoute(null);
    setAddedMsg('');
    try {
      const [g, w] = await Promise.all([api.getPlaces(dest, intVal), api.getWeather(dest)]);
      setGuide(g);
      setWeather(w);
      if (g.attractions?.length) setSelectedPlace(g.attractions[0]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadExplore(query, interest);
  }, []);

  const allPlaces = guide ? [...guide.attractions, ...(guide.nearby_facilities || [])] : [];
  const itineraryStops = (activeTrip?.itinerary || []).map((it, i) => ({
    id: it.id,
    name: `Day ${it.day}: ${it.activity}`,
    category: it.category || 'sightseeing',
    description: it.description,
    lat: it.lat,
    lng: it.lng,
    opening_hours: it.opening_hours,
    estimated_cost_inr: it.estimated_cost,
    is_outdoor: it.is_outdoor,
    address: it.location,
    data_label: it.data_label || 'Estimated',
    seq: i + 1,
  }));
  const [showItineraryOnMap, setShowItineraryOnMap] = useState(false);
  const displayedPlaces = showItineraryOnMap && itineraryStops.length ? itineraryStops : allPlaces;
  const itineraryPolyline = showItineraryOnMap && itineraryStops.length > 1 ? itineraryStops.map((s) => [s.lat, s.lng]) : null;

  const handleUseLocation = () => {
    if (!navigator.geolocation) return;
    navigator.geolocation.getCurrentPosition((pos) => {
      setUserLoc({ lat: pos.coords.latitude, lng: pos.coords.longitude });
    });
  };

  const handleRoute = async (target) => {
    if (!target) return;
    setSelectedPlace(target);
    const origin = userLoc || (allPlaces[0] && allPlaces[0].id !== target.id ? allPlaces[0] : { lat: target.lat - 0.01, lng: target.lng - 0.01 });
    const res = await api.computeRoute({
      origin_lat: origin.lat,
      origin_lng: origin.lng,
      dest_lat: target.lat,
      dest_lng: target.lng,
      mode: routeMode,
    });
    setRoute(res);
  };

  const handleAddToItinerary = async (place) => {
    if (!activeTrip || !place) return;
    await api.addActivity(activeTrip.id, {
      day: 1,
      period: 'afternoon',
      activity: place.name,
      category: place.category || 'sightseeing',
      description: place.description || '',
      location: place.address || guide?.destination || '',
      lat: place.lat,
      lng: place.lng,
      estimated_cost: place.estimated_cost_inr || 0,
      is_outdoor: place.is_outdoor ?? true,
    });
    await refreshAll();
    setAddedMsg(`Added "${place.name}" to Day 1 of your itinerary!`);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Explore, Travel Guide & Interactive Map</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">Search destinations, inspect markers, compute routes, and add places to your itinerary.</p>
        </div>
        <form onSubmit={(e) => { e.preventDefault(); loadExplore(query, interest); }} className="flex flex-wrap gap-2">
          <input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Destination (e.g. Singapore, Goa, Jaipur)" className="px-3.5 py-2 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-[#1F2937] text-sm" />
          <input value={interest} onChange={(e) => setInterest(e.target.value)} placeholder="Interest (culture, food, museum)" className="px-3.5 py-2 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-[#1F2937] text-sm" />
          <button type="submit" disabled={loading} className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-[#12B8A6] text-white text-sm font-semibold">
            {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Search className="w-4 h-4" />} Search
          </button>
        </form>
      </div>

      {addedMsg && <div className="p-3 rounded-xl bg-emerald-50 dark:bg-emerald-900/30 border border-emerald-200 dark:border-emerald-700 text-sm text-emerald-700 dark:text-emerald-200">{addedMsg}</div>}

      {/* 65-70% Map + 30-35% Place Details & Search Panel */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-8 space-y-2">
          {itineraryStops.length > 0 && (
            <div className="flex items-center justify-between px-1 text-xs">
              <span className="text-slate-500 dark:text-slate-400">
                Showing: <strong>{showItineraryOnMap ? `Active Trip Itinerary (${itineraryStops.length} stops)` : `${guide?.destination || query} Guide (${allPlaces.length} places)`}</strong>
              </span>
              <button
                type="button"
                onClick={() => {
                  setShowItineraryOnMap(!showItineraryOnMap);
                  setSelectedPlace(null);
                }}
                className="px-3 py-1 rounded-lg bg-[#12B8A6]/15 text-[#0F9B8E] dark:text-[#12B8A6] font-semibold hover:bg-[#12B8A6]/25"
              >
                {showItineraryOnMap ? 'Show Destination Guide' : 'Show My Itinerary Route'}
              </button>
            </div>
          )}
          <MapView
            places={displayedPlaces}
            selectedPlace={selectedPlace}
            onSelectPlace={(p) => setSelectedPlace(p)}
            routePolyline={route?.polyline || itineraryPolyline}
            userLocation={userLoc}
            heightPx={520}
          />
        </div>

        <div className="lg:col-span-4 space-y-4">
          <div className="p-4 rounded-2xl bg-white dark:bg-[#1F2937] border border-slate-200 dark:border-slate-700 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="font-bold text-sm flex items-center gap-1.5"><Navigation className="w-4 h-4 text-[#12B8A6]" /> Route & Location</h2>
              <button type="button" onClick={handleUseLocation} className="text-xs font-semibold text-[#12B8A6] hover:underline flex items-center gap-1">
                <LocateFixed className="w-3.5 h-3.5" /> {userLoc ? 'Located' : 'My Location'}
              </button>
            </div>
            <div className="flex gap-2">
              {['WALK', 'DRIVE'].map((m) => (
                <button key={m} onClick={() => setRouteMode(m)} className={`flex-1 py-1.5 rounded-xl text-xs font-semibold border ${routeMode === m ? 'bg-[#12B8A6] text-white border-[#12B8A6]' : 'border-slate-300 dark:border-slate-600'}`}>
                  {m === 'WALK' ? 'Walking' : 'Driving'}
                </button>
              ))}
            </div>
            {route && (
              <div className="p-3 rounded-xl bg-teal-50 dark:bg-teal-900/20 border border-teal-200 dark:border-teal-800 text-xs space-y-1">
                <div className="flex justify-between font-bold">
                  <span>{route.distance_km} km · ~{route.duration_minutes} mins</span>
                  <DataBadge label={route.data_label} />
                </div>
                {route.steps.map((s, i) => <p key={i}>• {s}</p>)}
              </div>
            )}
          </div>

          {selectedPlace && (
            <div className="p-4 rounded-2xl bg-white dark:bg-[#1F2937] border border-slate-200 dark:border-slate-700 space-y-2.5">
              <div className="flex items-center justify-between">
                <span className="text-xs uppercase font-bold text-[#12B8A6]">{selectedPlace.category}</span>
                <DataBadge label={selectedPlace.data_label} />
              </div>
              <h3 className="font-bold text-base">{selectedPlace.name}</h3>
              {selectedPlace.rating && <p className="text-xs text-amber-500 flex items-center gap-1"><Star className="w-3.5 h-3.5 fill-amber-400" /> {selectedPlace.rating}</p>}
              <p className="text-xs text-slate-600 dark:text-slate-300">{selectedPlace.description}</p>
              {selectedPlace.opening_hours && <p className="text-xs text-slate-500">Hours: {selectedPlace.opening_hours}</p>}
              <div className="flex gap-2 pt-2">
                <button onClick={() => handleRoute(selectedPlace)} className="flex-1 py-2 rounded-xl bg-[#102A43] text-white text-xs font-semibold">Navigate</button>
                {activeTrip && (
                  <button onClick={() => handleAddToItinerary(selectedPlace)} className="flex-1 py-2 rounded-xl bg-[#12B8A6] text-white text-xs font-semibold inline-flex items-center justify-center gap-1">
                    <Plus className="w-3.5 h-3.5" /> Add to Trip
                  </button>
                )}
              </div>
            </div>
          )}

          <div className="p-4 rounded-2xl bg-white dark:bg-[#1F2937] border border-slate-200 dark:border-slate-700">
            <p className="text-xs font-bold uppercase text-slate-500 mb-2">Places ({displayedPlaces.length})</p>
            <div className="max-h-48 overflow-y-auto space-y-1.5">
              {displayedPlaces.map((p) => (
                <button key={p.id} onClick={() => setSelectedPlace(p)} className={`w-full text-left px-3 py-2 rounded-xl text-xs border ${selectedPlace?.id === p.id ? 'bg-[#12B8A6]/15 border-[#12B8A6]' : 'border-slate-200 dark:border-slate-700'}`}>
                  <span className="font-semibold block">{p.name}</span>
                  <span className="text-slate-500 capitalize">{p.category}</span>
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* AI Travel Guide + Weather */}
      {guide && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 p-6 rounded-2xl bg-white dark:bg-[#1F2937] border border-slate-200 dark:border-slate-700 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="font-bold text-lg">{guide.destination} Travel Guide</h2>
              <DataBadge label={guide.data_label} />
            </div>
            <p className="text-sm text-slate-600 dark:text-slate-300">{guide.overview}</p>
            <p className="text-sm text-slate-600 dark:text-slate-300"><strong>History & Culture:</strong> {guide.history_and_culture}</p>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-2 text-xs">
              <div className="p-3.5 rounded-xl bg-amber-50 dark:bg-amber-900/20">
                <p className="font-bold mb-1.5 flex items-center gap-1.5"><Utensils className="w-4 h-4 text-amber-500" /> Local Food</p>
                <ul className="list-disc list-inside space-y-1">{guide.local_food.map((f, i) => <li key={i}>{f}</li>)}</ul>
              </div>
              <div className="p-3.5 rounded-xl bg-teal-50 dark:bg-teal-900/20">
                <p className="font-bold mb-1.5">Tips & Customs</p>
                <ul className="list-disc list-inside space-y-1">{guide.tips_and_customs.map((t, i) => <li key={i}>{t}</li>)}</ul>
              </div>
            </div>
          </div>

          {weather && (
            <div className="p-6 rounded-2xl bg-white dark:bg-[#1F2937] border border-slate-200 dark:border-slate-700 space-y-3">
              <div className="flex items-center justify-between">
                <h2 className="font-bold flex items-center gap-2"><CloudSun className="w-5 h-5 text-amber-500" /> 5-Day Forecast</h2>
                <DataBadge label={weather.data_label} />
              </div>
              {weather.daily.map((d) => (
                <div key={d.datetime_str} className="flex items-center justify-between p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800 text-xs">
                  <div><p className="font-semibold">{d.datetime_str}</p><p className="text-slate-500">{d.condition} · {d.rain_probability}% rain</p></div>
                  <span className="font-bold text-sm">{d.temp_c}°C</span>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

