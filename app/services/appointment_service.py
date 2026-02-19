import logging
from datetime import datetime
from typing import List, Optional, Dict, Any
from app.models.appointment import Appointment, AppointmentStatus
from app.services.data_manager import data_manager
from app.utils.mock_data import generate_appointment_id, get_daily_slots

logger = logging.getLogger(__name__)

class AppointmentService:
    """
    Handles business logic for managing hospital appointments.
    """
    def __init__(self):
        self.data = data_manager

    async def create_appointment(self, patient_name: str, phone: str, doctor_id: str, date: str, time: str) -> Dict[str, Any]:
        """
        Create a new appointment after validating doctor and slot availability.
        """
        logger.info(f"Attempting to create appointment for {patient_name} with {doctor_id}")
        
        doctor = self.data.get_doctor_by_id(doctor_id)
        if not doctor:
            return {"success": False, "error": "DOCTOR_NOT_FOUND"}

        # Validate slot availability
        available_slots = await self.get_available_slots(doctor_id, date)
        if time not in available_slots:
            return {"success": False, "error": "SLOT_UNAVAILABLE"}

        # Generate sequence (simplified: count total appointments in system + 1)
        sequence = len(self.data.appointments) + 1
        
        # Generate ID
        appointment_id = generate_appointment_id(phone, doctor.specialization, sequence)

        # Create record
        appointment = Appointment(
            id=appointment_id,
            patient_name=patient_name,
            phone=phone,
            doctor_id=doctor_id,
            doctor_name=doctor.name,
            specialization=doctor.display_specialization,
            date=date,
            time=time,
            status=AppointmentStatus.CONFIRMED
        )

        # Save
        self.data.save_appointment(appointment)
        logger.info(f"Appointment created successfully: {appointment_id}")
        
        return {
            "success": True, 
            "appointment_id": appointment_id,
            "appointment_data": appointment.model_dump()
        }

    async def reschedule_appointment(self, phone: str, appointment_id: str, new_date: str, new_time: str) -> Dict[str, Any]:
        """
        Reschedule an existing appointment for a patient.
        """
        logger.info(f"Attempting to reschedule appointment {appointment_id}")
        
        appointment = self.data.get_appointment_by_id(appointment_id)
        if not appointment:
            return {"success": False, "error": "APPOINTMENT_NOT_FOUND"}

        # Security check: phone number must match
        if appointment.phone != phone:
            return {"success": False, "error": "PHONE_MISMATCH"}

        if appointment.status == AppointmentStatus.CANCELED:
            return {"success": False, "error": "APPOINTMENT_CANCELED"}

        # Check availability of new slot
        available_slots = await self.get_available_slots(appointment.doctor_id, new_date)
        if new_time not in available_slots:
            return {"success": False, "error": "SLOT_UNAVAILABLE"}

        # Update
        appointment.date = new_date
        appointment.time = new_time
        appointment.status = AppointmentStatus.RESCHEDULED
        appointment.updated_at = datetime.now()
        
        logger.info(f"Appointment {appointment_id} rescheduled to {new_date} {new_time}")
        
        return {
            "success": True,
            "appointment_id": appointment_id,
            "appointment_data": appointment.model_dump()
        }

    async def cancel_appointment(self, phone: str, appointment_id: str) -> Dict[str, Any]:
        """
        Cancel an existing appointment.
        """
        logger.info(f"Attempting to cancel appointment {appointment_id}")
        
        appointment = self.data.get_appointment_by_id(appointment_id)
        if not appointment:
            return {"success": False, "error": "APPOINTMENT_NOT_FOUND"}

        # Security check: phone number must match
        if appointment.phone != phone:
            return {"success": False, "error": "PHONE_MISMATCH"}

        # Update status
        appointment.status = AppointmentStatus.CANCELED
        appointment.canceled_at = datetime.now()
        appointment.updated_at = datetime.now()
        
        logger.info(f"Appointment {appointment_id} canceled")
        
        return {"success": True, "appointment_id": appointment_id}

    async def get_available_slots(self, doctor_id: str, date: str) -> List[str]:
        """
        Calculate available time slots for a specific doctor on a given date.
        """
        standard_slots = get_daily_slots()
        
        # Find all booked (non-canceled) appointments for this doctor and date
        booked_times = [
            appt.time for appt in self.data.appointments.values()
            if appt.doctor_id == doctor_id and appt.date == date and appt.status != AppointmentStatus.CANCELED
        ]
        
        # Return slots that are not in the booked list
        return [slot for slot in standard_slots if slot not in booked_times]

    async def get_appointments_by_phone(self, phone: str) -> List[Dict[str, Any]]:
        """
        Retrieve all active appointments for a phone number.
        """
        appts = self.data.get_appointments_by_phone(phone)
        # Filter for non-canceled ones for general retrieval
        return [appt.model_dump() for appt in appts if appt.status != AppointmentStatus.CANCELED]

# Singleton instance
appointment_service = AppointmentService()
