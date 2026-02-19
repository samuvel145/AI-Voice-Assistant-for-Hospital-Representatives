import re
from typing import Dict, List

def generate_appointment_id(phone_number: str, specialization: str, sequence: int) -> str:
    """
    Generate an appointment ID in the format: SPECIALTY_INITIAL-PHONE_MIDDLE_4-SEQUENCE
    Format example: "D-5551-234-001"
    """
    initial = specialization[0].upper()
    # Remove non-numeric characters from phone
    clean_phone = re.sub(r'\D', '', phone_number)
    # Get middle 4 digits (e.g., from 5551234567, get 1234)
    # If the phone number is short, we'll just take what's available
    middle_segment = clean_phone[3:7] if len(clean_phone) >= 7 else clean_phone[-4:]
    
    return f"{initial}-{middle_segment}-{sequence:03d}"

def get_daily_slots() -> List[str]:
    """
    Return the standard working slots for doctors.
    """
    return ["07:00", "08:00", "09:00", "10:00", "11:00", "13:00", "14:00", "15:00"]

def get_out_of_scope_responses() -> Dict[str, str]:
    """
    Return predefined responses for queries outside the scope of appointment management.
    """
    redirect = " I can help you book, reschedule, or cancel an appointment. What would you like to do?"
    
    return {
        "fees": "Our consultation fees vary by specialization, typically ranging from $50 to $150. For detailed pricing, please speak with our billing department at extension 405." + redirect,
        "location": "We are located at 123 Medical Plaza Drive. You can find detailed directions on our website." + redirect,
        "doctor_background": "Our doctors are board-certified experts in their respective fields with an average of 10 years of experience. Biographies are available on our website." + redirect,
        "emergency": "If this is a medical emergency, please hang up and dial 102 immediately. I can only assist with appointment scheduling." + redirect,
        "hospital_hours": "The hospital is open 24/7 for emergencies. General OPD hours are from 7 AM to 4 PM, Monday through Saturday." + redirect,
        "insurance": "We accept most major insurance providers. For a specific coverage query, please contact our insurance desk at extension 201." + redirect,
        "test_results": "Test results are typically available 2-3 business days after your visit. You can check them via the patient portal or contact the lab directly." + redirect,
        "pharmacy": "The hospital pharmacy is located on the ground floor and is open 24 hours a day." + redirect
    }

def format_phone_number(phone_string: str) -> str:
    """
    Normalize phone numbers to +91-XXX-XXX-XXXX format.
    """
    # Remove all non-digit characters
    digits = re.sub(r'\D', '', phone_string)
    
    # Handle possible country code prefixes (like 91 or 0)
    if digits.startswith('91') and len(digits) == 12:
        digits = digits[2:]
    elif digits.startswith('0') and len(digits) == 11:
        digits = digits[1:]
    
    # If we have 10 digits, format them
    if len(digits) == 10:
        return f"+91-{digits[:3]}-{digits[3:6]}-{digits[6:]}"
    
    # Return as-is if we can't format it reliably
    return phone_string
