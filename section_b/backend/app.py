"""
Main Backend Server for AERAS
Implements real-time coordination, WebSocket communication, and REST API
Handles Test Cases 8, 9, 10, 11, 12
"""

import os
from flask import Flask, request, jsonify, render_template
from flask_socketio import SocketIO, emit, join_room, leave_room
from flask_cors import CORS
from datetime import datetime
import logging
import asyncio

from models.database import db, User, Puller, Ride, Location, PointsHistory, RideStatus, PointStatus
from utils.notification_system import NotificationSystem
from utils.point_management import PointManagementSystem
from utils.validation import (
    validate_gps_coordinates, validate_phone_number, validate_id,
    validate_string, validate_distance
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__, 
            template_folder='../admin_dashboard/templates',
            static_folder='../admin_dashboard/static')

# Configuration from environment with secure defaults
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'aeras_secret_key_2024')
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'sqlite:///aeras_system.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
    'pool_pre_ping': True,
    'pool_recycle': 300,
}

# Enable CORS
CORS(app)

# Initialize SocketIO
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

# Initialize systems
notification_system = NotificationSystem(socketio)
point_system = PointManagementSystem()

# =============================================================================
# WebSocket Event Handlers
# =============================================================================

@socketio.on('connect')
def handle_connect():
    """Handle client connection"""
    logger.info(f"Client connected: {request.sid}")
    emit('connected', {'message': 'Connected to AERAS backend'})

@socketio.on('disconnect')
def handle_disconnect():
    """Handle client disconnection"""
    logger.info(f"Client disconnected: {request.sid}")

@socketio.on('register_user')
def handle_user_registration(data):
    """Register user device to receive updates"""
    user_id = data.get('user_id')
    if user_id:
        join_room(f'user_{user_id}')
        logger.info(f"User {user_id} joined room")
        emit('registration_success', {'user_id': user_id})

@socketio.on('register_puller')
def handle_puller_registration(data):
    """Register puller device to receive ride alerts"""
    puller_id = data.get('puller_id')
    if puller_id:
        join_room(f'puller_{puller_id}')
        
        # Update puller online status
        session = db.get_session()
        puller = session.query(Puller).filter_by(id=puller_id).first()
        if puller:
            puller.is_online = True
            puller.last_active = datetime.utcnow()
            session.commit()
        session.close()
        
        logger.info(f"Puller {puller_id} is now online")
        emit('registration_success', {'puller_id': puller_id})

@socketio.on('update_puller_location')
def handle_puller_location_update(data):
    """Update puller's current GPS location"""
    puller_id = data.get('puller_id')
    latitude = data.get('latitude')
    longitude = data.get('longitude')
    
    if puller_id and latitude and longitude:
        session = db.get_session()
        puller = session.query(Puller).filter_by(id=puller_id).first()
        if puller:
            puller.current_latitude = latitude
            puller.current_longitude = longitude
            puller.last_active = datetime.utcnow()
            session.commit()
            logger.info(f"Updated Puller {puller_id} location: {latitude}, {longitude}")
        session.close()

@socketio.on('puller_go_offline')
def handle_puller_offline(data):
    """Handle puller going offline"""
    puller_id = data.get('puller_id')
    if puller_id:
        session = db.get_session()
        puller = session.query(Puller).filter_by(id=puller_id).first()
        if puller:
            puller.is_online = False
            session.commit()
        session.close()
        
        leave_room(f'puller_{puller_id}')
        logger.info(f"Puller {puller_id} went offline")

# =============================================================================
# REST API Endpoints - Ride Management
# =============================================================================

@app.route('/api/ride/request', methods=['POST'])
def create_ride_request():
    """
    Create a new ride request from user block
    Triggers notification system
    """
    data = request.json
    session = db.get_session()
    
    try:
        # Validate data
        user_id = data.get('user_id')
        pickup_location_id = data.get('pickup_location_id')
        dropoff_location_id = data.get('dropoff_location_id')
        
        if not all([user_id, pickup_location_id, dropoff_location_id]):
            return jsonify({'error': 'Missing required fields'}), 400
        
        # Get locations
        pickup_location = session.query(Location).filter_by(id=pickup_location_id).first()
        dropoff_location = session.query(Location).filter_by(id=dropoff_location_id).first()
        
        if not pickup_location or not dropoff_location:
            return jsonify({'error': 'Invalid location IDs'}), 400
        
        # Calculate estimated distance
        estimated_distance = notification_system.calculate_distance(
            pickup_location.latitude, pickup_location.longitude,
            dropoff_location.latitude, dropoff_location.longitude
        )
        
        # Create ride
        ride = Ride(
            user_id=user_id,
            pickup_location_id=pickup_location_id,
            dropoff_location_id=dropoff_location_id,
            status=RideStatus.PENDING,
            estimated_distance=estimated_distance,
            request_time=datetime.utcnow()
        )
        
        session.add(ride)
        session.commit()
        
        # Prepare ride data for notification
        ride_data = {
            'ride_id': ride.id,
            'user_id': user_id,
            'pickup_latitude': pickup_location.latitude,
            'pickup_longitude': pickup_location.longitude,
            'pickup_location_name': pickup_location.name,
            'dropoff_location_name': dropoff_location.name,
            'estimated_distance': round(estimated_distance, 2),
            'potential_points': 10,
            'request_time': ride.request_time.isoformat()
        }
        
        # Send alerts to pullers (async)
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        alert_result = loop.run_until_complete(
            notification_system.send_ride_alert(ride_data, session)
        )
        
        logger.info(f"Ride {ride.id} created and alerts sent")
        
        return jsonify({
            'status': 'success',
            'ride_id': ride.id,
            'alert_status': alert_result
        }), 201
        
    except Exception as e:
        logger.error(f"Error creating ride request: {e}")
        session.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        session.close()

@app.route('/api/ride/<int:ride_id>/accept', methods=['POST'])
def accept_ride(ride_id):
    """
    Puller accepts a ride request
    Implements first-accept-wins logic
    """
    data = request.json
    puller_id = data.get('puller_id')
    
    if not puller_id:
        return jsonify({'error': 'Missing puller_id'}), 400
    
    session = db.get_session()
    
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(
            notification_system.handle_puller_acceptance(ride_id, puller_id, session)
        )
        
        return jsonify(result), 200 if result['status'] == 'accepted' else 409
        
    except Exception as e:
        logger.error(f"Error accepting ride: {e}")
        return jsonify({'error': str(e)}), 500
    finally:
        session.close()

@app.route('/api/ride/<int:ride_id>/reject', methods=['POST'])
def reject_ride(ride_id):
    """Puller rejects a ride request"""
    data = request.json
    puller_id = data.get('puller_id')
    
    if not puller_id:
        return jsonify({'error': 'Missing puller_id'}), 400
    
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(
            notification_system.handle_puller_rejection(ride_id, puller_id)
        )
        
        return jsonify(result), 200
        
    except Exception as e:
        logger.error(f"Error rejecting ride: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/ride/<int:ride_id>/pickup', methods=['POST'])
def confirm_pickup(ride_id):
    """
    Puller confirms pickup of user
    User's LED should turn GREEN
    """
    session = db.get_session()
    
    try:
        ride = session.query(Ride).filter_by(id=ride_id).first()
        if not ride:
            return jsonify({'error': 'Ride not found'}), 404
        
        ride.status = RideStatus.IN_PROGRESS
        ride.pickup_time = datetime.utcnow()
        session.commit()
        
        # Notify user (Green LED)
        socketio.emit(
            'pickup_confirmed',
            {
                'ride_id': ride_id,
                'status': 'green_led',
                'message': 'Rickshaw has picked you up'
            },
            room=f'user_{ride.user_id}'
        )
        
        logger.info(f"Ride {ride_id} - Pickup confirmed")
        
        return jsonify({
            'status': 'success',
            'ride_id': ride_id,
            'pickup_time': ride.pickup_time.isoformat()
        }), 200
        
    except Exception as e:
        logger.error(f"Error confirming pickup: {e}")
        session.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        session.close()

@app.route('/api/ride/<int:ride_id>/complete', methods=['POST'])
def complete_ride(ride_id):
    """
    Complete a ride and calculate points
    GPS verification at drop-off location
    """
    data = request.json
    dropoff_lat = data.get('dropoff_latitude')
    dropoff_lon = data.get('dropoff_longitude')
    
    if not dropoff_lat or not dropoff_lon:
        return jsonify({'error': 'Missing GPS coordinates'}), 400
    
    session = db.get_session()
    
    try:
        ride = session.query(Ride).filter_by(id=ride_id).first()
        if not ride:
            return jsonify({'error': 'Ride not found'}), 404
        
        # Calculate distance from target block
        target_location = ride.dropoff_location
        distance_from_block = point_system.calculate_distance_from_block(
            dropoff_lat, dropoff_lon,
            target_location.latitude, target_location.longitude
        )
        
        # Calculate points
        point_result = point_system.calculate_points(distance_from_block)
        
        # Fraud detection
        fraud_check = point_system.detect_fraud(
            ride_id, ride.puller_id, dropoff_lat, dropoff_lon, session
        )
        
        # Update ride
        ride.status = RideStatus.COMPLETED
        ride.completion_time = datetime.utcnow()
        ride.dropoff_time = datetime.utcnow()
        ride.dropoff_latitude = dropoff_lat
        ride.dropoff_longitude = dropoff_lon
        ride.distance_from_block = distance_from_block
        
        if ride.pickup_time:
            ride.ride_duration = int((ride.dropoff_time - ride.pickup_time).total_seconds())
        
        # Award points
        point_award = point_system.award_points(
            ride_id, ride.puller_id, 
            point_result['points'], 
            point_result['status'],
            session
        )
        
        # Update puller stats
        puller = session.query(Puller).filter_by(id=ride.puller_id).first()
        if puller:
            puller.is_on_ride = False
            puller.total_rides_completed += 1
        
        # Update user stats
        user = session.query(User).filter_by(id=ride.user_id).first()
        if user:
            user.total_rides += 1
        
        session.commit()
        
        # Notify user (LED reset)
        socketio.emit(
            'ride_completed',
            {
                'ride_id': ride_id,
                'status': 'led_reset',
                'points_awarded': point_result['points'],
                'message': 'Ride completed successfully'
            },
            room=f'user_{ride.user_id}'
        )
        
        # Notify puller
        socketio.emit(
            'ride_completed',
            {
                'ride_id': ride_id,
                'points_awarded': point_result['points'],
                'total_points': puller.total_points,
                'message': point_result['message']
            },
            room=f'puller_{ride.puller_id}'
        )
        
        logger.info(f"Ride {ride_id} completed - Points: {point_result['points']}, Status: {point_result['status']}")
        
        return jsonify({
            'status': 'success',
            'ride_id': ride_id,
            'distance_from_block': round(distance_from_block, 2),
            'points_awarded': point_result['points'],
            'point_status': point_result['status'],
            'fraud_check': fraud_check
        }), 200
        
    except Exception as e:
        logger.error(f"Error completing ride: {e}")
        session.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        session.close()

@app.route('/api/ride/<int:ride_id>/cancel', methods=['POST'])
def cancel_ride(ride_id):
    """
    Cancel a ride (emergency)
    Re-alerts other pullers
    """
    data = request.json
    puller_id = data.get('puller_id')
    
    if not puller_id:
        return jsonify({'error': 'Missing puller_id'}), 400
    
    session = db.get_session()
    
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(
            notification_system.handle_puller_cancellation(ride_id, puller_id, session)
        )
        
        return jsonify(result), 200
        
    except Exception as e:
        logger.error(f"Error cancelling ride: {e}")
        return jsonify({'error': str(e)}), 500
    finally:
        session.close()

# =============================================================================
# REST API Endpoints - Points Management
# =============================================================================

@app.route('/api/puller/<int:puller_id>/points', methods=['GET'])
def get_puller_points(puller_id):
    """Get puller's current points balance and history"""
    session = db.get_session()
    
    try:
        puller = session.query(Puller).filter_by(id=puller_id).first()
        if not puller:
            return jsonify({'error': 'Puller not found'}), 404
        
        # Get points history
        history = session.query(PointsHistory).filter_by(puller_id=puller_id)\
                    .order_by(PointsHistory.created_at.desc()).limit(20).all()
        
        history_data = [{
            'id': h.id,
            'points': h.points,
            'type': h.transaction_type,
            'description': h.description,
            'date': h.created_at.isoformat(),
            'expires_at': h.expires_at.isoformat() if h.expires_at else None
        } for h in history]
        
        return jsonify({
            'puller_id': puller_id,
            'total_points': puller.total_points,
            'history': history_data
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting puller points: {e}")
        return jsonify({'error': str(e)}), 500
    finally:
        session.close()

@app.route('/api/puller/<int:puller_id>/redeem', methods=['POST'])
def redeem_points(puller_id):
    """Redeem points for rewards"""
    data = request.json
    points_to_redeem = data.get('points')
    reward_name = data.get('reward_name')
    
    if not points_to_redeem or not reward_name:
        return jsonify({'error': 'Missing required fields'}), 400
    
    session = db.get_session()
    
    try:
        result = point_system.redeem_points(puller_id, points_to_redeem, reward_name, session)
        
        status_code = 200 if result['status'] == 'success' else 400
        return jsonify(result), status_code
        
    except Exception as e:
        logger.error(f"Error redeeming points: {e}")
        return jsonify({'error': str(e)}), 500
    finally:
        session.close()

# =============================================================================
# REST API Endpoints - Admin Dashboard
# =============================================================================

@app.route('/api/admin/dashboard', methods=['GET'])
def get_admin_dashboard():
    """
    Get real-time dashboard overview
    Test Case 10: Admin Monitoring
    """
    session = db.get_session()
    
    try:
        # Active users (on blocks) - simulated for now
        active_users = session.query(User).filter_by(is_active=True, is_banned=False).count()
        
        # Online pullers
        online_pullers = session.query(Puller).filter_by(is_online=True, is_banned=False).count()
        
        # Active rides
        active_rides = session.query(Ride).filter(
            Ride.status.in_([RideStatus.PENDING, RideStatus.ACCEPTED, RideStatus.IN_PROGRESS])
        ).count()
        
        # Pending point reviews
        pending_reviews = session.query(Ride).filter_by(point_status=PointStatus.PENDING).count()
        
        # System health (simple check)
        total_rides_today = session.query(Ride).filter(
            Ride.request_time >= datetime.utcnow().replace(hour=0, minute=0, second=0)
        ).count()
        
        return jsonify({
            'active_users': active_users,
            'online_pullers': online_pullers,
            'active_rides': active_rides,
            'pending_reviews': pending_reviews,
            'total_rides_today': total_rides_today,
            'system_status': 'healthy'
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting dashboard data: {e}")
        return jsonify({'error': str(e)}), 500
    finally:
        session.close()

@app.route('/api/admin/rides', methods=['GET'])
def get_all_rides():
    """Get all rides with filtering options"""
    session = db.get_session()
    
    try:
        # Get query parameters
        limit = request.args.get('limit', 50, type=int)
        status = request.args.get('status')
        puller_id = request.args.get('puller_id', type=int)
        
        query = session.query(Ride)
        
        if status:
            query = query.filter_by(status=RideStatus[status.upper()])
        if puller_id:
            query = query.filter_by(puller_id=puller_id)
        
        rides = query.order_by(Ride.request_time.desc()).limit(limit).all()
        
        rides_data = [{
            'id': r.id,
            'user_id': r.user_id,
            'puller_id': r.puller_id,
            'pickup': r.pickup_location.name,
            'dropoff': r.dropoff_location.name,
            'status': r.status.value,
            'points_awarded': r.points_awarded,
            'point_status': r.point_status.value,
            'request_time': r.request_time.isoformat(),
            'completion_time': r.completion_time.isoformat() if r.completion_time else None
        } for r in rides]
        
        return jsonify({'rides': rides_data}), 200
        
    except Exception as e:
        logger.error(f"Error getting rides: {e}")
        return jsonify({'error': str(e)}), 500
    finally:
        session.close()

@app.route('/api/admin/ride/<int:ride_id>/adjust_points', methods=['POST'])
def admin_adjust_points(ride_id):
    """Admin manually adjusts points for a ride"""
    data = request.json
    new_points = data.get('points')
    reason = data.get('reason')
    
    if new_points is None or not reason:
        return jsonify({'error': 'Missing required fields'}), 400
    
    session = db.get_session()
    
    try:
        ride = session.query(Ride).filter_by(id=ride_id).first()
        if not ride:
            return jsonify({'error': 'Ride not found'}), 404
        
        result = point_system.adjust_points_admin(
            ride.puller_id, ride_id, new_points, reason, session
        )
        
        # Notify puller of adjustment
        socketio.emit(
            'points_adjusted',
            {
                'ride_id': ride_id,
                'new_points': new_points,
                'reason': reason
            },
            room=f'puller_{ride.puller_id}'
        )
        
        return jsonify(result), 200
        
    except Exception as e:
        logger.error(f"Error adjusting points: {e}")
        return jsonify({'error': str(e)}), 500
    finally:
        session.close()

@app.route('/api/admin/pullers', methods=['GET'])
def get_all_pullers():
    """Get all pullers (leaderboard)"""
    session = db.get_session()
    
    try:
        pullers = session.query(Puller).order_by(Puller.total_points.desc()).all()
        
        pullers_data = [{
            'id': p.id,
            'name': p.name,
            'phone': p.phone,
            'vehicle_number': p.vehicle_number,
            'total_points': p.total_points,
            'total_rides': p.total_rides_completed,
            'is_online': p.is_online,
            'is_on_ride': p.is_on_ride
        } for p in pullers]
        
        return jsonify({'pullers': pullers_data}), 200
        
    except Exception as e:
        logger.error(f"Error getting pullers: {e}")
        return jsonify({'error': str(e)}), 500
    finally:
        session.close()

@app.route('/api/admin/analytics', methods=['GET'])
def get_analytics():
    """Get system analytics"""
    session = db.get_session()
    
    try:
        from sqlalchemy import func
        
        # Most requested destinations
        destination_stats = session.query(
            Location.name,
            func.count(Ride.id).label('count')
        ).join(Ride, Ride.dropoff_location_id == Location.id)\
         .group_by(Location.id)\
         .order_by(func.count(Ride.id).desc()).all()
        
        # Average wait time (request to acceptance)
        completed_rides = session.query(Ride).filter(
            Ride.acceptance_time.isnot(None)
        ).all()
        
        if completed_rides:
            total_wait = sum((r.acceptance_time - r.request_time).total_seconds() 
                           for r in completed_rides)
            avg_wait = total_wait / len(completed_rides)
        else:
            avg_wait = 0
        
        # Average completion time (pickup to dropoff)
        completed_rides_full = session.query(Ride).filter(
            Ride.ride_duration.isnot(None)
        ).all()
        
        if completed_rides_full:
            avg_completion = sum(r.ride_duration for r in completed_rides_full) / len(completed_rides_full)
        else:
            avg_completion = 0
        
        return jsonify({
            'most_requested_destinations': [
                {'location': d[0], 'count': d[1]} for d in destination_stats
            ],
            'average_wait_time_seconds': round(avg_wait, 2),
            'average_completion_time_seconds': round(avg_completion, 2)
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting analytics: {e}")
        return jsonify({'error': str(e)}), 500
    finally:
        session.close()

# =============================================================================
# Admin Dashboard Route
# =============================================================================

@app.route('/')
@app.route('/admin')
def admin_dashboard():
    """Render admin dashboard"""
    return render_template('dashboard.html')

# =============================================================================
# Initialize and Run
# =============================================================================

if __name__ == '__main__':
    # Initialize database
    print("Initializing AERAS Backend Server...")
    db.create_tables()
    db.seed_locations()
    print("✓ Database ready")
    
    # Get configuration from environment variables
    HOST = os.getenv('FLASK_HOST', '0.0.0.0')
    PORT = int(os.getenv('FLASK_PORT', 5000))
    DEBUG = os.getenv('FLASK_DEBUG', 'False').lower() == 'true'
    
    # Run server
    print("\n" + "="*50)
    print("AERAS Backend Server Starting...")
    print("="*50)
    print(f"Admin Dashboard: http://localhost:{PORT}/admin")
    print(f"API Base URL: http://localhost:{PORT}/api")
    print(f"WebSocket: ws://localhost:{PORT}")
    print(f"Debug Mode: {'ON' if DEBUG else 'OFF'}")
    print("="*50 + "\n")
    
    socketio.run(app, host=HOST, port=PORT, debug=DEBUG)
