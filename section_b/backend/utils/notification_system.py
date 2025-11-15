"""
Notification System for AERAS
Implements priority-based alert distribution to pullers based on proximity
Handles Test Case 8: Rider Community Alert Distribution
"""

import asyncio
from typing import List, Dict, Optional
from datetime import datetime
from math import radians, sin, cos, sqrt, atan2
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class NotificationSystem:
    """
    Manages ride request notifications to pullers
    Implements proximity-based priority and first-accept-wins logic
    """
    
    def __init__(self, socketio):
        self.socketio = socketio
        self.active_requests = {}  # ride_id -> request_data
        self.puller_notifications = {}  # puller_id -> [ride_ids]
        
    def calculate_distance(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """
        Calculate distance between two GPS coordinates using Haversine formula
        Returns distance in kilometers
        """
        R = 6371  # Earth's radius in kilometers
        
        lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        
        a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
        c = 2 * atan2(sqrt(a), sqrt(1-a))
        distance = R * c
        
        return distance
    
    def get_online_pullers(self, session) -> List:
        """Get all online pullers who are not currently on a ride"""
        from models.database import Puller
        
        pullers = session.query(Puller).filter(
            Puller.is_online == True,
            Puller.is_on_ride == False,
            Puller.is_banned == False
        ).all()
        
        return pullers
    
    def calculate_puller_priority(self, puller, pickup_lat: float, pickup_lon: float) -> float:
        """
        Calculate priority score for a puller based on proximity
        Lower score = higher priority
        """
        if puller.current_latitude is None or puller.current_longitude is None:
            return float('inf')  # No location data, lowest priority
        
        distance = self.calculate_distance(
            puller.current_latitude, 
            puller.current_longitude,
            pickup_lat,
            pickup_lon
        )
        
        return distance
    
    def sort_pullers_by_proximity(self, pullers: List, pickup_lat: float, pickup_lon: float) -> List:
        """
        Sort pullers by proximity to pickup location
        Returns list of (puller, distance) tuples sorted by distance
        """
        puller_distances = []
        
        for puller in pullers:
            distance = self.calculate_puller_priority(puller, pickup_lat, pickup_lon)
            if distance != float('inf'):
                puller_distances.append((puller, distance))
        
        # Sort by distance (ascending)
        puller_distances.sort(key=lambda x: x[1])
        
        return puller_distances
    
    async def send_ride_alert(self, ride_data: Dict, session) -> Dict:
        """
        Send ride alert to all eligible pullers based on proximity
        Implements Test Case 8 requirements
        
        Args:
            ride_data: Dictionary containing ride information
            session: Database session
            
        Returns:
            Dictionary with alert status and notified pullers
        """
        ride_id = ride_data['ride_id']
        pickup_lat = ride_data['pickup_latitude']
        pickup_lon = ride_data['pickup_longitude']
        
        # Get all online pullers
        pullers = self.get_online_pullers(session)
        
        if not pullers:
            logger.warning(f"No online pullers available for ride {ride_id}")
            return {
                'status': 'no_pullers_available',
                'ride_id': ride_id,
                'notified_count': 0
            }
        
        # Sort pullers by proximity
        sorted_pullers = self.sort_pullers_by_proximity(pullers, pickup_lat, pickup_lon)
        
        # Store active request
        self.active_requests[ride_id] = {
            'ride_data': ride_data,
            'notified_pullers': [p[0].id for p in sorted_pullers],
            'created_at': datetime.utcnow(),
            'status': 'pending'
        }
        
        # Prepare notification data
        notification_payload = {
            'ride_id': ride_id,
            'user_id': ride_data.get('user_id'),
            'pickup_location': ride_data.get('pickup_location_name'),
            'dropoff_location': ride_data.get('dropoff_location_name'),
            'estimated_distance': ride_data.get('estimated_distance'),
            'potential_points': ride_data.get('potential_points', 10),
            'request_time': ride_data.get('request_time'),
            'timeout': 60  # 60 seconds to accept
        }
        
        # Send notifications to all pullers with their priority/distance
        notified_count = 0
        for puller, distance in sorted_pullers:
            notification_payload['distance_to_pickup'] = round(distance, 2)
            notification_payload['priority'] = 'high' if distance < 2 else 'medium' if distance < 5 else 'low'
            
            # Emit via WebSocket to specific puller
            self.socketio.emit(
                'ride_request',
                notification_payload,
                room=f'puller_{puller.id}'
            )
            
            # Track notification
            if puller.id not in self.puller_notifications:
                self.puller_notifications[puller.id] = []
            self.puller_notifications[puller.id].append(ride_id)
            
            notified_count += 1
            
            logger.info(f"Notified Puller {puller.id} ({puller.name}) - Distance: {distance:.2f}km")
        
        logger.info(f"Ride {ride_id}: Notified {notified_count} pullers")
        
        # Start timeout timer (60 seconds)
        asyncio.create_task(self._handle_request_timeout(ride_id, session))
        
        return {
            'status': 'alerts_sent',
            'ride_id': ride_id,
            'notified_count': notified_count,
            'nearest_puller_distance': sorted_pullers[0][1] if sorted_pullers else None
        }
    
    async def handle_puller_acceptance(self, ride_id: int, puller_id: int, session) -> Dict:
        """
        Handle when a puller accepts a ride request
        Implements first-accept-wins logic
        
        Args:
            ride_id: ID of the ride
            puller_id: ID of the puller accepting
            session: Database session
            
        Returns:
            Dictionary with acceptance status
        """
        from models.database import Ride, Puller, RideStatus
        
        # Check if request is still active
        if ride_id not in self.active_requests:
            return {
                'status': 'request_expired',
                'message': 'This ride request is no longer available'
            }
        
        request_data = self.active_requests[ride_id]
        
        # Check if already accepted by someone else
        if request_data['status'] == 'accepted':
            return {
                'status': 'already_accepted',
                'message': 'Another puller has already accepted this ride'
            }
        
        # Mark as accepted (first-accept-wins)
        request_data['status'] = 'accepted'
        request_data['accepted_by'] = puller_id
        request_data['accepted_at'] = datetime.utcnow()
        
        # Update database
        ride = session.query(Ride).filter_by(id=ride_id).first()
        if ride:
            ride.puller_id = puller_id
            ride.status = RideStatus.ACCEPTED
            ride.acceptance_time = datetime.utcnow()
            session.commit()
        
        # Update puller status
        puller = session.query(Puller).filter_by(id=puller_id).first()
        if puller:
            puller.is_on_ride = True
            session.commit()
        
        # Notify all other pullers that request is filled
        notified_pullers = request_data['notified_pullers']
        for p_id in notified_pullers:
            if p_id != puller_id:
                self.socketio.emit(
                    'ride_filled',
                    {
                        'ride_id': ride_id,
                        'message': 'This ride has been accepted by another puller'
                    },
                    room=f'puller_{p_id}'
                )
        
        # Notify user (LED should turn Yellow)
        self.socketio.emit(
            'ride_accepted',
            {
                'ride_id': ride_id,
                'puller_id': puller_id,
                'puller_name': puller.name if puller else 'Unknown',
                'status': 'yellow_led'
            },
            room=f'user_{ride.user_id}'
        )
        
        logger.info(f"Ride {ride_id} accepted by Puller {puller_id}")
        
        return {
            'status': 'accepted',
            'ride_id': ride_id,
            'puller_id': puller_id,
            'message': 'Ride accepted successfully'
        }
    
    async def handle_puller_rejection(self, ride_id: int, puller_id: int) -> Dict:
        """
        Handle when a puller rejects a ride request
        """
        logger.info(f"Puller {puller_id} rejected ride {ride_id}")
        
        # Remove from puller's notification list
        if puller_id in self.puller_notifications:
            if ride_id in self.puller_notifications[puller_id]:
                self.puller_notifications[puller_id].remove(ride_id)
        
        return {
            'status': 'rejected',
            'ride_id': ride_id,
            'puller_id': puller_id
        }
    
    async def _handle_request_timeout(self, ride_id: int, session):
        """
        Handle timeout if no puller accepts within 60 seconds
        """
        await asyncio.sleep(60)
        
        if ride_id in self.active_requests:
            request_data = self.active_requests[ride_id]
            
            if request_data['status'] == 'pending':
                from models.database import Ride, RideStatus
                
                # Mark as expired
                request_data['status'] = 'expired'
                
                # Update database
                ride = session.query(Ride).filter_by(id=ride_id).first()
                if ride:
                    ride.status = RideStatus.EXPIRED
                    session.commit()
                
                # Notify user (LED should turn Red)
                self.socketio.emit(
                    'ride_expired',
                    {
                        'ride_id': ride_id,
                        'message': 'No puller accepted your request. Please try again.',
                        'status': 'red_led'
                    },
                    room=f'user_{ride.user_id}'
                )
                
                logger.warning(f"Ride {ride_id} expired - no puller accepted within 60 seconds")
    
    async def handle_puller_cancellation(self, ride_id: int, puller_id: int, session) -> Dict:
        """
        Handle when a puller cancels mid-ride (emergency)
        Re-alert other pullers
        """
        from models.database import Ride, Puller, RideStatus
        
        logger.info(f"Puller {puller_id} cancelled ride {ride_id}")
        
        # Update ride status
        ride = session.query(Ride).filter_by(id=ride_id).first()
        if ride:
            ride.puller_id = None
            ride.status = RideStatus.PENDING
            session.commit()
        
        # Update puller status
        puller = session.query(Puller).filter_by(id=puller_id).first()
        if puller:
            puller.is_on_ride = False
            session.commit()
        
        # Re-send alerts to other available pullers
        if ride:
            ride_data = {
                'ride_id': ride.id,
                'user_id': ride.user_id,
                'pickup_latitude': ride.pickup_location.latitude,
                'pickup_longitude': ride.pickup_location.longitude,
                'pickup_location_name': ride.pickup_location.name,
                'dropoff_location_name': ride.dropoff_location.name,
                'estimated_distance': ride.estimated_distance,
                'potential_points': 10,
                'request_time': ride.request_time.isoformat()
            }
            
            await self.send_ride_alert(ride_data, session)
        
        return {
            'status': 'cancelled',
            'ride_id': ride_id,
            'message': 'Ride cancelled, re-alerting other pullers'
        }
