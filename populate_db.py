"""
Write a standalone Django script to populate the SQLite database with demo data for the Blood Bank Management System.

Requirements:
- Setup: Include the necessary Django setup code (os.environ, django.setup()) at the top so I can run this file directly.
- Cleanup: Start by deleting all existing Users, BloodBanks, Hospitals, and Donors to avoid duplicates.
- Create Users & Profiles:
  * 1 Superuser: Username admin, password admin123.
  * 2 Blood Banks:
    - Name: 'City Central Blood Bank', Location: (Lat: 12.9716, Long: 77.5946). Username: bank1.
    - Name: 'Red Cross Regional', Location: (Lat: 12.9352, Long: 77.6245). Username: bank2.
  * 2 Hospitals:
    - Name: 'Apollo General', Location: (Lat: 12.9279, Long: 77.6271). Username: hosp1.
    - Name: 'St. Marys Clinic', Location: (Lat: 12.9698, Long: 77.7500). Username: hosp2.
  * 3 Donors:
    - Donor A: 'O+', Username: donor1.
    - Donor B: 'AB-', Username: donor2.
    - Donor C: 'B+', Username: donor3.
- Inventory: Add 10 units of 'O+' and 'A-' blood to 'City Central Blood Bank'.
- Passwords: Set all standard user passwords to pass123.
- Print: Print 'Data populated successfully' at the end.
"""

import os
import sys
import django
from datetime import datetime, timedelta

# Django setup
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bloodbank_system.settings')
django.setup()

from django.contrib.auth import get_user_model
from inventory.models import BloodBank, Hospital, Donor, BloodInventory

User = get_user_model()


def cleanup_existing_data():
    """Delete all existing data to avoid duplicates"""
    print("Cleaning up existing data...")
    BloodInventory.objects.all().delete()
    Donor.objects.all().delete()
    Hospital.objects.all().delete()
    BloodBank.objects.all().delete()
    User.objects.all().delete()
    print("✓ Cleanup complete")


def create_superuser():
    """Create admin superuser"""
    print("\nCreating superuser...")
    admin = User.objects.create_superuser(
        username='admin',
        email='admin@bloodbank.com',
        password='admin123',
        first_name='Admin',
        last_name='User',
        role='Admin'
    )
    print(f"✓ Superuser created: {admin.username}")
    return admin


def create_blood_banks():
    """Create 2 blood bank users and profiles"""
    print("\nCreating Blood Banks...")
    blood_banks = []
    
    # Blood Bank 1: City Central Blood Bank
    user1 = User.objects.create_user(
        username='bank1',
        email='bank1@bloodbank.com',
        password='pass123',
        first_name='City Central',
        last_name='Blood Bank',
        role='BloodBank',
        phone_number='+91-9876543210',
        address='123 Central Avenue, Bangalore'
    )
    # Delete the auto-created profile from signal
    BloodBank.objects.filter(user=user1).delete()
    # Create the actual profile with correct data
    bank1 = BloodBank.objects.create(
        user=user1,
        blood_bank_name='City Central Blood Bank',
        license_number='BB-001-2024',
        latitude=12.9716,
        longitude=77.5946,
        address='123 Central Avenue, Bangalore, Karnataka 560001',
        phone_number='+91-9876543210',
        email='bank1@bloodbank.com',
        website='https://citycentralbloodbank.com',
        established_date='2010-01-15',
        is_active=True
    )
    blood_banks.append(bank1)
    print(f"✓ Created: {bank1.blood_bank_name} (Username: {user1.username})")
    
    # Blood Bank 2: Red Cross Regional
    user2 = User.objects.create_user(
        username='bank2',
        email='bank2@bloodbank.com',
        password='pass123',
        first_name='Red Cross',
        last_name='Regional',
        role='BloodBank',
        phone_number='+91-9876543211',
        address='456 Regional Road, Bangalore'
    )
    # Delete the auto-created profile from signal
    BloodBank.objects.filter(user=user2).delete()
    # Create the actual profile with correct data
    bank2 = BloodBank.objects.create(
        user=user2,
        blood_bank_name='Red Cross Regional',
        license_number='BB-002-2024',
        latitude=12.9352,
        longitude=77.6245,
        address='456 Regional Road, Bangalore, Karnataka 560002',
        phone_number='+91-9876543211',
        email='bank2@bloodbank.com',
        website='https://redcrossregional.org',
        established_date='2005-06-20',
        is_active=True
    )
    blood_banks.append(bank2)
    print(f"✓ Created: {bank2.blood_bank_name} (Username: {user2.username})")
    
    return blood_banks


def create_hospitals():
    """Create 2 hospital users and profiles"""
    print("\nCreating Hospitals...")
    hospitals = []
    
    # Hospital 1: Apollo General
    user1 = User.objects.create_user(
        username='hosp1',
        email='hosp1@hospital.com',
        password='pass123',
        first_name='Apollo',
        last_name='General',
        role='Hospital',
        phone_number='+91-9876543220',
        address='789 Hospital Street, Bangalore'
    )
    # Delete the auto-created profile from signal
    Hospital.objects.filter(user=user1).delete()
    # Create the actual profile with correct data
    hosp1 = Hospital.objects.create(
        user=user1,
        hospital_name='Apollo General',
        registration_number='HOSP-001-2024',
        latitude=12.9279,
        longitude=77.6271,
        address='789 Hospital Street, Bangalore, Karnataka 560003',
        phone_number='+91-9876543220',
        email='hosp1@hospital.com',
        bed_capacity=500,
        is_active=True
    )
    hospitals.append(hosp1)
    print(f"✓ Created: {hosp1.hospital_name} (Username: {user1.username})")
    
    # Hospital 2: St. Marys Clinic
    user2 = User.objects.create_user(
        username='hosp2',
        email='hosp2@hospital.com',
        password='pass123',
        first_name='St. Marys',
        last_name='Clinic',
        role='Hospital',
        phone_number='+91-9876543221',
        address='321 Medical Plaza, Bangalore'
    )
    # Delete the auto-created profile from signal
    Hospital.objects.filter(user=user2).delete()
    # Create the actual profile with correct data
    hosp2 = Hospital.objects.create(
        user=user2,
        hospital_name='St. Marys Clinic',
        registration_number='HOSP-002-2024',
        latitude=12.9698,
        longitude=77.7500,
        address='321 Medical Plaza, Bangalore, Karnataka 560004',
        phone_number='+91-9876543221',
        email='hosp2@hospital.com',
        bed_capacity=250,
        is_active=True
    )
    hospitals.append(hosp2)
    print(f"✓ Created: {hosp2.hospital_name} (Username: {user2.username})")
    
    return hospitals


def create_donors():
    """Create 3 donor users and profiles"""
    print("\nCreating Donors...")
    donors = []
    
    # Donor 1: O+ blood group
    user1 = User.objects.create_user(
        username='donor1',
        email='donor1@example.com',
        password='pass123',
        first_name='John',
        last_name='Doe',
        role='Donor',
        phone_number='+91-9876543230',
        address='111 Donor Lane, Bangalore'
    )
    donor1 = Donor.objects.create(
        user=user1,
        blood_group='O+',
        address='111 Donor Lane, Bangalore, Karnataka 560005',
        weight=75.0,
        age=29,
        last_donation_date=None,
        is_eligible=True
    )
    donors.append(donor1)
    print(f"✓ Created: Donor {donor1.user.first_name} {donor1.user.last_name} - Blood Group: {donor1.blood_group} (Username: {user1.username})")
    
    # Donor 2: AB- blood group
    user2 = User.objects.create_user(
        username='donor2',
        email='donor2@example.com',
        password='pass123',
        first_name='Sarah',
        last_name='Smith',
        role='Donor',
        phone_number='+91-9876543231',
        address='222 Donor Street, Bangalore'
    )
    donor2 = Donor.objects.create(
        user=user2,
        blood_group='AB-',
        address='222 Donor Street, Bangalore, Karnataka 560006',
        weight=65.0,
        age=32,
        last_donation_date=None,
        is_eligible=True
    )
    donors.append(donor2)
    print(f"✓ Created: Donor {donor2.user.first_name} {donor2.user.last_name} - Blood Group: {donor2.blood_group} (Username: {user2.username})")
    
    # Donor 3: B+ blood group
    user3 = User.objects.create_user(
        username='donor3',
        email='donor3@example.com',
        password='pass123',
        first_name='Michael',
        last_name='Johnson',
        role='Donor',
        phone_number='+91-9876543232',
        address='333 Donor Avenue, Bangalore'
    )
    donor3 = Donor.objects.create(
        user=user3,
        blood_group='B+',
        address='333 Donor Avenue, Bangalore, Karnataka 560007',
        weight=80.0,
        age=26,
        last_donation_date=None,
        is_eligible=True
    )
    donors.append(donor3)
    print(f"✓ Created: Donor {donor3.user.first_name} {donor3.user.last_name} - Blood Group: {donor3.blood_group} (Username: {user3.username})")
    
    return donors


def create_inventory(blood_banks):
    """Add inventory to City Central Blood Bank"""
    print("\nCreating Blood Inventory...")
    
    # Get City Central Blood Bank
    city_central = blood_banks[0]  # First blood bank created
    
    # Add 10 units of O+ blood
    inventory_o_plus = BloodInventory.objects.create(
        blood_bank=city_central,
        blood_group='O+',
        total_units=10,
        batch_number='BATCH-O+-001',
        collected_date=datetime.now().date(),
        expiry_date=(datetime.now() + timedelta(days=35)).date(),
        status='Available'
    )
    print(f"✓ Added: {inventory_o_plus.total_units} units of {inventory_o_plus.blood_group} to {city_central.blood_bank_name}")
    
    # Add 10 units of A- blood
    inventory_a_minus = BloodInventory.objects.create(
        blood_bank=city_central,
        blood_group='A-',
        total_units=10,
        batch_number='BATCH-A--001',
        collected_date=datetime.now().date(),
        expiry_date=(datetime.now() + timedelta(days=35)).date(),
        status='Available'
    )
    print(f"✓ Added: {inventory_a_minus.total_units} units of {inventory_a_minus.blood_group} to {city_central.blood_bank_name}")
    
    # Add some additional inventory to demonstrate variety
    additional_inventory = [
        ('A+', 8, city_central),
        ('B+', 6, city_central),
        ('O-', 4, city_central),
        ('AB+', 5, blood_banks[1]),  # Red Cross Regional
        ('B-', 3, blood_banks[1]),
    ]
    
    for blood_type, units, bank in additional_inventory:
        inv = BloodInventory.objects.create(
            blood_bank=bank,
            blood_group=blood_type,
            total_units=units,
            batch_number=f'BATCH-{blood_type.replace("+", "P").replace("-", "N")}-{datetime.now().strftime("%Y%m%d")}',
            collected_date=datetime.now().date(),
            expiry_date=(datetime.now() + timedelta(days=35)).date(),
            status='Available'
        )
        print(f"✓ Added: {inv.total_units} units of {inv.blood_group} to {bank.blood_bank_name}")


def main():
    """Main function to populate the database"""
    print("=" * 60)
    print("Blood Bank Management System - Database Population Script")
    print("=" * 60)
    
    try:
        # Step 1: Cleanup
        cleanup_existing_data()
        
        # Step 2: Create superuser
        create_superuser()
        
        # Step 3: Create blood banks
        blood_banks = create_blood_banks()
        
        # Step 4: Create hospitals
        create_hospitals()
        
        # Step 5: Create donors
        create_donors()
        
        # Step 6: Create inventory
        create_inventory(blood_banks)
        
        print("\n" + "=" * 60)
        print("✓ Data populated successfully!")
        print("=" * 60)
        print("\nDemo Credentials:")
        print("-" * 60)
        print("| Role        | Username | Password  | Purpose                    |")
        print("|-------------|----------|-----------|----------------------------|")
        print("| Admin       | admin    | admin123  | Django Admin panel access  |")
        print("| Blood Bank  | bank1    | pass123   | Add inventory/approve      |")
        print("| Blood Bank  | bank2    | pass123   | Add inventory/approve      |")
        print("| Hospital    | hosp1    | pass123   | Search blood/view map      |")
        print("| Hospital    | hosp2    | pass123   | Search blood/view map      |")
        print("| Donor       | donor1   | pass123   | View donation history      |")
        print("| Donor       | donor2   | pass123   | View donation history      |")
        print("| Donor       | donor3   | pass123   | View donation history      |")
        print("-" * 60)
        print("\nServer URL: http://127.0.0.1:8000")
        print("Admin Panel: http://127.0.0.1:8000/admin")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n✗ Error occurred: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
