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
    'quality/media-provenance-activites-bluewave.json': ('b65ff4778077595e5b9ea901665bf0f03ead4fbeac61e1614e0fc4b51fae664b',
        'PR 23 : preuves internes retirées du dépôt public'),
    'README.md': ('71af2fd233a3699378d06e6d8a4dfd57010aae0db6e8c632a6556832c834bb99',
        'PR 23 : preuves internes retirées du dépôt public'),
    'private/prepublication/brand/contact-kit/contact-bloc-maitre.json': ('47aa083181731f56198683e72de6deb56eec7d4928d2bd7b0b0f906b4c347250',
        'Préparation profil A : DNS, messagerie, Perspectives, radar'),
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
    'serverless/OPERATIONS.md': ('39c16cb428757f4f75798f835f8dc786c02a2b6cd656dbdd5646275bf5d2b2ab',
        'Textes de 02 pour BlueWave Perspectives'),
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
    'services.html': ('dd735f8a8d322baf90461fb1e5dc7a8fda787ea27736a1dc3f6407b8e7dce58c',
        'Refonte 2026-12 : ancienne URL conservée en redirection vers sa destination'),
    'preuves-demonstrateurs.html': ('2ae70901e911abbfa058d6f005536f2f538d9d502b17569282d806e3ff929943',
        'Refonte 2026-12 : architecture simplifiée, intitulés naturels et densité rédactionnelle réduite'),
    'notes-demonstrateurs.html': ('8b66c7da12bd4730f1baca0afa7ffe90429fa39f9f2a5c29d7de6b23df7e68f6',
        'Refonte 2026-12 : ancienne URL conservée en redirection vers sa destination'),
    'methode.html': ('919044960da3805d7c12779bfb46c000737ccc42ce65aa518f565a8d7db5dd57',
        'Refonte 2026-12 : architecture simplifiée, intitulés naturels et densité rédactionnelle réduite'),
    'mediatheque.html': ('4d44e8db95241989e5f69232cc422ef9af5f9f6e56bafbb8802ae8077e42e392',
        'Refonte 2026-12 : ancienne URL conservée en redirection vers sa destination'),
    'mediatheque-visualisations.html': ('06aafef679d47770624919e79fd1fb27a6dba6d28014e4654aeda57879a5dedc',
        'Refonte 2026-12 : ancienne URL conservée en redirection vers sa destination'),
    'mediatheque-activites.html': ('caf66d9a657511f1e2b6d3b6793179941cf86315f2d97aae99837d46394898c6',
        'Refonte 2026-12 : ancienne URL conservée en redirection vers sa destination'),
    'media-intervention.html': ('c431d9d626530b80a297b267af8dc57ae86395a92c99d9d6923cb8a26495fe7c',
        'Refonte 2026-12 : architecture simplifiée, intitulés naturels et densité rédactionnelle réduite'),
    'domaines.html': ('a31d9db10bab6f232267f331bea9dae6783a95d75cefc9d33e2edf72ae9ce139',
        'Refonte 2026-12 : ancienne URL conservée en redirection vers sa destination'),
    'contact.html': ('2af022e6fb312367ed77b370f5b59caa438a579cefef599f609da69b5fd1514a',
        'Refonte 2026-12 : ancienne URL conservée en redirection vers sa destination'),
    'assets/js/actualites.js': ('eee659f0aeb4ceebc0fdf7c2057d92ba67f8b7a6b3f1930acff45209f8f97dbd',
        'V3-FIN : textes visiteur, navigation, images et veille'),
    'a-propos.html': ('9397d9129ba165dbdbf156942475b47499b0744e4158da31331ed8915024b50a',
        'Refonte 2026-12 : architecture simplifiée, intitulés naturels et densité rédactionnelle réduite'),
    '404.html': ('50832a220ed2f72fbf1daf6b4b81f41d2d52ae668f124e0a523d4e5c116dabaa',
        'Refonte 2026-12 : architecture simplifiée, intitulés naturels et densité rédactionnelle réduite'),
    'quality/scripts/quality_check.py': ('56d16aa7c023d81c101826899d2167b8203ddcf8912e41d9f8ac08c0ac18023f',
        'Refonte 2026-12 : contrôles des corpus relocalisés sur leurs nouvelles pages, redirections contrôlées'),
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
    'serverless/bluewave-leads/tests/a01.test.mjs': ('72d82b8a5adbd5fa46b23cd5092b840eda68ce8bd2ff2c83f9451234c409b870',
        'Reprise A01 : horloge figée, le test ne dépend plus de la date de son exécution'),
    'serverless/bluewave-leads/replay.mjs': ('3a8e5892347bed2cbcdbe02a39a4f83922ba668abf7224f802eaa1adcafa5886',
        'Issue inconnue chez Brevo'),
    'serverless/bluewave-leads/lead-store.mjs': ('2a6a47fa7a19f8fa1fac1253fa85dfaa537e78db54c9d3a3ae5d4403be291fcb',
        'Retrait inscriptions fermées et supervision'),
    'serverless/bluewave-leads/handler.mjs': ('96705784394532a785ff0abdf5cdc5204ce61ed3db9f02f4f76a00e3fa9f63b5',
        'Issue inconnue chez Brevo'),
    'quality/scripts/render_production_wrangler.py': ('8ce33e4972c270b207fe4c661d4444338531dea76e7ba3ca9a1045c782b17330',
        'Lettre de veille : page dédiée sous option de build'),
    'actualites.html': ('e144d19166cb8a0b2c60550796ddef8fbeea790f6a2a7b8d0ab6200c09c1fee2',
        'Refonte 2026-12 : architecture simplifiée, intitulés naturels et densité rédactionnelle réduite'),
    'politique-confidentialite.html': ('9ed7446f8e503113e2c670137967cef69ae68246e103998a27ad8947f37dca23',
        'Refonte 2026-12 : architecture simplifiée, intitulés naturels et densité rédactionnelle réduite'),
    'mentions-legales.html': ('b1d2194d4a4b545f1d2406ae48aa39e2342f59de7f52c69722f651fbb45af994',
        'Refonte 2026-12 : architecture simplifiée, intitulés naturels et densité rédactionnelle réduite'),
    'solutions.html': ('2082a5c5cd27205a7a0c9d5a5ae2a984cf91cc9af6b3bc93b7f377367817ec5f',
        'Refonte 2026-12 : architecture simplifiée, intitulés naturels et densité rédactionnelle réduite'),
    'quality/scripts/build_dist.py': ('f5c2c1bfe334dad6bbe5b0e11cb8f3650c9fe21799ec59fb76b3945468aebe7c',
        '02-E11 : seules les pages suivies par Git entrent dans le site servi'),
    'serverless/cloudflare/PRODUCTION.md': ('b577f0e969e9be31a200c514b23193a7e32b3046200d3d3dc266551ad3dd2984',
        'Préparation profil A : DNS, messagerie, Perspectives, radar'),
    'data/actualites.json': ('dfc7ac62fb5befca4ec0917a78332e47a00021a350b533bb3d70dc736c510cf8',
        '02-E11 : veille actualisée le 16/10/2026 par le collecteur existant (sources vérifiées)'),
    'data/actualites-status.json': ('5f1422c2ac5e4abf2f21ecb736cb22402265f5bd6ce253edeac3c387b239f377',
        '02-E11 : état de la veille du 16/10/2026'),
    'assets/css/premium.css': ('c5420b7392e27403600f7383fb4e436539fba666f882e36918eaf29cf72ea1d8',
        'Refonte 2026-12 : cibles tactiles 44px et rangée des clientèles lisible sur fond clair'),
    'assets/js/automation.js': ('d77a3fad2165b8c4aea1dd27845de09a6e667380f4eb85cc280d53fd861b85ce',
        'Idempotence durable des demandes'),
    'assets/js/qualifier.js': ('665d345fda61c0373462c4dc724cefcc97979ed29250b8942e9e17f2b426f1b7',
        'W14 : contrat navigateur-serveur et perte de réponse'),
    'quality/scripts/build_production_dist.py': ('3eea861d325793112108918a7eba463ec801164db5a6b7bccd5ffd0ab062323e',
        'Refonte 2026-12 : surface servie portée à 22 pages (accueil.html en redirection)'),
    'quality/tests/test_production.py': ('75282558719eb97644c3bedd11ab227b165d2a7784e60655f084a812171a474d',
        'Refonte 2026-12 : comptages de pages et d’adresses canoniques alignés sur la nouvelle surface'),
    'projet.html': ('3ac17d6901c8665622c712cb70c61bd3946de32a4b1ba7fa7e3a1845446d5c52',
        'Refonte 2026-12 : architecture simplifiée, intitulés naturels et densité rédactionnelle réduite'),
    'collaboration.html': ('0c6b3714c0ea9a777e58c29f2b95bc1bdf8287be654b4f1a9871beef1b5816aa',
        'Refonte 2026-12 : architecture simplifiée, intitulés naturels et densité rédactionnelle réduite'),
    'formation.html': ('48e0448e79261e2a5edcfa9b2f2c536b6abc77085b266418e05d6be07c262127',
        'Refonte 2026-12 : architecture simplifiée, intitulés naturels et densité rédactionnelle réduite'),
    'qualifier-un-besoin.html': ('5872e56cb87be9e9b01f1a90d145b1fc4be8bc964d20c7e38eec174efeccc8c9',
        'Refonte 2026-12 : architecture simplifiée, intitulés naturels et densité rédactionnelle réduite'),
    'assets/js/journey-form.js': ('49ede1e58599668e55ccf269a70ceb3b6f630baa7fa17761947240020d9b8e0d',
        'W14 : contrat navigateur-serveur et perte de réponse'),
}
# Retraits de liens d'accueil autorisés (refonte architecturale 2026-12) : chaque
# lien disparu de l'accueil est nommé ici avec son motif. Tout autre lien perdu
# reste une erreur : la garde conserve sa force, une évolution assumée s'inscrit.
AUTHORIZED_HOME_LINK_REMOVALS = {
    'mediatheque.html':
        'Médiathèque dissoute : visualisations regroupées dans Cas d’application, activités dans '
        'Actualités & perspectives ; les trois anciennes URL restent servies en redirection',
    'preuves-demonstrateurs.html#sfn':
        'Démonstrateur SfN remplacé par les cas illustratifs TPM et SUEZ ; les trois cas sont ancrés '
        '#tpm, #suez et #port-lagune, et la situation SfN reste une entrée du formulaire',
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
    for link in sorted(old.links-now.links):
        if link in AUTHORIZED_HOME_LINK_REMOVALS: authorized.append(f'lien accueil {link}: '+AUTHORIZED_HOME_LINK_REMOVALS[link])
        else: errors.append('Lien accueil perdu : '+link)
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
    result={'status':'FAIL' if errors else 'PASS','base':BASE,'baseline_files':len(paths),'unchanged_baseline_files':len(preserved),'unchanged_pages':len([x for x in preserved if x.endswith('.html')]),'authorized_modifications':authorized,'old_home_links_preserved':len(old.links-now.links-set(AUTHORIZED_HOME_LINK_REMOVALS))==0,'old_home_scripts_preserved':len(old.scripts-now.scripts)==0,'canonical_offers':sorted(now.offers),'errors':errors}
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return bool(errors)
if __name__=='__main__': raise SystemExit(main())
