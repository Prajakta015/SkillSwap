from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from django.core.paginator import Paginator
from django.http import Http404, FileResponse
from django.utils import timezone
from django.utils._os import safe_join
import os
import mimetypes
from .models import Skill, SkillListing, SkillVerification
from .forms import SkillListingForm, SkillVerificationForm


def marketplace(request):
    """Public skill marketplace with search and filters."""
    query = request.GET.get('q', '')
    skill_filter = request.GET.get('skill', '')
    type_filter = request.GET.get('type', '')
    level_filter = request.GET.get('level', '')

    listings = SkillListing.objects.filter(is_active=True).select_related('student', 'skill')

    if query:
        listings = listings.filter(
            Q(title__icontains=query)
            | Q(description__icontains=query)
            | Q(skill__name__icontains=query)
            | Q(student__full_name__icontains=query)
        )

    if skill_filter:
        listings = listings.filter(skill_id=skill_filter)

    if type_filter:
        listings = listings.filter(type=type_filter)

    if level_filter:
        listings = listings.filter(experience_level=level_filter)

    listings = listings.order_by('-created_at')

    paginator = Paginator(listings, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    skills = Skill.objects.all().order_by('name')

    context = {
        'page_obj': page_obj,
        'skills': skills,
        'query': query,
        'skill_filter': skill_filter,
        'type_filter': type_filter,
        'level_filter': level_filter,
        'type_choices': SkillListing.TYPE_CHOICES,
        'level_choices': SkillListing.LEVEL_CHOICES,
    }
    return render(request, 'skills/marketplace.html', context)


def listing_detail(request, pk):
    """Detail view for a single skill listing."""
    listing = get_object_or_404(SkillListing.objects.select_related('student', 'skill'), pk=pk)
    return render(request, 'skills/listing_detail.html', {'listing': listing})


@login_required
def my_listings(request):
    """Current student's own skill listings."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can manage skill listings.')
        return redirect('skills:marketplace')

    listings = request.user.skill_listings.all().select_related('skill').order_by('-created_at')
    return render(request, 'skills/my_listings.html', {'listings': listings})


@login_required
def create_listing(request):
    """Create a new skill listing."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can create skill listings.')
        return redirect('skills:marketplace')

    if request.method == 'POST':
        form = SkillListingForm(request.POST)
        if form.is_valid():
            listing = form.save(commit=False)
            listing.student = request.user
            listing.save()
            messages.success(request, 'Skill listing created successfully.')
            return redirect('skills:my_listings')
    else:
        form = SkillListingForm()

    return render(request, 'skills/create_listing.html', {'form': form, 'action': 'Create'})


@login_required
def edit_listing(request, pk):
    """Edit an existing skill listing."""
    listing = get_object_or_404(SkillListing, pk=pk, student=request.user)

    if request.method == 'POST':
        form = SkillListingForm(request.POST, instance=listing)
        if form.is_valid():
            form.save()
            messages.success(request, 'Skill listing updated.')
            return redirect('skills:my_listings')
    else:
        form = SkillListingForm(instance=listing)

    return render(request, 'skills/create_listing.html', {'form': form, 'action': 'Update', 'listing': listing})


@login_required
def delete_listing(request, pk):
    """Delete a skill listing."""
    listing = get_object_or_404(SkillListing, pk=pk, student=request.user)

    if request.method == 'POST':
        listing.delete()
        messages.success(request, 'Skill listing deleted.')
        return redirect('skills:my_listings')

    return render(request, 'skills/delete_listing.html', {'listing': listing})


@login_required
def verify_skill(request):
    """Submit skill verification with evidence."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can submit skill verification.')
        return redirect('skills:marketplace')

    # Check if already pending for any skill
    existing = SkillVerification.objects.filter(student=request.user, status='pending').first()
    if existing:
        messages.info(request, f'You already have a pending verification for {existing.skill.name}.')
        return redirect('skills:my_verifications')

    if request.method == 'POST':
        form = SkillVerificationForm(request.POST, request.FILES)
        if form.is_valid():
            verification = form.save(commit=False)
            verification.student = request.user
            verification.status = SkillVerification.STATUS_PENDING
            verification.save()
            messages.success(request, 'Skill verification submitted. An admin will review it.')
            return redirect('skills:my_verifications')
    else:
        form = SkillVerificationForm()

    return render(request, 'skills/verify_skill.html', {'form': form})


@login_required
def my_verifications(request):
    """Current student's skill verifications."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can view skill verifications.')
        return redirect('skills:marketplace')

    verifications = request.user.skill_verifications.all().select_related('skill').order_by('-submitted_at')
    return render(request, 'skills/my_verifications.html', {'verifications': verifications})


@login_required
def serve_skill_evidence(request, verification_id):
    """Serve skill verification evidence with access control.

    Only the student who submitted the verification or admin staff
    can view the evidence file.
    """
    verification = get_object_or_404(
        SkillVerification.objects.select_related('student'), pk=verification_id
    )

    # Access control: only the student who submitted or staff can view
    if request.user != verification.student and not request.user.is_staff:
        messages.error(request, 'You do not have permission to view this file.')
        return redirect('skills:my_verifications')

    if not verification.evidence_file:
        raise Http404('Evidence file not found.')

    file_path = verification.evidence_file.path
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