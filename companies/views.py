from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.contrib.admin.views.decorators import staff_member_required
from .models import Company, Shortlist
from .forms import CompanyProfileForm, ShortlistForm


@login_required
def company_profile(request):
    """View or create a company profile."""
    if request.user.role != 'company':
        messages.error(request, 'Only company accounts can manage company profiles.')
        return redirect('skills:marketplace')

    company, created = Company.objects.get_or_create(
        user=request.user,
        defaults={
            'company_name': '',
            'description': '',
        },
    )

    if request.method == 'POST':
        form = CompanyProfileForm(request.POST, instance=company)
        if form.is_valid():
            form.save()
            messages.success(request, 'Company profile updated successfully.')
            return redirect('companies:company_profile')
    else:
        form = CompanyProfileForm(instance=company)

    return render(request, 'companies/company_profile.html', {
        'form': form,
        'company': company,
    })


@login_required
def company_dashboard(request):
    """Company dashboard showing shortlisted students."""
    if request.user.role != 'company':
        messages.error(request, 'Only company accounts can access this dashboard.')
        return redirect('skills:marketplace')

    company = get_object_or_404(Company, user=request.user)
    shortlists = company.shortlists.all().select_related('student').order_by('-created_at')

    return render(request, 'companies/company_dashboard.html', {
        'company': company,
        'shortlists': shortlists,
    })


@login_required
def company_students(request):
    """Browse verified students for shortlisting."""
    if request.user.role != 'company':
        messages.error(request, 'Only company accounts can browse students.')
        return redirect('skills:marketplace')

    from django.contrib.auth import get_user_model
    User = get_user_model()

    query = request.GET.get('q', '')
    students = User.objects.filter(role='student', is_email_verified=True)

    if query:
        students = students.filter(
            Q(full_name__icontains=query)
            | Q(email__icontains=query)
            | Q(college__icontains=query)
            | Q(course__icontains=query)
        )

    # Exclude already shortlisted
    shortlisted_ids = Shortlist.objects.filter(
        company__user=request.user
    ).values_list('student_id', flat=True)
    students = students.exclude(id__in=shortlisted_ids).order_by('-date_joined')

    paginator = Paginator(students, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'companies/company_students.html', {
        'page_obj': page_obj,
        'query': query,
    })


@login_required
def shortlist_student(request, student_id):
    """Shortlist a student."""
    if request.user.role != 'company':
        messages.error(request, 'Only company accounts can shortlist students.')
        return redirect('skills:marketplace')

    from django.contrib.auth import get_user_model
    User = get_user_model()
    student = get_object_or_404(User, pk=student_id, role='student', is_email_verified=True)

    company = get_object_or_404(Company, user=request.user)

    # Check if already shortlisted
    if Shortlist.objects.filter(company=company, student=student).exists():
        messages.info(request, f'{student.full_name or student.email} is already shortlisted.')
        return redirect('companies:company_students')

    if request.method == 'POST':
        form = ShortlistForm(request.POST, company=company)
        if form.is_valid():
            form.save()
            messages.success(
                request,
                f'{student.full_name or student.email} has been shortlisted.'
            )
            return redirect('companies:company_dashboard')
    else:
        form = ShortlistForm(company=company)
        form.fields['student'].initial = student.id

    return render(request, 'companies/shortlist_student.html', {
        'form': form,
        'student': student,
    })


@login_required
def unshortlist_student(request, student_id):
    """Remove a student from shortlist."""
    if request.user.role != 'company':
        messages.error(request, 'Only company accounts can manage shortlists.')
        return redirect('skills:marketplace')

    company = get_object_or_404(Company, user=request.user)
    from django.contrib.auth import get_user_model
    User = get_user_model()
    student = get_object_or_404(User, pk=student_id, role='student')

    shortlist = get_object_or_404(Shortlist, company=company, student=student)

    if request.method == 'POST':
        shortlist.delete()
        messages.success(
            request,
            f'{student.full_name or student.email} removed from shortlist.'
        )
        return redirect('companies:company_dashboard')

    return render(request, 'companies/unshortlist_student.html', {
        'student': student,
    })


@staff_member_required
def admin_companies(request):
    """Admin view: list all companies."""
    companies = Company.objects.all().select_related('user').order_by('-created_at')
    paginator = Paginator(companies, 15)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'companies/admin_companies.html', {
        'page_obj': page_obj,
    })