"""
IoT Device Simulator for AERAS Testing
Simulates user blocks and rickshaw devices sending data to backend
Tests notification system and real-time coordination
"""

import requests
import socketio
import time
import random
from datetime import datetime
from typing import Dict, List
import threading
import json

# Backend configuration
BACKEND_URL = "http://localhost:5000"
API_BASE = f"{BACKEND_URL}/api"

class UserBlockSimulator:
    """
    Simulates a physical location block with sensors
    User stands on block, triggers ultrasonic, verifies with laser, presses button
    """
    
    def __init__(self, user_id: int, user_name: str):
        self.user_id = user_id
        self.user_name = user_name
        self.sio = socketio.Client()
        self.connected = False
        
    def connect(self):
        """Connect to backend WebSocket"""
        try:
            self.sio.connect(BACKEND_URL)
            self.connected = True
            print(f"✓ User Block {self.user_id} ({self.user_name}) connected to backend")
            
            # Register user device
            self.sio.emit('register_user', {'user_id': self.user_id})
            
            # Setup event handlers
            self.setup_handlers()
            
        except Exception as e:
            print(f"✗ Failed to connect User Block {self.user_id}: {e}")
            self.connected = False
    
    def setup_handlers(self):
        """Setup WebSocket event handlers"""
        
        @self.sio.on('ride_accepted')
        def on_ride_accepted(data):
            print(f"\n[USER {self.user_id}] 🟡 YELLOW LED ON - Ride Accepted!")
            print(f"  Puller: {data.get('puller_name')}")
            print(f"  Ride ID: {data.get('ride_id')}")
        
        @self.sio.on('pickup_confirmed')
        def on_pickup_confirmed(data):
            print(f"\n[USER {self.user_id}] 🟢 GREEN LED ON - Pickup Confirmed!")
            print(f"  Ride ID: {data.get('ride_id')}")
        
        @self.sio.on('ride_completed')
        def on_ride_completed(data):
            print(f"\n[USER {self.user_id}] ⚪ LEDs RESET - Ride Completed!")
            print(f"  Points Awarded: {data.get('points_awarded')}")
        
        @self.sio.on('ride_expired')
        def on_ride_expired(data):
            print(f"\n[USER {self.user_id}] 🔴 RED LED ON - No Puller Available!")
            print(f"  Message: {data.get('message')}")
    
    def simulate_user_request(self, pickup_location_id: int, dropoff_location_id: int):
        """
        Simulate complete user interaction:
        1. Ultrasonic detects person (≥3 sec at ≤10m)
        2. Laser privilege verification
        3. Button press confirmation
        4. Send request to backend
        """
        print(f"\n{'='*60}")
        print(f"[USER {self.user_id}] Starting ride request simulation")
        print(f"{'='*60}")
        
        # Step 1: Ultrasonic detection
        print(f"[USER {self.user_id}] 📡 Ultrasonic: Person detected at 8m for 3.2 seconds")
        time.sleep(1)
        
        # Step 2: Laser privilege verification
        print(f"[USER {self.user_id}] 🔦 Laser: Privilege verified (correct frequency)")
        time.sleep(0.5)
        
        # Step 3: Button press
        print(f"[USER {self.user_id}] 🔘 Button: Pressed - Confirming ride request")
        time.sleep(0.5)
        
        # Step 4: Send request to backend
        try:
            response = requests.post(
                f"{API_BASE}/ride/request",
                json={
                    'user_id': self.user_id,
                    'pickup_location_id': pickup_location_id,
                    'dropoff_location_id': dropoff_location_id
                }
            )
            
            if response.status_code == 201:
                result = response.json()
                print(f"[USER {self.user_id}] ✓ Ride request created (ID: {result['ride_id']})")
                print(f"  Alert Status: {result['alert_status']['status']}")
                print(f"  Notified Pullers: {result['alert_status']['notified_count']}")
                return result['ride_id']
            else:
                print(f"[USER {self.user_id}] ✗ Failed to create ride request: {response.text}")
                return None
                
        except Exception as e:
            print(f"[USER {self.user_id}] ✗ Error sending request: {e}")
            return None
    
    def disconnect(self):
        """Disconnect from backend"""
        if self.connected:
            self.sio.disconnect()
            print(f"✓ User Block {self.user_id} disconnected")

class RickshawSimulator:
    """
    Simulates a rickshaw puller's device
    Receives notifications, accepts/rejects rides, updates GPS, confirms pickup/dropoff
    """
    
    def __init__(self, puller_id: int, puller_name: str, initial_lat: float, initial_lon: float):
        self.puller_id = puller_id
        self.puller_name = puller_name
        self.current_lat = initial_lat
        self.current_lon = initial_lon
        self.sio = socketio.Client()
        self.connected = False
        self.auto_accept = True  # Automatically accept rides for testing
        self.pending_rides = []
        
    def connect(self):
        """Connect to backend WebSocket"""
        try:
            self.sio.connect(BACKEND_URL)
            self.connected = True
            print(f"✓ Rickshaw {self.puller_id} ({self.puller_name}) connected to backend")
            
            # Register puller device
            self.sio.emit('register_puller', {'puller_id': self.puller_id})
            
            # Update GPS location
            self.update_location(self.current_lat, self.current_lon)
            
            # Setup event handlers
            self.setup_handlers()
            
        except Exception as e:
            print(f"✗ Failed to connect Rickshaw {self.puller_id}: {e}")
            self.connected = False
    
    def setup_handlers(self):
        """Setup WebSocket event handlers"""
        
        @self.sio.on('ride_request')
        def on_ride_request(data):
            print(f"\n[PULLER {self.puller_id}] 🔔 NEW RIDE REQUEST!")
            print(f"  Ride ID: {data.get('ride_id')}")
            print(f"  Pickup: {data.get('pickup_location')}")
            print(f"  Dropoff: {data.get('dropoff_location')}")
            print(f"  Distance to pickup: {data.get('distance_to_pickup')} km")
            print(f"  Potential Points: {data.get('potential_points')}")
            print(f"  Priority: {data.get('priority').upper()}")
            print(f"  Timeout: {data.get('timeout')} seconds")
            
            self.pending_rides.append(data)
            
            # Auto-accept if enabled
            if self.auto_accept:
                time.sleep(random.uniform(1, 5))  # Simulate decision time
                self.accept_ride(data['ride_id'])
        
        @self.sio.on('ride_filled')
        def on_ride_filled(data):
            print(f"\n[PULLER {self.puller_id}] ℹ️  Ride {data.get('ride_id')} already taken by another puller")
            # Remove from pending
            self.pending_rides = [r for r in self.pending_rides if r['ride_id'] != data.get('ride_id')]
        
        @self.sio.on('ride_completed')
        def on_ride_completed(data):
            print(f"\n[PULLER {self.puller_id}] ✓ Ride Completed!")
            print(f"  Points Earned: {data.get('points_awarded')}")
            print(f"  Total Points: {data.get('total_points')}")
        
        @self.sio.on('points_adjusted')
        def on_points_adjusted(data):
            print(f"\n[PULLER {self.puller_id}] ⚠️  Points Adjusted by Admin")
            print(f"  Ride ID: {data.get('ride_id')}")
            print(f"  New Points: {data.get('new_points')}")
            print(f"  Reason: {data.get('reason')}")
    
    def update_location(self, lat: float, lon: float):
        """Update puller's GPS location"""
        self.current_lat = lat
        self.current_lon = lon
        
        if self.connected:
            self.sio.emit('update_puller_location', {
                'puller_id': self.puller_id,
                'latitude': lat,
                'longitude': lon
            })
    
    def accept_ride(self, ride_id: int):
        """Accept a ride request"""
        print(f"\n[PULLER {self.puller_id}] ✓ Accepting ride {ride_id}...")
        
        try:
            response = requests.post(
                f"{API_BASE}/ride/{ride_id}/accept",
                json={'puller_id': self.puller_id}
            )
            
            if response.status_code == 200:
                result = response.json()
                print(f"[PULLER {self.puller_id}] ✓ Ride accepted successfully!")
                
                # Simulate traveling to pickup
                time.sleep(2)
                self.confirm_pickup(ride_id)
                
            else:
                result = response.json()
                print(f"[PULLER {self.puller_id}] ✗ Could not accept ride: {result.get('message')}")
                
        except Exception as e:
            print(f"[PULLER {self.puller_id}] ✗ Error accepting ride: {e}")
    
    def reject_ride(self, ride_id: int):
        """Reject a ride request"""
        try:
            response = requests.post(
                f"{API_BASE}/ride/{ride_id}/reject",
                json={'puller_id': self.puller_id}
            )
            print(f"[PULLER {self.puller_id}] Rejected ride {ride_id}")
        except Exception as e:
            print(f"[PULLER {self.puller_id}] Error rejecting ride: {e}")
    
    def confirm_pickup(self, ride_id: int):
        """Confirm user pickup"""
        print(f"\n[PULLER {self.puller_id}] 📍 Arrived at pickup location")
        print(f"[PULLER {self.puller_id}] Confirming pickup for ride {ride_id}...")
        
        try:
            response = requests.post(f"{API_BASE}/ride/{ride_id}/pickup")
            
            if response.status_code == 200:
                print(f"[PULLER {self.puller_id}] ✓ Pickup confirmed! Starting ride...")
                
                # Simulate traveling to destination
                time.sleep(3)
                self.complete_ride(ride_id)
                
        except Exception as e:
            print(f"[PULLER {self.puller_id}] Error confirming pickup: {e}")
    
    def complete_ride(self, ride_id: int, gps_accuracy: str = 'exact'):
        """
        Complete ride with GPS verification
        
        gps_accuracy options:
        - 'exact': Drop at exact block location (10 points)
        - 'close': Drop within 50m (8 points)
        - 'reduced': Drop 51-100m (5 points)
        - 'pending': Drop >100m (admin review)
        """
        print(f"\n[PULLER {self.puller_id}] 🏁 Arriving at destination...")
        
        # Get ride details to determine dropoff location
        # For simulation, we'll use predefined coordinates
        
        locations = {
            'exact': (22.4725, 91.9845),      # Exact Pahartoli coordinates
            'close': (22.4726, 91.9846),      # ~30m off
            'reduced': (22.4732, 91.9850),    # ~80m off
            'pending': (22.4740, 91.9860)     # ~150m off
        }
        
        dropoff_lat, dropoff_lon = locations.get(gps_accuracy, locations['exact'])
        
        print(f"[PULLER {self.puller_id}] Dropping off at: {dropoff_lat}, {dropoff_lon}")
        print(f"[PULLER {self.puller_id}] Completing ride {ride_id}...")
        
        try:
            response = requests.post(
                f"{API_BASE}/ride/{ride_id}/complete",
                json={
                    'dropoff_latitude': dropoff_lat,
                    'dropoff_longitude': dropoff_lon
                }
            )
            
            if response.status_code == 200:
                result = response.json()
                print(f"[PULLER {self.puller_id}] ✓ Ride completed successfully!")
                print(f"  Distance from block: {result['distance_from_block']} meters")
                print(f"  Points awarded: {result['points_awarded']}")
                print(f"  Point status: {result['point_status']}")
                
                if result.get('fraud_check', {}).get('fraud_detected'):
                    print(f"  ⚠️  Fraud flags: {result['fraud_check']['fraud_flags']}")
                
            else:
                print(f"[PULLER {self.puller_id}] ✗ Error completing ride: {response.text}")
                
        except Exception as e:
            print(f"[PULLER {self.puller_id}] ✗ Error completing ride: {e}")
    
    def cancel_ride(self, ride_id: int):
        """Cancel ride (emergency)"""
        print(f"\n[PULLER {self.puller_id}] ⚠️  Cancelling ride {ride_id} (emergency)")
        
        try:
            response = requests.post(
                f"{API_BASE}/ride/{ride_id}/cancel",
                json={'puller_id': self.puller_id}
            )
            
            if response.status_code == 200:
                print(f"[PULLER {self.puller_id}] ✓ Ride cancelled, others notified")
        except Exception as e:
            print(f"[PULLER {self.puller_id}] Error cancelling ride: {e}")
    
    def go_offline(self):
        """Go offline"""
        if self.connected:
            self.sio.emit('puller_go_offline', {'puller_id': self.puller_id})
    
    def disconnect(self):
        """Disconnect from backend"""
        if self.connected:
            self.go_offline()
            self.sio.disconnect()
            print(f"✓ Rickshaw {self.puller_id} disconnected")

# =============================================================================
# Test Scenarios
# =============================================================================

def test_scenario_1_basic_flow():
    """
    Test Case: Basic end-to-end flow
    1 User, 3 Pullers, successful ride completion
    """
    print("\n" + "="*70)
    print("TEST SCENARIO 1: Basic End-to-End Flow")
    print("="*70)
    
    # Create test data
    user = UserBlockSimulator(1, "Elderly User 1")
    pullers = [
        RickshawSimulator(1, "Puller A", 22.4640, 91.9720),  # 1.2km from CUET
        RickshawSimulator(2, "Puller B", 22.4620, 91.9700),  # 2.5km from CUET
        RickshawSimulator(3, "Puller C", 22.4680, 91.9750),  # 0.8km from CUET (closest)
    ]
    
    # Connect devices
    user.connect()
    for puller in pullers:
        puller.connect()
    
    time.sleep(2)
    
    # User requests ride: CUET Campus (id=1) to Pahartoli (id=2)
    ride_id = user.simulate_user_request(pickup_location_id=1, dropoff_location_id=2)
    
    # Wait for ride to complete
    time.sleep(15)
    
    # Disconnect devices
    user.disconnect()
    for puller in pullers:
        puller.disconnect()
    
    print("\n✓ Test Scenario 1 completed\n")

def test_scenario_2_no_pullers():
    """
    Test Case: No pullers available (timeout after 60 seconds)
    """
    print("\n" + "="*70)
    print("TEST SCENARIO 2: No Pullers Available (Timeout)")
    print("="*70)
    
    user = UserBlockSimulator(2, "Elderly User 2")
    user.connect()
    time.sleep(1)
    
    # Request ride with no pullers online
    print("\n[SYSTEM] No pullers online - expecting timeout and RED LED")
    user.simulate_user_request(pickup_location_id=1, dropoff_location_id=3)
    
    # Wait for timeout (would be 60 seconds in real scenario)
    print("\n[SYSTEM] Waiting for timeout (simulated)...")
    time.sleep(5)
    
    user.disconnect()
    print("\n✓ Test Scenario 2 completed\n")

def test_scenario_3_multiple_users():
    """
    Test Case: Multiple simultaneous requests with smart distribution
    """
    print("\n" + "="*70)
    print("TEST SCENARIO 3: Multiple Simultaneous Requests")
    print("="*70)
    
    users = [
        UserBlockSimulator(3, "User A"),
        UserBlockSimulator(4, "User B"),
        UserBlockSimulator(5, "User C"),
    ]
    
    pullers = [
        RickshawSimulator(4, "Puller D", 22.4640, 91.9720),
        RickshawSimulator(5, "Puller E", 22.4620, 91.9700),
        RickshawSimulator(6, "Puller F", 22.4680, 91.9750),
        RickshawSimulator(7, "Puller G", 22.4700, 91.9800),
        RickshawSimulator(8, "Puller H", 22.4600, 91.9680),
    ]
    
    # Connect all devices
    for user in users:
        user.connect()
    for puller in pullers:
        puller.connect()
    
    time.sleep(2)
    
    # All users request rides simultaneously
    threads = []
    for i, user in enumerate(users):
        t = threading.Thread(target=user.simulate_user_request, args=(1, i+2))
        threads.append(t)
        t.start()
    
    for t in threads:
        t.join()
    
    # Wait for completion
    time.sleep(20)
    
    # Disconnect
    for user in users:
        user.disconnect()
    for puller in pullers:
        puller.disconnect()
    
    print("\n✓ Test Scenario 3 completed\n")

def test_scenario_4_gps_accuracy():
    """
    Test Case: Different GPS accuracy levels for point calculation
    """
    print("\n" + "="*70)
    print("TEST SCENARIO 4: GPS Accuracy & Point Calculation")
    print("="*70)
    
    user = UserBlockSimulator(6, "User for GPS Test")
    puller = RickshawSimulator(9, "GPS Test Puller", 22.4640, 91.9720)
    puller.auto_accept = False  # Manual control
    
    user.connect()
    puller.connect()
    time.sleep(2)
    
    # Test different accuracy levels
    accuracy_levels = ['exact', 'close', 'reduced', 'pending']
    
    for accuracy in accuracy_levels:
        print(f"\n--- Testing {accuracy.upper()} drop-off accuracy ---")
        
        ride_id = user.simulate_user_request(pickup_location_id=1, dropoff_location_id=2)
        time.sleep(2)
        
        if ride_id:
            puller.accept_ride(ride_id)
            time.sleep(2)
            # Note: confirm_pickup is called automatically in accept_ride
            # We need to manually call complete_ride with accuracy
            puller.complete_ride(ride_id, gps_accuracy=accuracy)
            time.sleep(3)
    
    user.disconnect()
    puller.disconnect()
    
    print("\n✓ Test Scenario 4 completed\n")

def interactive_menu():
    """Interactive menu for manual testing"""
    print("\n" + "="*70)
    print("AERAS IoT Device Simulator - Interactive Mode")
    print("="*70)
    print("\nAvailable Test Scenarios:")
    print("1. Basic End-to-End Flow (1 User, 3 Pullers)")
    print("2. No Pullers Available (Timeout Test)")
    print("3. Multiple Simultaneous Requests (5 Users, 5 Pullers)")
    print("4. GPS Accuracy & Point Calculation")
    print("5. Run All Test Scenarios")
    print("0. Exit")
    
    choice = input("\nSelect a test scenario (0-5): ")
    
    if choice == '1':
        test_scenario_1_basic_flow()
    elif choice == '2':
        test_scenario_2_no_pullers()
    elif choice == '3':
        test_scenario_3_multiple_users()
    elif choice == '4':
        test_scenario_4_gps_accuracy()
    elif choice == '5':
        print("\n🚀 Running all test scenarios...\n")
        test_scenario_1_basic_flow()
        time.sleep(3)
        test_scenario_2_no_pullers()
        time.sleep(3)
        test_scenario_3_multiple_users()
        time.sleep(3)
        test_scenario_4_gps_accuracy()
        print("\n✓ All test scenarios completed!")
    elif choice == '0':
        print("Exiting...")
        return
    else:
        print("Invalid choice!")

if __name__ == "__main__":
    print("\n" + "="*70)
    print("AERAS IoT Device Simulator")
    print("Make sure the backend server is running at http://localhost:5000")
    print("="*70)
    
    # Check if backend is running
    try:
        response = requests.get(f"{BACKEND_URL}/api/admin/dashboard")
        print("✓ Backend server is running\n")
    except:
        print("✗ Backend server is not running!")
        print("  Please start the backend server first: python backend/app.py")
        exit(1)
    
    interactive_menu()
