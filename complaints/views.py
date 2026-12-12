from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.contrib.admin.views.decorators import staff_member_required
from django.core.exceptions import ValidationError
from django.http import Http404, FileResponse
from django.utils import timezone
from .models import Complaint, ComplaintEvidence
from .forms import ComplaintForm, AdminComplaintResponseForm
from skillswap.file_validators import validate_complaint_evidence_file
import os
import mimetypes


@login_required
def submit_complaint(request):
    """Submit a new complaint with optional evidence uploads."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can submit complaints.')
        return redirect('skills:marketplace')

    from django.contrib.auth import get_user_model
    User = get_user_model()

    if request.method == 'POST':
        form = ComplaintForm(request.POST, reporter=request.user)
        if form.is_valid():
            complaint = form.save(commit=False)
            complaint.reporter = request.user
            complaint.status = Complaint.STATUS_PENDING
            complaint.save()

            # Handle multiple evidence file uploads with validation
            files = request.FILES.getlist('evidence_files')
            allowed_extensions = ['pdf', 'jpg', 'jpeg', 'png', 'webp', 'doc', 'docx']
            max_size = 10 * 1024 * 1024  # 10 MB per file
            max_files = 5

            if len(files) > max_files:
                messages.error(
                    request,
                    f'You can upload at most {max_files} files.'
                )
                return render(request, 'complaints/submit_complaint.html', {'form': form})

            for f in files:
                try:
                    validate_complaint_evidence_file(f)
                except ValidationError as e:
                    messages.error(
                        request,
                        f'File "{f.name}": {e.messages[0] if e.messages else str(e)}.'
                    )
                    return render(request, 'complaints/submit_complaint.html', {'form': form})
                ComplaintEvidence.objects.create(complaint=complaint, file=f)

            messages.success(
                request,
                f'Complaint "#{complaint.id}" submitted successfully. It will be reviewed by our admin team.'
            )
            return redirect('complaints:my_complaints')
    else:
        form = ComplaintForm(reporter=request.user)

    return render(request, 'complaints/submit_complaint.html', {'form': form})


@login_required
def my_complaints(request):
    """View complaints reported by the current user."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can view complaints.')
        return redirect('skills:marketplace')

    complaints = request.user.complaints_reported.all().prefetch_related('evidence_files').order_by('-created_at')
    paginator = Paginator(complaints, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'complaints/my_complaints.html', {'page_obj': page_obj})


@login_required
def complaints_against_me(request):
    """View complaints received by the current user."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can view complaints.')
        return redirect('skills:marketplace')

    complaints = request.user.complaints_received.all().order_by('-created_at')
    paginator = Paginator(complaints, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'complaints/complaints_against_me.html', {'page_obj': page_obj})


@staff_member_required
def admin_complaints(request):
    """Admin view: list all complaints with filtering and moderation."""
    status_filter = request.GET.get('status', '')
    category_filter = request.GET.get('category', '')

    complaints = Complaint.objects.all().select_related('reporter', 'reported_user').prefetch_related('evidence_files')

    if status_filter:
        complaints = complaints.filter(status=status_filter)
    if category_filter:
        complaints = complaints.filter(category=category_filter)

    complaints = complaints.order_by('-created_at')
    paginator = Paginator(complaints, 15)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'complaints/admin_complaints.html', {
        'page_obj': page_obj,
        'status_filter': status_filter,
        'category_filter': category_filter,
        'status_choices': Complaint.STATUS_CHOICES,
        'category_choices': Complaint.CATEGORY_CHOICES,
    })


@staff_member_required
def admin_complaint_detail(request, pk):
    """Admin view: view a single complaint and respond/resolve/reject."""
    complaint = get_object_or_404(Complaint.objects.select_related('reporter', 'reported_user').prefetch_related('evidence_files'), pk=pk)

    if request.method == 'POST':
        form = AdminComplaintResponseForm(request.POST, instance=complaint)
        if form.is_valid():
            complaint = form.save(commit=False)
            if complaint.status in [Complaint.STATUS_RESOLVED, Complaint.STATUS_REJECTED]:
                complaint.resolved_by = request.user
                complaint.resolved_at = timezone.now()
            complaint.save()
            messages.success(request, f'Complaint #{complaint.id} updated successfully.')
            return redirect('complaints:admin_complaints')
    else:
        form = AdminComplaintResponseForm(instance=complaint)

    return render(request, 'complaints/admin_complaint_detail.html', {
        'complaint': complaint,
        'form': form,
    })


@login_required
def serve_complaint_evidence(request, evidence_id):
    """Serve complaint evidence with access control.

    Only the reporter, the reported user, or admin staff
    can view the evidence file.
    """
    complaint_evidence = get_object_or_404(
        ComplaintEvidence.objects.select_related('complaint__reporter', 'complaint__reported_user'),
        pk=evidence_id
    )
    complaint = complaint_evidence.complaint

    # Access control: reporter, reported user, or staff can view
    if request.user not in [complaint.reporter, complaint.reported_user] \
            and not request.user.is_staff:
        messages.error(request, 'You do not have permission to view this file.')
        return redirect('complaints:my_complaints')

    file_path = complaint_evidence.file.path
    if not os.path.exists(file_path):
        raise Http404('Evidence file not found.')

    content_type, _ = mimetypes.guess_type(file_path)
    if not content_type:
        content_type = 'application/octet-stream'

    return FileResponse(
        open(file_path, 'rb'),
        content_type=content_type,
        as_attachment=False,
    )