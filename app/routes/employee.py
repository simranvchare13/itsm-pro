from datetime import datetime, timezone
from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from app import db
from app.models import Ticket, TicketComment, TicketTimeline, User
from app.forms import TicketForm, CommentForm

employee_bp = Blueprint('employee', __name__)

@employee_bp.route('/dashboard')
@login_required
def dashboard():
    # Metrics for current user
    user_tickets = Ticket.query.filter_by(created_by_id=current_user.id)
    total_count = user_tickets.count()
    open_count = user_tickets.filter_by(status='Open').count()
    in_progress_count = user_tickets.filter_by(status='In Progress').count()
    resolved_count = user_tickets.filter_by(status='Resolved').count()
    closed_count = user_tickets.filter_by(status='Closed').count()

    recent_tickets = user_tickets.order_by(Ticket.created_at.desc()).limit(5).all()

    return render_template(
        'employee/dashboard.html',
        total_count=total_count,
        open_count=open_count,
        in_progress_count=in_progress_count,
        resolved_count=resolved_count,
        closed_count=closed_count,
        recent_tickets=recent_tickets
    )


@employee_bp.route('/tickets/new', methods=['GET', 'POST'])
@login_required
def new_ticket():
    form = TicketForm()
    if form.validate_on_submit():
        ticket_num = Ticket.generate_ticket_number()
        ticket = Ticket(
            ticket_number=ticket_num,
            title=form.title.data.strip(),
            category=form.category.data,
            priority=form.priority.data,
            status='Open',
            description=form.description.data.strip(),
            created_by_id=current_user.id
        )
        db.session.add(ticket)
        db.session.flush() # get ticket.id

        # Add initial timeline event
        timeline_entry = TicketTimeline(
            ticket_id=ticket.id,
            actor_id=current_user.id,
            action='Ticket Created',
            details=f'Ticket {ticket_num} submitted with priority "{ticket.priority}" under category "{ticket.category}".'
        )
        db.session.add(timeline_entry)
        db.session.commit()

        flash(f'Ticket #{ticket.ticket_number} has been successfully raised!', 'success')
        return redirect(url_for('employee.ticket_detail', ticket_number=ticket.ticket_number))

    return render_template('employee/new_ticket.html', form=form)


@employee_bp.route('/tickets')
@login_required
def my_tickets():
    status_filter = request.args.get('status', 'all')
    priority_filter = request.args.get('priority', 'all')
    category_filter = request.args.get('category', 'all')
    search_query = request.args.get('q', '').strip()
    page = request.args.get('page', 1, type=int)

    query = Ticket.query.filter_by(created_by_id=current_user.id)

    if status_filter != 'all':
        query = query.filter(Ticket.status == status_filter)
    if priority_filter != 'all':
        query = query.filter(Ticket.priority == priority_filter)
    if category_filter != 'all':
        query = query.filter(Ticket.category == category_filter)
    if search_query:
        search = f"%{search_query}%"
        query = query.filter(
            (Ticket.ticket_number.ilike(search)) |
            (Ticket.title.ilike(search)) |
            (Ticket.description.ilike(search))
        )

    pagination = query.order_by(Ticket.created_at.desc()).paginate(page=page, per_page=10, error_out=False)
    tickets = pagination.items

    return render_template(
        'employee/my_tickets.html',
        tickets=tickets,
        pagination=pagination,
        status_filter=status_filter,
        priority_filter=priority_filter,
        category_filter=category_filter,
        search_query=search_query
    )


@employee_bp.route('/tickets/<ticket_number>', methods=['GET', 'POST'])
@login_required
def ticket_detail(ticket_number):
    ticket = Ticket.query.filter_by(ticket_number=ticket_number).first_or_404()

    # Access control: only creator, admin, or assigned engineer can view
    if not (current_user.is_admin() or ticket.created_by_id == current_user.id or ticket.assigned_to_id == current_user.id):
        flash('You do not have permission to view this ticket.', 'danger')
        abort(403)

    comment_form = CommentForm()
    if comment_form.validate_on_submit():
        content = comment_form.content.data.strip()
        comment = TicketComment(
            ticket_id=ticket.id,
            user_id=current_user.id,
            content=content,
            is_internal=False # Employee comments are always public to ticket
        )
        db.session.add(comment)

        # Add timeline entry
        timeline_entry = TicketTimeline(
            ticket_id=ticket.id,
            actor_id=current_user.id,
            action='Comment Added',
            details=f'{current_user.full_name} posted an update.'
        )
        db.session.add(timeline_entry)
        db.session.commit()

        flash('Your comment has been posted.', 'success')
        return redirect(url_for('employee.ticket_detail', ticket_number=ticket.ticket_number))

    return render_template(
        'employee/ticket_detail.html',
        ticket=ticket,
        comment_form=comment_form
    )


@employee_bp.route('/tickets/<ticket_number>/delete', methods=['POST'])
@login_required
def delete_ticket(ticket_number):
    ticket = Ticket.query.filter_by(ticket_number=ticket_number).first_or_404()

    # Enforce Business Rules:
    # 1. Employees can only delete their own tickets.
    # 2. Status must be 'Open'.
    # 3. Once assigned, employees cannot delete it.
    if not ticket.can_be_deleted_by(current_user):
        if ticket.status != 'Open':
            flash(f'Cannot delete ticket #{ticket.ticket_number} because its status is "{ticket.status}". Only "Open" tickets can be deleted.', 'danger')
        elif ticket.is_assigned:
            flash(f'Cannot delete ticket #{ticket.ticket_number} because it has already been assigned to IT Support.', 'danger')
        else:
            flash('You do not have permission to delete this ticket.', 'danger')
        return redirect(url_for('employee.ticket_detail', ticket_number=ticket.ticket_number))

    deleted_num = ticket.ticket_number
    db.session.delete(ticket)
    db.session.commit()

    flash(f'Ticket #{deleted_num} was successfully deleted.', 'success')
    return redirect(url_for('employee.my_tickets'))
