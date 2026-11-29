// Popote — robot de prix.
// Ouvre chaque site d'épicerie dans un vrai navigateur (Chromium), choisit la succursale,
// puis relève les prix du panier de référence avec le même collecteur que celui testé dans le navigateur.
// Règle : aucune protection anti-robot n'est contournée. Si un site bloque (403, 429 répétés, page de blocage),
// le robot s'arrête pour ce site et garde les prix du relevé précédent pour les ingrédients manquants.
import { chromium } from 'playwright';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const DATA = path.join(ROOT, 'data');
const COLLECTEUR = fs.readFileSync(path.join(ROOT, 'collecteur-navigateur.js'), 'utf8');
const ING = JSON.parse(fs.readFileSync(path.join(DATA, 'ing.json'), 'utf8'));

// Succursales de Sherbrooke. Pour ajouter une ville : une entrée par magasin.
const MAGASINS = [
  { id: 'maxi', accueil: 'https://www.maxi.ca/fr', pause: 6000,
    // La succursale est passée dans l'adresse de recherche (storeId=8691, Grandes-Fourches).
    preparer: async () => {} },
  { id: 'superc', accueil: 'https://www.superc.ca/trouver-une-epicerie', pause: 9000,
    // Choisit la succursale 456 (Sherbrooke, Portland) avec le bouton « Choisir ce magasin ».
    preparer: async (page) => {
      const bouton = page.locator('[data-storeid="456"].setMyStoreButton, .setMyStoreButton[data-storeid="456"]').first();
      if (!(await bouton.count())) {
        const champ = page.locator('input[type="text"], input[type="search"]').first();
        await champ.fill('J1L 2Y7'); await champ.press('Enter'); await page.waitForTimeout(4000);
      }
      if (await bouton.count()) { await bouton.click(); await page.waitForTimeout(3000); }
      else console.warn('Super C : bouton de la succursale 456 introuvable, la succursale par défaut sera utilisée.');
      await page.goto('https://www.superc.ca/recherche?filter=lait', { waitUntil: 'domcontentloaded' });
      const nom = await page.evaluate(() => (document.body.innerText.match(/Super C - [^\n]+/) || [''])[0]);
      console.log('Super C :', nom || 'succursale non confirmée');
    } },
  { id: 'walmart', accueil: 'https://www.walmart.ca/fr', pause: 5000,
    // Le magasin de Sherbrooke (3086) est mémorisé dans le témoin assortmentStoreId.
    temoins: [{ name: 'assortmentStoreId', value: '3086', domain: '.walmart.ca', path: '/' }],
    preparer: async () => {} },
];

const attendre = (ms) => new Promise((r) => setTimeout(r, ms));

async function relever(navigateur, m) {
  const contexte = await navigateur.newContext({ locale: 'fr-CA', timezoneId: 'America/Toronto' });
  if (m.temoins) await contexte.addCookies(m.temoins);
  const page = await contexte.newPage();
  const res = {}; let bloque = null; let avert429 = 0;
  try {
    await page.goto(m.accueil, { waitUntil: 'domcontentloaded', timeout: 60000 });
    await m.preparer(page);
    const titre = await page.title();
    if (/access denied|pardon our interruption|robot|captcha/i.test(titre)) throw new Error('bloqué dès l’accueil : ' + titre);
    await page.evaluate(COLLECTEUR);
    for (let i = 0; i < ING.length; i++) {
      const id = ING[i][0];
      const r = await page.evaluate(([s, k]) => window.__POP.run(s, k, k + 1), [m.id, i]);
      const v = r[id];
      if (typeof v === 'string' && v.includes('blocked')) {
        if (v.includes('429') && avert429 < 2) { avert429++; i--; await attendre(60000 * avert429); continue; }
        bloque = id; break;
      }
      res[id] = v;
      await attendre(m.pause);
    }
  } catch (e) { bloque = bloque || String(e.message || e).slice(0, 120); }
  await contexte.close();
  return { res, bloque };
}

const navigateur = await chromium.launch({ headless: true });
const meta = { date: new Date().toISOString().slice(0, 10), magasins: {} };
for (const m of MAGASINS) {
  console.log('→', m.id);
  const { res, bloque } = await relever(navigateur, m);
  const fichier = path.join(DATA, m.id + '.json');
  const ancien = fs.existsSync(fichier) ? JSON.parse(fs.readFileSync(fichier, 'utf8')) : {};
  const fusion = { ...ancien, ...res };          // les ingrédients non relevés gardent leur ancien prix
  fs.writeFileSync(fichier, JSON.stringify(fusion));
  meta.magasins[m.id] = { releves: Object.keys(res).length, total: ING.length, bloque };
  console.log(`  ${Object.keys(res).length}/${ING.length} relevés${bloque ? ' — arrêt : ' + bloque : ''}`);
}
await navigateur.close();
fs.writeFileSync(path.join(DATA, 'meta.json'), JSON.stringify(meta, null, 2));
