from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from django.core.paginator import Paginator
from django.conf import settings
from .models import Connection, Message
from .forms import ConnectionRequestForm, MessageForm
from exchanges.models import Review, Session


@login_required
def my_connections(request):
    """View current user's connections."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can manage connections.')
        return redirect('skills:marketplace')

    accepted = request.user.connections_sent.filter(status='accepted') | \
               request.user.connections_received.filter(status='accepted')
    accepted = accepted.select_related('from_student', 'to_student').order_by('-created_at')

    pending_sent = request.user.connections_sent.filter(status='pending').select_related('to_student')
    pending_received = request.user.connections_received.filter(status='pending').select_related('from_student')

    return render(request, 'messaging/my_connections.html', {
        'accepted': accepted,
        'pending_sent': pending_sent,
        'pending_received': pending_received,
    })


@login_required
def send_connection_request(request, student_id=None):
    """Send a connection request to another student."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can send connection requests.')
        return redirect('skills:marketplace')

    from django.contrib.auth import get_user_model
    User = get_user_model()

    target_student = None
    if student_id:
        target_student = get_object_or_404(User, pk=student_id, role='student')

    # Check if already connected
    if target_student:
        existing = Connection.objects.filter(
            Q(from_student=request.user, to_student=target_student) |
            Q(from_student=target_student, to_student=request.user)
        ).first()
        if existing:
            messages.info(request, f'You already have a {existing.status} connection with {target_student.full_name or target_student.email}.')
            return redirect('messaging:my_connections')

    if request.method == 'POST':
        form = ConnectionRequestForm(request.POST, from_student=request.user)
        if form.is_valid():
            connection = form.save(commit=False)
            connection.from_student = request.user
            connection.status = Connection.STATUS_PENDING
            connection.save()
            messages.success(
                request,
                f'Connection request sent to {connection.to_student.full_name or connection.to_student.email}.'
            )
            return redirect('messaging:my_connections')
    else:
        form = ConnectionRequestForm(from_student=request.user)
        if target_student:
            form.fields['to_student'].initial = target_student.id

    return render(request, 'messaging/send_connection_request.html', {
        'form': form,
        'target_student': target_student,
    })


@login_required
def respond_to_connection(request, pk, action):
    """Accept or reject a pending connection request."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can respond to connection requests.')
        return redirect('skills:marketplace')

    connection = get_object_or_404(Connection, pk=pk, to_student=request.user, status='pending')

    if action == 'accept':
        connection.status = Connection.STATUS_ACCEPTED
        connection.save()
        messages.success(
            request,
            f'You are now connected with {connection.from_student.full_name or connection.from_student.email}.'
        )
    elif action == 'reject':
        connection.status = Connection.STATUS_BLOCKED
        connection.save()
        messages.success(request, 'Connection request declined.')
    else:
        messages.error(request, 'Invalid action.')

    return redirect('messaging:my_connections')


@login_required
def conversation_list(request):
    """List all accepted connections with unread message counts."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can view conversations.')
        return redirect('skills:marketplace')

    connections = Connection.objects.filter(
        Q(from_student=request.user) | Q(to_student=request.user),
        status='accepted',
    ).select_related('from_student', 'to_student')

    # Build conversation partner list
    conversations = []
    for conn in connections:
        partner = conn.to_student if conn.from_student == request.user else conn.from_student
        unread_count = Message.objects.filter(
            connection=conn,
            sender=partner,
            is_read=False,
        ).count()
        last_message = conn.messages.first()
        conversations.append({
            'connection': conn,
            'partner': partner,
            'unread_count': unread_count,
            'last_message': last_message,
        })

    conversations.sort(key=lambda c: c['last_message'].created_at if c['last_message'] else c['connection'].created_at, reverse=True)

    return render(request, 'messaging/conversation_list.html', {'conversations': conversations})


@login_required
def conversation_detail(request, connection_id):
    """View and send messages within a connection."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can view messages.')
        return redirect('skills:marketplace')

    connection = get_object_or_404(
        Connection,
        pk=connection_id,
        status='accepted',
    )

    # Ensure the current user is part of this connection
    if request.user not in [connection.from_student, connection.to_student]:
        messages.error(request, 'You are not part of this connection.')
        return redirect('messaging:conversation_list')

    partner = connection.to_student if connection.from_student == request.user else connection.from_student

    # Mark messages from partner as read
    Message.objects.filter(connection=connection, sender=partner, is_read=False).update(is_read=True)

    if request.method == 'POST':
        form = MessageForm(request.POST)
        if form.is_valid():
            message = form.save(commit=False)
            message.connection = connection
            message.sender = request.user
            message.save()
            return redirect('messaging:conversation_detail', connection_id=connection.id)
    else:
        form = MessageForm()

    messages_qs = connection.messages.all().order_by('created_at')
    paginator = Paginator(messages_qs, 50)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'messaging/conversation_detail.html', {
        'connection': connection,
        'partner': partner,
        'form': form,
        'page_obj': page_obj,
    })


@login_required
def all_students(request):
    """List all other students for connecting."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can view other students.')
        return redirect('skills:marketplace')

    from django.contrib.auth import get_user_model
    User = get_user_model()

    students = User.objects.filter(role='student').exclude(id=request.user.id)
    paginator = Paginator(students, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'messaging/all_students.html', {'page_obj': page_obj})