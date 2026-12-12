from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import get_user_model
from django.utils import timezone

from .models import (
    SavedProfile, SavedSkill, RecentlyViewedProfile,
    PlatformAnnouncement, CompanyOpportunityInvitation,
    BlockedUser, ProfileCompletionScore,
)
from skills.models import SkillListing
User = get_user_model()


# ---------- Saved Profiles ----------

@login_required
def saved_profiles(request):
    """View saved profiles."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can save profiles.')
        return redirect('skills:marketplace')

    saved = SavedProfile.objects.filter(student=request.user).select_related('saved_student')
    paginator = Paginator(saved, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'core_improvements/saved_profiles.html', {
        'page_obj': page_obj,
    })


@login_required
def save_profile(request, student_id):
    """Save a student's profile."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can save profiles.')
        return redirect('skills:marketplace')

    student_to_save = get_object_or_404(User, id=student_id, role='student')

    if student_to_save == request.user:
        messages.error(request, 'You cannot save your own profile.')
        return redirect('exchanges:student_profile', student_id=student_id)

    SavedProfile.objects.get_or_create(student=request.user, saved_student=student_to_save)
    messages.success(request, f'{student_to_save.full_name or student_to_save.email} saved to your profiles.')

    return redirect('exchanges:student_profile', student_id=student_id)


@login_required
def unsave_profile(request, student_id):
    """Remove a saved profile."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can manage saved profiles.')
        return redirect('skills:marketplace')

    saved = get_object_or_404(SavedProfile, student=request.user, saved_student_id=student_id)
    saved.delete()
    messages.success(request, 'Profile removed from saved profiles.')

    return redirect('core_improvements:saved_profiles')


# ---------- Saved Skills ----------

@login_required
def saved_skills(request):
    """View saved skill listings."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can save skills.')
        return redirect('skills:marketplace')

    saved = SavedSkill.objects.filter(student=request.user).select_related('listing')
    paginator = Paginator(saved, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'core_improvements/saved_skills.html', {
        'page_obj': page_obj,
    })


@login_required
def save_skill(request, listing_id):
    """Save a skill listing."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can save skills.')
        return redirect('skills:marketplace')

    listing = get_object_or_404(SkillListing, id=listing_id, is_active=True)

    SavedSkill.objects.get_or_create(student=request.user, listing=listing)
    messages.success(request, f'{listing.title} saved to your skills.')

    return redirect('skills:listing_detail', pk=listing_id)


@login_required
def unsave_skill(request, listing_id):
    """Remove a saved skill."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can manage saved skills.')
        return redirect('skills:marketplace')

    saved = get_object_or_404(SavedSkill, student=request.user, listing_id=listing_id)
    saved.delete()
    messages.success(request, 'Skill removed from saved skills.')

    return redirect('core_improvements:saved_skills')


# ---------- Recently Viewed Profiles ----------

@login_required
def recently_viewed(request):
    """View recently viewed profiles."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can view recently viewed profiles.')
        return redirect('skills:marketplace')

    viewed = RecentlyViewedProfile.objects.filter(student=request.user).select_related('viewed_student')
    paginator = Paginator(viewed, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'core_improvements/recently_viewed.html', {
        'page_obj': page_obj,
    })


@login_required
def record_profile_view(request, student_id):
    """Record that a student viewed another student's profile."""
    if request.user.role != 'student':
        return JsonResponse({'error': 'Only students'}, status=403)

    viewed_student = get_object_or_404(User, id=student_id, role='student')

    if viewed_student == request.user:
        return JsonResponse({'success': True})

    RecentlyViewedProfile.objects.update_or_create(
        student=request.user,
        viewed_student=viewed_student,
    )

    return JsonResponse({'success': True})


# ---------- Platform Announcements ----------

@login_required
def platform_announcements(request):
    """View active platform announcements."""
    now = timezone.now()
    announcements = PlatformAnnouncement.objects.filter(
        is_active=True,
        starts_at__lte=now,
    ).filter(
        Q(expires_at__isnull=True) | Q(expires_at__gt=now),
    )

    # Filter by user role
    user_roles = [request.user.role] if hasattr(request.user, 'role') else []
    visible_announcements = [
        a for a in announcements
        if a.target_roles == 'all' or any(r in a.target_roles.split(',') for r in user_roles)
    ]

    return render(request, 'core_improvements/announcements.html', {
        'announcements': visible_announcements,
    })


@staff_member_required
def admin_announcements(request):
    """Admin view: manage platform announcements."""
    announcements = PlatformAnnouncement.objects.all().select_related('created_by').order_by('-created_at')
    paginator = Paginator(announcements, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'core_improvements/admin_announcements.html', {
        'page_obj': page_obj,
    })


@staff_member_required
def create_announcement(request):
    """Create a platform announcement."""
    if request.method == 'POST':
        form = PlatformAnnouncementForm(request.POST)
        if form.is_valid():
            announcement = form.save(commit=False)
            announcement.created_by = request.user
            announcement.save()
            messages.success(request, 'Announcement created successfully.')
            return redirect('core_improvements:admin_announcements')
    else:
        form = PlatformAnnouncementForm()

    return render(request, 'core_improvements/create_announcement.html', {
        'form': form,
    })


# ---------- Profile Completion ----------

@login_required
def profile_completion(request):
    """View profile completion score."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can view profile completion.')
        return redirect('skills:marketplace')

    score, created = ProfileCompletionScore.objects.get_or_create(student=request.user)
    score = ProfileCompletionScore.calculate_for_student(request.user)

    return render(request, 'core_improvements/profile_completion.html', {
        'score': score,
    })


# ---------- Onboarding ----------

@login_required
def onboarding_state(request):
    """View onboarding tutorial state."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can access onboarding.')
        return redirect('skills:marketplace')

    from .models import OnboardingTutorialState
    state, created = OnboardingTutorialState.objects.get_or_create(student=request.user)

    return render(request, 'core_improvements/onboarding_state.html', {
        'state': state,
    })


@login_required
@require_POST
def update_onboarding_step(request, step):
    """Update onboarding step."""
    if request.user.role != 'student':
        return JsonResponse({'error': 'Only students'}, status=403)

    from .models import OnboardingTutorialState
    state, created = OnboardingTutorialState.objects.get_or_create(student=request.user)
    state.current_step = max(state.current_step, int(step))
    if int(step) >= 5:  # Assuming 5 steps total
        state.is_completed = True
        state.completed_at = timezone.now()
    state.save()

    return JsonResponse({'success': True, 'current_step': state.current_step})


# ---------- Company Opportunity Invitations ----------

@login_required
def company_invitations(request):
    """View company opportunity invitations."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can view invitations.')
        return redirect('skills:marketplace')

    invitations = CompanyOpportunityInvitation.objects.filter(student=request.user).select_related('company')
    paginator = Paginator(invitations, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'core_improvements/company_invitations.html', {
        'page_obj': page_obj,
    })


@login_required
def respond_to_invitation(request, invitation_id, response):
    """Respond to a company opportunity invitation."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can respond to invitations.')
        return redirect('skills:marketplace')

    invitation = get_object_or_404(
        CompanyOpportunityInvitation,
        id=invitation_id,
        student=request.user,
        status='pending',
    )

    if response == 'accept':
        invitation.status = 'accepted'
        invitation.responded_at = timezone.now()
        invitation.save()
        messages.success(request, f'You accepted the invitation: {invitation.title}')
    elif response == 'decline':
        invitation.status = 'declined'
        invitation.responded_at = timezone.now()
        invitation.save()
        messages.success(request, f'You declined the invitation: {invitation.title}')

    return redirect('core_improvements:company_invitations')


@staff_member_required
def company_invitations_admin(request):
    """Admin view: manage company opportunity invitations."""
    invitations = CompanyOpportunityInvitation.objects.all().select_related('company', 'student')
    paginator = Paginator(invitations, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'core_improvements/admin_invitations.html', {
        'page_obj': page_obj,
    })


# ---------- Blocked Users ----------

@login_required
def blocked_users(request):
    """View blocked users."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can manage blocked users.')
        return redirect('skills:marketplace')

    blocked = BlockedUser.objects.filter(blocker=request.user).select_related('blocked_user')
    paginator = Paginator(blocked, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'core_improvements/blocked_users.html', {
        'page_obj': page_obj,
    })


@login_required
def block_user(request, student_id):
    """Block a user."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can block users.')
        return redirect('skills:marketplace')

    user_to_block = get_object_or_404(User, id=student_id, role='student')

    if user_to_block == request.user:
        messages.error(request, 'You cannot block yourself.')
        return redirect('exchanges:student_profile', student_id=student_id)

    BlockedUser.objects.get_or_create(blocker=request.user, blocked_user=user_to_block)
    messages.success(request, f'{user_to_block.full_name or user_to_block.email} has been blocked.')

    return redirect('exchanges:student_profile', student_id=student_id)


@login_required
def unblock_user(request, student_id):
    """Unblock a user."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can manage blocked users.')
        return redirect('skills:marketplace')

    blocked = get_object_or_404(BlockedUser, blocker=request.user, blocked_user_id=student_id)
    blocked.delete()
    messages.success(request, 'User unblocked.')

    return redirect('core_improvements:blocked_users')