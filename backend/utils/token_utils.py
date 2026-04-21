import random
import string

def generate_registration_token():
    """Generate a unique 20-character alphanumeric token"""
    chars = string.ascii_uppercase + string.digits
    return ''.join(random.choices(chars, k=20))

def generate_otp():
    """Generate a 6-digit OTP"""
    return str(random.randint(100000, 999999))

def generate_school_code():
    """Generate a random 4-digit school code"""
    return str(random.randint(1000, 9999))

def assign_random_slot(used_slots):
    """
    Randomly assign a slot from 1-20
    used_slots: list of already assigned slots for this school
    """
    available = [i for i in range(1, 21) if i not in used_slots]
    if not available:
        return None
    return random.choice(available)