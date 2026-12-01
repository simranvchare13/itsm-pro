from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, SubmitField, SelectField, TextAreaField
from wtforms.validators import DataRequired, Email, EqualTo, Length, ValidationError, Optional
from app.models import User

DEPARTMENTS = [
    ('Engineering', 'Engineering / R&D'),
    ('IT Support', 'IT & Infrastructure'),
    ('Human Resources', 'Human Resources (HR)'),
    ('Finance & Accounting', 'Finance & Accounting'),
    ('Sales & Business Development', 'Sales & Business Development'),
    ('Marketing', 'Marketing & Communications'),
    ('Operations & Supply', 'Operations & Logistics'),
    ('Customer Success', 'Customer Success & Support'),
    ('Legal & Compliance', 'Legal & Compliance')
]

CATEGORIES = [
    ('Hardware', '💻 Hardware (Laptop, Monitor, Peripherals, Printer)'),
    ('Software', '📦 Software (OS, License, Installation, Crashing)'),
    ('Network & Wi-Fi', '🌐 Network & Wi-Fi (VPN, Internet, LAN, Firewall)'),
    ('Access & Permissions', '🔑 Access & Accounts (SSO, Active Directory, Roles)'),
    ('Email & Workspace', '✉️ Email & Productivity (Google Workspace / M365)'),
    ('Security & Antivirus', '🛡️ Security & Antivirus (Threats, Spam, Suspicious)'),
    ('Other IT Request', '📋 Other IT Request')
]

PRIORITIES = [
    ('Low', '🟢 Low - Minor inconvenience, normal timeline'),
    ('Medium', '🔵 Medium - Impairs work, reasonable workaround exists'),
    ('High', '🟠 High - Significant impact on critical business tasks'),
    ('Urgent', '🔴 Urgent - Work completely halted, critical outage')
]

STATUSES = [
    ('Open', 'Open'),
    ('In Progress', 'In Progress'),
    ('Resolved', 'Resolved'),
    ('Closed', 'Closed')
]

class RegistrationForm(FlaskForm):
    employee_id = StringField('Employee ID', validators=[
        DataRequired(),
        Length(min=3, max=30, message='Employee ID must be between 3 and 30 characters.')
    ])
    full_name = StringField('Full Name', validators=[
        DataRequired(),
        Length(min=2, max=100)
    ])
    email = StringField('Work Email', validators=[
        DataRequired(),
        Email(message='Please enter a valid email address.')
    ])
    department = SelectField('Department', choices=DEPARTMENTS, validators=[DataRequired()])
    phone = StringField('Phone / Extension', validators=[Optional(), Length(max=20)])
    password = PasswordField('Password', validators=[
        DataRequired(),
        Length(min=6, message='Password must be at least 6 characters.')
    ])
    confirm_password = PasswordField('Confirm Password', validators=[
        DataRequired(),
        EqualTo('password', message='Passwords must match.')
    ])
    submit = SubmitField('Create Account')

    def validate_employee_id(self, field):
        user = User.query.filter_by(employee_id=field.data.strip().upper()).first()
        if user:
            raise ValidationError('This Employee ID is already registered in the system.')

    def validate_email(self, field):
        user = User.query.filter_by(email=field.data.strip().lower()).first()
        if user:
            raise ValidationError('This Email address is already registered.')


class LoginForm(FlaskForm):
    identifier = StringField('Email or Employee ID', validators=[
        DataRequired(message='Please provide your registered Email or Employee ID.')
    ])
    password = PasswordField('Password', validators=[
        DataRequired(message='Please enter your password.')
    ])
    remember_me = BooleanField('Remember me on this computer')
    submit = SubmitField('Sign In')


class ForgotPasswordRequestForm(FlaskForm):
    email = StringField('Registered Email Address', validators=[
        DataRequired(),
        Email(message='Please enter a valid email address.')
    ])
    submit = SubmitField('Send Password Reset Link')


class ResetPasswordForm(FlaskForm):
    password = PasswordField('New Password', validators=[
        DataRequired(),
        Length(min=6, message='Password must be at least 6 characters.')
    ])
    confirm_password = PasswordField('Confirm New Password', validators=[
        DataRequired(),
        EqualTo('password', message='Passwords must match.')
    ])
    submit = SubmitField('Reset Password')


class TicketForm(FlaskForm):
    title = StringField('Ticket Subject / Summary', validators=[
        DataRequired(message='Please provide a clear subject for this ticket.'),
        Length(min=5, max=150, message='Subject must be between 5 and 150 characters.')
    ])
    category = SelectField('Issue Category', choices=CATEGORIES, validators=[DataRequired()])
    priority = SelectField('Priority Level', choices=PRIORITIES, default='Medium', validators=[DataRequired()])
    description = TextAreaField('Detailed Description', validators=[
        DataRequired(message='Please describe the issue, symptoms, and steps to reproduce.'),
        Length(min=10, max=4000, message='Description must be at least 10 characters.')
    ])
    submit = SubmitField('Submit Support Ticket')


class AdminTicketUpdateForm(FlaskForm):
    status = SelectField('Ticket Status', choices=STATUSES, validators=[DataRequired()])
    priority = SelectField('Priority Level', choices=PRIORITIES, validators=[DataRequired()])
    assigned_to_id = SelectField('Assign To Engineer / Admin', coerce=int, validators=[Optional()])
    resolution_notes = TextAreaField('Resolution / Internal Status Notes', validators=[Optional(), Length(max=4000)])
    submit = SubmitField('Update Ticket')


class CommentForm(FlaskForm):
    content = TextAreaField('Add Response / Update', validators=[
        DataRequired(message='Comment cannot be empty.'),
        Length(min=2, max=2000)
    ])
    is_internal = BooleanField('Internal IT Team Note (hidden from employee)')
    submit = SubmitField('Post Update')


class UserEditForm(FlaskForm):
    full_name = StringField('Full Name', validators=[DataRequired(), Length(min=2, max=100)])
    department = SelectField('Department', choices=DEPARTMENTS, validators=[DataRequired()])
    phone = StringField('Phone Number', validators=[Optional(), Length(max=20)])
    role = SelectField('System Role', choices=[
        ('employee', 'Employee'),
        ('engineer', 'Support Engineer'),
        ('admin', 'System Administrator')
    ], validators=[DataRequired()])
    is_active = BooleanField('Active Account')
    submit = SubmitField('Save User Changes')
