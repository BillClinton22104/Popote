// Popote — robot de prix.
// Ouvre chaque site d'épicerie dans un navigateur, choisit la succursale,
// puis relève les prix du panier de référence avec le même collecteur que celui testé dans le navigateur.
// Règle : aucune protection anti-robot n'est contournée. Si un site bloque (403, 429 répétés, page de blocage),
// le robot s'arrête pour ce site et garde les prix du relevé précédent pour les ingrédients manquants.
//
// Deux modes :
//   - sur un serveur (GitHub Actions) : navigateur invisible ;
//   - sur ton ordinateur (POPOTE_LOCAL=1, lancé par lancer-robot.cmd) : Microsoft Edge visible, rythme plus lent.
import { chromium } from 'playwright';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const LOCAL = process.env.POPOTE_LOCAL === '1';
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const DATA = path.join(ROOT, 'data');
const COLLECTEUR = fs.readFileSync(path.join(ROOT, 'collecteur-navigateur.js'), 'utf8');
const ING = JSON.parse(fs.readFileSync(path.join(DATA, 'ing.json'), 'utf8'));

// Succursales de Sherbrooke. Pour une autre ville : changer les identifiants.
const MAGASINS = [
  { id: 'maxi', nom: 'Maxi', accueil: 'https://www.maxi.ca/fr', pause: LOCAL ? 15000 : 6000,
    // La succursale (8691, Grandes-Fourches) est passée dans l'adresse de recherche par le collecteur.
    preparer: async () => true },
  { id: 'superc', nom: 'Super C', accueil: 'https://www.superc.ca/', pause: LOCAL ? 9000 : 9000,
    // Choisit la succursale 280 (Sherbrooke, Portland), comme le bouton « Confirmer mon magasin d'achat ».
    preparer: async (page) => {
      const res = await page.evaluate(async () => {
        const r = await fetch('/stores/my-store/280', { method: 'POST',
          headers: { 'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8', 'X-Requested-With': 'XMLHttpRequest' },
          body: 'userConfirmation=false&lang=fr' });
        const h = await (await fetch('/recherche?filter=lait')).text();
        return { status: r.status, magasin: (h.match(/Super C - [^<\n"]+/) || [''])[0] };
      });
      console.log(`  Super C : ${res.magasin || 'succursale non confirmée'} (réponse ${res.status})`);
      return /portland/i.test(res.magasin);
    } },
  { id: 'walmart', nom: 'Walmart', accueil: 'https://www.walmart.ca/fr', pause: LOCAL ? 5000 : 5000,
    // Le magasin de Sherbrooke (3086) est mémorisé dans le témoin assortmentStoreId.
    temoins: [{ name: 'assortmentStoreId', value: '3086', domain: '.walmart.ca', path: '/' }],
    preparer: async () => true },
];

const attendre = (ms) => new Promise((r) => setTimeout(r, ms));

async function ouvrirNavigateur() {
  if (!LOCAL) return chromium.launch({ headless: true });
  for (const channel of ['msedge', 'chrome']) {
    try { return await chromium.launch({ headless: false, channel }); } catch (e) { /* essaie le suivant */ }
  }
  return chromium.launch({ headless: false });
}

async function relever(navigateur, m) {
  const contexte = await navigateur.newContext({ locale: 'fr-CA', timezoneId: 'America/Toronto' });
  if (m.temoins) await contexte.addCookies(m.temoins);
  const page = await contexte.newPage();
  const res = {}; let bloque = null; let avert429 = 0;
  try {
    await page.goto(m.accueil, { waitUntil: 'domcontentloaded', timeout: 60000 });
    const titre = await page.title();
    if (/access denied|pardon our interruption|robot|captcha/i.test(titre)) throw new Error('bloqué dès l’accueil : ' + titre);
    if (!(await m.preparer(page))) console.warn(`  ${m.nom} : succursale non confirmée, relevé quand même.`);
    await page.evaluate(COLLECTEUR);
    for (let i = 0; i < ING.length; i++) {
      const id = ING[i][0];
      const r = await page.evaluate(([s, k]) => window.__POP.run(s, k, k + 1), [m.id, i]);
      const v = r[id];
      if (typeof v === 'string' && v.includes('blocked')) {
        if (v.includes('429') && avert429 < 2) { avert429++; i--; console.log(`  ${m.nom} : on me demande de ralentir, pause de ${avert429} min`); await attendre(60000 * avert429); continue; }
        bloque = `${id} (${v})`; break;
      }
      res[id] = v;
      if ((i + 1) % 10 === 0) console.log(`  ${m.nom} : ${i + 1}/${ING.length}`);
      await attendre(m.pause);
    }
  } catch (e) { bloque = bloque || String(e.message || e).split('\n')[0].slice(0, 160); }
  await contexte.close();
  return { res, bloque };
}

console.log(`Popote — relevé des prix ${LOCAL ? 'sur cet ordinateur' : 'sur le serveur'}`);
const navigateur = await ouvrirNavigateur();
const meta = { date: new Date().toISOString().slice(0, 10), lieu: LOCAL ? 'ordinateur' : 'serveur', magasins: {} };
// Les trois épiceries sont relevées en même temps, chacune dans sa fenêtre et à son propre rythme.
await Promise.all(MAGASINS.map(async (m) => {
  console.log(`→ ${m.nom} : début`);
  const { res, bloque } = await relever(navigateur, m);
  const fichier = path.join(DATA, m.id + '.json');
  const ancien = fs.existsSync(fichier) ? JSON.parse(fs.readFileSync(fichier, 'utf8')) : {};
  fs.writeFileSync(fichier, JSON.stringify({ ...ancien, ...res }));   // les ingrédients non relevés gardent leur ancien prix
  meta.magasins[m.id] = { releves: Object.keys(res).length, total: ING.length, bloque };
  console.log(`✓ ${m.nom} : ${Object.keys(res).length}/${ING.length} relevés${bloque ? ' — arrêt : ' + bloque : ''}`);
}));
await navigateur.close();
fs.writeFileSync(path.join(DATA, 'meta.json'), JSON.stringify(meta, null, 2));
console.log('\nBilan');
for (const m of MAGASINS) { const x = meta.magasins[m.id]; console.log(`  ${m.nom.padEnd(8)} ${String(x.releves).padStart(2)}/${x.total}${x.bloque ? '  (arrêt : ' + x.bloque + ')' : ''}`); }
