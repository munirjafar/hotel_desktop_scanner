"""
BACKEND BRIDGE FOR PYQT
=======================
Connects PyQt5 frontend to the hotel system backend
"""

import datetime
import json
import logging
from PyQt5.QtCore import QObject, pyqtSlot

from src.HotelSystem import HotelSystem

logger = logging.getLogger("BackendBridge")


class BackendBridge(QObject):

    def __init__(self, system_core: HotelSystem):
        super().__init__()
        self.sys = system_core
        self._current_user = None

    # ============================================================
    # AUTHENTICATION
    # ============================================================

    @pyqtSlot(str, str, result=str)
    def authenticate_user(self, username, password):
        """Authenticate a user and return user data."""
        res = self.sys.login(username, password)
        if res['success']:
            self._current_user = res['user']
            return json.dumps(res['user'])
        return json.dumps(None)

    @pyqtSlot(result=str)
    def get_current_user(self):
        """Get the currently logged in user."""
        if self._current_user:
            return json.dumps(self._current_user)
        return json.dumps(None)

    @pyqtSlot(result=str)
    def logout(self):
        """Log out the current user."""
        self._current_user = None
        self.sys.logout()
        return json.dumps({"success": True})

    # ============================================================
    # DASHBOARD & STATISTICS
    # ============================================================

    @pyqtSlot(result=str)
    def get_dashboard_stats(self):
        """Get dashboard statistics."""
        return json.dumps(self.sys.get_dashboard_stats())

    @pyqtSlot(result=str)
    def get_vat_rate(self):
        """Get the current VAT rate."""
        return str(self.sys.vat_rate)

    @pyqtSlot(result=str)
    def get_hotel_id(self):
        """Get the hotel ID."""
        return str(self.sys.hotel_id)

    # ============================================================
    # ROOM OPERATIONS
    # ============================================================

    @pyqtSlot(result=str)
    def get_all_rooms(self):
        """Get all rooms."""
        return json.dumps(self.sys.get_all_rooms())

    @pyqtSlot(str, result=str)
    def get_room_by_number(self, room_number):
        """Get room by number."""
        return json.dumps(self.sys.get_room_by_number(str(room_number)))

    @pyqtSlot(str, str, result=bool)
    def create_building(self, building_number, building_name):
        """Create a new building."""
        return self.sys.db.create_building(building_number, building_name)

    @pyqtSlot(result=str)
    def get_all_buildings(self):
        """Get all buildings."""
        return json.dumps(self.sys.db.get_all_buildings())

    @pyqtSlot(str, result=bool)
    def create_room_extended(self, json_payload_str):
        try:
            data = json.loads(json_payload_str)

            building_id = int(data.get('building_id') or 0)
            room_number = str(data.get('room_number') or '').strip()
            floor = int(data.get('floor') or 0)
            room_type = str(data.get('room_type') or 'Standard')
            price = float(data.get('price') or 0.0)
            discount = float(data.get('discount') or 0.0)
            description = str(data.get('description') or '')
            amenities = str(data.get('amenities') or '')
            image_url = str(data.get('image_url') or '')
            max_cards = int(data.get('max_cards') or 1)
            lock_no = str(data.get('lock_no') or '00000000')

            hour_startup = float(data.get('hour_startup') or data.get('hour_rate_startup') or 0.0)
            hour_price = float(data.get('hour_price') or data.get('hour_rate_price') or 0.0)

            return self.sys.create_room_extended(
                building_id, room_number, floor, room_type, price, discount,
                description, amenities, image_url, max_cards, lock_no,
                hour_startup, hour_price
            )
        except Exception as e:
            logger.error(f"Room creation payload translation failure: {e}", exc_info=True)
            return False

    @pyqtSlot(str, str)
    def update_room_status(self, room_number, status):
        """Update room status."""
        self.sys.update_room_status(str(room_number), status)

    @pyqtSlot(str, result=bool)
    def delete_room(self, room_number):
        """Delete a room."""
        return self.sys.delete_room(str(room_number))

    # ============================================================
    # CARD OPERATIONS
    # ============================================================

    @pyqtSlot(result=str)
    def get_all_cards(self):
        """Get all cards."""
        return json.dumps(self.sys.get_all_cards())

    @pyqtSlot(result=str)
    def verify_card(self):
        """Verify a card on the encoder."""
        return json.dumps(self.sys.verify_physical_card())

    @pyqtSlot(str, result=str)
    def verify_card_with_hotel_id(self, hotel_id):
        """Verify a card with a specific Hotel ID."""
        try:
            result = self.sys.verify_card_with_hotel_id(int(hotel_id))
            return json.dumps(result)
        except Exception as e:
            return json.dumps({"success": False, "error": str(e)})

    @pyqtSlot(str, str, str, str, str, str, str, str, str, str, int, float, float, float, float, str, result=str)
    def issue_guest_card(self, room_number, building_id, checkin, checkout,
                         guest_name, guest_phone, guest_email, guest_address,
                         guest_gender, booking_type, duration, price,
                         discount, vat, total, issued_by):
        try:
            checkin_dt = datetime.datetime.strptime(checkin, "%Y-%m-%d %H:%M")
            checkout_dt = datetime.datetime.strptime(checkout, "%Y-%m-%d %H:%M")

            result = self.sys.issue_guest_card(
                room_number=str(room_number).strip(),
                building_id=int(building_id),
                checkin_dt=checkin_dt,
                checkout_dt=checkout_dt,
                guest_name=guest_name,
                guest_phone=guest_phone,
                guest_email=guest_email,
                guest_address=guest_address,
                guest_gender=guest_gender,
                booking_type=booking_type,
                duration=int(duration),
                price=float(price),
                discount=float(discount),
                vat=float(vat),
                total=float(total),
                staff_id=issued_by
            )
            return json.dumps(result)
        except Exception as e:
            logger.error(f"Guest Card issuance execution cycle fault: {e}", exc_info=True)
            return json.dumps({"success": False, "error": str(e)})

    @pyqtSlot(str, result=str)
    def issue_master_card(self, staff_id):
        """Issue a master card."""
        result = self.sys.issue_master_card(staff_id=staff_id)
        return json.dumps(result)

    @pyqtSlot(int, str, result=str)
    def issue_floor_card(self, floor, staff_id):
        """Issue a floor card."""
        result = self.sys.issue_floor_card(floor, staff_id=staff_id)
        return json.dumps(result)

    @pyqtSlot(str, result=str)
    def issue_emergency_card(self, staff_id):
        """Issue an emergency card."""
        result = self.sys.issue_emergency_card(staff_id=staff_id)
        return json.dumps(result)

    @pyqtSlot(str, str, result=str)
    def issue_clock_card(self, target_time, staff_id):
        """Issue a clock synchronization card."""
        result = self.sys.issue_clock_card(target_time_str=str(target_time), staff_id=staff_id)
        return json.dumps(result)

    @pyqtSlot(str, str, str, result=str)
    def issue_room_definition_card(self, building_id, room_number, staff_id):
        """Issue a room definition card."""
        try:
            b_id = int(building_id)
            r_num = int(room_number)
            lock_no = f"{b_id:02d}{r_num:04d}"
        except ValueError:
            lock_no = f"{str(building_id).zfill(2)}{str(room_number).zfill(4)}"

        result = self.sys.issue_room_definition_card(
            building_id=str(building_id),
            room_number=str(room_number),
            lock_no=lock_no,
            staff_id=staff_id
        )
        return json.dumps(result)

    @pyqtSlot(str, result=str)
    def check_out_card(self, card_number):
        """Check out a card."""
        result = self.sys.check_out_card(card_number)
        return json.dumps(result)

    @pyqtSlot(str, result=str)
    def clear_card(self, card_number):
        """Clear/Lost a card."""
        result = self.sys.clear_card(card_number)
        return json.dumps(result)

    # ============================================================
    # USER OPERATIONS
    # ============================================================

    @pyqtSlot(result=str)
    def get_all_users(self):
        """Get all users."""
        return json.dumps(self.sys.db.get_all_users())

    @pyqtSlot(str, str, str, str, str, str, str, str, str, result=bool)
    def register_user(self, username, password, full_name, role, staff_id, email, mobile, gender, address):
        """Register a new user."""
        return self.sys.register_staff(
            username, password, full_name, role, staff_id, email, mobile, gender, address
        )

    @pyqtSlot(int, result=bool)
    def delete_user(self, user_id):
        """Delete a user by ID."""
        return self.sys.db.delete_user(user_id)

    @pyqtSlot(int, str, result=bool)
    def update_user_role(self, user_id, new_role):
        """Update a user's role."""
        return self.sys.db.update_user_role(user_id, new_role)

    # ============================================================
    # ENCODER CONTROL
    # ============================================================

    @pyqtSlot(result=bool)
    def initialize_encoder(self):
        """Initialize the USB encoder."""
        return self.sys.encoder.initialize() is not None

    @pyqtSlot(result=bool)
    def close_encoder(self):
        """Close the USB encoder connection."""
        self.sys.encoder.close()
        return True

    @pyqtSlot(result=bool)
    def is_encoder_ready(self):
        """Check if the encoder is ready."""
        return self.sys.encoder.is_dll_loaded()

    @pyqtSlot(result=str)
    def read_card_raw(self):
        """Read raw card data from the encoder."""
        try:
            self.sys.encoder.initialize()
            raw_data = self.sys.encoder.read_card_raw()
            self.sys.encoder.close()
            return json.dumps({"success": True, "data": raw_data})
        except Exception as e:
            return json.dumps({"success": False, "error": str(e)})

    # ============================================================
    # CARD LOGS
    # ============================================================

    @pyqtSlot(result=str)
    def get_card_logs(self):
        """Get all card logs."""
        return json.dumps(self.sys.db.get_card_logs())

    @pyqtSlot(str, result=str)
    def get_card_logs_by_date(self, date_str):
        """Get card logs by date."""
        return json.dumps(self.sys.db.get_card_logs_by_date(date_str))

    @pyqtSlot(str, result=str)
    def get_card_logs_by_user(self, staff_id):
        """Get card logs by staff ID."""
        return json.dumps(self.sys.db.get_card_logs_by_user(staff_id))

    # ============================================================
    # DIRECT ENCODER OPERATIONS
    # ============================================================

    @pyqtSlot(int, int, int, result=str)
    def write_guest_card_direct(self, hotel_id, room_number, slot):
        """Direct write guest card."""
        try:
            checkin = datetime.datetime.now()
            checkout = checkin + datetime.timedelta(days=3)

            self.sys.encoder.initialize()
            result = self.sys.encoder.write_guest_card(
                hotel_id=hotel_id,
                room_number=room_number,
                checkin_dt=checkin,
                checkout_dt=checkout,
                slot=slot
            )
            self.sys.encoder.close()
            return json.dumps({"success": True, "card_data": result})
        except Exception as e:
            return json.dumps({"success": False, "error": str(e)})

    @pyqtSlot(int, int, result=str)
    def write_master_card_direct(self, hotel_id, slot):
        """Direct write master card."""
        try:
            checkin = datetime.datetime.now()
            checkout = checkin + datetime.timedelta(days=365)

            self.sys.encoder.initialize()
            result = self.sys.encoder.write_master_card(
                hotel_id=hotel_id,
                checkin_dt=checkin,
                checkout_dt=checkout,
                slot=slot
            )
            self.sys.encoder.close()
            return json.dumps({"success": True, "card_data": result})
        except Exception as e:
            return json.dumps({"success": False, "error": str(e)})

    @pyqtSlot(int, int, int, result=str)
    def write_floor_card_direct(self, hotel_id, floor, slot):
        """Direct write floor card."""
        try:
            checkin = datetime.datetime.now()
            checkout = checkin + datetime.timedelta(days=30)

            self.sys.encoder.initialize()
            result = self.sys.encoder.write_floor_card(
                hotel_id=hotel_id,
                floor=floor,
                checkin_dt=checkin,
                checkout_dt=checkout,
                slot=slot
            )
            self.sys.encoder.close()
            return json.dumps({"success": True, "card_data": result})
        except Exception as e:
            return json.dumps({"success": False, "error": str(e)})

    @pyqtSlot(int, int, result=str)
    def write_emergency_card_direct(self, hotel_id, slot):
        """Direct write emergency card."""
        try:
            checkin = datetime.datetime.now()
            checkout = checkin + datetime.timedelta(days=1)

            self.sys.encoder.initialize()
            result = self.sys.encoder.write_emergency_card(
                hotel_id=hotel_id,
                checkin_dt=checkin,
                checkout_dt=checkout,
                slot=slot
            )
            self.sys.encoder.close()
            return json.dumps({"success": True, "card_data": result})
        except Exception as e:
            return json.dumps({"success": False, "error": str(e)})

    @pyqtSlot(result=bool)
    def erase_card_direct(self):
        """Direct erase of current card."""
        try:
            self.sys.encoder.initialize()
            result = self.sys.encoder.erase_card()
            self.sys.encoder.close()
            return result
        except Exception as e:
            logger.error(f"Encoder native block hard format fail: {e}")
            return False