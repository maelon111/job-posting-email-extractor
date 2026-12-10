from pathlib import Path
import unittest
from job_email_extractor import extract, find_emails, rank, is_service_address, asks_for_email_application
from job_email_extractor.__main__ import main


class Test(unittest.TestCase):
    def test_html_mailto_and_service_dropped(self):
        r = extract(Path('exemples/offre-fr.html').read_text(encoding='utf-8'))
        self.assertEqual(r['email'], 'recrutement@exemple-pme.be')
        self.assertEqual(r['all'], ['recrutement@exemple-pme.be'])
        self.assertTrue(r['apply_by_email'])
        self.assertEqual(r['kind'], 'recruiting')

    def test_disguised(self):
        r = extract(Path('exemples/posting-en.txt').read_text(encoding='utf-8'))
        self.assertEqual(r['email'], 'careers@example-startup.ie')
        self.assertIn('hello@example-startup.ie', r['all'])
        self.assertNotIn('press@example-startup.ie', r['all'])
        self.assertTrue(r['apply_by_email'])

    def test_disguise_variants(self):
        for t in ('jobs(at)firma.de', 'jobs (at) firma (dot) de', 'jobs AT firma DOT de', 'jobs @ firma . de',
                  'jobs&#64;firma&#46;de', 'jobs[arobase]firma[point]de'):
            self.assertEqual(find_emails(t), ['jobs@firma.de'], t)

    def test_cloudflare(self):
        key, email = 0x42, 'hr@acme.com'
        enc = '%02x' % key + ''.join('%02x' % (ord(c) ^ key) for c in email)
        self.assertEqual(find_emails(f'<a class="__cf_email__" data-cfemail="{enc}">[email&#160;protected]</a>'), [email])

    def test_service(self):
        for e in ('noreply@x.com', 'privacy@x.com', 'datenschutz@x.de', 'dpo@x.fr', 'sales@x.com', 'logo@2x.png'):
            self.assertTrue(is_service_address(e), e)
        self.assertFalse(is_service_address('anna.peeters@x.be'))

    def test_rank_and_domain(self):
        self.assertEqual(rank('bewerbung@x.de'), 0)
        self.assertEqual(rank('info@x.de'), 1)
        self.assertEqual(rank('anna.peeters@x.be'), 2)
        self.assertEqual(rank('customer.care@x.com'), 3)
        self.assertEqual(find_emails('anna@other.com, marc@acme.be', company_domain='acme.be')[0], 'marc@acme.be')

    def test_wording(self):
        self.assertTrue(asks_for_email_application('Bitte senden Sie Ihre Unterlagen per E-Mail an jobs@firma.de'))
        self.assertTrue(asks_for_email_application('Stuur je cv naar vacatures@bedrijf.nl'))
        self.assertTrue(asks_for_email_application('Envía tu CV a empleo@empresa.es'))
        self.assertFalse(asks_for_email_application('Apply on our careers portal. Contact: info@x.com'))

    def test_nothing(self):
        self.assertEqual(extract('Apply on our website.'), {'email': None, 'all': [], 'apply_by_email': False, 'kind': None})

    def test_cli(self):
        self.assertEqual(main(['exemples/offre-fr.html', '--json']), 0)


if __name__ == '__main__':
    unittest.main()
