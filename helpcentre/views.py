from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.contrib.admin.views.decorators import staff_member_required
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.http import JsonResponse
from .models import (
    FAQ, FAQCategory,
    KnowledgeBaseArticle, KnowledgeBaseCategory,
    SupportTicket, SupportTicketReply,
)
from .forms import SupportTicketForm, SupportTicketReplyForm, AdminTicketResponseForm


# ---------- FAQ Views ----------

def faq_list(request):
    """Public FAQ listing with categories."""
    categories = FAQCategory.objects.filter(is_active=True).prefetch_related('faqs')
    featured_faqs = FAQ.objects.filter(is_active=True, is_featured=True)[:6]
    return render(request, 'helpcentre/faq_list.html', {
        'categories': categories,
        'featured_faqs': featured_faqs,
    })


def faq_category(request, slug):
    """FAQ items for a specific category."""
    category = get_object_or_404(FAQCategory, slug=slug, is_active=True)
    faqs = category.faqs.filter(is_active=True)
    return render(request, 'helpcentre/faq_category.html', {
        'category': category,
        'faqs': faqs,
    })


# ---------- Knowledge Base Views ----------

def kb_list(request):
    """Public knowledge base listing."""
    categories = KnowledgeBaseCategory.objects.filter(is_active=True).prefetch_related('articles')
    featured_articles = KnowledgeBaseArticle.objects.filter(is_published=True, is_featured=True)[:6]
    recent_articles = KnowledgeBaseArticle.objects.filter(is_published=True).order_by('-created_at')[:6]
    return render(request, 'helpcentre/kb_list.html', {
        'categories': categories,
        'featured_articles': featured_articles,
        'recent_articles': recent_articles,
    })


def kb_category(request, slug):
    """KB articles for a specific category."""
    category = get_object_or_404(KnowledgeBaseCategory, slug=slug, is_active=True)
    articles = category.articles.filter(is_published=True)
    paginator = Paginator(articles, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    return render(request, 'helpcentre/kb_category.html', {
        'category': category,
        'page_obj': page_obj,
    })


def kb_article(request, slug):
    """View a single KB article."""
    article = get_object_or_404(KnowledgeBaseArticle, slug=slug, is_published=True)
    article.view_count += 1
    article.save(update_fields=['view_count'])
    related = KnowledgeBaseArticle.objects.filter(
        category=article.category, is_published=True
    ).exclude(id=article.id)[:4]
    return render(request, 'helpcentre/kb_article.html', {
        'article': article,
        'related': related,
    })


# ---------- Support Ticket Views ----------

@login_required
def ticket_list(request):
    """List current user's support tickets."""
    tickets = request.user.support_tickets.all().order_by('-created_at')
    paginator = Paginator(tickets, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    return render(request, 'helpcentre/ticket_list.html', {'page_obj': page_obj})


@login_required
def ticket_create(request):
    """Create a new support ticket."""
    if request.method == 'POST':
        form = SupportTicketForm(request.POST)
        if form.is_valid():
            ticket = form.save(commit=False)
            ticket.user = request.user
            ticket.status = SupportTicket.STATUS_OPEN
            ticket.save()
            messages.success(request, f'Ticket #{ticket.id} submitted successfully.')
            return redirect('helpcentre:ticket_detail', pk=ticket.id)
    else:
        form = SupportTicketForm()
    return render(request, 'helpcentre/ticket_create.html', {'form': form})


@login_required
def ticket_detail(request, pk):
    """View a support ticket and its replies."""
    ticket = get_object_or_404(SupportTicket, pk=pk, user=request.user)
    replies = ticket.replies.all().select_related('user').order_by('created_at')

    if request.method == 'POST':
        form = SupportTicketReplyForm(request.POST)
        if form.is_valid():
            reply = form.save(commit=False)
            reply.ticket = ticket
            reply.user = request.user
            reply.is_admin_reply = False
            reply.save()
            # Mark ticket as awaiting admin if user replied
            if ticket.status == SupportTicket.STATUS_RESOLVED:
                ticket.status = SupportTicket.STATUS_OPEN
                ticket.save()
            messages.success(request, 'Reply sent.')
            return redirect('helpcentre:ticket_detail', pk=ticket.id)
    else:
        form = SupportTicketReplyForm()

    return render(request, 'helpcentre/ticket_detail.html', {
        'ticket': ticket,
        'replies': replies,
        'form': form,
    })


@staff_member_required
def admin_ticket_list(request):
    """Admin view: list all tickets."""
    status_filter = request.GET.get('status', '')
    category_filter = request.GET.get('category', '')

    tickets = SupportTicket.objects.all().select_related('user', 'resolved_by')

    if status_filter:
        tickets = tickets.filter(status=status_filter)
    if category_filter:
        tickets = tickets.filter(category=category_filter)

    tickets = tickets.order_by('-created_at')
    paginator = Paginator(tickets, 15)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'helpcentre/admin_ticket_list.html', {
        'page_obj': page_obj,
        'status_filter': status_filter,
        'category_filter': category_filter,
        'status_choices': SupportTicket.STATUS_CHOICES,
        'category_choices': SupportTicket.CATEGORY_CHOICES,
    })


@staff_member_required
def admin_ticket_detail(request, pk):
    """Admin view: view and respond to a ticket."""
    ticket = get_object_or_404(SupportTicket.objects.select_related('user', 'resolved_by'), pk=pk)

    if request.method == 'POST':
        form = AdminTicketResponseForm(request.POST, instance=ticket)
        if form.is_valid():
            ticket = form.save(commit=False)
            if ticket.status in [SupportTicket.STATUS_RESOLVED, SupportTicket.STATUS_CLOSED]:
                ticket.resolved_by = request.user
                ticket.resolved_at = timezone.now()
            ticket.save()
            messages.success(request, f'Ticket #{ticket.id} updated.')
            return redirect('helpcentre:admin_ticket_list')
    else:
        form = AdminTicketResponseForm(instance=ticket)

    replies = ticket.replies.all().select_related('user').order_by('created_at')
    reply_form = SupportTicketReplyForm()

    return render(request, 'helpcentre/admin_ticket_detail.html', {
        'ticket': ticket,
        'replies': replies,
        'form': form,
        'reply_form': reply_form,
    })


@staff_member_required
@require_POST
def admin_ticket_reply(request, pk):
    """Admin reply to a ticket."""
    ticket = get_object_or_404(SupportTicket, pk=pk)
    form = SupportTicketReplyForm(request.POST)
    if form.is_valid():
        reply = form.save(commit=False)
        reply.ticket = ticket
        reply.user = request.user
        reply.is_admin_reply = True
        reply.save()
        # Update ticket status
        if ticket.status == SupportTicket.STATUS_OPEN:
            ticket.status = SupportTicket.STATUS_IN_PROGRESS
            ticket.save()
        messages.success(request, 'Reply sent.')
    return redirect('helpcentre:admin_ticket_detail', pk=ticket.id)