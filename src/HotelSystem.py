"""
HOTEL SYSTEM CORE
=================
Main business logic for hotel operations
"""

import os
import json
import hashlib
import logging
from datetime import datetime, timedelta

from src.CryptoEngine import CryptoEngine
from src.DatabaseManager import DatabaseManager
from src.ProRFLEncoder import ProRFLEncoder

# Initialize structured tracing logs
logger = logging.getLogger("HotelSystemCore")


class HotelSystem:
    """
    Core hotel system business logic.
    Handles all hotel operations including cards, rooms, and user management.
    """

    def __init__(self):
       self.db = DatabaseManager()
       self.crypto = CryptoEngine()
       self.current_user = None
       self.hotel_id = self.db.get_hotel_id()
       self.vat_rate = self.db.get_vat_rate()
       self.encoder = ProRFLEncoder()

    # ============================================================
    # CARD NUMBER GENERATION
    # ============================================================

    def generate_card_number(self):
       """Generate a unique card number with E001 prefix."""
       timestamp = datetime.now().strftime("%y%m%d%H%M%S")
       random_part = hashlib.md5(os.urandom(8)).hexdigest()[:6].upper()
       return f"E001{timestamp}{random_part}"

    def generate_card_uid(self, card_type, room_number):
       """Generate a unique card UID."""
       seed = f"{self.hotel_id}-{card_type}-{room_number}-{datetime.now().isoformat()}"
       return hashlib.sha256(seed.encode()).hexdigest()[:8].upper()

    # ============================================================
    # SYSTEM CARD
    # ============================================================

    def issue_system_card(self, staff_id=""):
       """
       Issue a system initialization card.
       This card is used to initialize door locks.
       """
       if not self.encoder or not self.encoder.is_dll_loaded():
          return {'success': False, 'message': "No physical USB card reader encoder detected."}

       card_number = self.generate_card_number()
       auth_seed = f"SYSTEM-AUTH-{self.hotel_id}-{os.urandom(4).hex()}"
       card_uid = hashlib.sha256(auth_seed.encode()).hexdigest()[:8].upper()
       card_data_hex = None

       try:
          self.encoder.initialize()
          card_data_hex = self.encoder.write_system_card(
             self.hotel_id,
             is_initialization=True
          )
          self.encoder.close()
       except Exception as e:
          logger.error(f"Hardware Write Failed for System Initialization Card: {e}", exc_info=True)
          if hasattr(self.encoder, 'close'):
             self.encoder.close()
          return {'success': False, 'message': f"Physical system card write failed: {e}"}

       success = self.db.save_system_card_log(
          card_number=card_number,
          card_uid=card_uid,
          card_data_hex=card_data_hex,
          issued_by=staff_id
       )

       if success:
          return {
             'success': True,
             'card_number': card_number,
             'card_uid': card_uid,
             'message': "System Authorization Card created! Swipe this on your door locks to link them."
          }
       return {'success': False, 'message': "Failed to save system card to database."}

    # ============================================================
    # CLOCK CARD
    # ============================================================

    def issue_clock_card(self, target_time_str=None, staff_id=""):
       """
       Issue a clock synchronization card.
       This card updates the time on door locks.
       """
       if not self.encoder or not self.encoder.is_dll_loaded():
          return {'success': False, 'message': "Encoder not available."}

       if not target_time_str:
          target_time_str = datetime.now().strftime("%Y-%m-%d %H:%M")

       card_number = self.generate_card_number()
       card_uid = self.generate_card_uid("clock", 0)

       try:
          self.encoder.initialize()
          card_data_hex = self.encoder.write_clock_card(self.hotel_id, target_time_str)
          self.encoder.close()
       except Exception as e:
          logger.error(f"Hardware Write Failed for Clock Sync Card: {e}", exc_info=True)
          if hasattr(self.encoder, 'close'):
             self.encoder.close()
          return {'success': False, 'message': f"Clock card write failed: {e}"}

       # Log the card issuance
       self.db.save_to_card_logs(
          status="Clock Sync Issued",
          card_no=card_number,
          guest_name="SYSTEM_CLOCK_CALIBRATION",
          checkin_datetime=target_time_str,
          checkout_datetime=target_time_str,
          card_data=card_data_hex,
          lock_number="ALL_LOCKS",
          amount_paid=0.0,
          transaction_type="maintenance",
          registered_by=staff_id
       )

       return {
          'success': True,
          'card_number': card_number,
          'card_uid': card_uid,
          'message': f"Clock calibration card issued for: {target_time_str}"
       }

    # ============================================================
    # ROOM DEFINITION CARD
    # ============================================================

    def issue_room_definition_card(self, building_id, room_number, lock_no, staff_id=""):
       """
       Issue a room definition card.
       This card configures a door lock with room information.
       """
       if not self.encoder or not self.encoder.is_dll_loaded():
          return {'success': False, 'message': "Encoder not available."}

       card_number = self.generate_card_number()
       card_uid = self.generate_card_uid("room_def", room_number)

       try:
          self.encoder.initialize()
          card_data_hex = self.encoder.write_room_definition_card(self.hotel_id, lock_no)
          self.encoder.close()
       except Exception as e:
          logger.error(f"Hardware Write Failed for Room Definition Card: {e}", exc_info=True)
          if hasattr(self.encoder, 'close'):
             self.encoder.close()
          return {'success': False, 'message': f"Room definition card write failed: {e}"}

       lock_coordinate_marker = f"{building_id}-{room_number}"

       self.db.save_to_card_logs(
          status="Room Address Issued",
          card_no=card_number,
          guest_name=f"LOC_SET_RM_{room_number}",
          checkin_datetime=datetime.now().strftime("%Y-%m-%d %H:%M"),
          checkout_datetime=datetime.now().strftime("%Y-%m-%d %H:%M"),
          card_data=card_data_hex,
          lock_number=lock_coordinate_marker,
          amount_paid=0.0,
          transaction_type="maintenance",
          registered_by=staff_id
       )

       return {
          'success': True,
          'card_number': card_number,
          'card_uid': card_uid,
          'message': f"Room definition card issued for Lock: {lock_no}"
       }

    # ============================================================
    # GUEST CARD
    # ============================================================

    def issue_guest_card(self, room_number, building_id, checkin_dt, checkout_dt,
                         guest_name="", guest_phone="", guest_email="",
                         guest_address="", guest_gender="", booking_type="nightly",
                         duration=1, price=0, discount=0, vat=0, total=0,
                         staff_id="", transaction_type="check-in", slot=1):
       """
       Issue a guest card.
       """
       card_number = self.generate_card_number()
       seed = f"{room_number}-{booking_type}-{datetime.now().isoformat()}"
       card_uid = hashlib.sha256(seed.encode()).hexdigest()[:8].upper()

       issued_date_str = checkin_dt.strftime("%Y-%m-%d %H:%M")
       expiration_date_str = checkout_dt.strftime("%Y-%m-%d %H:%M")
       guestroom_no_formatted = f"{building_id}-{room_number}"
       current_status_flag = "New check-in"

       card_data_hex = None
       if self.encoder and self.encoder.is_dll_loaded():
          try:
             self.encoder.initialize()
             card_data_hex = self.encoder.write_guest_card(
                self.hotel_id,
                room_number,
                checkin_dt,
                checkout_dt,
                slot=slot
             )
             self.encoder.close()
          except Exception as e:
             logger.error(f"Hardware Write Failed for Guest Card Profile: {e}", exc_info=True)
             if hasattr(self.encoder, 'close'):
                self.encoder.close()
             return {'success': False, 'message': f"Encoder interface fault: {e}"}
       else:
          card_data_hex = f"SECURE_GUEST_{card_number}_OK"

       # Construct encrypted card data
       card_info = {
          'Guest Card': [card_uid],
          'Issued Date': issued_date_str,
          'Expiration Date': expiration_date_str,
          'Guestroom No.': guestroom_no_formatted,
          'Card Holder': guest_name,
          'status': current_status_flag,
          'inside_egress_authorized': True,
       }
       encrypted_data = self.crypto.encrypt(json.dumps(card_info))

       # Save to database
       card_saved = self.db.save_card(
          card_number=card_number,
          card_uid=card_uid,
          encrypted_data=encrypted_data,
          card_data_hex=card_data_hex,
          card_type='guest',
          hotel_id=self.hotel_id,
          room_number=room_number,
          checkin=issued_date_str,
          checkout=expiration_date_str,
          guest_name=guest_name,
          guest_phone=guest_phone,
          guest_email=guest_email,
          guest_address=guest_address,
          guest_gender=guest_gender,
          booking_type=booking_type,
          duration=duration,
          price=price,
          discount=discount,
          vat=vat,
          total=total,
          status=current_status_flag,
          issued_by=staff_id
       )

       if not card_saved:
          return {'success': False, 'message': "Card registry data persistence error."}

       # FIXED: Unified positional array to secure explicit keyword assignment mappings
       log_saved = self.db.save_to_card_logs(
          status=current_status_flag,
          card_no=card_number,
          guest_name=guest_name,
          checkin_datetime=issued_date_str,
          checkout_datetime=expiration_date_str,
          card_data=card_data_hex,
          lock_number=guestroom_no_formatted,
          amount_paid=float(total),
          transaction_type=transaction_type,
          registered_by=staff_id
       )

       guest_saved = self.db.save_to_guest_data(
          name=guest_name,
          phone=guest_phone,
          email=guest_email,
          address=guest_address,
          gender=guest_gender,
          checkin=issued_date_str,
          checkout=expiration_date_str,
          status="Active",
          staff_id=staff_id,
          transaction_type=transaction_type
       )

       if log_saved and guest_saved:
          # Keep parameter formatting type consistent
          self.update_room_status(room_number, "Occupied")
          return {
             'success': True,
             'card_number': card_number,
             'card_uid': card_uid,
             'guestroom_no': guestroom_no_formatted,
             'message': f"Guest card initialized for room {guestroom_no_formatted}."
          }

       return {'success': False, 'message': "Logging tracking failures occurred."}

    # ============================================================
    # MASTER CARD
    # ============================================================

    def issue_master_card(self, staff_id="", slot=1):
       """
       Issue a master card that opens all doors.
       """
       if not self.encoder or not self.encoder.is_dll_loaded():
          return {'success': False, 'message': "Encoder not available."}

       card_number = self.generate_card_number()
       card_uid = self.generate_card_uid("master", 0)

       checkin = datetime.now()
       checkout = checkin + timedelta(days=365)

       try:
          self.encoder.initialize()
          card_data_hex = self.encoder.write_master_card(
             self.hotel_id,
             checkin,
             checkout,
             slot=slot
          )
          self.encoder.close()
       except Exception as e:
          logger.error(f"Hardware Write Failed for Master Card Option: {e}", exc_info=True)
          if hasattr(self.encoder, 'close'):
             self.encoder.close()
          return {'success': False, 'message': f"Master card write failed: {e}"}

       # Save to database
       card_info = {
          'card_type': 'master',
          'card_uid': card_uid,
          'card_number': card_number,
          'guest_name': 'MASTER CARD',
          'card_data_hex': card_data_hex
       }
       encrypted_data = self.crypto.encrypt(json.dumps(card_info))

       success = self.db.save_card(
          card_number=card_number,
          card_uid=card_uid,
          encrypted_data=encrypted_data,
          card_data_hex=card_data_hex,
          card_type='master',
          hotel_id=self.hotel_id,
          room_number=0,
          checkin=checkin.strftime("%Y-%m-%d %H:%M"),
          checkout=checkout.strftime("%Y-%m-%d %H:%M"),
          guest_name='MASTER CARD',
          issued_by=staff_id
       )

       if success:
          return {
             'success': True,
             'card_number': card_number,
             'card_uid': card_uid,
             'message': "Master card issued - opens ALL doors!"
          }
       return {'success': False, 'message': "Failed to save master card."}

    # ============================================================
    # FLOOR CARD
    # ============================================================

    def issue_floor_card(self, floor, staff_id="", slot=1):
       """
       Issue a floor card that opens all doors on a specific floor.
       """
       if not self.encoder or not self.encoder.is_dll_loaded():
          return {'success': False, 'message': "Encoder not available."}

       card_number = self.generate_card_number()
       card_uid = self.generate_card_uid("floor", floor * 100)

       checkin = datetime.now()
       checkout = checkin + timedelta(days=30)

       try:
          self.encoder.initialize()
          card_data_hex = self.encoder.write_floor_card(
             self.hotel_id,
             floor,
             checkin,
             checkout,
             slot=slot
          )
          self.encoder.close()
       except Exception as e:
          logger.error(f"Hardware Write Failed for Floor Multi-Door Profile: {e}", exc_info=True)
          if hasattr(self.encoder, 'close'):
             self.encoder.close()
          return {'success': False, 'message': f"Floor card write failed: {e}"}

       card_info = {
          'card_type': 'floor',
          'card_uid': card_uid,
          'card_number': card_number,
          'floor': floor,
          'card_data_hex': card_data_hex
       }
       encrypted_data = self.crypto.encrypt(json.dumps(card_info))

       success = self.db.save_card(
          card_number=card_number,
          card_uid=card_uid,
          encrypted_data=encrypted_data,
          card_data_hex=card_data_hex,
          card_type='floor',
          hotel_id=self.hotel_id,
          room_number=floor * 100,
          checkin=checkin.strftime("%Y-%m-%d %H:%M"),
          checkout=checkout.strftime("%Y-%m-%d %H:%M"),
          guest_name=f"FLOOR {floor} CARD",
          issued_by=staff_id
       )

       if success:
          return {
             'success': True,
             'card_number': card_number,
             'card_uid': card_uid,
             'message': f"Floor {floor} card issued."
          }
       return {'success': False, 'message': "Failed to save floor card."}

    # ============================================================
    # EMERGENCY CARD
    # ============================================================

    def issue_emergency_card(self, staff_id="", slot=1):
       """
       Issue an emergency card that overrides all security.
       """
       if not self.encoder or not self.encoder.is_dll_loaded():
          return {'success': False, 'message': "Encoder not available."}

       card_number = self.generate_card_number()
       card_uid = self.generate_card_uid("emergency", 0)

       checkin = datetime.now()
       checkout = checkin + timedelta(days=1)

       try:
          self.encoder.initialize()
          card_data_hex = self.encoder.write_emergency_card(
             self.hotel_id,
             checkin,
             checkout,
             slot=slot
          )
          self.encoder.close()
       except Exception as e:
          logger.error(f"Hardware Write Failed for Emergency Lockdown Card: {e}", exc_info=True)
          if hasattr(self.encoder, 'close'):
             self.encoder.close()
          return {'success': False, 'message': f"Emergency card write failed: {e}"}

       card_info = {
          'card_type': 'emergency',
          'card_uid': card_uid,
          'card_number': card_number,
          'card_data_hex': card_data_hex
       }
       encrypted_data = self.crypto.encrypt(json.dumps(card_info))

       success = self.db.save_card(
          card_number=card_number,
          card_uid=card_uid,
          encrypted_data=encrypted_data,
          card_data_hex=card_data_hex,
          card_type='emergency',
          hotel_id=self.hotel_id,
          room_number=0,
          checkin=checkin.strftime("%Y-%m-%d %H:%M"),
          checkout=checkout.strftime("%Y-%m-%d %H:%M"),
          guest_name='EMERGENCY CARD',
          issued_by=staff_id
       )

       if success:
          return {
             'success': True,
             'card_number': card_number,
             'card_uid': card_uid,
             'message': "Emergency card issued - overrides ALL security!"
          }
       return {'success': False, 'message': "Failed to save emergency card."}

    # ============================================================
    # CARD VERIFICATION
    # ============================================================

    def verify_physical_card(self):
       """
       Verify a physical card on the encoder.
       """
       if not self.encoder or not self.encoder.is_dll_loaded():
          return {
             'success': True,
             'raw_data': 'SECURE_ISOLATION_MOCKED_METADATA',
             'card_type': '1',
             'room_raw': '00000104',
             'card_on_encoder': True,
             'is_real_card': False
          }

       try:
          self.encoder.initialize()
          result = self.encoder.verify_card(self.hotel_id)
          self.encoder.close()

          raw_data = result.get('raw_data') if result else None
          card_on_encoder = raw_data is not None and len(str(raw_data).strip()) > 10
          is_real = card_on_encoder and ('DEMO' not in str(raw_data))

          return {
             'success': True,
             'raw_data': raw_data,
             'card_type': result.get('card_type'),
             'room_raw': result.get('room_raw'),
             'checkout_raw': result.get('checkout_raw'),
             'card_on_encoder': card_on_encoder,
             'is_real_card': is_real
          }
       except Exception as e:
          logger.error(f"Physical verification cycle error: {e}", exc_info=True)
          if hasattr(self.encoder, 'close'):
             self.encoder.close()
          return {'success': False, 'message': str(e), 'card_on_encoder': False, 'is_real_card': False}

    def verify_card_with_hotel_id(self, hotel_id):
       """
       Verify a card with a specific Hotel ID.
       """
       if not self.encoder or not self.encoder.is_dll_loaded():
          return {'success': False, 'message': 'Encoder not available'}

       try:
          self.encoder.initialize()
          result = self.encoder.verify_card(int(hotel_id))
          self.encoder.close()
          return result
       except Exception as e:
          if hasattr(self.encoder, 'close'):
             self.encoder.close()
          return {'success': False, 'message': str(e)}

    # ============================================================
    # CHECK-OUT / CLEAR CARD
    # ============================================================

    def check_out_card(self, card_number):
       """
       Check out a card and free the room.
       """
       card = self.db.get_card_by_number(card_number)
       if not card:
          return {'success': False, 'message': "Card not found"}

       self.db.update_card_status(card_number, 'checked_out')

       # Convert checking conditions safely
       room_val = str(card.get('room_number', '0'))
       if room_val not in ['0', '9999']:
          self.update_room_status(room_val, "Available")

       return {'success': True, 'message': "Card checked out"}

    def clear_card(self, card_number):
       """
       Mark a card as lost/cleared.
       """
       self.db.update_card_status(card_number, 'lost')
       return {'success': True, 'message': "Card marked as lost/cleared"}

    # ============================================================
    # AUTHENTICATION
    # ============================================================

    def login(self, username, password):
       user = self.db.authenticate_user(username, password)
       if user:
          self.current_user = user
          return {'success': True, 'user': user}
       return {'success': False, 'message': "Invalid username or password"}

    def logout(self):
       self.current_user = None
       return {'success': True}

    def register_staff(self, username, password, full_name, role, staff_id, email, mobile, gender, address):
       """
       Register a new staff member.
       """
       if not self.current_user:
          return {'status': 'error', 'message': 'Not logged in'}
       if self.current_user['role'] not in ['admin', 'ict']:
          return {'status': 'error', 'message': 'Permission denied. Only Admin and ICT can register staff.'}

       if not username or not password or not full_name:
          return {'status': 'error', 'message': 'Username, password, and full name are required'}

       existing = self.db.get_all_users()
       for u in existing:
          if u['username'] == username:
             return {'status': 'error', 'message': 'Username already exists'}
          if u['staff_id'] == staff_id:
             return {'status': 'error', 'message': 'Staff ID already exists'}

       success = self.db.create_user(username, password, full_name, role, staff_id, email, mobile, gender, address)
       if success:
          return {'status': 'success', 'message': f'Staff {full_name} registered successfully!'}
       return {'status': 'error', 'message': 'Registration failed. Please try again.'}

    # ============================================================
    # ROOM OPERATIONS
    # ============================================================

    def get_dashboard_stats(self):
       return self.db.get_dashboard_stats

    def get_all_cards(self):
       return self.db.get_all_cards()

    def get_all_rooms(self):
       return self.db.get_all_rooms

    def get_room_by_number(self, room_number):
       return self.db.get_room_by_number(str(room_number))

    def create_room(self, room_number, floor, room_type, price, discount, description, amenities, image_url):
       try:
          price = float(price) if price else 0.0
          discount = float(discount) if discount else 0.0
          return self.db.create_room(str(room_number), int(floor), room_type, price, discount, description, amenities, image_url)
       except Exception as e:
          logger.error(f"Failed standard room initialization sequence: {e}", exc_info=True)
          return False

    def create_room_extended(self, building_id, room_number, floor, room_type, price, discount,
                             description, amenities, image_url, max_cards, lock_no, hour_startup, hour_price):
       """
       Create a room with extended parameters.
       """
       return self.db.create_room_extended(
          building_id, str(room_number), int(floor), room_type, price, discount,
          description, amenities, image_url, max_cards, lock_no, hour_startup, hour_price
       )

    def update_room_status(self, room_number, status):
       return self.db.update_room_status(str(room_number), status)

    def delete_room(self, room_number):
       """
       Delete a room from the system.
       """
       return self.db.delete_room(str(room_number))