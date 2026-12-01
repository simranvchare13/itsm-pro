from datetime import datetime, timezone
import random
import string
from flask import current_app
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from itsdangerous import URLSafeTimedSerializer, SignatureExpired, BadSignature
from app import db, login_manager

class User(UserMixin, db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.String(30), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    full_name = db.Column(db.String(100), nullable=False)
    department = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), nullable=True)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), default='employee', nullable=False) # 'employee', 'admin', 'engineer'
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    tickets_created = db.relationship('Ticket', foreign_keys='Ticket.created_by_id', backref='creator', lazy='dynamic', cascade='all, delete-orphan')
    tickets_assigned = db.relationship('Ticket', foreign_keys='Ticket.assigned_to_id', backref='assignee', lazy='dynamic')
    comments = db.relationship('TicketComment', backref='author', lazy='dynamic')
    timeline_actions = db.relationship('TicketTimeline', backref='actor', lazy='dynamic')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def is_admin(self):
        return self.role == 'admin'

    def is_engineer(self):
        return self.role in ('engineer', 'admin')

    def generate_reset_token(self):
        s = URLSafeTimedSerializer(current_app.config['SECRET_KEY'])
        return s.dumps({'user_id': self.id}, salt='password-reset-salt')

    @staticmethod
    def verify_reset_token(token, expires_sec=3600):
        s = URLSafeTimedSerializer(current_app.config['SECRET_KEY'])
        try:
            data = s.loads(token, salt='password-reset-salt', max_age=expires_sec)
            user_id = data.get('user_id')
        except (SignatureExpired, BadSignature):
            return None
        return db.session.get(User, user_id)

    def __repr__(self):
        return f'<User {self.employee_id} - {self.email} ({self.role})>'


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


class Ticket(db.Model):
    __tablename__ = 'tickets'

    id = db.Column(db.Integer, primary_key=True)
    ticket_number = db.Column(db.String(30), unique=True, nullable=False, index=True)
    title = db.Column(db.String(150), nullable=False)
    category = db.Column(db.String(50), nullable=False) # Hardware, Software, Network, Access & Account, Email/Communication, Other
    priority = db.Column(db.String(20), default='Medium', nullable=False) # Low, Medium, High, Urgent
    status = db.Column(db.String(20), default='Open', nullable=False) # Open, In Progress, Resolved, Closed
    description = db.Column(db.Text, nullable=False)
    resolution_notes = db.Column(db.Text, nullable=True)

    created_by_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    assigned_to_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)

    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    resolved_at = db.Column(db.DateTime, nullable=True)
    closed_at = db.Column(db.DateTime, nullable=True)

    # Relationships
    comments = db.relationship('TicketComment', backref='ticket', cascade='all, delete-orphan', order_by='TicketComment.created_at.asc()')
    timeline = db.relationship('TicketTimeline', backref='ticket', cascade='all, delete-orphan', order_by='TicketTimeline.created_at.asc()')

    @property
    def is_assigned(self):
        return self.assigned_to_id is not None

    def can_be_deleted_by(self, user):
        """
        Business Rule:
        Employees can delete tickets ONLY when the status is Open AND unassigned.
        Once a ticket is assigned, employees cannot delete it.
        Administrators have full administrative authority.
        """
        if not user or not user.is_authenticated:
            return False
        if user.is_admin():
            return True
        if self.created_by_id == user.id:
            return self.status == 'Open' and self.assigned_to_id is None
        return False

    @staticmethod
    def generate_ticket_number():
        """Generates a human-friendly unique ticket number, e.g. ITSM-20261114-8492"""
        date_str = datetime.now(timezone.utc).strftime("%Y%m%d")
        rand_str = ''.join(random.choices(string.digits, k=4))
        candidate = f"ITSM-{date_str}-{rand_str}"
        while Ticket.query.filter_by(ticket_number=candidate).first() is not None:
            rand_str = ''.join(random.choices(string.digits, k=4))
            candidate = f"ITSM-{date_str}-{rand_str}"
        return candidate

    @property
    def priority_color(self):
        return {
            'Low': 'bg-slate-100 text-slate-700 border-slate-300 dark:bg-slate-800 dark:text-slate-300',
            'Medium': 'bg-blue-50 text-blue-700 border-blue-200 dark:bg-blue-950/50 dark:text-blue-300 dark:border-blue-800',
            'High': 'bg-amber-50 text-amber-700 border-amber-200 dark:bg-amber-950/50 dark:text-amber-300 dark:border-amber-800',
            'Urgent': 'bg-rose-50 text-rose-700 border-rose-200 dark:bg-rose-950/50 dark:text-rose-300 dark:border-rose-800'
        }.get(self.priority, 'bg-gray-100 text-gray-700')

    @property
    def status_color(self):
        return {
            'Open': 'bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-950/50 dark:text-emerald-300 dark:border-emerald-800',
            'In Progress': 'bg-indigo-50 text-indigo-700 border-indigo-200 dark:bg-indigo-950/50 dark:text-indigo-300 dark:border-indigo-800',
            'Resolved': 'bg-purple-50 text-purple-700 border-purple-200 dark:bg-purple-950/50 dark:text-purple-300 dark:border-purple-800',
            'Closed': 'bg-slate-100 text-slate-600 border-slate-200 dark:bg-slate-800 dark:text-slate-400 dark:border-slate-700'
        }.get(self.status, 'bg-gray-100 text-gray-700')

    def __repr__(self):
        return f'<Ticket {self.ticket_number} - {self.title}>'


class TicketComment(db.Model):
    __tablename__ = 'ticket_comments'

    id = db.Column(db.Integer, primary_key=True)
    ticket_id = db.Column(db.Integer, db.ForeignKey('tickets.id', ondelete='CASCADE'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    content = db.Column(db.Text, nullable=False)
    is_internal = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def __repr__(self):
        return f'<TicketComment {self.id} for Ticket {self.ticket_id}>'


class TicketTimeline(db.Model):
    __tablename__ = 'ticket_timelines'

    id = db.Column(db.Integer, primary_key=True)
    ticket_id = db.Column(db.Integer, db.ForeignKey('tickets.id', ondelete='CASCADE'), nullable=False)
    actor_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    action = db.Column(db.String(100), nullable=False) # e.g. "Ticket Created", "Assigned", "Status Updated", "Note Added"
    details = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def __repr__(self):
        return f'<TicketTimeline {self.action} on Ticket {self.ticket_id}>'
