import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {runInNewContext} from 'node:vm';
import {createHash} from 'node:crypto';

const source = readFileSync(new URL('../../assets/js/experience.js', import.meta.url), 'utf8');
function element(dataset = {}) {
  const handlers = {}, attrs = {}, classes = new Set();
  return {dataset, hidden: true, textContent: '', attrs, handlers,
    setAttribute(key, value) {attrs[key] = value;}, getAttribute(key) {return attrs[key];},
    addEventListener(key, fn) {handlers[key] = fn;}, focus() {this.focused = true;},
    classList: {add(key) {classes.add(key);}, remove(key) {classes.delete(key);}, toggle(key, value) {value ? classes.add(key) : classes.delete(key);}, contains(key) {return classes.has(key);}}};
}
function setup({reduce = false, present = true, observer = null} = {}) {
  const root = element(), menu = element(), panel = element(), header = element(), motion = element(), description = element();
  const backgrounds = [element(), element(), element()];
  const buttons = ['1','2','3'].map(usage => element({usage}));
  const reduced = {matches: reduce, addEventListener(_, fn) {this.change = fn;}};
  const desktop = {matches: false, addEventListener(_, fn) {this.change = fn;}};
  const doc = {handlers: {}, querySelector(selector) {return ({'.home-premium': present ? root : null, '.menu-toggle': menu, '.topbar': header, '[data-motion-toggle]': motion, '[data-matrix-description]': description})[selector];}, getElementById() {return panel;}, querySelectorAll(selector) {return selector === '[data-usage]' ? buttons : backgrounds;}, addEventListener(key, fn) {this.handlers[key] = fn;}};
  const win = {scrollY: 0, handlers: {}, matchMedia(query) {return query.includes('reduced') ? reduced : desktop;}, addEventListener(key, fn) {this.handlers[key] = fn;}, requestAnimationFrame(fn) {fn();}};
  if (observer) win.IntersectionObserver = observer;
  runInNewContext(source, {document: doc, window: win, IntersectionObserver: observer});
  return {root, menu, panel, header, motion, description, buttons, backgrounds, reduced, desktop, doc, win};
}
test('mobile navigation opens, closes on a link, Escape restores focus', () => {
  const x = setup(); assert.equal(x.panel.hidden, true); assert.equal(x.menu.hidden, false);
  x.menu.handlers.click(); assert.equal(x.panel.hidden, false); assert.equal(x.menu.attrs['aria-expanded'], 'true');
  assert.equal(x.root.classList.contains('menu-open'), true);
  x.panel.handlers.click({target: {closest: () => ({})}}); assert.equal(x.panel.hidden, true);
  x.menu.handlers.click(); x.doc.handlers.keydown({key: 'Escape'});
  assert.equal(x.panel.hidden, true); assert.equal(x.menu.focused, true);
});
test('returning to desktop closes the mobile overlay', () => {
  const x=setup(); x.menu.handlers.click(); x.desktop.change({matches: true});
  assert.equal(x.panel.hidden,true); assert.equal(x.root.classList.contains('menu-open'),false);
});
test('animations pause and respect changes to reduced motion', () => {
  const x=setup(); assert.equal(x.motion.hidden,false); x.motion.handlers.click();
  assert.equal(x.root.dataset.motionPaused,'true'); assert.equal(x.motion.attrs['aria-pressed'],'true');
  x.motion.handlers.click(); assert.equal(x.root.dataset.motionPaused,'false');
  x.reduced.matches=true; x.reduced.change(); assert.equal(x.root.dataset.motionPaused,'true'); assert.equal(x.motion.hidden,true);
  const initial=setup({reduce:true}); assert.equal(initial.root.dataset.motionPaused,'true'); assert.equal(initial.motion.hidden,true);
});
test('matrix selection changes the explanatory text and selected state', () => {
  const x=setup(); x.buttons[1].handlers.click(); assert.match(x.description.textContent,/acteur B/);
  assert.deepEqual(x.buttons.map(b=>b.attrs['aria-pressed']), ['false','true','false']);
  x.buttons[2].handlers.click(); assert.match(x.description.textContent,/restent à documenter/);
});
test('home enhancement has no effect on other pages', () => {const x=setup({present:false}); assert.equal(x.menu.handlers.click,undefined);});
test('large background images wait for their section, or load at once without observer', () => {
  const eager = setup();
  assert.ok(eager.backgrounds.every(node => node.classList.contains('is-near')));
  const watched = [];
  let notify;
  class Observer { constructor(fn, options) { notify = fn; this.options = options; } observe(node) { watched.push(node); } unobserve() {} }
  const lazy = setup({observer: Observer});
  assert.equal(watched.length, 3);
  assert.ok(lazy.backgrounds.every(node => !node.classList.contains('is-near')));
  notify([{isIntersecting: true, target: lazy.backgrounds[1]}, {isIntersecting: false, target: lazy.backgrounds[2]}], {unobserve() {}});
  assert.equal(lazy.backgrounds[1].classList.contains('is-near'), true);
  assert.equal(lazy.backgrounds[2].classList.contains('is-near'), false);
});
test('sticky header changes at the scroll threshold', () => {
  const x=setup(); assert.equal(x.header.classList.contains('scrolled'),false);
  x.win.scrollY=75; x.win.handlers.scroll(); assert.equal(x.header.classList.contains('scrolled'),true);
  x.win.scrollY=0; x.win.handlers.scroll(); assert.equal(x.header.classList.contains('scrolled'),false);
});

const home = readFileSync(new URL('../../index.html', import.meta.url), 'utf8');
const sha = text => createHash('sha256').update(text, 'utf8').digest('hex');

// Contenus d'accueil épinglés par empreinte, avec le motif de leur version
// courante. La refonte architecturale a remplacé la comparaison à l'accueil
// approuvé de 6333ccbd par ces empreintes : la garde conserve sa force — rien
// ne change en silence — mais une évolution assumée s'inscrit ici, datée et
// motivée, au lieu d'être impossible.
const APPROVED = {
  situations: ['35a1d0e80f1698105f7e1f9ea97bbaad90eba9f3465b9b75977864cc9f92ddd5',
    'Refonte 2026-12 : sept situations resserrées, grille d’entrée unique et ouverte'],
  cases: ['c2526b35dcc4e05577caef526f58180ddeac7e4fbe8770f3a2c943f15e9d7e8d',
    'Refonte 2026-12 : cas TPM et SUEZ illustratifs non contractuels, cas port–lagune conservé'],
  heroPrimary: 'Nous contacter',
};
const PRESELECTIONS = ['vulnerabilite', 'strategie', 'gouvernance', 'sfn', 'projet', 'planification', 'formation'];

test('the seven situations retain every text, link and preselection', () => {
  const cards = home.match(/<article class="problem-card">[\s\S]*?<\/article>/g) || [];
  assert.equal(cards.length, 7);
  for (const key of PRESELECTIONS) {
    assert.equal(cards.filter(card => card.includes(`qualifier-un-besoin.html?problematique=${key}`)).length, 1, key);
  }
  for (const card of cards) {
    assert.match(card, /<span class="problem-index">\d\d<\/span>/);
    assert.match(card, /<h3>[^<]+<\/h3>/);
    assert.match(card, /<p>[^<]+<\/p>/);
  }
  assert.equal(sha(cards.join('')), APPROVED.situations[0], APPROVED.situations[1]);
});
test('situations are the primary entry grid, open and labelled', () => {
  const section = home.match(/<section class="section alt" id="situations">[\s\S]*?<\/section>/);
  assert.ok(section, 'la grille des situations est une section propre de l’accueil');
  assert.match(section[0], /<h2>Reconnaître rapidement votre besoin\.<\/h2>/);
  assert.equal((section[0].match(/class="problem-card"/g) || []).length, 7);
  // La grille n'est plus repliée : elle est le point d'entrée principal.
  assert.doesNotMatch(section[0], /<details\b/);
});
test('the compact proof strip retains all three contents and destinations', () => {
  const cases = home.match(/<article class="proof-strip-item">[\s\S]*?<\/article>/g) || [];
  assert.equal(cases.length, 3);
  for (const anchor of ['#tpm', '#suez', '#port-lagune']) {
    assert.equal(cases.filter(c => c.includes(`preuves-demonstrateurs.html${anchor}`)).length, 1, anchor);
  }
  // Chaque cas porte sa réserve de non-contractualité dès l'accueil.
  assert.equal(cases.filter(c => /non contractuel|construit pour l’exercice/.test(c)).length, 3);
  assert.equal(sha(cases.join('')), APPROVED.cases[0], APPROVED.cases[1]);
});
test('hero actions contact first and reveal the offers, with method still in both menus', () => {
  const actions = home.match(/<div class="hero-actions">([\s\S]*?)<\/div>/)[1];
  assert.match(actions, new RegExp(`class="btn btn-primary" href="qualifier-un-besoin\\.html">${APPROVED.heroPrimary}`));
  assert.match(actions, /class="btn btn-glass" href="#expertises">/);
  for (const mode of ['desktop', 'mobile']) {
    const nav = home.match(new RegExp('<nav class="' + mode + '-nav"[\\s\\S]*?<\\/nav>'))[0];
    assert.match(nav, /href="methode\.html"/);
    assert.match(nav, /href="qualifier-un-besoin\.html"/);
  }
});
