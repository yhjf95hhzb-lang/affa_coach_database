import csv, os
from datetime import date
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import HttpResponse, FileResponse, Http404
from django.shortcuts import render, redirect, get_object_or_404
from django.utils.text import slugify
from django.views.decorators.http import require_POST
from .models import Coach, License, CoachDocument, CustomField, CustomFieldValue, AuditLog, ImportBatch

def audit(request, action, obj, details=None):
    AuditLog.objects.create(actor=request.user if request.user.is_authenticated else None, action=action, object_type=obj.__class__.__name__, object_id=str(obj.pk), details=details or {}, ip_address=request.META.get('REMOTE_ADDR'))
def coach_form(request, coach=None):
    fields=list(CustomField.objects.filter(is_active=True))
    if request.method=='POST':
        data=request.POST
        required=['first_name','last_name']
        if not all(data.get(k,'').strip() for k in required): return render(request,'registry/coach_form.html',{'coach':coach,'fields':fields,'error':'Ad və soyad mütləqdir.'})
        fin=data.get('fin_reference','').strip()
        dup=Coach.objects.filter(is_deleted=False).exclude(pk=coach.pk if coach else None).filter(Q(fin_reference=fin)&~Q(fin_reference='')) if fin else Coach.objects.none()
        if dup.exists(): return render(request,'registry/coach_form.html',{'coach':coach,'fields':fields,'error':f'FIN üzrə mümkün dublikat tapıldı: {dup.first().affa_id}. Əvvəl yoxlayın.'})
        c=coach or Coach(created_by=request.user)
        for k in ['first_name','last_name','father_name','fin_reference','phone','email','region','club','notes']:
            setattr(c,k,data.get(k,'').strip())
        bd=data.get('birth_date') or None
        c.birth_date=bd; c.save()
        for f in fields: CustomFieldValue.objects.update_or_create(coach=c,field=f,defaults={'value':data.get('custom_'+str(f.id),'').strip()})
        audit(request,'coach_saved',c,{'affa_id':c.affa_id})
        messages.success(request,'Məşqçi məlumatları yadda saxlanıldı.')
        return redirect('coach_detail',pk=c.pk)
    vals={v.field_id:v.value for v in coach.custom_values.all()} if coach else {}
    return render(request,'registry/coach_form.html',{'coach':coach,'fields':fields,'values':vals})
@login_required
def dashboard(request):
    coaches=Coach.objects.filter(is_deleted=False); licenses=License.objects.filter(coach__is_deleted=False)
    stats={'coaches':coaches.count(),'active':sum(x.status=='active' for x in licenses),'expiring':sum(x.status=='expiring' for x in licenses),'expired':sum(x.status=='expired' for x in licenses),'docs':CoachDocument.objects.count()}
    return render(request,'registry/dashboard.html',{'stats':stats,'recent':coaches.order_by('-created_at')[:8]})
@login_required
def coach_list(request):
    qs=Coach.objects.filter(is_deleted=False).prefetch_related('licenses'); q=request.GET.get('q','').strip(); region=request.GET.get('region','').strip()
    if q: qs=qs.filter(Q(affa_id__icontains=q)|Q(first_name__icontains=q)|Q(last_name__icontains=q)|Q(fin_reference__icontains=q)|Q(phone__icontains=q)|Q(club__icontains=q))
    if region: qs=qs.filter(region__icontains=region)
    return render(request,'registry/coach_list.html',{'coaches':qs.order_by('last_name','first_name'),'q':q,'region':region,'fields':CustomField.objects.filter(is_active=True)})
@login_required
def coach_create(request): return coach_form(request)
@login_required
def coach_edit(request,pk): return coach_form(request,get_object_or_404(Coach,pk=pk,is_deleted=False))
@login_required
@require_POST
def coach_restore(request,pk):
    c=get_object_or_404(Coach,pk=pk,is_deleted=True); c.is_deleted=False; c.save(update_fields=['is_deleted','updated_at']); audit(request,'coach_restored',c); messages.success(request,'Məşqçi reyestrə bərpa edildi.'); return redirect('coach_detail',pk=c.pk)

@login_required
def coach_detail(request,pk): return render(request,'registry/coach_detail.html',{'coach':get_object_or_404(Coach,pk=pk,is_deleted=False)})
@login_required
@require_POST
def coach_delete(request,pk):
    c=get_object_or_404(Coach,pk=pk); c.is_deleted=True; c.save(update_fields=['is_deleted','updated_at']); audit(request,'coach_soft_deleted',c); messages.success(request,'Məşqçi arxivə köçürüldü.'); return redirect('coach_list')
@login_required
def license_list(request):
    qs=License.objects.filter(coach__is_deleted=False).select_related('coach')
    status=request.GET.get('status')
    if status in ('active','expiring','expired'): qs=[x for x in qs if x.status==status]
    return render(request,'registry/license_list.html',{'licenses':qs,'status':status})
@login_required
def license_create(request):
    coaches=Coach.objects.filter(is_deleted=False).order_by('last_name')
    if request.method=='POST':
        c=get_object_or_404(Coach,pk=request.POST.get('coach'),is_deleted=False)
        try: issued=date.fromisoformat(request.POST.get('issue_date',''))
        except ValueError: return render(request,'registry/license_form.html',{'coaches':coaches,'error':'Verilmə tarixini düzgün daxil edin.'})
        lic=License.objects.create(coach=c,category=request.POST.get('category','').strip(),license_number=request.POST.get('license_number','').strip(),issue_date=issued,created_by=request.user)
        audit(request,'license_issued',lic,{'expiry_date':lic.expiry_date.isoformat()}); messages.success(request,f'Lisenziya yaradıldı. Bitmə tarixi: {lic.expiry_date}.'); return redirect('coach_detail',pk=c.pk)
    return render(request,'registry/license_form.html',{'coaches':coaches})
@login_required
def import_page(request): return render(request,'registry/imports.html',{'batches':ImportBatch.objects.order_by('-created_at')[:30]})
@login_required
def import_upload(request):
    if request.method!='POST' or not request.FILES.get('file'): return redirect('import_page')
    f=request.FILES['file']; batch=ImportBatch.objects.create(file=f,original_name=f.name,uploaded_by=request.user)
    errors=[]; valid=0; total=0
    try:
        if f.name.lower().endswith('.csv'):
            content=f.read().decode('utf-8-sig').splitlines(); rows=list(csv.DictReader(content))
        elif f.name.lower().endswith('.xlsx'):
            from openpyxl import load_workbook
            wb=load_workbook(f,data_only=True,read_only=True); ws=wb.active; it=ws.iter_rows(values_only=True); headers=[str(x).strip() if x is not None else '' for x in next(it)]; rows=[dict(zip(headers,r)) for r in it]
        else: raise ValueError('Yalnız CSV və XLSX faylları qəbul edilir.')
        total=len(rows)
        # Import is deliberately staged: no coach records are committed automatically.
        for i,row in enumerate(rows, start=2):
            if not row.get('first_name') or not row.get('last_name'): errors.append({'row':i,'error':'first_name və last_name tələb olunur'})
            else: valid+=1
        batch.rows_total=total; batch.rows_valid=valid; batch.errors=errors; batch.save()
    except Exception as e:
        batch.status='failed'; batch.errors=[{'error':str(e)}]; batch.save()
    audit(request,'import_staged',batch,{'file':f.name,'rows':batch.rows_total,'valid':batch.rows_valid})
    messages.info(request,f'Fayl yoxlama mərhələsinə əlavə edildi: {batch.rows_valid}/{batch.rows_total} uyğun sətir. Heç bir qeyd avtomatik bazaya yazılmadı.')
    return redirect('import_page')
@login_required
def export_csv(request):
    qs=Coach.objects.filter(is_deleted=False).order_by('last_name'); response=HttpResponse(content_type='text/csv; charset=utf-8'); response['Content-Disposition']='attachment; filename="affa_coaches.csv"'; response.write('\ufeff'); w=csv.writer(response)
    fields=list(CustomField.objects.filter(is_active=True)); w.writerow(['AFFA ID','first_name','last_name','father_name','birth_date','fin_reference','phone','email','region','club']+[x.name for x in fields])
    for c in qs:
        vals={v.field_id:v.value for v in c.custom_values.all()}; w.writerow([c.affa_id,c.first_name,c.last_name,c.father_name,c.birth_date or '',c.fin_reference,c.phone,c.email,c.region,c.club]+[vals.get(x.id,'') for x in fields])
    audit(request,'coach_export',qs.first() if qs.exists() else Coach(first_name='export',last_name='empty'),{'count':qs.count()}); return response
@login_required
def custom_fields(request):
    if request.method=='POST':
        name=request.POST.get('name','').strip(); typ=request.POST.get('field_type','text')
        if name:
            slug=slugify(name)[:80] or 'field'
            base=slug; n=2
            while CustomField.objects.filter(slug=slug).exists(): slug=f'{base}-{n}'; n+=1
            f=CustomField.objects.create(name=name,slug=slug,field_type=typ); audit(request,'custom_field_created',f)
        return redirect('custom_fields')
    return render(request,'registry/custom_fields.html',{'fields':CustomField.objects.all().order_by('name')})
@login_required
@require_POST
def document_upload(request,pk):
    coach=get_object_or_404(Coach,pk=pk,is_deleted=False)
    f=request.FILES.get('file'); title=request.POST.get('title','').strip()
    if not f or not title:
        messages.error(request,'Sənəd adı və fayl mütləqdir.'); return redirect('coach_detail',pk=pk)
    if f.size > 15*1024*1024:
        messages.error(request,'Fayl ölçüsü 15 MB-dan çox ola bilməz.'); return redirect('coach_detail',pk=pk)
    doc=CoachDocument.objects.create(coach=coach,title=title,file=f,uploaded_by=request.user)
    audit(request,'document_uploaded',doc,{'coach_id':coach.pk,'filename':f.name})
    messages.success(request,'Sənəd yükləndi.'); return redirect('coach_detail',pk=pk)

@login_required
@require_POST
def document_download(request,pk):
    d=get_object_or_404(CoachDocument,pk=pk)
    if not d.file: raise Http404
    audit(request,'document_accessed',d)
    return FileResponse(d.file.open('rb'),as_attachment=True,filename=os.path.basename(d.file.name))
