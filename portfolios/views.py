from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import get_user_model

from .models import Project, ProjectCategory
from .forms import ProjectForm

User = get_user_model()


# ---------- Public Project Listing ----------

def project_list(request):
    """Public project portfolio listing with search and filters."""
    query = request.GET.get('q', '')
    category_filter = request.GET.get('category', '')
    technology_filter = request.GET.get('tech', '')

    # Only show public projects and projects visible to the current user
    projects = Project.objects.filter(visibility=Project.VISIBILITY_PUBLIC).select_related(
        'student', 'category'
    ).order_by('-is_featured', '-created_at')

    # If user is logged in, also include their own projects and connection-visible projects
    if request.user.is_authenticated:
        user_projects = Project.objects.filter(student=request.user)
        connection_projects = Project.objects.filter(
            visibility=Project.VISIBILITY_CONNECTIONS,
        ).select_related('student', 'category')
        # Filter connection projects to only those where user is connected
        from messaging.models import Connection
        connected_student_ids = Connection.objects.filter(
            Q(from_student=request.user) | Q(to_student=request.user),
            status='accepted',
        ).values_list('from_student_id', 'to_student_id')
        connected_ids = set()
        for a, b in connected_student_ids:
            connected_ids.add(a if a != request.user.id else b)
        connection_projects = connection_projects.filter(student_id__in=connected_ids)
        projects = (projects | user_projects | connection_projects).distinct()

    if query:
        projects = projects.filter(
            Q(title__icontains=query)
            | Q(description__icontains=query)
            | Q(student__full_name__icontains=query)
            | Q(student__email__icontains=query)
            | Q(technologies_used__icontains=query)
        )

    if category_filter:
        projects = projects.filter(category_id=category_filter)

    if technology_filter:
        projects = projects.filter(technologies_used__icontains=technology_filter)

    paginator = Paginator(projects, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    categories = ProjectCategory.objects.filter(is_active=True)

    # Get all technologies for filter
    all_technologies = set()
    for p in Project.objects.all():
        all_technologies.update(p.technologies_list)

    return render(request, 'portfolios/project_list.html', {
        'page_obj': page_obj,
        'categories': categories,
        'query': query,
        'category_filter': category_filter,
        'technology_filter': technology_filter,
        'all_technologies': sorted(all_technologies),
    })


def project_detail(request, username, slug):
    """View a single project detail."""
    student = get_object_or_404(User, email=username)
    project = get_object_or_404(Project, student=student, slug=slug)

    if not project.can_view(request.user):
        messages.error(request, 'You do not have permission to view this project.')
        return redirect('portfolios:project_list')

    return render(request, 'portfolios/project_detail.html', {
        'project': project,
        'student': student,
    })


# ---------- Student Project Management ----------

@login_required
def my_projects(request):
    """Current student's own projects."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can manage projects.')
        return redirect('portfolios:project_list')

    projects = request.user.projects.all().select_related('category').order_by('-is_featured', '-created_at')
    return render(request, 'portfolios/my_projects.html', {'projects': projects})


@login_required
def create_project(request):
    """Create a new project."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can create projects.')
        return redirect('portfolios:project_list')

    if request.method == 'POST':
        form = ProjectForm(request.POST, request.FILES, user=request.user)
        if form.is_valid():
            project = form.save(commit=False)
            project.student = request.user
            project.save()
            messages.success(request, 'Project created successfully.')
            return redirect('portfolios:my_projects')
    else:
        form = ProjectForm(user=request.user)

    return render(request, 'portfolios/create_project.html', {'form': form, 'action': 'Create'})


@login_required
def edit_project(request, slug):
    """Edit an existing project."""
    project = get_object_or_404(Project, slug=slug, student=request.user)

    if request.method == 'POST':
        form = ProjectForm(request.POST, request.FILES, instance=project, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Project updated successfully.')
            return redirect('portfolios:my_projects')
    else:
        form = ProjectForm(instance=project, user=request.user)

    return render(request, 'portfolios/create_project.html', {
        'form': form,
        'action': 'Update',
        'project': project,
    })


@login_required
def delete_project(request, slug):
    """Delete a project."""
    project = get_object_or_404(Project, slug=slug, student=request.user)

    if request.method == 'POST':
        project.delete()
        messages.success(request, 'Project deleted successfully.')
        return redirect('portfolios:my_projects')

    return render(request, 'portfolios/delete_project.html', {'project': project})


# ---------- Admin ----------

@staff_member_required
def admin_projects(request):
    """Admin view: list all projects."""
    projects = Project.objects.all().select_related('student', 'category').order_by('-created_at')
    paginator = Paginator(projects, 15)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'portfolios/admin_projects.html', {
        'page_obj': page_obj,
    })


@staff_member_required
def admin_project_detail(request, pk):
    """Admin view: view a single project."""
    project = get_object_or_404(Project.objects.select_related('student', 'category'), pk=pk)
    return render(request, 'portfolios/admin_project_detail.html', {'project': project})