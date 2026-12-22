"""Unified persistence layer: Firebase Firestore with local JSON fallback."""

from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional

from ..config import get_settings

_LOCK = threading.Lock()


class StorageService:
    """Stores trips, expenses, bookings, and alerts in Firestore or local JSON."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self._db = None
        self._backend_mode = "local_json"
        self._store_path: Path = self.settings.data_dir / "store.json"
        self._init_firestore()
        if self._db is None:
            self._ensure_local_store()

    def _init_firestore(self) -> None:
        cred_path = self.settings.firebase_credentials_path.strip()
        if not cred_path or not Path(cred_path).exists():
            return
        try:
            import firebase_admin
            from firebase_admin import credentials, firestore

            if not firebase_admin._apps:
                cred = credentials.Certificate(cred_path)
                firebase_admin.initialize_app(cred)
            self._db = firestore.client()
            self._backend_mode = "firestore"
        except Exception:
            self._db = None
            self._backend_mode = "local_json"

    def _ensure_local_store(self) -> None:
        self._store_path.parent.mkdir(parents=True, exist_ok=True)
        if not self._store_path.exists():
            initial = {
                "trips": {},
                "active_trip_id": None,
                "expenses": [],
                "bookings": [],
                "alerts": [],
            }
            self._store_path.write_text(json.dumps(initial, indent=2), encoding="utf-8")

    def _read_local(self) -> Dict[str, Any]:
        with _LOCK:
            self._ensure_local_store()
            return json.loads(self._store_path.read_text(encoding="utf-8"))

    def _write_local(self, data: Dict[str, Any]) -> None:
        with _LOCK:
            self._store_path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    @property
    def mode(self) -> str:
        return self._backend_mode

    # --- Trips ---
    def save_trip(self, trip: Dict[str, Any], set_active: bool = True) -> Dict[str, Any]:
        if self._db is not None:
            self._db.collection("trips").document(trip["id"]).set(trip)
            if set_active:
                self._db.collection("meta").document("active").set({"trip_id": trip["id"]})
            return trip
        data = self._read_local()
        data["trips"][trip["id"]] = trip
        if set_active:
            data["active_trip_id"] = trip["id"]
        self._write_local(data)
        return trip

    def get_trip(self, trip_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        if self._db is not None:
            target_id = trip_id
            if not target_id or target_id == "active":
                meta = self._db.collection("meta").document("active").get()
                target_id = meta.to_dict().get("trip_id") if meta.exists else None
            if not target_id:
                return None
            doc = self._db.collection("trips").document(target_id).get()
            return doc.to_dict() if doc.exists else None

        data = self._read_local()
        target_id = data.get("active_trip_id") if (not trip_id or trip_id == "active") else trip_id
        if not target_id:
            return None
        return data.get("trips", {}).get(target_id)

    def list_trips(self) -> List[Dict[str, Any]]:
        if self._db is not None:
            return [d.to_dict() for d in self._db.collection("trips").stream()]
        data = self._read_local()
        return list(data.get("trips", {}).values())

    # --- Expenses ---
    def add_expense(self, expense: Dict[str, Any]) -> Dict[str, Any]:
        if self._db is not None:
            self._db.collection("expenses").document(expense["id"]).set(expense)
            return expense
        data = self._read_local()
        data["expenses"].append(expense)
        self._write_local(data)
        return expense

    def list_expenses(self, trip_id: Optional[str] = None) -> List[Dict[str, Any]]:
        if self._db is not None:
            items = [d.to_dict() for d in self._db.collection("expenses").stream()]
        else:
            items = self._read_local().get("expenses", [])
        if trip_id and trip_id != "all":
            return [e for e in items if e.get("trip_id") == trip_id]
        return items

    def delete_expense(self, expense_id: str) -> bool:
        if self._db is not None:
            self._db.collection("expenses").document(expense_id).delete()
            return True
        data = self._read_local()
        before = len(data["expenses"])
        data["expenses"] = [e for e in data["expenses"] if e.get("id") != expense_id]
        self._write_local(data)
        return len(data["expenses"]) < before

    # --- Bookings ---
    def add_booking(self, booking: Dict[str, Any]) -> Dict[str, Any]:
        if self._db is not None:
            self._db.collection("bookings").document(booking["id"]).set(booking)
            return booking
        data = self._read_local()
        data["bookings"].append(booking)
        self._write_local(data)
        return booking

    def list_bookings(self, trip_id: Optional[str] = None) -> List[Dict[str, Any]]:
        if self._db is not None:
            items = [d.to_dict() for d in self._db.collection("bookings").stream()]
        else:
            items = self._read_local().get("bookings", [])
        if trip_id and trip_id != "all":
            items = [b for b in items if b.get("trip_id") == trip_id]
        return sorted(items, key=lambda x: x.get("start_datetime", ""))

    def update_booking_status(self, booking_id: str, status: str) -> Optional[Dict[str, Any]]:
        if self._db is not None:
            ref = self._db.collection("bookings").document(booking_id)
            doc = ref.get()
            if not doc.exists:
                return None
            ref.update({"status": status})
            updated = doc.to_dict()
            updated["status"] = status
            return updated
        data = self._read_local()
        for b in data["bookings"]:
            if b.get("id") == booking_id:
                b["status"] = status
                self._write_local(data)
                return b
        return None

    def delete_booking(self, booking_id: str) -> bool:
        if self._db is not None:
            self._db.collection("bookings").document(booking_id).delete()
            return True
        data = self._read_local()
        before = len(data["bookings"])
        data["bookings"] = [b for b in data["bookings"] if b.get("id") != booking_id]
        self._write_local(data)
        return len(data["bookings"]) < before

    # --- Alerts ---
    def add_alert(self, alert: Dict[str, Any]) -> Dict[str, Any]:
        if self._db is not None:
            self._db.collection("alerts").document(alert["id"]).set(alert)
            return alert
        data = self._read_local()
        # Avoid duplicate identical titles within same trip
        existing = [
            a for a in data["alerts"]
            if a.get("title") == alert.get("title") and a.get("trip_id") == alert.get("trip_id")
        ]
        if existing:
            return existing[0]
        data["alerts"].insert(0, alert)
        data["alerts"] = data["alerts"][:50]
        self._write_local(data)
        return alert

    def list_alerts(self, trip_id: Optional[str] = None) -> List[Dict[str, Any]]:
        if self._db is not None:
            items = [d.to_dict() for d in self._db.collection("alerts").stream()]
        else:
            items = self._read_local().get("alerts", [])
        if trip_id and trip_id != "all":
            items = [a for a in items if a.get("trip_id") in (trip_id, "active")]
        return items

    def mark_alert_read(self, alert_id: str) -> bool:
        if self._db is not None:
            self._db.collection("alerts").document(alert_id).update({"read": True})
            return True
        data = self._read_local()
        for a in data["alerts"]:
            if a.get("id") == alert_id:
                a["read"] = True
                self._write_local(data)
                return True
        return False


_storage_instance: Optional[StorageService] = None


def get_storage() -> StorageService:
    global _storage_instance
    if _storage_instance is None:
        _storage_instance = StorageService()
    return _storage_instance

