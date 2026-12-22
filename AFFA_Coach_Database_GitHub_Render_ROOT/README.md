# AFFA Coach Database — self-hosted application

Bu paket kliklənən maket deyil: Django server tətbiqi, PostgreSQL verilənlər bazası, istifadəçi autentifikasiyası, məşqçi CRUD, unikal AFFA ID, FIN üzrə ilkin dublikat yoxlaması, lisenziya tarixçəsi və 3 təqvim ili bitmə hesablaması, status filtri, CSV/XLSX idxalının staging mərhələsi, CSV ixracı, xüsusi sahə tərifləri, audit jurnalı və mobilə uyğun interfeys ehtiva edir.

**Vacib:** ZIP-in içində public internetdə artıq yayımlanmış server yoxdur. Serveri işlətmək üçün domen/VPS, DNS və HTTPS reverse proxy konfiqurasiyası lazımdır. Bunlar istifadəçinin hosting hesabına giriş olmadan mənim tərəfimdən yayımlana bilməz. Bu buraxılış AFFA-nın istehsal məlumatları ilə istifadəyə başlamazdan əvvəl təhlükəsizlik və qəbul sınaqlarından keçirilməli olan self-hosted tətbiq bazasıdır; aşağıda “hələ tamamlanmalı” bölməsində göstərilən funksiyalar hazır deyil və mövcud kimi təqdim edilmir.

## Daxil olan funksiyalar
- Admin hesabı ilə giriş (Django auth); `/admin/` üzərindən istifadəçi və qrup icazələrinin idarəsi.
- Məşqçi profilləri: AFFA ID avtomatik unikal yaradılır; şəxsi və əlaqə məlumatları; yumşaq arxivləmə.
- FIN üzrə mümkün dublikat xəbərdarlığı.
- Lisenziya qeydləri immutable tarixçə kimi saxlanır; bitmə tarixi faktiki verilmə tarixindən 3 təqvim ili sonra hesablanır; aktiv / 30 gün ərzində bitən / bitmiş statusları.
- CSV və XLSX fayllarının staging yoxlaması; yükləmə zamanı master məşqçi cədvəlinə avtomatik yazılmır.
- CSV ixracı, konfiqurasiya olunan xüsusi sahə tərifləri, audit qeydləri.
- Şəxsi media volume və login tələb edən sənəd yükləmə endpoint-i (sənədlər admin panelindən məşqçiyə bağlanır).
- Responsive web UI.

## Hələ tamamlanmalı / bu paketdə aktiv deyil
Google Forms/Sheets OAuth inteqrasiyası; OCR/AI extraction və təsdiq workflow-u; staging sətrlərinin admin tərəfindən master bazaya təsdiqli köçürülməsi və sütun mapping UI; e-poçt/SMS/push bildiriş göndərişi və scheduler; coach hesabları; iOS/Android native tətbiqlər; secure expiring share link; xüsusi sahə dəyərlərinin tam inline spreadsheet redaktəsi və sahə silinməsi/rename workflow-u; MFA; avtomatlaşdırılmış backup/restore sınaqları; tam RBAC matrisi və security penetration test. Bunlar üçüncü tərəf açarları və əlavə implementasiya tələb edir.

## Lokal yoxlama
Python 3.12 tələb olunur.

```bash
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Lokal SQLite istifadə olunur. `http://127.0.0.1:8000/` ünvanına daxil olun.

## VPS-də public yerləşdirmə (Docker)
1. Ubuntu VPS hazırlayın; domenin A/AAAA qeydlərini VPS IP ünvanına yönəldin.
2. ZIP-i serverə köçürüb açın.
3. `.env.example` faylını `.env` adı ilə kopyalayın; güclü random `DJANGO_SECRET_KEY`, unikal `POSTGRES_PASSWORD`, `DJANGO_ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS` dəyərlərini daxil edin. `.env` faylını heç vaxt paylaşmayın və Git-ə yükləməyin.
4. `docker compose up -d --build` işlədin.
5. `docker compose exec web python manage.py createsuperuser` ilə ilk admin yaradın.
6. Nginx/Caddy-ni reverse proxy kimi 127.0.0.1:8000-a yönəldin və Let's Encrypt TLS aktiv edin. Public internetə yalnız HTTPS reverse proxy-ni açın; PostgreSQL portunu açmayın.
7. Fayl və DB backup siyasəti qurun, bərpa testini edin, log/monitorinq əlavə edin.

## Məlumat importu
CSV/XLSX başlıq adları: `first_name`, `last_name`, `father_name`, `birth_date`, `fin_reference`, `phone`, `email`, `region`, `club`. Hazırkı import endpoint-i faylı staging növbəsinə alır və ilkin tələb olunan sütunları yoxlayır; master bazaya yazma əməliyyatı qəsdən aktiv edilməyib.

## Təhlükəsizlik qeydləri
FIN və şəxsiyyət məlumatları həssasdır. Real şəxsi məlumatları daxil etməzdən əvvəl AFFA-nın hüquq və informasiya təhlükəsizliyi komandası ilə hüquqi əsas, giriş səlahiyyətləri, şifrələmə, retention, audit, backup, incident response və hosting regionunu təsdiqləyin. Fayl storage üçün hazırkı Docker volume server diskində saxlanılır; production üçün encrypted volume/object storage və malware scanning tövsiyə olunur.


## GitHub + Render yerləşdirməsi

Bu repo Render üçün `render.yaml` və `DATABASE_URL` dəstəyi ilə konfiqurasiya edilib.

1. ZIP-i açın və `affa_coach_database` qovluğunun içindəkiləri GitHub-da yeni, private repository-yə yükləyin. `.env` və real məşqçi məlumatlarını GitHub-a yükləməyin.
2. Render hesabında **New → Blueprint** seçin və GitHub repository-ni qoşun. `render.yaml` web servisini yaradır.
3. Render Dashboard-da ayrıca **PostgreSQL** database yaradın. Database-in **Internal Database URL** dəyərini web service-in `DATABASE_URL` environment variable sahəsinə əlavə edin.
4. Web service üçün `DJANGO_SECRET_KEY` avtomatik yaradılır. `DJANGO_DEBUG=0` saxlayın.
5. Deploy bitdikdən sonra `/healthz/` cavabının `ok` olduğunu yoxlayın.
6. Render Shell açıb `python manage.py createsuperuser` işlədin və admin hesabı yaradın.
7. Fayl yükləmələri üçün Render disk mount-u aktiv saxlayın. Bu disk ödənişli web service planı tələb edir; disk olmadan lokal media faylları redeploy zamanı itə bilər.
8. Database backup/PITR planını ayrıca aktiv edin və bərpa sınağı aparın.

**Qeyd:** Render-də deploy etmək tətbiqin bütün AFFA tələblərinin tamamlandığı demək deyil. Google Forms/Sheets, OCR təsdiq axını, bildiriş göndərişi, tam role matrix, təhlükəsiz paylaşım linkləri və native mobil tətbiqlər bu versiyada hələ implementasiya edilməyib. Real FIN və şəxsiyyət məlumatlarını daxil etməzdən əvvəl təhlükəsizlik, hüquqi uyğunluq və backup yoxlamaları aparılmalıdır.
