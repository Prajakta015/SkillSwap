from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import get_user_model

from .models import (
    VibeProject, VibeProjectCategory, VibeTeamMember,
    VibeResource, VibeProgressUpdate, VibeReport,
)
from .forms import VibeProjectForm, VibeResourceForm, VibeProgressUpdateForm, VibeReportForm

User = get_user_model()


# ---------- Public Project Listing ----------

def project_list(request):
    """Public list of Vibe Coding projects."""
    query = request.GET.get('q', '')
    category_filter = request.GET.get('category', '')
    status_filter = request.GET.get('status', '')
    technology_filter = request.GET.get('tech', '')

    projects = VibeProject.objects.filter(is_active=True).select_related('creator', 'category')

    if query:
        projects = projects.filter(
            Q(title__icontains=query)
            | Q(description__icontains=query)
            | Q(creator__full_name__icontains=query)
            | Q(required_skills__icontains=query)
        )

    if category_filter:
        projects = projects.filter(category_id=category_filter)

    if status_filter:
        projects = projects.filter(status=status_filter)

    if technology_filter:
        projects = projects.filter(required_skills__icontains=technology_filter)

    paginator = Paginator(projects, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    categories = VibeProjectCategory.objects.filter(is_active=True)

    all_skills = set()
    for p in VibeProject.objects.all():
        all_skills.update(p.skills_list)

    return render(request, 'vibecoding/project_list.html', {
        'page_obj': page_obj,
        'categories': categories,
        'query': query,
        'category_filter': category_filter,
        'status_filter': status_filter,
        'technology_filter': technology_filter,
        'all_skills': sorted(all_skills),
        'status_choices': VibeProject.STATUS_CHOICES,
    })


def project_detail(request, slug):
    """View a single Vibe Coding project."""
    project = get_object_or_404(
        VibeProject.objects.select_related('creator', 'category'),
        slug=slug,
        is_active=True,
    )

    team_members = project.team_members.filter(is_active=True).select_related('user')
    resources = project.resources.all().select_related('created_by').order_by('-created_at')
    progress_updates = project.progress_updates.all().select_related('created_by').order_by('-created_at')[:5]
    is_member = False
    is_creator = False

    if request.user.is_authenticated:
        is_creator = project.creator == request.user
        is_member = team_members.filter(user=request.user).exists()

    return render(request, 'vibecoding/project_detail.html', {
        'project': project,
        'team_members': team_members,
        'resources': resources,
        'progress_updates': progress_updates,
        'is_member': is_member,
        'is_creator': is_creator,
    })


# ---------- Project Management ----------

@login_required
def create_project(request):
    """Create a new Vibe Coding project."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can create Vibe Coding projects.')
        return redirect('vibecoding:project_list')

    if request.method == 'POST':
        form = VibeProjectForm(request.POST, request.FILES, user=request.user)
        if form.is_valid():
            project = form.save(commit=False)
            project.creator = request.user
            project.save()
            messages.success(request, 'Vibe Coding project created successfully.')
            return redirect('vibecoding:project_detail', slug=project.slug)
    else:
        form = VibeProjectForm(user=request.user)

    return render(request, 'vibecoding/create_project.html', {'form': form, 'action': 'Create'})


@login_required
def edit_project(request, slug):
    """Edit an existing Vibe Coding project."""
    project = get_object_or_404(VibeProject, slug=slug, creator=request.user)

    if request.method == 'POST':
        form = VibeProjectForm(request.POST, request.FILES, instance=project, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Project updated successfully.')
            return redirect('vibecoding:project_detail', slug=project.slug)
    else:
        form = VibeProjectForm(instance=project, user=request.user)

    return render(request, 'vibecoding/create_project.html', {
        'form': form,
        'action': 'Update',
        'project': project,
    })


@login_required
def delete_project(request, slug):
    """Delete a Vibe Coding project."""
    project = get_object_or_404(VibeProject, slug=slug, creator=request.user)

    if request.method == 'POST':
        project.delete()
        messages.success(request, 'Project deleted successfully.')
        return redirect('vibecoding:project_list')

    return render(request, 'vibecoding/delete_project.html', {'project': project})


@login_required
def join_project(request, slug):
    """Join a Vibe Coding project as a team member."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can join projects.')
        return redirect('vibecoding:project_list')

    project = get_object_or_404(VibeProject, slug=slug, is_active=True)

    if project.creator == request.user:
        messages.info(request, 'You are the creator of this project.')
        return redirect('vibecoding:project_detail', slug=project.slug)

    existing = VibeTeamMember.objects.filter(project=project, user=request.user).first()
    if existing:
        if existing.is_active:
            messages.info(request, 'You are already a member of this project.')
        else:
            existing.is_active = True
            existing.save()
            messages.success(request, 'You have rejoined the project.')
        return redirect('vibecoding:project_detail', slug=project.slug)

    VibeTeamMember.objects.create(project=project, user=request.user, role='member')
    messages.success(request, f'You have joined "{project.title}" as a team member.')
    return redirect('vibecoding:project_detail', slug=project.slug)


@login_required
def leave_project(request, slug):
    """Leave a Vibe Coding project."""
    project = get_object_or_404(VibeProject, slug=slug, is_active=True)

    if project.creator == request.user:
        messages.error(request, 'As the project creator, you cannot leave. Delete the project instead.')
        return redirect('vibecoding:project_detail', slug=project.slug)

    member = get_object_or_404(VibeTeamMember, project=project, user=request.user, is_active=True)
    member.is_active = False
    member.save()
    messages.success(request, f'You have left "{project.title}".')
    return redirect('vibecoding:project_list')


@login_required
def my_projects(request):
    """Current student's Vibe Coding projects (created or joined)."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can view their projects.')
        return redirect('vibecoding:project_list')

    created = request.user.vibe_projects_created.filter(is_active=True).select_related('category')
    joined = VibeTeamMember.objects.filter(
        user=request.user, is_active=True
    ).select_related('project__category').values('project')

    joined_projects = VibeProject.objects.filter(
        id__in=[j['project'] for j in joined], is_active=True
    ).select_related('creator', 'category')

    return render(request, 'vibecoding/my_projects.html', {
        'created_projects': created,
        'joined_projects': joined_projects,
    })


# ---------- Resources ----------

@login_required
def add_resource(request, slug):
    """Add a resource to a project."""
    project = get_object_or_404(VibeProject, slug=slug, is_active=True)

    if not (request.user == project.creator or project.team_members.filter(user=request.user, is_active=True).exists()):
        messages.error(request, 'You must be a team member to add resources.')
        return redirect('vibecoding:project_detail', slug=project.slug)

    if request.method == 'POST':
        form = VibeResourceForm(request.POST)
        if form.is_valid():
            resource = form.save(commit=False)
            resource.project = project
            resource.created_by = request.user
            resource.save()
            messages.success(request, 'Resource added successfully.')
            return redirect('vibecoding:project_detail', slug=project.slug)
    else:
        form = VibeResourceForm()

    return render(request, 'vibecoding/add_resource.html', {
        'form': form,
        'project': project,
    })


# ---------- Progress Updates ----------

@login_required
def add_progress_update(request, slug):
    """Add a progress update to a project."""
    project = get_object_or_404(VibeProject, slug=slug, is_active=True)

    if not (request.user == project.creator or project.team_members.filter(user=request.user, is_active=True).exists()):
        messages.error(request, 'You must be a team member to add progress updates.')
        return redirect('vibecoding:project_detail', slug=project.slug)

    if request.method == 'POST':
        form = VibeProgressUpdateForm(request.POST)
        if form.is_valid():
            update = form.save(commit=False)
            update.project = project
            update.created_by = request.user
            update.save()
            messages.success(request, 'Progress update added.')
            return redirect('vibecoding:project_detail', slug=project.slug)
    else:
        form = VibeProgressUpdateForm()

    return render(request, 'vibecoding/add_progress_update.html', {
        'form': form,
        'project': project,
    })


# ---------- Reports ----------

@login_required
def report_project(request, slug):
    """Report a Vibe Coding project."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can report projects.')
        return redirect('vibecoding:project_list')

    project = get_object_or_404(VibeProject, slug=slug, is_active=True)

    if request.method == 'POST':
        form = VibeReportForm(request.POST)
        if form.is_valid():
            report = form.save(commit=False)
            report.project = project
            report.reporter = request.user
            report.save()
            messages.success(request, 'Report submitted successfully. An admin will review it.')
            return redirect('vibecoding:project_detail', slug=project.slug)
    else:
        form = VibeReportForm()

    return render(request, 'vibecoding/report_project.html', {
        'form': form,
        'project': project,
    })


# ---------- Admin ----------

@staff_member_required
def admin_projects(request):
    """Admin view: list all Vibe Coding projects."""
    projects = VibeProject.objects.all().select_related('creator', 'category').order_by('-created_at')
    paginator = Paginator(projects, 15)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'vibecoding/admin_projects.html', {
        'page_obj': page_obj,
    })


@staff_member_required
def admin_reports(request):
    """Admin view: list all reports."""
    reports = VibeReport.objects.all().select_related('project', 'reporter').order_by('-created_at')
    paginator = Paginator(reports, 15)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'vibecoding/admin_reports.html', {
        'page_obj': page_obj,
        'status_choices': VibeReport.STATUS_CHOICES,
    })