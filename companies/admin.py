from django.contrib import admin
from .models import Company, Shortlist


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ('company_name', 'user', 'industry', 'location', 'is_verified', 'created_at')
    list_filter = ('is_verified', 'industry', 'created_at')
    search_fields = ('company_name', 'user__email', 'user__full_name', 'industry')
    ordering = ('-created_at',)
    list_editable = ('is_verified',)


@admin.register(Shortlist)
class ShortlistAdmin(admin.ModelAdmin):
    list_display = ('company', 'student', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('company__company_name', 'student__email', 'student__full_name')
    ordering = ('-created_at',)