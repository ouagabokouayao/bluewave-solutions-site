#!/usr/bin/env python3
"""Contrôle de conservation du socle A01 lors de l'intégration de l'accueil."""
import hashlib
import json
import re
import subprocess
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[2]
BASE = '70b683105ca2e660dc21076173d0f019fe6e1bd7'
ALLOWED = {'index.html', 'MANIFEST_SHA256.json', 'quality/scripts/update_manifest.py', '.github/workflows/site-quality.yml'}
# V03 est autorisée exclusivement dans renderStatus ; les données, filtres,
# cartes et parcours historiques restent contrôlés octet pour octet.
STATUS_BLOCK = re.compile(rb'  const renderStatus = \(status\) => \{.*?\n  const renderHome =', re.S)
# Retraits autorisés (PR 23) : seuls ces fichiers du socle peuvent manquer, à
# condition que le socle contienne exactement les octets épinglés ici. Ils ne
# peuvent pas revenir : s'ils sont présents, la garde échoue. Tout autre
# fichier manquant reste un « Fichier perdu ».
AUTHORIZED_REMOVALS = {
    'quality/media-evidence/arbe-sfn-aix-2026.webp': ('64b316f195a7657676026737a90df8537c3e0a53c41ab58612849a2ff323e2c1',
        'Preuve interne retirée du dépôt public, copie privée vérifiée'),
    'quality/media-evidence/loi-littoral-marseille-2026.webp': ('86d999007033c0401533c2fbac5c87a7bf3a631d30e1029b34711f7c3df44feb',
        'Preuve interne retirée du dépôt public, copie privée vérifiée'),
    'quality/media-evidence/rfdi-gouvernance-oceans-nice-2026.webp': ('3bed79197a912ebbc7f10b612ceeabdaa3cfe5dd9adf2c34c6c38d789ecd17d1',
        'Preuve interne retirée du dépôt public, copie privée vérifiée'),
}
# Correctifs 02 du 15/10/2026 : chaque fichier ne peut différer du socle que
# dans sa version exacte épinglée ici. Toute autre modification échoue.
AUTHORIZED_VERSIONS = {
    'quality/radar/doctrine-recherche-appliquee.md': ('2269d7930368c1abb4cb79324d0f28432a94b21a7388d77aefe8df3bbe21f2ee',
        'Textes alignés sur le Kbis : études d’impact, cadres réglementaires, sécurité et sûreté (26/12)'),
    'serverless/bluewave-leads/tests/commercial-readiness.test.mjs': ('8e515ab61be807eff7f3e017a920271b792d81c1becfe2486b06da7a87c36507',
        'Post-immatriculation : capital social du pied de page exclu du contrôle des prix (25/12)'),
    'private/prepublication/brand/contact-kit/contact-signature-html-v1.html': ('a63fb6050dbe188274a7cbba407aa476dfbc473332c06a9694818b8f25e5b446',
        'Post-immatriculation : statut juridique et mentions légales (25/12)'),
    'private/prepublication/brand/contact-kit/contact-signature-texte-v1.txt': ('740900db17ba35dba2db34f8b26a00209845f0d2788872daff4427fe34b1ca5a',
        'Post-immatriculation : statut juridique et mentions légales (25/12)'),
    'private/prepublication/brand/contact-kit/contact-vcard-v1.vcf': ('ee2462f06cd59f85f4be836af56a6f3855a34a3e74bae1545836a60d1f893456',
        'Post-immatriculation : statut juridique et mentions légales (25/12)'),
    'quality/media-provenance-activites-bluewave.json': ('b65ff4778077595e5b9ea901665bf0f03ead4fbeac61e1614e0fc4b51fae664b',
        'PR 23 : preuves internes retirées du dépôt public'),
    'README.md': ('c6a3b6f3613bd803a066e006e3ca76099574ee226bd3b762ac98a349b46dea10',
        'Textes alignés sur le Kbis : études d’impact, cadres réglementaires, sécurité et sûreté (26/12)'),
    'private/prepublication/brand/contact-kit/contact-bloc-maitre.json': ('7bdab1cbfcd3454b278477c08793126f0b91bf078f5bb070e1b8ecd0ffaceb8e',
        'Textes alignés sur le Kbis : études d’impact, cadres réglementaires, sécurité et sûreté (26/12)'),
    'serverless/cloudflare/tests/production.test.mjs': ('0b8c1cc9bd4e77edeeef193fa9aefb11a23c6e01cfbb76677b14ac47945897a1',
        'Alias historique sans barre finale'),
    'serverless/a01/reporting.mjs': ('bedb0c2c1d8585294fc0a594b108544bb501e913f49d96b3b2e4ce8f97693a2f',
        'Issue inconnue chez Brevo'),
    'serverless/a01/contracts.mjs': ('f570b00962552777b40b0108e02e30d8cf9bad869cffb7dea3856749dad80e46',
        'Retrait inscriptions fermées et supervision'),
    'serverless/cloudflare/tests/guard.test.mjs': ('c9dd63362ff484439a78f9d647c01da6a2595cf9e58a4ee46b61d72320b7ee9f',
        'Idempotence durable des demandes'),
    'serverless/cloudflare/tests/d1-native.test.mjs': ('b0153a6e2f0cc8a08212c5e4c182b7f860963ba4403b3a2a3d245a80ad0b0024',
        'Idempotence durable des demandes'),
    'serverless/cloudflare/leads-schema.sql': ('30fcb930dfc279209b7508959ce3840b68775974c85aa7d4c0b2c965ec00f007',
        'Idempotence durable des demandes'),
    'serverless/cloudflare/guard.mjs': ('abe38d6ecfbf6cbaf2d43d336d1d8031f63c352801b1d475309e8d3e5e26c264',
        'Idempotence durable des demandes'),
    'serverless/bluewave-leads/tests/lead-store.test.mjs': ('1c892a7f6a69f70b184cbc36853d837bbe2373b8d8c5b2c268a9c3f965411050',
        'Idempotence durable des demandes'),
    'serverless/bluewave-leads/tests/d1-double.mjs': ('d882b60ee85a3c1d78bfd0b5b217bba681c4b2015e8782cfd7b672e931d6c7ed',
        'Retrait inscriptions fermées et supervision'),
    'serverless/bluewave-leads/security.mjs': ('b8a91daadacde6c7cbc29ebf4b1dbd1b46a30dbbc505b6ad965365539a261a36',
        'Idempotence durable des demandes'),
    'serverless/a01/README.md': ('dc980d700292c557469b4aa8cc199e125737f3a4cacd3bf665911ca65a84947c',
        'Idempotence durable des demandes'),
    'serverless/OPERATIONS.md': ('6665b85c95ed8ce57bfca9db11057e281e9790465b79eb1c223c2f7c76cdf40f',
        'Post-immatriculation : statut juridique et mentions légales (25/12)'),
    'quality/privacy-approval.json': ('ad6ade641db60c6a220e307c887db5194c6a7a902f60fc5dd7246e2217141247',
        'Lettre de veille : page dédiée sous option de build'),
    'serverless/bluewave-leads/tests/newsletter.test.mjs': ('64bb965cedf984522d98779a1314f45ce509e6356ae794d31144071f5f064bd3',
        'Retrait inscriptions fermées et supervision'),
    'serverless/bluewave-leads/observability.mjs': ('dac1d3d0b298de5b78e501c86796b91618ee3931dfd5c31f7ef1e8dbe28acb7d',
        'Retrait inscriptions fermées et supervision'),
    'serverless/bluewave-leads/newsletter.mjs': ('2f1645794f6c7c3acffac151b69777dfa1540242869671a5ae9cf49eb8755365',
        'Retrait inscriptions fermées et supervision'),
    'serverless/a01/newsletter-test-schema.sql': ('c072876ddfaf55fafdde75388c44c3bba3f1d540dd7cf69e36190107d2c35387',
        'Retrait inscriptions fermées et supervision'),
    'serverless/a01/newsletter-test-channel.mjs': ('db4c7757c0ce7eb9c6ee35a5ae8b1d486def2b83c26429f7cf487641ddf12753',
        'Lettre de veille : jetons opaques, usage unique en base, retrait exécuté'),
    'serverless/cloudflare/wrangler.production.jsonc': ('830fa47468cf25ba1835769915efc4cde68cee7e30fc6f6680b3ace39f29ce23',
        'Lettre de veille : jetons opaques, usage unique en base, retrait exécuté'),
    'serverless/cloudflare/wrangler.preproduction.jsonc': ('fbff2992d0f75358351e1f1159497ef4c7f50f104876c3046c369d69d1967641',
        'Lettre de veille : jetons opaques, usage unique en base, retrait exécuté'),
    'serverless/cloudflare/wrangler.jsonc': ('619cb1b3f36a722535e9f56f3c9f6768d3bfec6f899718cb2f077a2cca188e2b',
        'Lettre de veille : jetons opaques, usage unique en base, retrait exécuté'),
    'serverless/bluewave-leads/brevo-client.mjs': ('c3e9d28b392131381f504dc7edfbebffe8698615e1a4b88c57f72b99dc491980',
        'Issue inconnue chez Brevo'),
    'serverless/bluewave-leads/.env.example': ('2fff0663e6764bfd77b431d32a3b6d5d59335efa8bcd1f2303ee0f88cd6d3246',
        'Lettre de veille : jetons opaques, usage unique en base, retrait exécuté'),
    'services.html': ('209e8e329e7fa80b74a9cc9a6af5ce3d1a6dc61584a5c1abd4d33b78464185f7',
        'Post-immatriculation : statut juridique et mentions légales (25/12)'),
    'preuves-demonstrateurs.html': ('16292a545a415ef27c5fb94a3768660be56dacc71fc8b680c89346438de9bb2c',
        'Post-immatriculation : statut juridique et mentions légales (25/12)'),
    'notes-demonstrateurs.html': ('cc5dfefe8685b8ce402b861b7854f5a8da7a71cbf9875a38d5478be92f6af6a9',
        'Post-immatriculation : statut juridique et mentions légales (25/12)'),
    'methode.html': ('24fef066f567734943d688f3f387d26b1dcb7374c094c5c010a97ffdc7cf043d',
        'Textes alignés sur le Kbis : études d’impact, cadres réglementaires, sécurité et sûreté (26/12)'),
    'mediatheque.html': ('97ac9e19eac6ba324370624e158140e6be116dad8d270c2faa1770003427c064',
        'Post-immatriculation : statut juridique et mentions légales (25/12)'),
    'mediatheque-visualisations.html': ('ce7ea321305fa9a21c90fd6368e3e643f3889b4344554bc73efb18d59152286c',
        'Post-immatriculation : statut juridique et mentions légales (25/12)'),
    'mediatheque-activites.html': ('349a3ea6656ffaf7857f0f731ee7d38bf37b336c698979e7ce324052489e4ae2',
        'Post-immatriculation : statut juridique et mentions légales (25/12)'),
    'media-intervention.html': ('9856f2b9ccf8e6f370cf840b4a84acb2f4207c6f6ed0fe57a5605c3b6b3f9c08',
        'Textes alignés sur le Kbis : études d’impact, cadres réglementaires, sécurité et sûreté (26/12)'),
    'domaines.html': ('111aec019b2f6f9ed5b2f8a453bd1f89db424ca21b6ff85bd1c126085c252d86',
        'Post-immatriculation : statut juridique et mentions légales (25/12)'),
    'contact.html': ('bb6723ee17b3dae8c35f8a3b4c81a1ec6519b8515ad9dd286e86056665ca2d4b',
        'Post-immatriculation : statut juridique et mentions légales (25/12)'),
    'assets/js/actualites.js': ('eee659f0aeb4ceebc0fdf7c2057d92ba67f8b7a6b3f1930acff45209f8f97dbd',
        'V3-FIN : textes visiteur, navigation, images et veille'),
    'a-propos.html': ('63f5fb8b5b9e6670a0bca05eef0ce835898566142b96d9f835ab3c7a5b9f5026',
        'Textes alignés sur le Kbis : études d’impact, cadres réglementaires, sécurité et sûreté (26/12)'),
    '404.html': ('99fe6fd804c6656739bfea25eaa7e4b6dafd814be5abb9ca2d048b45fc8f1cae',
        'Post-immatriculation : statut juridique et mentions légales (25/12)'),
    'quality/scripts/quality_check.py': ('7c263b9c47065b25556988d80823910bfd0c0462ca8e33282d7f47f03107eee2',
        'Textes alignés sur le Kbis : études d’impact, cadres réglementaires, sécurité et sûreté (26/12)'),
    'assets/js/lead-schema.js': ('06640eb09919da8eaaa152852cbaad046c8a46de37eb71f80b70d359081d64a2',
        'W14 : contrat navigateur-serveur et perte de réponse'),
    'serverless/cloudflare/worker.mjs': ('d66fcfd8994a548b0b956d1453ec418fc94f85a142651847404f957e22e84b53',
        'Retrait inscriptions fermées et supervision'),
    'serverless/cloudflare/tests/readiness.test.mjs': ('cb74ca6ce9defb248861ad05a1fcec35d57734c40feb1b4888d4d2ae8dae1bca',
        'Retrait inscriptions fermées et supervision'),
    'serverless/cloudflare/tests/operations.test.mjs': ('df4f220e4173c199cc9749bc16589015697e492790fe54afbbc0480fddda01d4',
        'W14-P0 : correctif et preuve de non-régression'),
    'serverless/cloudflare/tests/native-worker.check.mjs': ('dd685a6e2b372f67f4f553ff7557904807d9b852a65c6cae131fe3135baf5186',
        'Idempotence durable des demandes'),
    'serverless/cloudflare/readiness.mjs': ('5c523938078c3c47e7058649da841198c22dfb7d8cddc62e48db74f4e8a24be8',
        'Retrait inscriptions fermées et supervision'),
    'serverless/bluewave-leads/tests/replay.test.mjs': ('8c628ed2729d37c3b5e1708fa9d5ac7b8bfaf67e09263d6441e27068f6c41877',
        'Issue inconnue chez Brevo'),
    'serverless/bluewave-leads/tests/pipeline.test.mjs': ('dccf813a00a5ea5e6561a2c0c585a64f6bca3b8c603a259a5ead15df327a34e8',
        'Cas W14 panne D1 avec la garde réelle'),
    'serverless/bluewave-leads/tests/handler.test.mjs': ('af15fd238f936477612fe41c9e3f63213e24d84de151a0a69f49d87440d1f46f',
        'Idempotence durable des demandes'),
    'serverless/bluewave-leads/tests/a01.test.mjs': ('5ec4726a24cf5150d66b68b062abd29c2e497e00333c3b67267b5a19df556391',
        'Test A01 : horloge figée pour la reprise, la conservation de 30 jours expirait avec le calendrier réel (25/12)'),
    'serverless/bluewave-leads/replay.mjs': ('3a8e5892347bed2cbcdbe02a39a4f83922ba668abf7224f802eaa1adcafa5886',
        'Issue inconnue chez Brevo'),
    'serverless/bluewave-leads/lead-store.mjs': ('2a6a47fa7a19f8fa1fac1253fa85dfaa537e78db54c9d3a3ae5d4403be291fcb',
        'Retrait inscriptions fermées et supervision'),
    'serverless/bluewave-leads/handler.mjs': ('96705784394532a785ff0abdf5cdc5204ce61ed3db9f02f4f76a00e3fa9f63b5',
        'Issue inconnue chez Brevo'),
    'quality/scripts/render_production_wrangler.py': ('8ce33e4972c270b207fe4c661d4444338531dea76e7ba3ca9a1045c782b17330',
        'Lettre de veille : page dédiée sous option de build'),
    'actualites.html': ('f6bd584e831b98a93204845c5f91eadef5b5b88cb1daa352884f9a093bccc04a',
        'Post-immatriculation : statut juridique et mentions légales (25/12)'),
    'politique-confidentialite.html': ('19e6c09e28b796789688fbfac893754a151a514ecda0e2e4c35451dd01dcf777',
        'Post-immatriculation : statut juridique et mentions légales (25/12)'),
    'mentions-legales.html': ('bc35f9bd5178d90be1027ea97185bd4e29a3694ed3106e0504bd0fe1729ce644',
        'Textes alignés sur le Kbis : études d’impact, cadres réglementaires, sécurité et sûreté (26/12)'),
    'solutions.html': ('5bdde54f764bf8974734d8415a41be88f699ce34ac044a7af6163e1094e2a409',
        'Textes alignés sur le Kbis : études d’impact, cadres réglementaires, sécurité et sûreté (26/12)'),
    'quality/scripts/build_dist.py': ('f5c2c1bfe334dad6bbe5b0e11cb8f3650c9fe21799ec59fb76b3945468aebe7c',
        '02-E11 : seules les pages suivies par Git entrent dans le site servi'),
    'serverless/cloudflare/PRODUCTION.md': ('b577f0e969e9be31a200c514b23193a7e32b3046200d3d3dc266551ad3dd2984',
        'Préparation profil A : DNS, messagerie, Perspectives, radar'),
    'data/actualites.json': ('dfc7ac62fb5befca4ec0917a78332e47a00021a350b533bb3d70dc736c510cf8',
        '02-E11 : veille actualisée le 16/10/2026 par le collecteur existant (sources vérifiées)'),
    'data/actualites-status.json': ('5f1422c2ac5e4abf2f21ecb736cb22402265f5bd6ce253edeac3c387b239f377',
        '02-E11 : état de la veille du 16/10/2026'),
    'assets/css/premium.css': ('04d3cd4a77f3572000b774940b4abc55aaebe23e3b13f9369fb8578a410e7790',
        'V3-FIN : adresse insécable sur écran étroit'),
    'assets/js/automation.js': ('d77a3fad2165b8c4aea1dd27845de09a6e667380f4eb85cc280d53fd861b85ce',
        'Idempotence durable des demandes'),
    'assets/js/qualifier.js': ('665d345fda61c0373462c4dc724cefcc97979ed29250b8942e9e17f2b426f1b7',
        'W14 : contrat navigateur-serveur et perte de réponse'),
    'quality/scripts/build_production_dist.py': ('c7847a2f9f8c230f8e5e14593bf1bbf7e71c05ce138b5fc1cc3680933ae299cb',
        'Post-immatriculation : statut juridique et mentions légales (25/12)'),
    'quality/tests/test_production.py': ('7cdfe8d7b669720ef37753c3de330b521dfdc0d3519bd63ad518a33ed7904e95',
        'Textes de 02 pour BlueWave Perspectives'),
    'projet.html': ('93ecb0877d6a06f55c11b15c6c4c5d8a55c910f63900cb9e81838bd3303ae86a',
        'Post-immatriculation : statut juridique et mentions légales (25/12)'),
    'collaboration.html': ('6d77196e1d025fd1931ae7116e0f310143a69475ecf23497488879dff3982aec',
        'Post-immatriculation : statut juridique et mentions légales (25/12)'),
    'formation.html': ('867282c4c475d67b2227f9a1f804eab51b97c556015f266b4f4c2991dff3d36f',
        'Post-immatriculation : statut juridique et mentions légales (25/12)'),
    'qualifier-un-besoin.html': ('5cea2b805ece7bf92229f135a56f58db8659f0d916b2ea016c28ef39f835b8ce',
        'Post-immatriculation : statut juridique et mentions légales (25/12)'),
    'assets/js/journey-form.js': ('49ede1e58599668e55ccf269a70ceb3b6f630baa7fa17761947240020d9b8e0d',
        'W14 : contrat navigateur-serveur et perte de réponse'),
}
def outside_news_status(content):
    if len(STATUS_BLOCK.findall(content)) != 1:
        raise ValueError('Bloc renderStatus absent ou ambigu')
    return STATUS_BLOCK.sub(b'  const renderHome =', content)
class Page(HTMLParser):
    def __init__(self):
        super().__init__(); self.links=set(); self.ids=set(); self.scripts=set(); self.offers=set()
    def handle_starttag(self, tag, attrs):
        a=dict(attrs)
        if tag=='a' and a.get('href'): self.links.add(a['href'])
        if a.get('id'): self.ids.add(a['id'])
        if tag=='script' and a.get('src'): self.scripts.add(a['src'])
        if a.get('data-offer'): self.offers.add(a['data-offer'])
def git(*args):
    return subprocess.check_output(['git',*args],cwd=ROOT)
def main():
    errors=[]
    authorized=[]
    paths=git('ls-tree','-r','--name-only',BASE).decode().splitlines()
    preserved=[]
    for path in paths:
        target=ROOT/path
        if path in AUTHORIZED_REMOVALS:
            pinned,reason=AUTHORIZED_REMOVALS[path]
            if target.exists(): errors.append('Fichier retiré réintroduit : '+path)
            elif hashlib.sha256(git('show',BASE+':'+path)).hexdigest()!=pinned: errors.append('Retrait hors version autorisée : '+path)
            else: authorized.append(f'{path}: {reason}')
            continue
        if not target.is_file(): errors.append('Fichier perdu : '+path); continue
        if path not in ALLOWED:
            before=git('show',BASE+':'+path)
            if path == 'assets/js/actualites.js' and path not in AUTHORIZED_VERSIONS and before != target.read_bytes():
                try:
                    if outside_news_status(before) != outside_news_status(target.read_bytes()):
                        errors.append('Modification Actualités hors statut autorisé')
                    else:
                        authorized.append('assets/js/actualites.js:renderStatus uniquement (V03)')
                except ValueError as error:
                    errors.append(str(error))
                continue
            current=target.read_bytes()
            if path in AUTHORIZED_VERSIONS and before!=current:
                pinned,reason=AUTHORIZED_VERSIONS[path]
                if hashlib.sha256(current).hexdigest()==pinned: authorized.append(f'{path}: {reason}')
                else: errors.append('Modification hors version autorisée : '+path)
                continue
            if before!=current: errors.append('Modification hors accueil : '+path)
            else: preserved.append(path)
    old=Page(); old.feed(git('show',BASE+':index.html').decode())
    now=Page(); now.feed((ROOT/'index.html').read_text())
    for link in sorted(old.links-now.links): errors.append('Lien accueil perdu : '+link)
    for script in sorted(old.scripts-now.scripts): errors.append('Script accueil perdu : '+script)
    expected={'diagnostic-strategique','vulnerabilite-cotiere','gouvernance-acteurs','structuration-projet','formation-capacites','note-strategique','atelier-cadrage'}
    if now.offers!=expected: errors.append('Sept entrées commerciales non canoniques')
    for page in ROOT.glob('*.html'):
        p=Page();p.feed(page.read_text())
        for link in p.links:
            u=urlsplit(link)
            if u.scheme or link.startswith('//'): continue
            target=(ROOT/unquote(u.path)).resolve() if u.path else page
            if not target.is_file(): errors.append(f'{page.name}: cible absente {link}'); continue
            if u.fragment and target.suffix=='.html':
                dest=Page();dest.feed(target.read_text())
                if unquote(u.fragment) not in dest.ids: errors.append(f'{page.name}: ancre absente {link}')
    result={'status':'FAIL' if errors else 'PASS','base':BASE,'baseline_files':len(paths),'unchanged_baseline_files':len(preserved),'unchanged_pages':len([x for x in preserved if x.endswith('.html')]),'authorized_modifications':authorized,'old_home_links_preserved':len(old.links-now.links)==0,'old_home_scripts_preserved':len(old.scripts-now.scripts)==0,'canonical_offers':sorted(now.offers),'errors':errors}
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return bool(errors)
if __name__=='__main__': raise SystemExit(main())
