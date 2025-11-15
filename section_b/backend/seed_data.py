"""
Seed Script - Add sample data for testing
Creates sample users and pullers in the database
"""

import sys
sys.path.append('..')

from models.database import db, User, Puller, Location
from datetime import datetime

def seed_database():
    """Seed the database with sample data"""
    
    print("Seeding AERAS Database with sample data...")
    
    session = db.get_session()
    
    # Seed Users (Elderly/Special Needs Individuals)
    users = [
        User(name="Abdul Rahman", age=68, privilege_laser_id="LASER_001", phone="01711111111"),
        User(name="Fatema Begum", age=72, privilege_laser_id="LASER_002", phone="01722222222"),
        User(name="Karim Ahmed", age=65, privilege_laser_id="LASER_003", phone="01733333333"),
        User(name="Hasina Khatun", age=70, privilege_laser_id="LASER_004", phone="01744444444"),
        User(name="Rahim Mia", age=63, privilege_laser_id="LASER_005", phone="01755555555"),
        User(name="Ayesha Siddiqua", age=75, privilege_laser_id="LASER_006", phone="01766666666"),
    ]
    
    for user in users:
        existing = session.query(User).filter_by(phone=user.phone).first()
        if not existing:
            session.add(user)
            print(f"✓ Added user: {user.name}")
    
    # Seed Pullers (Rickshaw Drivers)
    pullers = [
        Puller(
            name="Mohammad Ali",
            phone="01811111111",
            vehicle_number="CTG-R-1001",
            current_latitude=22.4640,
            current_longitude=91.9720,
            is_online=True
        ),
        Puller(
            name="Rafiqul Islam",
            phone="01822222222",
            vehicle_number="CTG-R-1002",
            current_latitude=22.4620,
            current_longitude=91.9700,
            is_online=True
        ),
        Puller(
            name="Jahangir Alam",
            phone="01833333333",
            vehicle_number="CTG-R-1003",
            current_latitude=22.4680,
            current_longitude=91.9750,
            is_online=True
        ),
        Puller(
            name="Shahin Mia",
            phone="01844444444",
            vehicle_number="CTG-R-1004",
            current_latitude=22.4700,
            current_longitude=91.9800,
            is_online=True
        ),
        Puller(
            name="Babul Hossain",
            phone="01855555555",
            vehicle_number="CTG-R-1005",
            current_latitude=22.4600,
            current_longitude=91.9680,
            is_online=True
        ),
        Puller(
            name="Sumon Ahmed",
            phone="01866666666",
            vehicle_number="CTG-R-1006",
            current_latitude=22.4720,
            current_longitude=91.9830,
            is_online=False
        ),
        Puller(
            name="Kamal Uddin",
            phone="01877777777",
            vehicle_number="CTG-R-1007",
            current_latitude=22.4550,
            current_longitude=91.9670,
            is_online=False
        ),
        Puller(
            name="Habib Rahman",
            phone="01888888888",
            vehicle_number="CTG-R-1008",
            current_latitude=22.4730,
            current_longitude=91.9860,
            is_online=True
        ),
    ]
    
    for puller in pullers:
        existing = session.query(Puller).filter_by(phone=puller.phone).first()
        if not existing:
            session.add(puller)
            print(f"✓ Added puller: {puller.name} ({puller.vehicle_number})")
    
    session.commit()
    session.close()
    
    print("\n✓ Database seeding completed successfully!")
    print(f"  - {len(users)} users added")
    print(f"  - {len(pullers)} pullers added")
    print(f"  - 4 locations already seeded")

if __name__ == "__main__":
    # Initialize database if needed
    db.create_tables()
    db.seed_locations()
    
    # Seed sample data
    seed_database()
    
    print("\n" + "="*60)
    print("Database is ready for testing!")
    print("="*60)
    print("\nYou can now:")
    print("1. Start the backend server: python app.py")
    print("2. Run the IoT simulator: python ../iot_simulator/simulator.py")
    print("3. Access admin dashboard: http://localhost:5000/admin")
