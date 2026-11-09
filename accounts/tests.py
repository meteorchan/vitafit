from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import User


class RegistrasiLoginTest(TestCase):
    def setUp(self):
        cache.clear()
        self.user = User(email="lama@vitafit.id", first_name="Lama")
        self.user.set_password("RahasiaKuat#1")
        self.user.save()

    def data_registrasi(self, **kw):
        data = {
            "first_name": "Budi", "last_name": "Santoso", "email": "budi@vitafit.id",
            "password": "RahasiaKuat#1", "confirm_password": "RahasiaKuat#1",
            "goal": "weight_loss", "dietary_preference": "none", "fitness_level": "beginner",
        }
        data.update(kw)
        return data

    def test_registrasi_berhasil_dan_login_otomatis(self):
        resp = self.client.post(reverse("signup"), self.data_registrasi())
        self.assertRedirects(resp, "/")
        u = User.objects.get(email="budi@vitafit.id")
        self.assertEqual(u.username, "budi")
        self.assertTrue(u.check_password("RahasiaKuat#1"))
        self.assertNotEqual(u.password, "RahasiaKuat#1")  # tersimpan dalam bentuk hash

    def test_registrasi_email_duplikat_ditolak(self):
        resp = self.client.post(reverse("signup"), self.data_registrasi(email="lama@vitafit.id"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "sudah terdaftar")

    def test_registrasi_konfirmasi_password_tidak_sama(self):
        resp = self.client.post(reverse("signup"), self.data_registrasi(confirm_password="BedaSendiri#2"))
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(User.objects.filter(email="budi@vitafit.id").exists())

    def test_registrasi_password_terlalu_pendek(self):
        resp = self.client.post(reverse("signup"), self.data_registrasi(password="abc12", confirm_password="abc12"))
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(User.objects.filter(email="budi@vitafit.id").exists())

    def test_login_valid(self):
        resp = self.client.post(reverse("signin"), {"email": "lama@vitafit.id", "password": "RahasiaKuat#1"})
        self.assertRedirects(resp, "/")

    def test_login_password_salah(self):
        resp = self.client.post(reverse("signin"), {"email": "lama@vitafit.id", "password": "salah"})
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "tidak valid")

    def test_keep_me_signed_in_7_hari(self):
        self.client.post(reverse("signin"), {"email": "lama@vitafit.id", "password": "RahasiaKuat#1", "remember_me": "on"})
        self.assertAlmostEqual(self.client.session.get_expiry_age(), 7 * 24 * 3600, delta=5)

    def test_redirect_next_ke_domain_lain_diblokir(self):
        resp = self.client.post(reverse("signin") + "?next=https://evil.com",
                                {"email": "lama@vitafit.id", "password": "RahasiaKuat#1"})
        self.assertRedirects(resp, "/", fetch_redirect_response=False)

    def test_logout_harus_post(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse("signout")).status_code, 405)
        self.assertRedirects(self.client.post(reverse("signout")), "/")

    def test_update_profil_dan_bmi(self):
        self.client.force_login(self.user)
        resp = self.client.post(reverse("profile"), {
            "first_name": "Lama", "last_name": "Baru", "goal": "muscle_gain",
            "dietary_preference": "none", "fitness_level": "intermediate",
            "age": 22, "weight_kg": 70, "height_cm": 175})
        self.assertRedirects(resp, reverse("profile"))
        self.user.refresh_from_db()
        self.assertEqual(self.user.bmi, 22.9)

    # ---------- pengujian keamanan tambahan ----------
    def test_redirect_next_protocol_relative_diblokir(self):
        resp = self.client.post(reverse("signin") + "?next=//evil.com",
                                {"email": "lama@vitafit.id", "password": "RahasiaKuat#1"})
        self.assertRedirects(resp, "/", fetch_redirect_response=False)

    def test_redirect_next_backslash_diblokir(self):
        resp = self.client.post(reverse("signin") + "?next=/\\evil.com",
                                {"email": "lama@vitafit.id", "password": "RahasiaKuat#1"})
        self.assertRedirects(resp, "/", fetch_redirect_response=False)

    def test_redirect_next_internal_diizinkan(self):
        resp = self.client.post(reverse("signin") + "?next=/my-activity/",
                                {"email": "lama@vitafit.id", "password": "RahasiaKuat#1"})
        self.assertRedirects(resp, "/my-activity/", fetch_redirect_response=False)

    def test_registrasi_next_ke_domain_lain_diblokir(self):
        resp = self.client.post(reverse("signup") + "?next=https://evil.com", self.data_registrasi())
        self.assertRedirects(resp, "/", fetch_redirect_response=False)

    def test_registrasi_awalan_email_sama_tetap_bisa(self):
        self.client.post(reverse("signup"), self.data_registrasi(email="lama@domainlain.com"))
        baru = User.objects.get(email="lama@domainlain.com")
        self.assertEqual(baru.username, "lama1")

    def test_registrasi_email_duplikat_beda_huruf_besar(self):
        resp = self.client.post(reverse("signup"), self.data_registrasi(email="LAMA@VitaFit.id"))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(User.objects.filter(email__iexact="lama@vitafit.id").count(), 1)

    def test_login_email_huruf_besar(self):
        resp = self.client.post(reverse("signin"), {"email": "LAMA@VitaFit.ID", "password": "RahasiaKuat#1"})
        self.assertRedirects(resp, "/")

    @override_settings(LOGIN_MAX_ATTEMPTS=5)
    def test_login_dikunci_setelah_5_kali_gagal(self):
        for _ in range(5):
            self.client.post(reverse("signin"), {"email": "lama@vitafit.id", "password": "salah"})
        # password benar pun ditolak selama masa kunci
        resp = self.client.post(reverse("signin"), {"email": "lama@vitafit.id", "password": "RahasiaKuat#1"})
        self.assertEqual(resp.status_code, 429)
        self.assertContains(resp, "Terlalu banyak percobaan", status_code=429)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_login_berhasil_mereset_hitungan_gagal(self):
        for _ in range(4):
            self.client.post(reverse("signin"), {"email": "lama@vitafit.id", "password": "salah"})
        self.client.post(reverse("signin"), {"email": "lama@vitafit.id", "password": "RahasiaKuat#1"})
        self.client.post(reverse("signout"))
        self.client.post(reverse("signin"), {"email": "lama@vitafit.id", "password": "salah"})
        resp = self.client.post(reverse("signin"), {"email": "lama@vitafit.id", "password": "RahasiaKuat#1"})
        self.assertRedirects(resp, "/")

    def test_profil_berat_negatif_ditolak(self):
        self.client.force_login(self.user)
        resp = self.client.post(reverse("profile"), {
            "first_name": "Lama", "last_name": "", "goal": "energy", "dietary_preference": "none",
            "fitness_level": "beginner", "age": 22, "weight_kg": -70, "height_cm": 175})
        self.assertEqual(resp.status_code, 200)
        self.user.refresh_from_db()
        self.assertIsNone(self.user.weight_kg)
