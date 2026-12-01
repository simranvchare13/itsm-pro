from datetime import datetime, timezone
from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from sqlalchemy import func
from app import db
from app.models import Ticket, TicketComment, TicketTimeline, User
from app.forms import AdminTicketUpdateForm, CommentForm, UserEditForm
from app.routes import admin_required

admin_bp = Blueprint('admin', __name__)

@admin_bp.before_request
@login_required
@admin_required
def check_admin():
    pass # Managed by decorators

@admin_bp.route('/dashboard')
def dashboard():
    total_tickets = Ticket.query.count()
    open_tickets = Ticket.query.filter_by(status='Open').count()
    in_progress = Ticket.query.filter_by(status='In Progress').count()
    resolved = Ticket.query.filter_by(status='Resolved').count()
    closed = Ticket.query.filter_by(status='Closed').count()
    unassigned = Ticket.query.filter(Ticket.assigned_to_id.is_(None), Ticket.status != 'Closed').count()

    total_users = User.query.count()
    total_employees = User.query.filter_by(role='employee').count()
    total_engineers = User.query.filter(User.role.in_(['engineer', 'admin'])).count()

    # Priority distribution
    priority_stats = {
        'Urgent': Ticket.query.filter_by(priority='Urgent').count(),
        'High': Ticket.query.filter_by(priority='High').count(),
        'Medium': Ticket.query.filter_by(priority='Medium').count(),
        'Low': Ticket.query.filter_by(priority='Low').count()
    }

    # Category distribution
    categories = db.session.query(Ticket.category, func.count(Ticket.id)).group_by(Ticket.category).all()

    # Recent tickets
    recent_tickets = Ticket.query.order_by(Ticket.created_at.desc()).limit(7).all()

    # Recent activity timeline
    recent_timeline = TicketTimeline.query.order_by(TicketTimeline.created_at.desc()).limit(8).all()

    return render_template(
        'admin/dashboard.html',
        total_tickets=total_tickets,
        open_tickets=open_tickets,
        in_progress=in_progress,
        resolved=resolved,
        closed=closed,
        unassigned=unassigned,
        total_users=total_users,
        total_employees=total_employees,
        total_engineers=total_engineers,
        priority_stats=priority_stats,
        categories=categories,
        recent_tickets=recent_tickets,
        recent_timeline=recent_timeline
    )


@admin_bp.route('/tickets')
def all_tickets():
    status_filter = request.args.get('status', 'all')
    priority_filter = request.args.get('priority', 'all')
    category_filter = request.args.get('category', 'all')
    assigned_filter = request.args.get('assigned', 'all')
    search_query = request.args.get('q', '').strip()
    page = request.args.get('page', 1, type=int)

    query = Ticket.query

    if status_filter != 'all':
        query = query.filter(Ticket.status == status_filter)
    if priority_filter != 'all':
        query = query.filter(Ticket.priority == priority_filter)
    if category_filter != 'all':
        query = query.filter(Ticket.category == category_filter)
    if assigned_filter == 'unassigned':
        query = query.filter(Ticket.assigned_to_id.is_(None))
    elif assigned_filter != 'all' and assigned_filter.isdigit():
        query = query.filter(Ticket.assigned_to_id == int(assigned_filter))

    if search_query:
        search = f"%{search_query}%"
        query = query.join(Ticket.creator).filter(
            (Ticket.ticket_number.ilike(search)) |
            (Ticket.title.ilike(search)) |
            (Ticket.description.ilike(search)) |
            (User.full_name.ilike(search)) |
            (User.employee_id.ilike(search))
        )

    pagination = query.order_by(Ticket.created_at.desc()).paginate(page=page, per_page=12, error_out=False)
    tickets = pagination.items

    # Staff list for filter dropdown
    staff_members = User.query.filter(User.role.in_(['engineer', 'admin'])).all()

    return render_template(
        'admin/all_tickets.html',
        tickets=tickets,
        pagination=pagination,
        staff_members=staff_members,
        status_filter=status_filter,
        priority_filter=priority_filter,
        category_filter=category_filter,
        assigned_filter=assigned_filter,
        search_query=search_query
    )


@admin_bp.route('/tickets/<ticket_number>', methods=['GET', 'POST'])
def ticket_detail(ticket_number):
    ticket = Ticket.query.filter_by(ticket_number=ticket_number).first_or_404()

    # Form to update status, priority, assignment, and resolution notes
    update_form = AdminTicketUpdateForm()
    staff_members = User.query.filter(User.role.in_(['engineer', 'admin'])).all()
    update_form.assigned_to_id.choices = [(0, '-- Unassigned --')] + [(u.id, f"{u.full_name} ({u.role.title()})") for u in staff_members]

    comment_form = CommentForm()

    if request.method == 'GET':
        update_form.status.data = ticket.status
        update_form.priority.data = ticket.priority
        update_form.assigned_to_id.data = ticket.assigned_to_id if ticket.assigned_to_id else 0
        update_form.resolution_notes.data = ticket.resolution_notes

    return render_template(
        'admin/ticket_detail.html',
        ticket=ticket,
        update_form=update_form,
        comment_form=comment_form,
        staff_members=staff_members
    )


@admin_bp.route('/tickets/<ticket_number>/update', methods=['POST'])
def update_ticket(ticket_number):
    ticket = Ticket.query.filter_by(ticket_number=ticket_number).first_or_404()

    form = AdminTicketUpdateForm()
    staff_members = User.query.filter(User.role.in_(['engineer', 'admin'])).all()
    form.assigned_to_id.choices = [(0, '-- Unassigned --')] + [(u.id, f"{u.full_name} ({u.role.title()})") for u in staff_members]

    if form.validate_on_submit():
        old_status = ticket.status
        old_priority = ticket.priority
        old_assigned_id = ticket.assigned_to_id

        new_status = form.status.data
        new_priority = form.priority.data
        new_assigned_id = form.assigned_to_id.data if form.assigned_to_id.data != 0 else None
        new_notes = form.resolution_notes.data.strip() if form.resolution_notes.data else None

        changes = []

        if old_status != new_status:
            ticket.status = new_status
            if new_status == 'Resolved' and not ticket.resolved_at:
                ticket.resolved_at = datetime.now(timezone.utc)
            elif new_status == 'Closed' and not ticket.closed_at:
                ticket.closed_at = datetime.now(timezone.utc)
            changes.append(f'Status changed from "{old_status}" to "{new_status}"')

        if old_priority != new_priority:
            ticket.priority = new_priority
            changes.append(f'Priority changed from "{old_priority}" to "{new_priority}"')

        if old_assigned_id != new_assigned_id:
            ticket.assigned_to_id = new_assigned_id
            if new_assigned_id:
                new_assignee = db.session.get(User, new_assigned_id)
                changes.append(f'Assigned to {new_assignee.full_name} ({new_assignee.role.title()})')
            else:
                changes.append('Ticket unassigned')

        if new_notes != ticket.resolution_notes:
            ticket.resolution_notes = new_notes
            changes.append('Resolution notes updated')

        if changes:
            timeline_entry = TicketTimeline(
                ticket_id=ticket.id,
                actor_id=current_user.id,
                action='Ticket Updated',
                details='; '.join(changes)
            )
            db.session.add(timeline_entry)
            db.session.commit()
            flash(f'Ticket #{ticket.ticket_number} updated successfully.', 'success')
        else:
            flash('No changes were made to the ticket.', 'info')

    else:
        for field, errors in form.errors.items():
            for error in errors:
                flash(f'Error in {field}: {error}', 'danger')

    return redirect(url_for('admin.ticket_detail', ticket_number=ticket.ticket_number))


@admin_bp.route('/tickets/<ticket_number>/comment', methods=['POST'])
def add_comment(ticket_number):
    ticket = Ticket.query.filter_by(ticket_number=ticket_number).first_or_404()
    form = CommentForm()

    if form.validate_on_submit():
        comment = TicketComment(
            ticket_id=ticket.id,
            user_id=current_user.id,
            content=form.content.data.strip(),
            is_internal=form.is_internal.data
        )
        db.session.add(comment)

        tag = "Internal Note" if form.is_internal.data else "Public Reply"
        timeline_entry = TicketTimeline(
            ticket_id=ticket.id,
            actor_id=current_user.id,
            action=f'{tag} Added',
            details=f'By {current_user.full_name}'
        )
        db.session.add(timeline_entry)
        db.session.commit()

        flash(f'{tag} added to ticket.', 'success')
    return redirect(url_for('admin.ticket_detail', ticket_number=ticket.ticket_number))


@admin_bp.route('/tickets/<ticket_number>/delete', methods=['POST'])
def delete_ticket(ticket_number):
    ticket = Ticket.query.filter_by(ticket_number=ticket_number).first_or_404()
    deleted_num = ticket.ticket_number
    db.session.delete(ticket)
    db.session.commit()
    flash(f'Ticket #{deleted_num} permanently deleted by administrator.', 'success')
    return redirect(url_for('admin.all_tickets'))


@admin_bp.route('/users')
def users():
    users_list = User.query.order_by(User.created_at.desc()).all()
    departments = db.session.query(User.department, func.count(User.id)).group_by(User.department).all()
    return render_template('admin/users.html', users=users_list, departments=departments)


@admin_bp.route('/users/<int:user_id>/toggle-status', methods=['POST'])
def toggle_user_status(user_id):
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash('You cannot deactivate your own administrator account.', 'warning')
        return redirect(url_for('admin.users'))

    user.is_active = not user.is_active
    db.session.commit()
    status_str = "activated" if user.is_active else "deactivated"
    flash(f'User {user.full_name} ({user.employee_id}) has been {status_str}.', 'info')
    return redirect(url_for('admin.users'))


@admin_bp.route('/users/<int:user_id>/change-role', methods=['POST'])
def change_user_role(user_id):
    user = User.query.get_or_404(user_id)
    new_role = request.form.get('role')
    if new_role not in ['employee', 'engineer', 'admin']:
        flash('Invalid role specified.', 'danger')
        return redirect(url_for('admin.users'))

    if user.id == current_user.id and new_role != 'admin':
        flash('You cannot demote yourself from Administrator.', 'warning')
        return redirect(url_for('admin.users'))

    user.role = new_role
    db.session.commit()
    flash(f'Updated role for {user.full_name} to {new_role.title()}.', 'success')
    return redirect(url_for('admin.users'))
