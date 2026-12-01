import os
import sys
import unittest

# Ensure project root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import create_app, db
from app.models import User, Ticket, TicketComment, TicketTimeline
from config import Config

class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    WTF_CSRF_ENABLED = False
    SERVER_NAME = 'localhost'

class ITSMProTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app(TestConfig)
        self.client = self.app.test_client()
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()

        # Create Admin
        self.admin = User(
            employee_id="ADM-001",
            email="admin@test.com",
            full_name="Admin User",
            department="IT Support",
            role="admin"
        )
        self.admin.set_password("AdminPass123")

        # Create Engineer
        self.engineer = User(
            employee_id="ENG-001",
            email="engineer@test.com",
            full_name="Support Engineer",
            department="IT Support",
            role="engineer"
        )
        self.engineer.set_password("EngPass123")

        # Create Employee 1
        self.emp1 = User(
            employee_id="EMP-001",
            email="alice@test.com",
            full_name="Alice Smith",
            department="Engineering",
            role="employee"
        )
        self.emp1.set_password("AlicePass123")

        # Create Employee 2
        self.emp2 = User(
            employee_id="EMP-002",
            email="bob@test.com",
            full_name="Bob Jones",
            department="Finance",
            role="employee"
        )
        self.emp2.set_password("BobPass123")

        db.session.add_all([self.admin, self.engineer, self.emp1, self.emp2])
        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def login(self, identifier, password):
        return self.client.post('/auth/login', data={
            'identifier': identifier,
            'password': password
        }, follow_redirects=True)

    def logout(self):
        return self.client.get('/auth/logout', follow_redirects=True)

    def test_password_encryption(self):
        """Test Werkzeug password encryption and verification."""
        self.assertTrue(self.emp1.check_password("AlicePass123"))
        self.assertFalse(self.emp1.check_password("WrongPassword"))
        self.assertNotEqual(self.emp1.password_hash, "AlicePass123")

    def test_user_registration_unique_rules(self):
        """Business Rule: Every Employee ID and Email must be unique."""
        # Test registering duplicate Employee ID
        response = self.client.post('/auth/register', data={
            'employee_id': 'EMP-001', # Already exists
            'full_name': 'Duplicate User',
            'email': 'unique@test.com',
            'department': 'Marketing',
            'password': 'Password123',
            'confirm_password': 'Password123'
        })
        self.assertIn(b'Employee ID is already registered', response.data)

        # Test registering duplicate Email
        response2 = self.client.post('/auth/register', data={
            'employee_id': 'EMP-NEW',
            'full_name': 'Duplicate Email User',
            'email': 'alice@test.com', # Already exists
            'department': 'Marketing',
            'password': 'Password123',
            'confirm_password': 'Password123'
        })
        self.assertIn(b'Email address is already registered', response2.data)

        # Test valid registration
        response3 = self.client.post('/auth/register', data={
            'employee_id': 'EMP-003',
            'full_name': 'Charlie Brown',
            'email': 'charlie@test.com',
            'department': 'Human Resources',
            'password': 'CharliePass123',
            'confirm_password': 'CharliePass123'
        }, follow_redirects=True)
        self.assertIn(b'Registration successful', response3.data)
        user = User.query.filter_by(employee_id='EMP-003').first()
        self.assertIsNotNone(user)

    def test_login_by_email_and_employee_id(self):
        """Users can log in by either Email or Employee ID."""
        # Login by email
        resp1 = self.login('alice@test.com', 'AlicePass123')
        self.assertIn(b'Welcome back, Alice Smith', resp1.data)
        self.logout()

        # Login by Employee ID
        resp2 = self.login('EMP-001', 'AlicePass123')
        self.assertIn(b'Welcome back, Alice Smith', resp2.data)

    def test_raise_ticket_auto_generation(self):
        """Ticket numbers are generated automatically and status defaults to Open."""
        self.login('EMP-001', 'AlicePass123')
        response = self.client.post('/employee/tickets/new', data={
            'title': 'VPN connection failure when traveling',
            'category': 'Network & Wi-Fi',
            'priority': 'High',
            'description': 'Cannot connect to company VPN from hotel Wi-Fi.'
        }, follow_redirects=True)

        self.assertIn(b'has been successfully raised', response.data)
        ticket = Ticket.query.filter_by(title='VPN connection failure when traveling').first()
        self.assertIsNotNone(ticket)
        self.assertTrue(ticket.ticket_number.startswith('ITSM-'))
        self.assertEqual(ticket.status, 'Open')
        self.assertIsNone(ticket.assigned_to_id)

    def test_ticket_deletion_business_rules(self):
        """
        Business Rules for deletion:
        - Employees can delete tickets only when the status is Open.
        - Once a ticket is assigned, employees cannot delete it.
        """
        # Create ticket for Alice (Open, Unassigned)
        t_unassigned = Ticket(
            ticket_number="ITSM-TEST-001",
            title="Laptop keyboard key sticking",
            category="Hardware",
            priority="Low",
            status="Open",
            description="Spacebar sticks sometimes.",
            created_by_id=self.emp1.id,
            assigned_to_id=None
        )
        db.session.add(t_unassigned)

        # Create ticket for Alice (Open, but ASSIGNED to engineer)
        t_assigned = Ticket(
            ticket_number="ITSM-TEST-002",
            title="Software install request",
            category="Software",
            priority="Medium",
            status="Open",
            description="Need VS Code installed.",
            created_by_id=self.emp1.id,
            assigned_to_id=self.engineer.id
        )
        db.session.add(t_assigned)

        # Create ticket for Alice (In Progress)
        t_inprogress = Ticket(
            ticket_number="ITSM-TEST-003",
            title="Server access required",
            category="Access & Permissions",
            priority="Urgent",
            status="In Progress",
            description="Need SSH access.",
            created_by_id=self.emp1.id,
            assigned_to_id=self.engineer.id
        )
        db.session.add(t_inprogress)
        db.session.commit()

        # Case 1: Alice deletes Open Unassigned Ticket -> Should Succeed
        self.assertTrue(t_unassigned.can_be_deleted_by(self.emp1))
        self.login('EMP-001', 'AlicePass123')
        del_resp = self.client.post('/employee/tickets/ITSM-TEST-001/delete', follow_redirects=True)
        self.assertIn(b'successfully deleted', del_resp.data)
        self.assertIsNone(Ticket.query.filter_by(ticket_number="ITSM-TEST-001").first())

        # Case 2: Alice attempts to delete Assigned Ticket -> Should be Blocked!
        self.assertFalse(t_assigned.can_be_deleted_by(self.emp1))
        del_resp2 = self.client.post('/employee/tickets/ITSM-TEST-002/delete', follow_redirects=True)
        self.assertIn(b'already been assigned', del_resp2.data)
        self.assertIsNotNone(Ticket.query.filter_by(ticket_number="ITSM-TEST-002").first())

        # Case 3: Alice attempts to delete In Progress Ticket -> Should be Blocked!
        self.assertFalse(t_inprogress.can_be_deleted_by(self.emp1))
        del_resp3 = self.client.post('/employee/tickets/ITSM-TEST-003/delete', follow_redirects=True)
        self.assertIn(b'tickets can be deleted', del_resp3.data)
        self.assertIsNotNone(Ticket.query.filter_by(ticket_number="ITSM-TEST-003").first())

        # Case 4: Bob attempts to delete Alice's ticket -> Should be Forbidden!
        self.logout()
        self.login('EMP-002', 'BobPass123')
        del_resp4 = self.client.post('/employee/tickets/ITSM-TEST-002/delete', follow_redirects=True)
        self.assertIn(b'permission', del_resp4.data)

    def test_admin_ticket_assignment_and_status_update(self):
        """Admin can assign tickets, update status, and add resolution notes."""
        ticket = Ticket(
            ticket_number="ITSM-TEST-010",
            title="Broken Ethernet port at desk 4A",
            category="Network & Wi-Fi",
            priority="Medium",
            status="Open",
            description="Ethernet jack is loose and disconnects constantly.",
            created_by_id=self.emp1.id
        )
        db.session.add(ticket)
        db.session.commit()

        # Admin logs in
        self.login('ADM-001', 'AdminPass123')

        # Admin updates ticket: assigns to engineer, changes status to In Progress
        resp = self.client.post('/admin/tickets/ITSM-TEST-010/update', data={
            'status': 'In Progress',
            'priority': 'High',
            'assigned_to_id': self.engineer.id,
            'resolution_notes': 'Sent technician to replace wall jack.'
        }, follow_redirects=True)

        self.assertIn(b'updated successfully', resp.data)
        updated_ticket = Ticket.query.filter_by(ticket_number="ITSM-TEST-010").first()
        self.assertEqual(updated_ticket.status, 'In Progress')
        self.assertEqual(updated_ticket.priority, 'High')
        self.assertEqual(updated_ticket.assigned_to_id, self.engineer.id)
        self.assertIn('Sent technician', updated_ticket.resolution_notes)

        # Admin resolves ticket
        resp2 = self.client.post('/admin/tickets/ITSM-TEST-010/update', data={
            'status': 'Resolved',
            'priority': 'High',
            'assigned_to_id': self.engineer.id,
            'resolution_notes': 'Replaced RJ-45 keystone jack. Verified 1Gbps link.'
        }, follow_redirects=True)
        self.assertIn(b'updated successfully', resp2.data)
        updated_ticket = Ticket.query.filter_by(ticket_number="ITSM-TEST-010").first()
        self.assertEqual(updated_ticket.status, 'Resolved')
        self.assertIsNotNone(updated_ticket.resolved_at)

    def test_admin_user_management(self):
        """Admin can change user roles and deactivate/activate accounts."""
        self.login('ADM-001', 'AdminPass123')

        # Promote emp2 (Bob) to engineer
        resp = self.client.post(f'/admin/users/{self.emp2.id}/change-role', data={
            'role': 'engineer'
        }, follow_redirects=True)
        self.assertIn(b'Updated role for Bob Jones to Engineer', resp.data)
        self.assertEqual(User.query.get(self.emp2.id).role, 'engineer')

        # Deactivate emp2
        resp2 = self.client.post(f'/admin/users/{self.emp2.id}/toggle-status', follow_redirects=True)
        self.assertIn(b'deactivated', resp2.data)
        self.assertFalse(User.query.get(self.emp2.id).is_active)

        # Deactivated user cannot log in
        self.logout()
        resp3 = self.login('EMP-002', 'BobPass123')
        self.assertIn(b'account has been deactivated', resp3.data)

    def test_password_reset_token(self):
        """Test token generation and verification for password recovery."""
        token = self.emp1.generate_reset_token()
        self.assertIsNotNone(token)

        verified_user = User.verify_reset_token(token)
        self.assertIsNotNone(verified_user)
        self.assertEqual(verified_user.id, self.emp1.id)

        # Test invalid token
        self.assertIsNone(User.verify_reset_token("invalid-garbage-token"))

if __name__ == '__main__':
    unittest.main()
