"""
Database models for AERAS (Accessible E-Rickshaw Automation System)
Implements all required tables: Users, Pullers, Rides, Locations, Points_History
"""

from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Boolean, ForeignKey, Enum
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, sessionmaker
from datetime import datetime, timedelta
import enum

Base = declarative_base()

class RideStatus(enum.Enum):
    """Enum for ride status"""
    PENDING = "pending"
    ACCEPTED = "accepted"
    PICKUP_CONFIRMED = "pickup_confirmed"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    EXPIRED = "expired"

class PointStatus(enum.Enum):
    """Enum for point reward status"""
    REWARDED = "rewarded"
    PENDING = "pending"
    REVIEWED = "reviewed"
    REJECTED = "rejected"

class User(Base):
    """Users table - stores elderly/special needs individuals"""
    __tablename__ = 'users'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    age = Column(Integer, nullable=False)
    privilege_laser_id = Column(String(50), unique=True, nullable=False)
    phone = Column(String(15), unique=True)
    registered_at = Column(DateTime, default=datetime.utcnow)
    is_active = Column(Boolean, default=True)
    is_banned = Column(Boolean, default=False)
    total_rides = Column(Integer, default=0)
    
    # Relationships
    rides = relationship("Ride", back_populates="user")
    
    def __repr__(self):
        return f"<User(id={self.id}, name={self.name}, age={self.age})>"

class Puller(Base):
    """Pullers table - stores registered rickshaw pullers"""
    __tablename__ = 'pullers'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    phone = Column(String(15), unique=True, nullable=False)
    vehicle_number = Column(String(20), unique=True, nullable=False)
    current_latitude = Column(Float, nullable=True)
    current_longitude = Column(Float, nullable=True)
    is_online = Column(Boolean, default=False)
    is_on_ride = Column(Boolean, default=False)
    is_banned = Column(Boolean, default=False)
    total_points = Column(Integer, default=0)
    total_rides_completed = Column(Integer, default=0)
    registered_at = Column(DateTime, default=datetime.utcnow)
    last_active = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    rides = relationship("Ride", back_populates="puller")
    points_history = relationship("PointsHistory", back_populates="puller")
    
    def __repr__(self):
        return f"<Puller(id={self.id}, name={self.name}, points={self.total_points})>"

class Location(Base):
    """Locations table - stores destination blocks with GPS coordinates"""
    __tablename__ = 'locations'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), unique=True, nullable=False)
    block_id = Column(String(20), unique=True, nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    is_active = Column(Boolean, default=True)
    
    # Relationships
    pickup_rides = relationship("Ride", foreign_keys="Ride.pickup_location_id", back_populates="pickup_location")
    dropoff_rides = relationship("Ride", foreign_keys="Ride.dropoff_location_id", back_populates="dropoff_location")
    
    def __repr__(self):
        return f"<Location(id={self.id}, name={self.name}, block={self.block_id})>"

class Ride(Base):
    """Rides table - stores all ride requests and their details"""
    __tablename__ = 'rides'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    puller_id = Column(Integer, ForeignKey('pullers.id'), nullable=True)
    pickup_location_id = Column(Integer, ForeignKey('locations.id'), nullable=False)
    dropoff_location_id = Column(Integer, ForeignKey('locations.id'), nullable=False)
    
    status = Column(Enum(RideStatus), default=RideStatus.PENDING, nullable=False)
    
    request_time = Column(DateTime, default=datetime.utcnow, nullable=False)
    acceptance_time = Column(DateTime, nullable=True)
    pickup_time = Column(DateTime, nullable=True)
    dropoff_time = Column(DateTime, nullable=True)
    completion_time = Column(DateTime, nullable=True)
    
    dropoff_latitude = Column(Float, nullable=True)
    dropoff_longitude = Column(Float, nullable=True)
    distance_from_block = Column(Float, nullable=True)  # in meters
    
    estimated_distance = Column(Float, nullable=True)  # in km
    ride_duration = Column(Integer, nullable=True)  # in seconds
    
    points_awarded = Column(Integer, default=0)
    point_status = Column(Enum(PointStatus), default=PointStatus.PENDING, nullable=False)
    
    # Relationships
    user = relationship("User", back_populates="rides")
    puller = relationship("Puller", back_populates="rides")
    pickup_location = relationship("Location", foreign_keys=[pickup_location_id])
    dropoff_location = relationship("Location", foreign_keys=[dropoff_location_id])
    
    def __repr__(self):
        return f"<Ride(id={self.id}, status={self.status.value}, points={self.points_awarded})>"

class PointsHistory(Base):
    """Points History table - tracks all point transactions"""
    __tablename__ = 'points_history'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    puller_id = Column(Integer, ForeignKey('pullers.id'), nullable=False)
    ride_id = Column(Integer, ForeignKey('rides.id'), nullable=True)
    
    points = Column(Integer, nullable=False)
    transaction_type = Column(String(20), nullable=False)  # EARNED, REDEEMED, ADJUSTED, EXPIRED
    description = Column(String(255), nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    expires_at = Column(DateTime, nullable=True)
    is_expired = Column(Boolean, default=False)
    
    # Relationships
    puller = relationship("Puller", back_populates="points_history")
    
    def __repr__(self):
        return f"<PointsHistory(id={self.id}, puller_id={self.puller_id}, points={self.points})>"

class Database:
    """Database manager class"""
    
    def __init__(self, db_url='sqlite:///aeras_system.db'):
        self.engine = create_engine(db_url, echo=False)
        self.SessionLocal = sessionmaker(bind=self.engine)
        
    def create_tables(self):
        """Create all tables"""
        Base.metadata.create_all(self.engine)
        print("✓ Database tables created successfully")
        
    def drop_tables(self):
        """Drop all tables"""
        Base.metadata.drop_all(self.engine)
        print("✓ Database tables dropped")
        
    def get_session(self):
        """Get a new database session"""
        return self.SessionLocal()
    
    def seed_locations(self):
        """Seed initial location data"""
        session = self.get_session()
        
        locations = [
            Location(name="CUET Campus", block_id="CUET_01", latitude=22.4633, longitude=91.9714),
            Location(name="Pahartoli", block_id="PAHAR_01", latitude=22.4725, longitude=91.9845),
            Location(name="Noapara", block_id="NOAP_01", latitude=22.4580, longitude=91.9920),
            Location(name="Raojan", block_id="RAOJ_01", latitude=22.4520, longitude=91.9650),
        ]
        
        for loc in locations:
            existing = session.query(Location).filter_by(block_id=loc.block_id).first()
            if not existing:
                session.add(loc)
        
        session.commit()
        session.close()
        print("✓ Location data seeded")

# Initialize database
db = Database()

if __name__ == "__main__":
    print("Initializing AERAS Database...")
    db.create_tables()
    db.seed_locations()
    print("\n✓ Database initialization complete!")
