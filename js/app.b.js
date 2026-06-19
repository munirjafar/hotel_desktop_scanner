window.globalAppInstanceLink = null;

function appEngine() {
    return {
        isAuthenticated: false,
        currentTab: 'dashboard',
        loginError: false,
        loginErrorMsg: '',
        mainSuccessMsg: '',
        scanOutput: 'Operational Diagnostics Frame Ready for Scan Initialization Block Context...',
        checkinStatusMsg: 'System Idle. Input values into matrix fields above, then confirm.',

        // Dynamic Repository Stores mapped directly to SQLite schemas
        dbRooms: [],
        dbCards: [],
        dbStaff: [],
        stats: { total_rooms: 0, available: 0, occupied: 0, today_cards: 0, active_cards: 0, checked_out: 0 },
        vatRate: 7.5,
        hotelId: 1001,

        loginForm: { username: '', password: '' },
        currentUser: { username: '', full_name: '', role: 'guest' },

        checkinForm: {
            room: '', guestName: '', guestPhone: '', guestEmail: '',
            guestGender: 'Male', guestAddress: '', bookingType: 'hourly', duration: 1
        },

        selectedRoomDetails: {
            room_number: '',
            price: 0,
            discount: 0,
            room_type: '',
            amenities: ''
        },

        showBuildingModal: false,
        showRoomModal: false,
        selectedBuildingFilter: null,
        dbBuildings: [],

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

        // TAB A: CHECK-IN ENGINE STATE OBJECT (WITH UPDATED SYSTEM MANAGEMENT PARAMETERS)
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
            hotel_db_id: '1001', // Displays hotel-generated id from database as read-only
            system_name: 'FrontDesk-Terminal01'
        },

        // TAB B: RESERVATION ENGINE STATE OBJECT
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

        // =========================================================================
        // LOCK & HARDWARE HARD INITIALIZATION ENGINE
        // =========================================================================
        activeSubTab: 'system',
        loading: false,
        forms: {
            system: { holder_name: '', memo: '' },
            datetime: { synchronized_time: '' },
            room_no: { building_id: '', room_number: '', lock_no: '' }
        },

        init() {
            window.globalAppInstanceLink = this;
            this.updateCheckinTimes();
            this.refreshClock();

            setInterval(() => { this.updateCheckinTimes(); }, 30000);
            setInterval(() => { this.refreshClock(); }, 60000); // Live sync sub-tab calendar track

            // Auto-load current infrastructure tracking variables if backend is immediately active
            setTimeout(() => { this.refreshTabContextRecords(); }, 500);
        },

        // Sub-Tab helper to synchronize running runtime clocks down to input nodes
        refreshClock() {
            const now = new Date();
            this.forms.datetime.synchronized_time = now.getFullYear() + '-' +
                String(now.getMonth() + 1).padStart(2, '0') + '-' +
                String(now.getDate()).padStart(2, '0') + ' ' +
                String(now.getHours()).padStart(2, '0') + ':' +
                String(now.getMinutes()).padStart(2, '0');
        },

        toast: {
            show: false,
            message: '',
            type: 'success' // tracks bootstrap modifier classes: 'success', 'danger', 'info', 'warning'
        },

        showToast(messageStr, typeStr = 'success') {
            this.toast.message = messageStr;
            this.toast.type = typeStr;
            this.toast.show = true;

            // Auto-dismiss the popup message overlay element frame clean after 4 seconds
            setTimeout(() => {
                this.toast.show = false;
            }, 4000);
        },

        generateRandomLockNo() {
            let characters = '0123456789ABCDEF';
            let generatedResultStr = '';
            for (let i = 0; i < 8; i++) {
                generatedResultStr += characters.charAt(Math.floor(Math.random() * characters.length));
            }
            this.roomForm.lock_no = generatedResultStr;
        },

        triggerHardwareBeepSound(frequencyHz = 880, durationMs = 150) {
            try {
                let audioCtx = new (window.AudioContext || window.webkitAudioContext)();
                let oscillatorNode = audioCtx.createOscillator();
                let gainNode = audioCtx.createGain();
                oscillatorNode.type = 'sine';
                oscillatorNode.frequency.setValueAtTime(frequencyHz, audioCtx.currentTime);
                gainNode.gain.setValueAtTime(0.12, audioCtx.currentTime);
                oscillatorNode.connect(gainNode);
                gainNode.connect(audioCtx.destination);
                oscillatorNode.start();
                setTimeout(() => { oscillatorNode.stop(); audioCtx.close(); }, durationMs);
            } catch (e) { console.warn("Audio node driver mismatch block interface.", e); }
        },

        switchTab(tabKeyStr) {
            this.currentTab = tabKeyStr;
            this.refreshTabContextRecords();
        },

        refreshTabContextRecords() {
            this.refreshInfrastructureData();
            if (window.backendBridgeHostRef && this.isAuthenticated) {
                window.backendBridgeHostRef.get_dashboard_stats().then(data => {
                    this.stats = JSON.parse(data);
                });
            }
        },

        refreshInfrastructureData: function () {
            if (window.backendBridgeHostRef) {
                window.backendBridgeHostRef.get_all_buildings().then(data => {
                    this.dbBuildings = JSON.parse(data);
                }).catch(e => console.error("Building fetch failed", e));

                window.backendBridgeHostRef.get_all_rooms().then(data => {
                    this.dbRooms = JSON.parse(data);
                }).catch(e => console.error("Rooms fetch failed", e));
            }
        },

        executeAddBuilding() {
            if (!this.buildingForm.number || !this.buildingForm.name) {
                alert('Validation Check Error: Provide required building metadata codes.');
                return;
            }
            if (!window.backendBridgeHostRef) return;

            window.backendBridgeHostRef.create_building(this.buildingForm.number, this.buildingForm.name).then(success => {
                if (success) {
                    this.buildingForm.number = '';
                    this.buildingForm.name = '';
                    this.showBuildingModal = false;
                    this.refreshInfrastructureData();
                } else {
                    alert('Write Error: Core database constraints violation. Check duplicate building numbers.');
                }
            });
        },

        executeAddRoomExtended() {
            if (!this.roomForm.building_id || !this.roomForm.room_number || !this.roomForm.lock_no) {
                this.showToast('Validation Check Error: Complete the explicit lock setup configuration properties.', 'danger');
                return;
            }
            if (!window.backendBridgeHostRef) {
                this.showToast('System Error: Backend channel transport connection is broken.', 'danger');
                return;
            }

            let payloadObject = {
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

            window.backendBridgeHostRef.create_room_extended(JSON.stringify(payloadObject))
                .then(success => {
                    if (success) {
                        this.showRoomModal = false;
                        this.refreshInfrastructureData();
                        this.roomForm.room_number = '';
                        this.roomForm.lock_no = '';
                        this.showToast('Success: Room data asset successfully saved to records!', 'success');
                    } else {
                        this.showToast('Write Error: Room index collision. The target room number already exists.', 'danger');
                    }
                })
                .catch(err => {
                    this.showToast('Bridge Error: Failed to pipe configuration payload to Python layer.', 'danger');
                });
        },

        issueCard(cardType = null) {
            // Overloaded hook capture to catch Lock Settings sub-tab forms execution cleanly
            if (this.currentTab === 'lock_settings' || cardType !== null) {
                const targetedType = cardType || this.activeSubTab;

                if (!window.backendBridgeHostRef) {
                    this.showToast('Host driver layer connection framework link detached.', 'danger');
                    return;
                }

                this.loading = true;
                let payload = {
                    card_type: targetedType,
                    meta: { ...this.forms[targetedType] }
                };

                window.backendBridgeHostRef.issue_lock_configuration_card(JSON.stringify(payload))
                    .then(responseRaw => {
                        let result = JSON.parse(responseRaw);
                        if (result.success) {
                            this.triggerHardwareBeepSound(1000, 100);
                            this.showToast(result.message, 'success');

                            // Reset targeted form data properties following execution write boundaries
                            if (targetedType === 'system') {
                                this.forms.system.holder_name = '';
                                this.forms.system.memo = '';
                            } else if (targetedType === 'room_no') {
                                this.forms.room_no.room_number = '';
                                this.forms.room_no.lock_no = '';
                            }
                        } else {
                            this.triggerHardwareBeepSound(300, 350);
                            this.showToast(result.error || 'Write transaction declined.', 'danger');
                        }
                    })
                    .catch(err => {
                        console.error("Hardware transaction fail:", err);
                        this.showToast('Hardware Pipeline Fault: Communication interrupted.', 'danger');
                    })
                    .finally(() => {
                        this.loading = false;
                    });
                return;
            }

            // Default client guest checkin issueCard logic processing paths
            if (!window.backendBridgeHostRef) return;
            if (!this.checkInForm.room_number || !this.checkInForm.guestName) {
                this.checkinStatusMsg = 'Validation Error: Mapped Unit Reference Code and Target Client Label are required elements.';
                this.triggerHardwareBeepSound(350, 300);
                return;
            }
            this.checkinStatusMsg = 'Communicating data elements to peripheral track systems over serial pipeline...';

            let summary = this.financialSummary;
            let mockCardNo = "NLC-" + Math.floor(100000 + Math.random() * 900000);
            let mockUid = "UID-" + Math.random().toString(16).substr(2, 8).toUpperCase();

            window.backendBridgeHostRef.save_card(
                mockCardNo, mockUid, "ENCRYPTED_DATA_BLOCK", "HEX_STREAM_A5_B2", "guest", parseInt(this.hotelId),
                parseInt(this.checkInForm.room_number), this.checkinDisplayTime, this.checkoutDisplayTime,
                this.checkInForm.guestName, this.checkInForm.guestPhone, this.checkInForm.guestEmail,
                this.checkInForm.guestAddress, this.checkInForm.guestGender, this.checkInForm.bookingType,
                parseInt(this.checkInForm.duration), parseFloat(this.checkInForm.base_price), parseFloat(this.checkInForm.discount_allowed),
                parseFloat(summary.vatAmount), parseFloat(summary.total), this.currentUser.username
            ).then((res) => {
                if(res) {
                    window.backendBridgeHostRef.update_room_status(parseInt(this.checkInForm.room_number), "Occupied");
                    this.checkinStatusMsg = 'Card Sector Verification successfully deployed: Assigned serial ' + mockCardNo;
                    this.mainSuccessMsg = 'Client sector assigned configuration locked down. System tracking registered on index row matching card: ' + mockCardNo;

                    this.checkInForm = {
                        room_number: '', room_type: '', building_id: null, building_name: '', base_price: 0, discount_allowed: 0,
                        guestName: '', guestPhone: '', guestEmail: '', guestGender: 'Male', guestAddress: '', bookingType: 'nightly',
                        duration: 1, payment_method: 'Cash', staff_id: String(this.hotelId), hotel_db_id: String(this.hotelId), system_name: this.checkInForm.system_name
                    };
                    this.selectedRoomDetails = { room_number: '', price: 0, discount: 0, room_type: '', amenities: '' };

                    this.triggerHardwareBeepSound(880, 80);
                    setTimeout(() => { this.triggerHardwareBeepSound(1760, 120); }, 100);
                } else {
                    this.checkinStatusMsg = 'Dataset transaction fault exception reported.';
                    this.triggerHardwareBeepSound(300, 500);
                }
            });
        },

        setBookingType(typeStr) {
            this.checkInForm.bookingType = typeStr;
            this.updateCheckinTimes();
        },

        updateCheckinTimes() {
            let currentDateObj = new Date();
            let tzOffsetCheckinDate = new Date(currentDateObj.getTime() - currentDateObj.getTimezoneOffset() * 60000);
            this.checkinDisplayTime = tzOffsetCheckinDate.toISOString().slice(0, 16).replace('T', ' ');

            let durationCountInt = parseInt(this.checkInForm.duration) || 1;
            let calculatedTimeoutTargetDate = new Date(tzOffsetCheckinDate);

            if (this.checkInForm.bookingType === 'hourly') {
                calculatedTimeoutTargetDate.setHours(calculatedTimeoutTargetDate.getHours() + durationCountInt);
            } else {
                calculatedTimeoutTargetDate.setDate(calculatedTimeoutTargetDate.getDate() + durationCountInt);
            }
            this.checkoutDisplayTime = calculatedTimeoutTargetDate.toISOString().slice(0, 16).replace('T', ' ');
        },

        get financialSummary() {
            let parsedBaseRateValue = 0;
            if (this.checkInForm.bookingType === 'hourly' && this.selectedRoomDetails) {
                parsedBaseRateValue = parseFloat(this.selectedRoomDetails.hour_rate_startup || 0) +
                    (Math.max(0, this.checkInForm.duration - 1) * parseFloat(this.selectedRoomDetails.hour_rate_price || 0));
            } else {
                parsedBaseRateValue = (parseFloat(this.checkInForm.base_price || 0) * parseInt(this.checkInForm.duration || 1));
            }

            let campaignDiscount = parseFloat(this.checkInForm.discount_allowed || 0) || 0;
            let transactionalSubtotal = Math.max(0, parsedBaseRateValue - campaignDiscount);
            let calculatedVatTaxSumValue = transactionalSubtotal * ((this.vatRate || 7.5) / 100);
            let finalNetTotalFinancialObligationAmount = transactionalSubtotal + calculatedVatTaxSumValue;

            return {
                basePrice: parsedBaseRateValue.toFixed(2),
                discountAmount: campaignDiscount.toFixed(2),
                subtotal: transactionalSubtotal.toFixed(2),
                vatAmount: calculatedVatTaxSumValue.toFixed(2),
                total: finalNetTotalFinancialObligationAmount.toFixed(2)
            };
        },

        executeLogin() {
            this.loginError = false;
            if (!window.backendBridgeHostRef) {
                this.loginError = true;
                this.loginErrorMsg = 'Something whent wrong .';
                return;
            }

            window.backendBridgeHostRef.authenticate_user(this.loginForm.username, this.loginForm.password).then((callbackResponsePayloadString) => {
                try {
                    let data = JSON.parse(callbackResponsePayloadString);
                    if (data) {
                        this.currentUser = data;
                        this.isAuthenticated = true;
                        this.mainSuccessMsg = 'System authorization handshake authenticated successfully: ' + data.full_name;
                        this.triggerHardwareBeepSound(1200, 100);

                        window.backendBridgeHostRef.get_vat_rate().then((v) => {
                            this.vatRate = parseFloat(v) || 7.5;
                        });
                        window.backendBridgeHostRef.get_hotel_id().then((h) => {
                            this.hotelId = parseInt(h) || 1001;
                            this.checkInForm.hotel_db_id = String(this.hotelId);
                            this.checkInForm.system_name = 'FrontDesk-Node-' + this.hotelId;
                        });

                        this.switchTab('dashboard');
                    } else {
                        this.loginError = true;
                        this.loginErrorMsg = 'Invalid authorization structural matching attributes.';
                        this.triggerHardwareBeepSound(400, 400);
                    }
                } catch(e) {
                    this.loginError = true;
                    this.loginErrorMsg = 'Data formatting configuration mismatch execution fault.';
                }
            }).catch(e => {
                this.loginError = true;
                this.loginErrorMsg = 'invalid login input.';
            });
        },

        executeLogout() {
            this.isAuthenticated = false;
            this.loginForm.password = '';
            this.loginError = false;
            this.mainSuccessMsg = '';
        },

        onRoomSelect(formType) {
            const currentForm = formType === 'reservation' ? this.reservationForm : this.checkInForm;
            const targetRoom = this.dbRooms.find(r => r.room_number === currentForm.room_number);

            if (targetRoom) {
                this.selectedRoomDetails = { ...targetRoom };
                currentForm.room_type = targetRoom.room_type;
                currentForm.building_id = targetRoom.building_id;
                currentForm.building_name = targetRoom.building_name;
                currentForm.base_price = targetRoom.price;
                currentForm.discount_allowed = targetRoom.discount;
            } else {
                if (formType === 'checkin') this.selectedRoomDetails = {};
            }
        },

        executeAddRoom() {
            if (!window.backendBridgeHostRef) return;
            if (!this.roomForm.room_number || !this.roomForm.floor) {
                alert("Error: Room allocation parameter indicators cannot be left blank.");
                return;
            }

            window.backendBridgeHostRef.create_room(
                this.roomForm.room_number, this.roomForm.floor, this.roomForm.room_type,
                parseFloat(this.roomForm.price) || 0, parseFloat(this.roomForm.discount) || 0,
                this.roomForm.description, this.roomForm.amenities, this.roomForm.image_url
            ).then((res) => {
                if (res) {
                    this.mainSuccessMsg = "Room configuration record mapped successfully to internal dataset context loops.";
                    this.roomForm = { room_number: '', floor: '', room_type: 'Standard', price: '', discount: 0, description: '', amenities: '', image_url: '' };
                    this.refreshTabContextRecords();
                    this.triggerHardwareBeepSound(1000, 150);
                } else {
                    alert("Database Constraint Fault: Room reference allocation conflict error.");
                }
            });
        },

        verifyCard() {
            if (!window.backendBridgeHostRef) return;
            this.scanOutput = 'Establishing connection context handshake with USB RF Interface reader stack...';

            window.backendBridgeHostRef.verify_card().then((res) => {
                try {
                    let trackingSectorDiagnosticDataNode = JSON.parse(res);
                    if (trackingSectorDiagnosticDataNode.success) {
                        this.scanOutput = `Card structural tracks verification matches payload signatures:\n\nRaw Core Track Hex Field: ${trackingSectorDiagnosticDataNode.raw_data || 'N/A'}\nCard Allocation Variant Class: ${trackingSectorDiagnosticDataNode.card_type || 'N/A'}\nMapped Sector Tracking Allocation Destination Code: ${trackingSectorDiagnosticDataNode.room_raw || 'N/A'}\nHardware Timeout Sequence Parameter Boundary: ${trackingSectorDiagnosticDataNode.checkout || 'N/A'}`;
                        this.triggerHardwareBeepSound(1000, 150);
                    } else {
                        this.scanOutput = 'Encoder Reader Pipeline Validation Sector Access Flag Error: ' + trackingSectorDiagnosticDataNode.message;
                        this.triggerHardwareBeepSound(250, 400);
                    }
                } catch(e) {
                    this.scanOutput = 'Fallback monitoring state validation response:\n' + res;
                    this.triggerHardwareBeepSound(1000, 100);
                }
            }).catch(err => {
                this.scanOutput = 'Link Interface Driver Exception: Error accessing system lock reader.';
            });
        },

        getRoomImage(roomType) {
            const images = {
                'Standard': 'https://images.unsplash.com/photo-1598928506311-c55ded91a20c?w=500&auto=format&fit=crop&q=60',
                'Deluxe': 'https://images.unsplash.com/photo-1566665797739-1674de7a421a?w=500&auto=format&fit=crop&q=60',
                'Executive': 'https://images.unsplash.com/photo-1618773928121-c32242e63f39?w=500&auto=format&fit=crop&q=60',
                'Presidential': 'https://images.unsplash.com/photo-1590490360182-c33d57733427?w=500&auto=format&fit=crop&q=60'
            };
            return images[roomType] || images['Standard'];
        },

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
        }
    };
}

// Global QWebChannel Channel Initialization Engine Pipeline Hook Tracking
window.backendBridgeHostRef = null;
function initQWebChannelPipeline() {
    if (typeof qt !== 'undefined' && qt.webChannelTransport) {
        new QWebChannel(qt.webChannelTransport, function (channelInstanceObject) {
            window.backendBridgeHostRef = channelInstanceObject.objects.backend;
            console.log('✅ Synchronized core layer native components drivers successfully.');

            if (window.globalAppInstanceLink) {
                window.globalAppInstanceLink.refreshInfrastructureData();
            }
        });
    } else {
        setTimeout(initQWebChannelPipeline, 200);
    }
}
initQWebChannelPipeline();