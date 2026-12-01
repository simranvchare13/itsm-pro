from datetime import datetime, timezone, timedelta
from app import create_app, db
from app.models import User, Ticket, TicketComment, TicketTimeline

app = create_app()

def seed_database():
    with app.app_context():
        # Drop and create all tables
        db.drop_all()
        db.create_all()

        print("Creating users...")

        # 1. Administrator
        admin = User(
            employee_id="EMP-ADMIN01",
            email="admin@itsmpro.local",
            full_name="Alex Rivera",
            department="IT Support",
            phone="+1 (555) 010-8800",
            role="admin"
        )
        admin.set_password("Admin@123")

        # 2. Support Engineer 1
        eng1 = User(
            employee_id="EMP-ENG01",
            email="engineer@itsmpro.local",
            full_name="David Kim",
            department="IT Support",
            phone="+1 (555) 010-8811",
            role="engineer"
        )
        eng1.set_password("Eng@123")

        # 3. Support Engineer 2
        eng2 = User(
            employee_id="EMP-ENG02",
            email="priya@itsmpro.local",
            full_name="Priya Patel",
            department="IT Support",
            phone="+1 (555) 010-8822",
            role="engineer"
        )
        eng2.set_password("Eng@123")

        # 4. Standard Employee 1
        emp1 = User(
            employee_id="EMP-1001",
            email="employee@itsmpro.local",
            full_name="Sarah Connor",
            department="Engineering",
            phone="+1 (555) 019-3344",
            role="employee"
        )
        emp1.set_password("Emp@123")

        # 5. Standard Employee 2
        emp2 = User(
            employee_id="EMP-1002",
            email="michael@itsmpro.local",
            full_name="Michael Scott",
            department="Operations & Supply",
            phone="+1 (555) 019-7788",
            role="employee"
        )
        emp2.set_password("Emp@123")

        db.session.add_all([admin, eng1, eng2, emp1, emp2])
        db.session.commit()

        print("Seeding sample tickets...")

        now = datetime.now(timezone.utc)

        # Ticket 1: Open & Unassigned (Sarah Connor) -> CAN be deleted by Sarah Connor!
        t1 = Ticket(
            ticket_number="ITSM-20261114-1001",
            title="External 4K Monitor flickering via Thunderbolt Dock",
            category="Hardware",
            priority="Medium",
            status="Open",
            description="My external Dell 4K display begins flickering black intermittently every 2-3 minutes when plugged into the CalDigit dock. I have swapped HDMI and DisplayPort cables with no change.",
            created_by_id=emp1.id,
            assigned_to_id=None,
            created_at=now - timedelta(hours=3),
            updated_at=now - timedelta(hours=3)
        )
        db.session.add(t1)
        db.session.flush()

        db.session.add(TicketTimeline(
            ticket_id=t1.id,
            actor_id=emp1.id,
            action="Ticket Created",
            details="Ticket submitted by employee with priority 'Medium' under Hardware.",
            created_at=now - timedelta(hours=3)
        ))

        # Ticket 2: Open & Assigned (Sarah Connor) -> CANNOT be deleted by employee because it is assigned!
        t2 = Ticket(
            ticket_number="ITSM-20261114-1002",
            title="Requesting Docker Desktop license for containerized microservices development",
            category="Software",
            priority="High",
            status="Open",
            description="Our sprint requires running local Kubernetes and Docker containers for testing auth microservices. Requesting commercial enterprise Docker Desktop seat approval.",
            created_by_id=emp1.id,
            assigned_to_id=eng1.id,
            created_at=now - timedelta(days=1),
            updated_at=now - timedelta(hours=18)
        )
        db.session.add(t2)
        db.session.flush()

        db.session.add_all([
            TicketTimeline(
                ticket_id=t2.id,
                actor_id=emp1.id,
                action="Ticket Created",
                details="Ticket submitted with priority 'High'.",
                created_at=now - timedelta(days=1)
            ),
            TicketTimeline(
                ticket_id=t2.id,
                actor_id=admin.id,
                action="Ticket Updated",
                details="Assigned to David Kim (Engineer)",
                created_at=now - timedelta(hours=18)
            ),
            TicketComment(
                ticket_id=t2.id,
                user_id=eng1.id,
                content="Hi Sarah, I verified your manager's approval. Procuring the license key now.",
                is_internal=False,
                created_at=now - timedelta(hours=17)
            )
        ])

        # Ticket 3: In Progress (Sarah Connor -> Priya Patel)
        t3 = Ticket(
            ticket_number="ITSM-20261114-1003",
            title="Frequent VPN Disconnections on GlobalProtect when switching gateways",
            category="Network & Wi-Fi",
            priority="Urgent",
            status="In Progress",
            description="GlobalProtect VPN disconnects every 10 minutes when connected from home broadband, triggering security timeouts on staging servers.",
            created_by_id=emp1.id,
            assigned_to_id=eng2.id,
            created_at=now - timedelta(days=2),
            updated_at=now - timedelta(hours=5)
        )
        db.session.add(t3)
        db.session.flush()

        db.session.add_all([
            TicketTimeline(
                ticket_id=t3.id,
                actor_id=emp1.id,
                action="Ticket Created",
                details="Ticket submitted with priority 'Urgent'.",
                created_at=now - timedelta(days=2)
            ),
            TicketTimeline(
                ticket_id=t3.id,
                actor_id=admin.id,
                action="Ticket Updated",
                details="Assigned to Priya Patel (Engineer)",
                created_at=now - timedelta(days=1, hours=20)
            ),
            TicketTimeline(
                ticket_id=t3.id,
                actor_id=eng2.id,
                action="Ticket Updated",
                details="Status changed from 'Open' to 'In Progress'",
                created_at=now - timedelta(hours=5)
            ),
            TicketComment(
                ticket_id=t3.id,
                user_id=eng2.id,
                content="Identified MTU packet size mismatch on the home router path. Reconfiguring tunnel MTU to 1350 bytes.",
                is_internal=False,
                created_at=now - timedelta(hours=4)
            ),
            TicketComment(
                ticket_id=t3.id,
                user_id=eng2.id,
                content="Internal Note: Also checking firewall session limits on Gateway US-East.",
                is_internal=True,
                created_at=now - timedelta(hours=4)
            )
        ])

        # Ticket 4: Resolved (Michael Scott -> Alex Rivera)
        t4 = Ticket(
            ticket_number="ITSM-20261114-1004",
            title="Password reset & MFA hardware token resynchronization",
            category="Access & Permissions",
            priority="Medium",
            status="Resolved",
            description="My YubiKey MFA token went out of sync after 3 failed PIN attempts during travel.",
            resolution_notes="Reset user MFA hardware key counter in Okta Directory and performed test verification login over phone. Everything is working normally.",
            created_by_id=emp2.id,
            assigned_to_id=admin.id,
            created_at=now - timedelta(days=3),
            updated_at=now - timedelta(hours=10),
            resolved_at=now - timedelta(hours=10)
        )
        db.session.add(t4)
        db.session.flush()

        db.session.add_all([
            TicketTimeline(
                ticket_id=t4.id,
                actor_id=emp2.id,
                action="Ticket Created",
                details="Ticket submitted by employee.",
                created_at=now - timedelta(days=3)
            ),
            TicketTimeline(
                ticket_id=t4.id,
                actor_id=admin.id,
                action="Ticket Updated",
                details="Assigned to Alex Rivera (Admin); Status changed to 'In Progress'",
                created_at=now - timedelta(days=2)
            ),
            TicketTimeline(
                ticket_id=t4.id,
                actor_id=admin.id,
                action="Ticket Updated",
                details="Status changed from 'In Progress' to 'Resolved'; Resolution notes updated",
                created_at=now - timedelta(hours=10)
            )
        ])

        # Ticket 5: Closed (Michael Scott -> David Kim)
        t5 = Ticket(
            ticket_number="ITSM-20261114-1005",
            title="New Ergonomic Mechanical Keyboard & Trackpad Request",
            category="Hardware",
            priority="Low",
            status="Closed",
            description="Requesting Logitech MX Mechanical Wireless keyboard and ergonomic trackball mouse for workplace ergonomic setup.",
            resolution_notes="Hardware kit dispatched via internal mail tracking #IT-99214. Delivered and verified with employee.",
            created_by_id=emp2.id,
            assigned_to_id=eng1.id,
            created_at=now - timedelta(days=7),
            updated_at=now - timedelta(days=4),
            resolved_at=now - timedelta(days=4),
            closed_at=now - timedelta(days=3)
        )
        db.session.add(t5)
        db.session.flush()

        db.session.add(TicketTimeline(
            ticket_id=t5.id,
            actor_id=admin.id,
            action="Ticket Updated",
            details="Status changed to 'Closed'",
            created_at=now - timedelta(days=3)
        ))

        db.session.commit()
        print("Database successfully seeded with realistic sample data!")

if __name__ == '__main__':
    seed_database()
