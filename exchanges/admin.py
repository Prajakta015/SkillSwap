from django.contrib import admin
from .models import ExchangeRequest, Session, CreditTransaction, Review


@admin.register(ExchangeRequest)
class ExchangeRequestAdmin(admin.ModelAdmin):
    list_display = ('learner', 'teacher', 'listing', 'status', 'credits', 'created_at', 'responded_at')
    list_filter = ('status', 'created_at', 'responded_at')
    search_fields = ('learner__email', 'learner__full_name', 'teacher__email', 'teacher__full_name', 'listing__title')
    ordering = ('-created_at',)
    list_editable = ('status',)
    readonly_fields = ('created_at', 'responded_at')


@admin.register(Session)
class SessionAdmin(admin.ModelAdmin):
    list_display = ('exchange', 'scheduled_at', 'duration_minutes', 'status', 'created_at')
    list_filter = ('status', 'scheduled_at', 'created_at')
    search_fields = ('exchange__learner__email', 'exchange__teacher__email', 'exchange__listing__title')
    ordering = ('-scheduled_at',)
    list_editable = ('status',)


@admin.register(CreditTransaction)
class CreditTransactionAdmin(admin.ModelAdmin):
    list_display = ('student', 'amount', 'type', 'reference', 'created_at')
    list_filter = ('type', 'created_at')
    search_fields = ('student__email', 'student__full_name', 'reference')
    ordering = ('-created_at',)


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('reviewer', 'rated_student', 'rating', 'created_at')
    list_filter = ('rating', 'created_at')
    search_fields = ('reviewer__email', 'rated_student__email', 'comment')
    ordering = ('-created_at',)