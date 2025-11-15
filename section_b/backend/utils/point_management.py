"""
Point Reward Management System
Implements Test Case 11: Point Reward Management
Handles point calculation, tracking, redemption, and fraud detection
"""

from datetime import datetime, timedelta
from typing import Dict, Optional
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class PointManagementSystem:
    """
    Manages point rewards for pullers
    Implements point calculation based on GPS accuracy
    """
    
    BASE_POINTS = 10
    POINT_EXPIRY_DAYS = 180
    
    def __init__(self):
        self.fraud_detection_enabled = True
    
    def calculate_distance_from_block(self, actual_lat: float, actual_lon: float, 
                                     block_lat: float, block_lon: float) -> float:
        """
        Calculate distance between actual drop-off and block location
        Returns distance in meters
        """
        from math import radians, sin, cos, sqrt, atan2
        
        R = 6371000  # Earth's radius in meters
        
        lat1, lon1, lat2, lon2 = map(radians, [actual_lat, actual_lon, block_lat, block_lon])
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        
        a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
        c = 2 * atan2(sqrt(a), sqrt(1-a))
        distance = R * c
        
        return distance
    
    def calculate_points(self, distance_from_block: float) -> Dict:
        """
        Calculate points based on GPS accuracy at drop-off
        
        Formula from requirements:
        Base Points = 10
        Distance Penalty = (Actual Distance from Block / 10m)
        Final Points = Base Points - Distance Penalty (minimum 0)
        
        Returns:
            Dictionary with points and status
        """
        if distance_from_block <= 0:
            # Exact location
            return {
                'points': self.BASE_POINTS,
                'status': 'REWARDED',
                'message': 'Full reward - exact location'
            }
        elif distance_from_block <= 50:
            # Within 50m - Partial reward
            penalty = distance_from_block / 10
            points = max(0, int(self.BASE_POINTS - penalty))
            return {
                'points': max(points, 8),  # At least 8 points for within 50m
                'status': 'REWARDED',
                'message': f'Partial reward - {distance_from_block:.1f}m from block'
            }
        elif distance_from_block <= 100:
            # 51-100m - Reduced reward
            return {
                'points': 5,
                'status': 'REWARDED',
                'message': f'Reduced reward - {distance_from_block:.1f}m from block'
            }
        else:
            # Over 100m - Requires admin review
            return {
                'points': 0,
                'status': 'PENDING',
                'message': f'Admin review required - {distance_from_block:.1f}m from block'
            }
    
    def award_points(self, ride_id: int, puller_id: int, points: int, 
                    status: str, session) -> Dict:
        """
        Award points to a puller and record in history
        
        Args:
            ride_id: ID of the completed ride
            puller_id: ID of the puller
            points: Points to award
            status: Point status (REWARDED or PENDING)
            session: Database session
            
        Returns:
            Dictionary with award status
        """
        from models.database import Puller, PointsHistory, Ride, PointStatus
        
        # Get puller
        puller = session.query(Puller).filter_by(id=puller_id).first()
        if not puller:
            return {'status': 'error', 'message': 'Puller not found'}
        
        # Update ride with points
        ride = session.query(Ride).filter_by(id=ride_id).first()
        if ride:
            ride.points_awarded = points
            ride.point_status = PointStatus.REWARDED if status == 'REWARDED' else PointStatus.PENDING
        
        # Add points to puller's balance only if REWARDED
        if status == 'REWARDED' and points > 0:
            puller.total_points += points
        
        # Create points history entry
        expiry_date = datetime.utcnow() + timedelta(days=self.POINT_EXPIRY_DAYS)
        
        points_entry = PointsHistory(
            puller_id=puller_id,
            ride_id=ride_id,
            points=points,
            transaction_type='EARNED',
            description=f'Ride {ride_id} completed',
            expires_at=expiry_date
        )
        
        session.add(points_entry)
        session.commit()
        
        logger.info(f"Awarded {points} points to Puller {puller_id} for Ride {ride_id} (Status: {status})")
        
        return {
            'status': 'success',
            'puller_id': puller_id,
            'points_awarded': points,
            'total_points': puller.total_points,
            'point_status': status
        }
    
    def redeem_points(self, puller_id: int, points_to_redeem: int, 
                     reward_name: str, session) -> Dict:
        """
        Redeem points for rewards
        
        Args:
            puller_id: ID of the puller
            points_to_redeem: Points to redeem
            reward_name: Name of the reward
            session: Database session
            
        Returns:
            Dictionary with redemption status
        """
        from models.database import Puller, PointsHistory
        
        # Get puller
        puller = session.query(Puller).filter_by(id=puller_id).first()
        if not puller:
            return {'status': 'error', 'message': 'Puller not found'}
        
        # Check if puller has enough points
        if puller.total_points < points_to_redeem:
            return {
                'status': 'insufficient_points',
                'message': f'Insufficient points. Available: {puller.total_points}, Required: {points_to_redeem}'
            }
        
        # Deduct points
        puller.total_points -= points_to_redeem
        
        # Create points history entry
        points_entry = PointsHistory(
            puller_id=puller_id,
            ride_id=None,
            points=-points_to_redeem,
            transaction_type='REDEEMED',
            description=f'Redeemed for: {reward_name}'
        )
        
        session.add(points_entry)
        session.commit()
        
        logger.info(f"Puller {puller_id} redeemed {points_to_redeem} points for {reward_name}")
        
        return {
            'status': 'success',
            'puller_id': puller_id,
            'points_redeemed': points_to_redeem,
            'remaining_points': puller.total_points,
            'reward': reward_name
        }
    
    def adjust_points_admin(self, puller_id: int, ride_id: int, new_points: int, 
                           reason: str, session) -> Dict:
        """
        Admin manually adjusts points for a ride
        Used for disputed rides or manual review
        
        Args:
            puller_id: ID of the puller
            ride_id: ID of the ride
            new_points: New point value
            reason: Reason for adjustment
            session: Database session
            
        Returns:
            Dictionary with adjustment status
        """
        from models.database import Puller, PointsHistory, Ride, PointStatus
        
        # Get ride
        ride = session.query(Ride).filter_by(id=ride_id).first()
        if not ride:
            return {'status': 'error', 'message': 'Ride not found'}
        
        # Get puller
        puller = session.query(Puller).filter_by(id=puller_id).first()
        if not puller:
            return {'status': 'error', 'message': 'Puller not found'}
        
        old_points = ride.points_awarded
        point_difference = new_points - old_points
        
        # Update ride points
        ride.points_awarded = new_points
        ride.point_status = PointStatus.REVIEWED
        
        # Update puller's total points
        puller.total_points += point_difference
        
        # Create adjustment entry in points history
        points_entry = PointsHistory(
            puller_id=puller_id,
            ride_id=ride_id,
            points=point_difference,
            transaction_type='ADJUSTED',
            description=f'Admin adjustment: {reason}'
        )
        
        session.add(points_entry)
        session.commit()
        
        logger.info(f"Admin adjusted points for Ride {ride_id}: {old_points} -> {new_points}. Reason: {reason}")
        
        return {
            'status': 'success',
            'ride_id': ride_id,
            'old_points': old_points,
            'new_points': new_points,
            'point_difference': point_difference,
            'puller_total_points': puller.total_points
        }
    
    def detect_fraud(self, ride_id: int, puller_id: int, dropoff_lat: float, 
                    dropoff_lon: float, session) -> Dict:
        """
        Detect potential GPS spoofing or fraud
        
        Checks for:
        1. GPS coordinates that are suspiciously accurate (possible spoofing)
        2. Rapid location changes (impossible travel speed)
        3. Pattern of always perfect drops
        
        Args:
            ride_id: ID of the ride
            puller_id: ID of the puller
            dropoff_lat: Drop-off latitude
            dropoff_lon: Drop-off longitude
            session: Database session
            
        Returns:
            Dictionary with fraud detection results
        """
        from models.database import Ride, Puller
        
        if not self.fraud_detection_enabled:
            return {'fraud_detected': False}
        
        fraud_flags = []
        
        # Get puller's recent rides
        recent_rides = session.query(Ride).filter(
            Ride.puller_id == puller_id,
            Ride.distance_from_block.isnot(None)
        ).order_by(Ride.completion_time.desc()).limit(10).all()
        
        # Check 1: Too many perfect drops (within 1m)
        if len(recent_rides) >= 5:
            perfect_drops = sum(1 for r in recent_rides if r.distance_from_block < 1)
            if perfect_drops >= 4:
                fraud_flags.append('suspicious_accuracy_pattern')
        
        # Check 2: Impossible travel speed (for current ride)
        current_ride = session.query(Ride).filter_by(id=ride_id).first()
        if current_ride and len(recent_rides) > 0:
            last_ride = recent_rides[0]
            if last_ride.dropoff_latitude and last_ride.dropoff_longitude:
                time_diff = (current_ride.dropoff_time - last_ride.dropoff_time).total_seconds()
                if time_diff < 300:  # Less than 5 minutes between rides
                    from utils.notification_system import NotificationSystem
                    ns = NotificationSystem(None)
                    distance = ns.calculate_distance(
                        last_ride.dropoff_latitude,
                        last_ride.dropoff_longitude,
                        dropoff_lat,
                        dropoff_lon
                    )
                    # If traveled more than 5km in less than 5 minutes (unrealistic for rickshaw)
                    if distance > 5:
                        fraud_flags.append('impossible_travel_speed')
        
        fraud_detected = len(fraud_flags) > 0
        
        if fraud_detected:
            logger.warning(f"Fraud detected for Puller {puller_id}, Ride {ride_id}: {fraud_flags}")
            
            # Flag puller for review
            puller = session.query(Puller).filter_by(id=puller_id).first()
            if puller:
                # Could add a fraud_score or flag field in production
                pass
        
        return {
            'fraud_detected': fraud_detected,
            'fraud_flags': fraud_flags,
            'action': 'flag_for_admin_review' if fraud_detected else 'none'
        }
    
    def expire_old_points(self, session) -> Dict:
        """
        Auto-deduct expired points (180 days old)
        Should be run as a scheduled task
        
        Args:
            session: Database session
            
        Returns:
            Dictionary with expiration results
        """
        from models.database import PointsHistory, Puller
        
        now = datetime.utcnow()
        
        # Get all expired points that haven't been processed
        expired_entries = session.query(PointsHistory).filter(
            PointsHistory.expires_at <= now,
            PointsHistory.is_expired == False,
            PointsHistory.transaction_type == 'EARNED'
        ).all()
        
        total_expired = 0
        affected_pullers = set()
        
        for entry in expired_entries:
            # Deduct points from puller
            puller = session.query(Puller).filter_by(id=entry.puller_id).first()
            if puller:
                puller.total_points = max(0, puller.total_points - entry.points)
                affected_pullers.add(entry.puller_id)
            
            # Mark as expired
            entry.is_expired = True
            total_expired += entry.points
            
            # Create expiration record
            expiry_record = PointsHistory(
                puller_id=entry.puller_id,
                ride_id=entry.ride_id,
                points=-entry.points,
                transaction_type='EXPIRED',
                description=f'Points expired after {self.POINT_EXPIRY_DAYS} days'
            )
            session.add(expiry_record)
        
        session.commit()
        
        logger.info(f"Expired {total_expired} points from {len(affected_pullers)} pullers")
        
        return {
            'status': 'success',
            'total_points_expired': total_expired,
            'affected_pullers': len(affected_pullers)
        }
