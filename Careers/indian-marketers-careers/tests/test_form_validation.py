"""
Unit tests for Indian Marketers Careers - Form Validation Logic
"""
import re
import unittest

def validate_candidate_name(name):
    if not name or not isinstance(name, str):
        return False, "Please enter your full name."
    name = name.strip()
    if len(name) < 2 or len(name) > 100:
        return False, "Full name must be between 2 and 100 characters."
    return True, ""

def validate_mobile_number(phone):
    if not phone or not isinstance(phone, str):
        return False, "Please provide your mobile number."
    phone = phone.strip()
    # Digits count between 10 and 15
    digits = re.sub(r'[^0-9]', '', phone)
    if len(digits) < 10 or len(digits) > 15:
        return False, "Please enter a valid 10 to 15 digit mobile number."
    return True, ""

def check_honeypot(post_data):
    hp_val = post_data.get('im_hp_check', '')
    if hp_val:
        return False, "Bot submission detected."
    return True, ""

def validate_privacy_ack(post_data):
    ack = post_data.get('privacy_acknowledged')
    if not ack or ack not in ['1', True, 'true']:
        return False, "Privacy acknowledgement required."
    return True, ""


class TestFormValidation(unittest.TestCase):

    def test_valid_names(self):
        valid_names = ["Aarav Sharma", "Priya Patel", "Dr. Rajesh Kumar", "Jean-Luc Picard", "O'Connor"]
        for name in valid_names:
            valid, msg = validate_candidate_name(name)
            self.assertTrue(valid, f"Expected {name} to be valid, got: {msg}")

    def test_invalid_names(self):
        invalid_names = ["", " ", "A", "x" * 101, None]
        for name in invalid_names:
            valid, msg = validate_candidate_name(name)
            self.assertFalse(valid, f"Expected {name} to be invalid")

    def test_valid_indian_and_intl_phones(self):
        valid_phones = [
            "+91 98765 43210",
            "+91-9876543210",
            "9876543210",
            "+1 (555) 234-5678",
            "+44 20 7946 0958",
            "+971 50 123 4567"
        ]
        for phone in valid_phones:
            valid, msg = validate_mobile_number(phone)
            self.assertTrue(valid, f"Expected {phone} to be valid, got: {msg}")

    def test_invalid_phones(self):
        invalid_phones = [
            "",
            "123",
            "abcdefghij",
            "123456789", # 9 digits
            "1234567890123456", # 16 digits
            None
        ]
        for phone in invalid_phones:
            valid, msg = validate_mobile_number(phone)
            self.assertFalse(valid, f"Expected {phone} to be invalid")

    def test_honeypot_detection(self):
        # Clean user submission
        valid, _ = check_honeypot({'im_hp_check': ''})
        self.assertTrue(valid)

        # Spambot submission
        valid, msg = check_honeypot({'im_hp_check': 'I am a bot'})
        self.assertFalse(valid)
        self.assertEqual(msg, "Bot submission detected.")

    def test_privacy_acknowledgement(self):
        # Acknowledged
        valid, _ = validate_privacy_ack({'privacy_acknowledged': '1'})
        self.assertTrue(valid)

        # Missing or unchecked
        valid, _ = validate_privacy_ack({})
        self.assertFalse(valid)
        valid, _ = validate_privacy_ack({'privacy_acknowledged': ''})
        self.assertFalse(valid)


if __name__ == '__main__':
    unittest.main()
