import uuid
from datetime import timedelta
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.validators import FileExtensionValidator

class Coach(models.Model):
    affa_id = models.CharField(max_length=24, unique=True, editable=False)
    first_name=models.CharField(max_length=100); last_name=models.CharField(max_length=100); father_name=models.CharField(max_length=100, blank=True)
    birth_date=models.DateField(null=True, blank=True); fin_reference=models.CharField(max_length=32, blank=True, db_index=True)
    phone=models.CharField(max_length=40, blank=True); email=models.EmailField(blank=True); region=models.CharField(max_length=100, blank=True, db_index=True)
    club=models.CharField(max_length=180, blank=True); notes=models.TextField(blank=True)
    is_deleted=models.BooleanField(default=False); created_at=models.DateTimeField(auto_now_add=True); updated_at=models.DateTimeField(auto_now=True)
    created_by=models.ForeignKey(User,null=True,blank=True,on_delete=models.SET_NULL,related_name='created_coaches')
    def save(self,*args,**kwargs):
        if not self.affa_id: self.affa_id='AFFA-'+uuid.uuid4().hex[:10].upper()
        super().save(*args,**kwargs)
    @property
    def full_name(self): return f'{self.first_name} {self.last_name}'.strip()
    @property
    def current_license(self): return self.licenses.order_by('-issue_date','-id').first()
    def __str__(self): return f'{self.affa_id} — {self.full_name}'

class License(models.Model):
    coach=models.ForeignKey(Coach,on_delete=models.PROTECT,related_name='licenses')
    category=models.CharField(max_length=40); license_number=models.CharField(max_length=80,blank=True)
    issue_date=models.DateField(); expiry_date=models.DateField(editable=False)
    created_at=models.DateTimeField(auto_now_add=True); created_by=models.ForeignKey(User,null=True,on_delete=models.SET_NULL)
    class Meta: ordering=['-issue_date','-id']
    def save(self,*args,**kwargs):
        # Three calendar years; preserve month/day where possible (Feb 29 -> Feb 28).
        from datetime import date
        try: self.expiry_date=self.issue_date.replace(year=self.issue_date.year+3)
        except ValueError: self.expiry_date=self.issue_date.replace(year=self.issue_date.year+3,day=28)
        super().save(*args,**kwargs)
    @property
    def status(self):
        today=timezone.localdate()
        if self.expiry_date < today: return 'expired'
        if self.expiry_date <= today+timedelta(days=30): return 'expiring'
        return 'active'

class CoachDocument(models.Model):
    coach=models.ForeignKey(Coach,on_delete=models.CASCADE,related_name='documents')
    title=models.CharField(max_length=180); file=models.FileField(upload_to='coach-documents/%Y/%m/',validators=[FileExtensionValidator(['pdf','png','jpg','jpeg','doc','docx','xlsx'])])
    uploaded_at=models.DateTimeField(auto_now_add=True); uploaded_by=models.ForeignKey(User,null=True,on_delete=models.SET_NULL)

class CustomField(models.Model):
    FIELD_TYPES=[('text','Mətn'),('date','Tarix'),('number','Rəqəm'),('email','E-poçt'),('phone','Telefon')]
    name=models.CharField(max_length=80,unique=True); slug=models.SlugField(max_length=90,unique=True); field_type=models.CharField(max_length=12,choices=FIELD_TYPES,default='text'); is_active=models.BooleanField(default=True); created_at=models.DateTimeField(auto_now_add=True)
    def __str__(self): return self.name
class CustomFieldValue(models.Model):
    coach=models.ForeignKey(Coach,on_delete=models.CASCADE,related_name='custom_values'); field=models.ForeignKey(CustomField,on_delete=models.PROTECT); value=models.TextField(blank=True)
    class Meta: unique_together=[('coach','field')]
class AuditLog(models.Model):
    actor=models.ForeignKey(User,null=True,on_delete=models.SET_NULL); action=models.CharField(max_length=80); object_type=models.CharField(max_length=80); object_id=models.CharField(max_length=80); details=models.JSONField(default=dict,blank=True); ip_address=models.GenericIPAddressField(null=True,blank=True); created_at=models.DateTimeField(auto_now_add=True)
    class Meta: ordering=['-created_at']
class ImportBatch(models.Model):
    STATUS=[('review','Yoxlama gözləyir'),('committed','Təsdiqlənib'),('failed','Xəta')]
    file=models.FileField(upload_to='imports/%Y/%m/'); original_name=models.CharField(max_length=255); status=models.CharField(max_length=12,choices=STATUS,default='review'); rows_total=models.PositiveIntegerField(default=0); rows_valid=models.PositiveIntegerField(default=0); errors=models.JSONField(default=list,blank=True); uploaded_by=models.ForeignKey(User,null=True,on_delete=models.SET_NULL); created_at=models.DateTimeField(auto_now_add=True)
