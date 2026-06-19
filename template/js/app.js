/**
 * Hotel Management System - Main Application Engine
 * Alpine.js component for the hotel management dashboard
 */

window.globalAppInstanceLink = null;

function appEngine() {
    return {
        // ============================================================
        // AUTHENTICATION STATE
        // ============================================================
        isAuthenticated: false,
        currentTab: 'dashboard',
        loginError: false,
        loginErrorMsg: '',
        mainSuccessMsg: '',
        // scanOutput: 'Operational Diagnostics Frame Ready for Scan Initialization...',
        checkinStatusMsg: '',
        loading: false,

        // ============================================================
        // DATABASE STORES
        // ============================================================
        dbRooms: [],
        dbCards: [],
        dbStaff: [],
        dbBuildings: [],
        stats: {
            total_rooms: 0,
            available: 0,
            occupied: 0,
            today_cards: 0,
            active_cards: 0,
            checked_out: 0
        },
        vatRate: 7.5,
        hotelId: 1001,

        // ============================================================
        // TOAST NOTIFICATIONS
        // ============================================================
        toast: {
            show: false,
            message: '',
            type: 'success'
        },

        // ============================================================
        // FORMS
        // ============================================================
        loginForm: {
            username: '',
            password: ''
        },

        currentUser: {
            username: '',
            full_name: '',
            role: 'guest'
        },

        checkInForm: {
            room_number: '',
            room_type: '',
            building_id: null,
            building_name: '',
            base_price: 0,
            discount_allowed: 0,
            guestName: '',
            guestPhone: '',
            guestEmail: '',
            guestGender: 'Male',
            guestAddress: '',
            bookingType: 'nightly',
            duration: 1,
            payment_method: 'Cash',
            staff_id: '',
            hotel_db_id: '1001',
            system_name: 'FrontDesk-Terminal01'
        },

        reservationForm: {
            room_number: '',
            room_type: '',
            building_id: null,
            building_name: '',
            base_price: 0,
            discount_allowed: 0,
            guestName: '',
            guestPhone: '',
            guestEmail: '',
            arrivalDate: '',
            depositPaid: 0,
            duration: 1
        },

        buildingForm: {
            number: '',
            name: ''
        },

        roomForm: {
            building_id: '',
            room_number: '',
            floor: '',
            room_type: 'Standard',
            price: 0,
            discount: 0,
            amenities: '',
            description: '',
            image_url: '',
            max_cards: 1,
            lock_no: '',
            hour_rate_startup: 0,
            hour_rate_price: 0
        },

        selectedRoomDetails: {
            room_number: '',
            price: 0,
            discount: 0,
            room_type: '',
            amenities: '',
            hour_rate_startup: 0,
            hour_rate_price: 0
        },

        selectedBuildingFilter: null,

        // ============================================================
        // LOCK SETTINGS
        // ============================================================
        activeSubTab: 'system',
        forms: {
            system: {
                holder_name: '',
                memo: ''
            },
            datetime: {
                synchronized_time: ''
            },
            room_no: {
                building_id: '',
                room_number: '',
                lock_no: ''
            }
        },

        // ============================================================
        // MODAL CONTROLS
        // ============================================================
        showBuildingModal: false,
        showRoomModal: false,

        // ============================================================
        // COMPUTED PROPERTIES
        // ============================================================
        get checkinDisplayTime() {
            const now = new Date();
            const tzOffset = new Date(now.getTime() - now.getTimezoneOffset() * 60000);
            return tzOffset.toISOString().slice(0, 16).replace('T', ' ');
        },

        get checkoutDisplayTime() {
            const now = new Date();
            const tzOffset = new Date(now.getTime() - now.getTimezoneOffset() * 60000);
            const duration = parseInt(this.checkInForm.duration) || 1;
            const checkout = new Date(tzOffset);

            if (this.checkInForm.bookingType === 'hourly') {
                checkout.setHours(checkout.getHours() + duration);
            } else {
                checkout.setDate(checkout.getDate() + duration);
            }
            return checkout.toISOString().slice(0, 16).replace('T', ' ');
        },

        get financialSummary() {
            let baseRate = 0;
            const duration = parseInt(this.checkInForm.duration) || 1;

            if (this.checkInForm.bookingType === 'hourly' && this.selectedRoomDetails) {
                baseRate = parseFloat(this.selectedRoomDetails.hour_rate_startup || 0) +
                    (Math.max(0, duration - 1) * parseFloat(this.selectedRoomDetails.hour_rate_price || 0));
            } else {
                baseRate = parseFloat(this.checkInForm.base_price || 0) * duration;
            }

            const discount = parseFloat(this.checkInForm.discount_allowed || 0);
            const subtotal = Math.max(0, baseRate - discount);
            const vatAmount = subtotal * ((this.vatRate || 7.5) / 100);
            const total = subtotal + vatAmount;

            return {
                basePrice: baseRate.toFixed(2),
                discountAmount: discount.toFixed(2),
                subtotal: subtotal.toFixed(2),
                vatAmount: vatAmount.toFixed(2),
                total: total.toFixed(2)
            };
        },

        // ============================================================
        // INITIALIZATION
        // ============================================================
        init() {
            window.globalAppInstanceLink = this;
            this.refreshClock();

            // Auto-refresh data every 30 seconds
            setInterval(() => {
                this.refreshClock();
                if (this.isAuthenticated) {
                    this.refreshInfrastructureData();
                }
            }, 30000);

            // Initial data load
            setTimeout(() => {
                this.refreshInfrastructureData();
            }, 500);
        },

        // ============================================================
        // DATA REFRESH METHODS
        // ============================================================
        refreshClock() {
            const now = new Date();
            this.forms.datetime.synchronized_time =
                now.getFullYear() + '-' +
                String(now.getMonth() + 1).padStart(2, '0') + '-' +
                String(now.getDate()).padStart(2, '0') + ' ' +
                String(now.getHours()).padStart(2, '0') + ':' +
                String(now.getMinutes()).padStart(2, '0');
        },

        refreshInfrastructureData() {
            if (!window.backendBridgeHostRef) return;

            window.backendBridgeHostRef.get_all_buildings()
                .then(data => {
                    this.dbBuildings = JSON.parse(data);
                })
                .catch(e => console.error('Building fetch failed:', e));

            window.backendBridgeHostRef.get_all_rooms()
                .then(data => {
                    this.dbRooms = JSON.parse(data);
                })
                .catch(e => console.error('Rooms fetch failed:', e));

            window.backendBridgeHostRef.get_all_cards()
                .then(data => {
                    this.dbCards = JSON.parse(data);
                })
                .catch(e => console.error('Cards fetch failed:', e));

            window.backendBridgeHostRef.get_dashboard_stats()
                .then(data => {
                    this.stats = JSON.parse(data);
                })
                .catch(e => console.error('Stats fetch failed:', e));

            window.backendBridgeHostRef.get_all_users()
                .then(data => {
                    this.dbStaff = JSON.parse(data);
                })
                .catch(e => console.error('Staff fetch failed:', e));
        },

        refreshTabContextRecords() {
            this.refreshInfrastructureData();
        },

        // ============================================================
        // TOAST NOTIFICATIONS
        // ============================================================
        showToast(message, type = 'success') {
            this.toast.message = message;
            this.toast.type = type;
            this.toast.show = true;

            setTimeout(() => {
                this.toast.show = false;
            }, 4000);
        },

        // ============================================================
        // HARDWARE CONTROL
        // ============================================================
        triggerBeep(frequency = 880, duration = 150) {
            try {
                const audioCtx = new (window.AudioContext || window.webkitAudioContext)();
                const oscillator = audioCtx.createOscillator();
                const gain = audioCtx.createGain();

                oscillator.type = 'sine';
                oscillator.frequency.setValueAtTime(frequency, audioCtx.currentTime);
                gain.gain.setValueAtTime(0.12, audioCtx.currentTime);

                oscillator.connect(gain);
                gain.connect(audioCtx.destination);
                oscillator.start();

                setTimeout(() => {
                    oscillator.stop();
                    audioCtx.close();
                }, duration);
            } catch (e) {
                console.warn('Audio beep failed:', e);
            }
        },

        generateRandomLockNo() {
            const chars = '0123456789ABCDEF';
            let result = '';
            for (let i = 0; i < 8; i++) {
                result += chars.charAt(Math.floor(Math.random() * chars.length));
            }
            this.roomForm.lock_no = result;
        },

        // ============================================================
        // TAB NAVIGATION
        // ============================================================
        switchTab(tabKey) {
            this.currentTab = tabKey;
            this.refreshTabContextRecords();
        },

        // ============================================================
        // ROOM SELECTION
        // ============================================================
        onRoomSelect() {
            const roomNumber = this.checkInForm.room_number;
            const targetRoom = this.dbRooms.find(r => r.room_number == roomNumber);

            if (targetRoom) {
                this.selectedRoomDetails = { ...targetRoom };
                this.checkInForm.room_type = targetRoom.room_type;
                this.checkInForm.building_id = targetRoom.building_id;
                this.checkInForm.building_name = targetRoom.building_name;
                this.checkInForm.base_price = targetRoom.price;
                this.checkInForm.discount_allowed = targetRoom.discount;
            }
        },

        // ============================================================
        // BUILDING MANAGEMENT
        // ============================================================
        executeAddBuilding() {
            if (!this.buildingForm.number || !this.buildingForm.name) {
                this.showToast('Building number and name are required.', 'danger');
                return;
            }

            if (!window.backendBridgeHostRef) {
                this.showToast('Backend not connected.', 'danger');
                return;
            }

            window.backendBridgeHostRef.create_building(
                this.buildingForm.number,
                this.buildingForm.name
            ).then(success => {
                if (success) {
                    this.buildingForm.number = '';
                    this.buildingForm.name = '';
                    this.showBuildingModal = false;
                    this.refreshInfrastructureData();
                    this.showToast('Building added successfully!', 'success');
                } else {
                    this.showToast('Building number already exists.', 'danger');
                }
            });
        },

        // ============================================================
        // ROOM MANAGEMENT
        // ============================================================
        executeAddRoomExtended() {
            if (!this.roomForm.building_id || !this.roomForm.room_number || !this.roomForm.lock_no) {
                this.showToast('Please fill in all required fields.', 'danger');
                return;
            }

            if (!window.backendBridgeHostRef) {
                this.showToast('Backend not connected.', 'danger');
                return;
            }

            const payload = {
                building_id: parseInt(this.roomForm.building_id),
                room_number: parseInt(this.roomForm.room_number),
                floor: parseInt(this.roomForm.floor || 0),
                room_type: this.roomForm.room_type,
                price: parseFloat(this.roomForm.price || 0),
                discount: parseFloat(this.roomForm.discount || 0),
                description: this.roomForm.description || '',
                amenities: this.roomForm.amenities || '',
                image_url: this.roomForm.image_url || '',
                max_cards: parseInt(this.roomForm.max_cards || 1),
                lock_no: String(this.roomForm.lock_no),
                hour_rate_startup: parseFloat(this.roomForm.hour_rate_startup || 0),
                hour_rate_price: parseFloat(this.roomForm.hour_rate_price || 0)
            };

            window.backendBridgeHostRef.create_room_extended(JSON.stringify(payload))
                .then(success => {
                    if (success) {
                        this.showRoomModal = false;
                        this.refreshInfrastructureData();
                        this.roomForm.room_number = '';
                        this.roomForm.lock_no = '';
                        this.showToast('Room added successfully!', 'success');
                    } else {
                        this.showToast('Room number already exists.', 'danger');
                    }
                })
                .catch(err => {
                    this.showToast('Error saving room: ' + err, 'danger');
                });
        },

        // ============================================================
        // CARD ISSUANCE
        // ============================================================
        issueCard() {
            // Check if we're in lock settings tab
            if (this.currentTab === 'lock_settings') {
                this.issueLockCard();
                return;
            }

            // Guest check-in
            if (!window.backendBridgeHostRef) {
                this.showToast('Backend not connected.', 'danger');
                return;
            }

            if (!this.checkInForm.room_number || !this.checkInForm.guestName) {
                this.checkinStatusMsg = 'Please select a room and enter guest name.';
                this.triggerBeep(350, 300);
                return;
            }

            this.checkinStatusMsg = 'Processing card issuance...';
            this.loading = true;

            const summary = this.financialSummary;
            const mockCardNo = 'NLC-' + Math.floor(100000 + Math.random() * 900000);
            const mockUid = 'UID-' + Math.random().toString(16).substr(2, 8).toUpperCase();

            window.backendBridgeHostRef.save_card(
                mockCardNo,
                mockUid,
                'ENCRYPTED_DATA_BLOCK',
                'HEX_STREAM_A5_B2',
                'guest',
                parseInt(this.hotelId),
                parseInt(this.checkInForm.room_number),
                this.checkinDisplayTime,
                this.checkoutDisplayTime,
                this.checkInForm.guestName,
                this.checkInForm.guestPhone,
                this.checkInForm.guestEmail,
                this.checkInForm.guestAddress,
                this.checkInForm.guestGender,
                this.checkInForm.bookingType,
                parseInt(this.checkInForm.duration),
                parseFloat(this.checkInForm.base_price),
                parseFloat(this.checkInForm.discount_allowed),
                parseFloat(summary.vatAmount),
                parseFloat(summary.total),
                this.currentUser.username
            ).then(success => {
                if (success) {
                    // Update room status
                    window.backendBridgeHostRef.update_room_status(
                        parseInt(this.checkInForm.room_number),
                        'Occupied'
                    );

                    this.checkinStatusMsg = '✅ Card issued successfully: ' + mockCardNo;
                    this.mainSuccessMsg = 'Guest checked in successfully. Card: ' + mockCardNo;
                    this.showToast('Guest checked in successfully!', 'success');

                    // Reset form
                    this.checkInForm = {
                        room_number: '',
                        room_type: '',
                        building_id: null,
                        building_name: '',
                        base_price: 0,
                        discount_allowed: 0,
                        guestName: '',
                        guestPhone: '',
                        guestEmail: '',
                        guestGender: 'Male',
                        guestAddress: '',
                        bookingType: 'nightly',
                        duration: 1,
                        payment_method: 'Cash',
                        staff_id: String(this.hotelId),
                        hotel_db_id: String(this.hotelId),
                        system_name: this.checkInForm.system_name
                    };
                    this.selectedRoomDetails = {
                        room_number: '',
                        price: 0,
                        discount: 0,
                        room_type: '',
                        amenities: '',
                        hour_rate_startup: 0,
                        hour_rate_price: 0
                    };

                    this.triggerBeep(880, 80);
                    setTimeout(() => { this.triggerBeep(1760, 120); }, 100);
                    this.refreshInfrastructureData();
                } else {
                    this.checkinStatusMsg = '❌ Failed to issue card. Please try again.';
                    this.triggerBeep(300, 500);
                }
                this.loading = false;
            });
        },

        // ============================================================
        // LOCK CONFIGURATION CARDS
        // ============================================================
        issueLockCard() {
            if (!window.backendBridgeHostRef) {
                this.showToast('Backend not connected.', 'danger');
                return;
            }

            this.loading = true;
            const cardType = this.activeSubTab;
            const payload = {
                card_type: cardType,
                meta: { ...this.forms[cardType] }
            };

            window.backendBridgeHostRef.issue_system_card(JSON.stringify(payload))
                .then(response => {
                    const result = JSON.parse(response);
                    if (result.success) {
                        this.triggerBeep(1000, 100);
                        this.showToast(result.message, 'success');

                        // Reset form
                        if (cardType === 'system') {
                            this.forms.system.holder_name = '';
                            this.forms.system.memo = '';
                        } else if (cardType === 'room_no') {
                            this.forms.room_no.room_number = '';
                            this.forms.room_no.lock_no = '';
                        }
                    } else {
                        console.log(result)
                        this.triggerBeep(300, 350);
                        this.showToast(result.error || 'Card issuance failed.', 'danger');
                    }
                })
                .catch(err => {
                    console.error('Card issuance error:', err);
                    this.showToast('Hardware communication error.', 'danger');
                })
                .finally(() => {
                    this.loading = false;
                });
        },

        // ============================================================
        // NAVIGATION HELPERS
        // ============================================================
        navigateToCheckIn(room) {
            if (!room || typeof room !== 'object') {
                console.error("❌ Mismatched payload: navigateToCheckIn expected a room object, but received:", room);
                return;
            }

            if (this.checkInForm) {
                this.checkInForm.room_number = room.room_number;
                this.checkInForm.room_type = room.room_type;
                this.checkInForm.building_id = room.building_id;
                this.checkInForm.building_name = room.building_name;
                this.checkInForm.base_price = room.price || room.base_price || 0;
                this.checkInForm.discount_allowed = room.discount || 0;
            }

            this.selectedRoomDetails = { ...room };

            if (typeof this.switchTab === 'function') {
                this.switchTab('checkin');
            } else {
                this.activeTab = 'checkin';
            }

            if (typeof this.updateCheckinTimes === 'function') {
                this.updateCheckinTimes();
            }
        },
        navigateToReservation(room) {
            if (!room || typeof room !== 'object') {
                console.error("❌ Mismatched payload: navigateToReservation expected a room object, but received:", room);
                return;
            }

            if (this.reservationForm) {
                this.reservationForm.room_number = room.room_number;
                this.reservationForm.room_type = room.room_type;
                this.reservationForm.building_id = room.building_id;
                this.reservationForm.building_name = room.building_name;
                this.reservationForm.base_price = room.price || room.base_price || 0;
                this.reservationForm.discount_allowed = room.discount || 0;
            }

            this.selectedRoomDetails = { ...room };

            if (typeof this.switchTab === 'function') {
                this.switchTab('reservation');
            } else {
                this.activeTab = 'reservation';
            }
        },

        // ============================================================
        // AUTHENTICATION
        // ============================================================
        executeLogin() {
            this.loginError = false;

            if (!window.backendBridgeHostRef) {
                this.loginError = true;
                this.loginErrorMsg = 'Backend connection unavailable.';
                return;
            }

            window.backendBridgeHostRef.authenticate_user(
                this.loginForm.username,
                this.loginForm.password
            ).then(response => {
                try {
                    const data = JSON.parse(response);
                    if (data) {
                        this.currentUser = data;
                        this.isAuthenticated = true;
                        this.mainSuccessMsg = 'Welcome, ' + data.full_name + '!';
                        this.triggerBeep(5200, 100);

                        // Load system settings
                        window.backendBridgeHostRef.get_vat_rate()
                            .then(v => {
                                this.vatRate = parseFloat(v) || 7.5;
                            });

                        window.backendBridgeHostRef.get_hotel_id()
                            .then(h => {
                                this.hotelId = parseInt(h) || 1001;
                                this.checkInForm.hotel_db_id = String(this.hotelId);
                                this.checkInForm.system_name = 'FrontDesk-Node-' + this.hotelId;
                            });
                        if (data.role === 'receptionist') {
                            this.switchTab('rooms');
                        } else {
                            this.refreshInfrastructureData();
                            this.switchTab('dashboard');
                        }

                    } else {
                        this.loginError = true;
                        this.loginErrorMsg = 'Invalid credentials.';
                        this.triggerBeep(400, 400);
                    }
                } catch (e) {
                    this.loginError = true;
                    this.loginErrorMsg = 'Login error: ' + e.message;
                }
            }).catch(err => {
                this.loginError = true;
                this.loginErrorMsg = 'Connection error: ' + err;
            });
        },

        executeLogout() {
            this.isAuthenticated = false;
            this.loginForm.password = '';
            this.loginError = false;
            this.mainSuccessMsg = '';
            this.showToast('Logged out successfully.', 'info');
        },

        // ============================================================
        // IMAGE HELPER
        // ============================================================
        getRoomImage(roomType) {
            const images = {
                'Standard': 'https://images.unsplash.com/photo-1598928506311-c55ded91a20c?w=500&auto=format&fit=crop&q=60',
                'Deluxe': 'https://images.unsplash.com/photo-1566665797739-1674de7a421a?w=500&auto=format&fit=crop&q=60',
                'Executive': 'https://images.unsplash.com/photo-1618773928121-c32242e63f39?w=500&auto=format&fit=crop&q=60',
                'Presidential': 'https://images.unsplash.com/photo-1590490360182-c33d57733427?w=500&auto=format&fit=crop&q=60'
            };
            return images[roomType] || images['Standard'];
        }
    };
}

// ============================================================
// QWEBCHANNEL INITIALIZATION
// ============================================================
window.backendBridgeHostRef = null;

function initQWebChannelPipeline() {
    if (typeof qt !== 'undefined' && qt.webChannelTransport) {
        new QWebChannel(qt.webChannelTransport, function(channel) {
            window.backendBridgeHostRef = channel.objects.backend;
            console.log('✅ QWebChannel connected successfully.');

            if (window.globalAppInstanceLink) {
                window.globalAppInstanceLink.refreshInfrastructureData();
            }
        });
    } else {
        setTimeout(initQWebChannelPipeline, 200);
    }
}

initQWebChannelPipeline();