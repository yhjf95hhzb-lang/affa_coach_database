from datetime import date
from django.test import TestCase
from django.contrib.auth.models import User
from .models import Coach, License
class CoachLicenseTests(TestCase):
    def test_affa_id_is_generated_and_unique(self):
        a=Coach.objects.create(first_name='A',last_name='B')
        b=Coach.objects.create(first_name='C',last_name='D')
        self.assertTrue(a.affa_id.startswith('AFFA-')); self.assertNotEqual(a.affa_id,b.affa_id)
    def test_license_expiry_three_calendar_years(self):
        u=User.objects.create_user('admin',password='StrongPass123!')
        c=Coach.objects.create(first_name='A',last_name='B')
        l=License.objects.create(coach=c,category='B',issue_date=date(2024,5,15),created_by=u)
        self.assertEqual(l.expiry_date,date(2027,5,15))
    def test_leap_day_expiry(self):
        u=User.objects.create_user('admin2',password='StrongPass123!')
        c=Coach.objects.create(first_name='A',last_name='B')
        l=License.objects.create(coach=c,category='B',issue_date=date(2024,2,29),created_by=u)
        self.assertEqual(l.expiry_date,date(2027,2,28))
