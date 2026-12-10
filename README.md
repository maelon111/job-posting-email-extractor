# job-posting-email-extractor

Find the address to apply to in a job posting, and tell whether the posting actually asks for applications by e-mail.

Most job postings that show an e-mail address show several: the recruiter, a general inbox, the DPO in the privacy
footer, a no-reply sender, sometimes press or sales. Taking the first match sends a CV to the wrong inbox. This
library keeps the addresses that read applications, puts the recruiting one first, and reads the address even when
it is disguised.

Python, no dependency, MIT.

```bash
pip install git+https://github.com/maelon111/job-posting-email-extractor
job-email-extractor posting.html
# posting.html: recrutement@exemple-pme.be (recruiting; asks for e-mail applications)
```

```python
from job_email_extractor import extract

extract(html_or_text, company_domain="exemple-pme.be")
# {'email': 'recrutement@exemple-pme.be', 'all': ['recrutement@exemple-pme.be'],
#  'apply_by_email': True, 'kind': 'recruiting'}
```

## What it handles

| Case | Example | Result |
|---|---|---|
| `mailto:` links, HTML entities | `jobs&#64;firma&#46;de` | `jobs@firma.de` |
| Disguised addresses | `careers [at] acme [dot] ie`, `jobs(at)firma.de`, `jobs @ firma . de`, `[arobase]` / `[point]` | read |
| Cloudflare email protection | `<a data-cfemail="…">[email protected]</a>` | decoded |
| Service addresses | `no-reply@`, `privacy@`, `datenschutz@`, `dpo@`, `press@`, `sales@`, `support@`, `logo@2x.png` | dropped |
| Ranking | `bewerbung@` / `recrutement@` / `careers@` → `info@` → `anna.peeters@` → `customer.care@` | best first |
| Employer domain | `company_domain="acme.be"` | its own addresses before others of the same rank |
| "Apply by e-mail" wording | EN, FR, DE, NL, ES ("Bewerbung per E-Mail an", "stuur je cv naar", "envía tu CV a"…) | `apply_by_email: True` |

`kind` is `recruiting`, `general`, `person` or `service`. An address of a person can be the hiring manager; the
library keeps it but ranks it after a recruiting or general inbox.

## Where these rules come from

Our team builds [JobSpeeder](https://jobspeeder.online), a job search assistant that sends applications by e-mail
from the candidate's own address. Its job collectors and its database apply the same filters to every posting before
an address is shown to anyone: an application sent to `dpo@` or `no-reply@` is lost, and a CV sent to `press@`
is worse than no application at all. We publish the rules so that anyone building a job board, a scraper or a
spreadsheet of openings can use them. JobSpeeder is the hosted version, with
[job offers that show the recruiter's address](https://jobspeeder.online/offres-email-recruteur); this library does
not call it and works fully offline.

## Limits

- It does not visit the employer's site. If the posting has no address, the result is `None`.
- An address found in a posting is not proof that the mailbox exists. Check before sending in bulk.
- Respect the posting: when it says "apply via our portal only", `apply_by_email` stays `False` and the address
  found (often `info@`) is better left alone.

## Tests

```bash
python3 -m unittest discover -s tests -t .
```

---

### En français

Trouve l'adresse à laquelle postuler dans une offre d'emploi (texte ou HTML), écarte les adresses qui ne lisent pas
les candidatures (no-reply, DPO, presse, ventes…), lit les adresses déguisées (`[at]`, `[arobase]`, Cloudflare) et
détecte si l'offre demande une candidature par e-mail, en français, anglais, allemand, néerlandais et espagnol. Ces
règles sont celles que notre équipe applique dans [JobSpeeder](https://jobspeeder.online), un assistant en recherche
d'emploi ; la bibliothèque fonctionne seule, sans appel à JobSpeeder.
