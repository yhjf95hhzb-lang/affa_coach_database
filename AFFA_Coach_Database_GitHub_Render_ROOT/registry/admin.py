from django.contrib import admin
from .models import Coach, License, CoachDocument, CustomField, CustomFieldValue, AuditLog, ImportBatch
class LicenseInline(admin.TabularInline): model=License; extra=0; readonly_fields=('expiry_date','created_at')
class DocumentInline(admin.TabularInline): model=CoachDocument; extra=0; readonly_fields=('uploaded_at',)
@admin.register(Coach)
class CoachAdmin(admin.ModelAdmin): list_display=('affa_id','first_name','last_name','region','club','is_deleted'); search_fields=('affa_id','first_name','last_name','fin_reference','phone'); list_filter=('region','is_deleted'); inlines=[LicenseInline,DocumentInline]
admin.site.register([License,CoachDocument,CustomField,CustomFieldValue,AuditLog,ImportBatch])
