import json
import os
from typing import List, Optional, Dict
from app.models.doctor import Doctor
from app.models.appointment import Appointment

from app.services.redis_service import redis_service

class DataManager:
    def __init__(self, doctors_file: str = "data/doctors.json"):
        self.doctors_file = doctors_file
        self.doctors: Dict[str, Doctor] = {}
        self.appointments: Dict[str, Appointment] = {}
        self.load_doctors()

    def load_doctors(self):
        """Load doctors from the JSON file."""
        if not os.path.exists(self.doctors_file):
            return

        with open(self.doctors_file, 'r') as f:
            data = json.load(f)
            for item in data:
                doctor = Doctor(**item)
                self.doctors[doctor.id] = doctor

    async def get_doctor_by_id(self, doctor_id: str) -> Optional[Doctor]:
        """Retrieve a doctor by their ID with Redis caching."""
        cache_key = f"doctor:{doctor_id}"
        cached_data = await redis_service.get(cache_key)
        
        if cached_data:
            return Doctor(**json.loads(cached_data))
            
        doctor = self.doctors.get(doctor_id)
        if doctor:
            await redis_service.set(cache_key, doctor.model_dump_json(), expire=3600)
        return doctor

    def get_doctors_by_specialization(self, specialization: str) -> List[Doctor]:
        """Retrieve all doctors matching a specific specialization (case-insensitive)."""
        spec = specialization.lower()
        return [doc for doc in self.doctors.values() if doc.specialization.lower() == spec]

    def get_all_specializations(self) -> List[str]:
        """Get a unique list of all doctor specializations."""
        specs = {doc.display_specialization for doc in self.doctors.values()}
        return sorted(list(specs))

    def save_appointment(self, appointment: Appointment):
        """Store an appointment in the in-memory dictionary."""
        self.appointments[appointment.id] = appointment

    def get_appointment_by_id(self, appointment_id: str) -> Optional[Appointment]:
        """Retrieve an appointment by its ID."""
        return self.appointments.get(appointment_id)

    def get_appointments_by_phone(self, phone: str) -> List[Appointment]:
        """Retrieve all appointments for a specific phone number."""
        return [appt for appt in self.appointments.values() if appt.phone == phone]

    def delete_appointment(self, appointment_id: str):
        """Remove an appointment from memory (e.g., on cancellation)."""
        if appointment_id in self.appointments:
            del self.appointments[appointment_id]

# Singleton instance for easy access across the app
data_manager = DataManager()
