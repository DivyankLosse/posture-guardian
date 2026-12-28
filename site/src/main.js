import './styles.css';
import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { initDownloads } from './downloads.js';
import { initPoses } from './poses.js';
import sky from './sky.json';

gsap.registerPlugin(ScrollTrigger);

const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
document.documentElement.classList.add('js');
window.__pgReady = true;
const isHome = Boolean(document.querySelector('[data-opening]'));

const HOW = [
  { title: 'Your camera sees you', body: 'Care Up reads frames from the camera you already use. You can pause it at any moment. Each frame is measured, then discarded.' },
  { title: 'Points on shoulders and head', body: 'An on-device pose model places points on shoulders, head and hips. The engine works from those points, and the lines on screen show what it measured.' },
  { title: 'One gentle cue', body: 'When a lean holds for 30 seconds, Care Up says so once, then waits until you move before it speaks again.' },
  { title: 'Pictures stay on the device', body: 'Camera pictures are not saved or sent. The privacy page sets out what stays on the device and what leaves it.' },
];

/* ---------- Nav follows the world you are in ---------- */
function initNavTheme() {
  const nav = document.querySelector('[data-nav]');
  if (!nav || !isHome) return;
  const zones = [
    ['.approach', 'paper'], ['#keel', 'keel'], ['#sunfold', 'plum'], ['.poses', 'paper'], ['.how', 'paper'],
    ['.line', 'paper'], ['.devices', 'paper'], ['.download', 'paper'],
    ['.faq', 'paper'],
  ];
  zones.forEach(([selector, theme]) => {
    ScrollTrigger.create({
      trigger: selector,
      start: 'top 48px',
      end: 'bottom 48px',
      onToggle: (self) => { if (self.isActive) nav.dataset.navTheme = theme; },
    });
  });
  ScrollTrigger.create({
    trigger: '.opening', start: 'top top', end: 'bottom 48px',
    onToggle: (self) => { if (self.isActive) nav.dataset.navTheme = 'keel'; },
  });
}

/* ---------- 1. Opening ---------- */
function initOpening() {
  if (reduceMotion) return;
  const readout = document.querySelector('[data-level-value]');
  const level = { deg: 4 };
  const nav = document.querySelector('[data-nav]');

  const tl = gsap.timeline({
    defaults: { ease: 'none' },
    scrollTrigger: {
      trigger: '.opening-stage',
      start: 'top top',
      end: '+=220%',
      pin: true,
      scrub: 0.7,
      onUpdate: (self) => { if (nav) nav.dataset.navTheme = self.progress > 0.78 ? 'sunfold' : 'keel'; },
    },
  });

  tl.to('.opening-cue', { autoAlpha: 0, duration: 0.2 }, 0)
    .to(level, { deg: 0, duration: 1, ease: 'power2.inOut', onUpdate: () => { readout.textContent = level.deg.toFixed(1); } }, 0)
    .to('.level-line', { rotation: 0, duration: 1, ease: 'power2.inOut' }, 0)
    .to('.frame-1', { autoAlpha: 0, y: -50, duration: 0.35 }, 0.7)
    .fromTo('.frame-2', { autoAlpha: 0, y: 50 }, { autoAlpha: 1, y: 0, duration: 0.35 }, 0.95)
    .to('.art-sunrise', { opacity: 1, duration: 0.9 }, 1.6)
    .to('.frame-2', { autoAlpha: 0, y: -50, duration: 0.35 }, 1.75)
    .to('.level-read', { autoAlpha: 0, duration: 0.3 }, 2.2)
    .fromTo('.art-sunfold', { opacity: 0 }, { opacity: 1, duration: 0.6 }, 2.8)
    .fromTo('.sf-layer', { yPercent: 70 }, { yPercent: 0, duration: 1, stagger: 0.08, ease: 'power2.out' }, 2.8)
    .fromTo('.sf-sun', { yPercent: 120 }, { yPercent: 0, duration: 1, ease: 'power2.out' }, 2.85)
    .to('.level-line', { opacity: 0, duration: 0.4 }, 3.0)
    // The Sunfold landscape rises, and the privacy line arrives with it and holds as the scene's headline.
    .fromTo('.frame-4', { autoAlpha: 0, y: 50 }, { autoAlpha: 1, y: 0, duration: 0.45 }, 3.0)
    .to({}, { duration: 0.9 });
}

/* ---------- 5. How it works ---------- */
function initHow() {
  const tabs = [...document.querySelectorAll('.how-stations [role="tab"]')];
  const panel = document.getElementById('how-panel');
  if (!tabs.length || !panel) return;
  const visual = panel.querySelector('.how-visual');
  const title = panel.querySelector('[data-how-title]');
  const body = panel.querySelector('[data-how-body]');
  const progress = document.querySelector('[data-how-progress]');

  const select = (index, focus = false) => {
    tabs.forEach((tab, i) => {
      tab.setAttribute('aria-selected', String(i === index));
      tab.tabIndex = i === index ? 0 : -1;
    });
    panel.setAttribute('aria-labelledby', tabs[index].id);
    visual.dataset.active = String(index);
    title.textContent = HOW[index].title;
    body.textContent = HOW[index].body;
    progress.style.transform = `scaleX(${(index + 0.5) / tabs.length})`;
    if (focus) tabs[index].focus();
  };

  let pinned = null;
  let current = 0;
  // While the stations are pinned, a click scrolls to that station so scroll and selection agree.
  const go = (index, focus = false) => {
    if (pinned) {
      const span = pinned.end - pinned.start;
      window.scrollTo({ top: pinned.start + ((index + 0.5) / tabs.length) * span, behavior: 'smooth' });
    }
    current = index;
    select(index, focus);
  };

  tabs.forEach((tab, index) => {
    tab.addEventListener('click', () => go(index));
    tab.addEventListener('keydown', (event) => {
      const step = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[event.key];
      if (step) { event.preventDefault(); go((index + step + tabs.length) % tabs.length, true); }
      if (event.key === 'Home') { event.preventDefault(); go(0, true); }
      if (event.key === 'End') { event.preventDefault(); go(tabs.length - 1, true); }
    });
  });
  select(0);

  // Called after the opening pin exists, so the pin spacing above is already counted.
  return function pinToScroll() {
    if (reduceMotion) return;
    gsap.matchMedia().add('(min-height: 720px)', () => {
      progress.style.transition = 'none';
      pinned = ScrollTrigger.create({
        trigger: '.how-line',
        start: 'top 104px',
        end: () => `+=${tabs.length * 45}%`,
        pin: true,
        onUpdate: (self) => {
          const index = Math.min(tabs.length - 1, Math.floor(self.progress * tabs.length));
          if (index !== current) { current = index; select(index); }
          progress.style.transform = `scaleX(${(0.5 + self.progress * (tabs.length - 1)) / tabs.length})`;
        },
      });
      return () => { pinned = null; progress.style.transition = ''; };
    });
  };
}


/* ---------- 6. Screens on the line: a slow loop that never asks you to scroll ---------- */
function initLine() {
  const stage = document.querySelector('[data-line]');
  const track = stage?.querySelector('[data-line-track]');
  if (!track) return;
  const originals = [...track.children];
  // Lazy pictures would arrive blank as they slide in from the side, so all of them load once the line is near.
  new IntersectionObserver(([entry], observer) => {
    if (!entry.isIntersecting) return;
    track.querySelectorAll('img').forEach((img) => { img.loading = 'eager'; });
    observer.disconnect();
  }, { rootMargin: '100% 0px' }).observe(stage);
  // Each piece hangs slightly off true, like washing on a line.
  const rest = (i) => (i % 2 ? 1.4 : -1.1);
  originals.forEach((item, i) => gsap.set(item, { rotation: rest(i) }));
  if (reduceMotion) return;

  // A second copy follows the first, so the loop wraps without a jump. Copies are hidden from assistive tech.
  originals.forEach((item) => {
    const copy = item.cloneNode(true);
    copy.setAttribute('aria-hidden', 'true');
    copy.querySelectorAll('img').forEach((img) => { img.alt = ''; });
    track.append(copy);
  });
  const items = [...track.children];
  items.forEach((item, i) => gsap.set(item, { rotation: rest(i % originals.length) }));

  const loopWidth = () => items[originals.length].offsetLeft - items[0].offsetLeft;
  const loop = gsap.to(track, { x: () => -loopWidth(), duration: originals.length * 7, ease: 'none', repeat: -1 });
  const sways = items.map((item, i) => gsap.to(item, {
    rotation: rest(i % originals.length) * -0.6,
    duration: 2.6 + (i % 3) * 0.7,
    ease: 'sine.inOut',
    yoyo: true,
    repeat: -1,
    delay: (i % 4) * 0.4,
  }));
  window.addEventListener('resize', () => loop.invalidate());

  // Only run while the line is on screen; nobody can see it stop there.
  new IntersectionObserver(([entry]) => {
    [loop, ...sways].forEach((t) => (entry.isIntersecting ? t.resume() : t.pause()));
  }).observe(stage);
}

/* ---------- Quiet entrances for the rest ---------- */
function initReveals() {
  if (reduceMotion) return;
  const targets = ['.approach-title', '.approach-body > p', '.app-text > *', '.app-shot'];
  targets.forEach((selector) => {
    gsap.utils.toArray(selector).forEach((node, i) => {
      // Opacity only: visibility:hidden would drop headings from the accessibility tree.
      gsap.fromTo(node, { opacity: 0, y: 36 }, {
        opacity: 1, y: 0, duration: 1, ease: 'power3.out', delay: (i % 4) * 0.06,
        scrollTrigger: { trigger: node, start: 'top 88%', once: true },
      });
    });
  });
}

if (!reduceMotion && isHome) document.documentElement.classList.add('motion-on');
if (import.meta.env.DEV) window.__ScrollTrigger = ScrollTrigger;
// Pinned sections must be created in page order so each one accounts for the pins above it.
initDownloads();
initPoses();
window.addEventListener('poses:resized', () => ScrollTrigger.refresh());
const pinHow = initHow();
if (isHome) {
  initOpening();
  pinHow?.();
  initLine();
  initReveals();
  initNavTheme();
}
