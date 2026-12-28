import poses from './poses.json';

const KINDS = { standing: 'Standing', balance: 'Balance', strength: 'Strength', backbend: 'Backbends', seated: 'Seated', floor: 'On the floor', inversion: 'Legs up' };
const picture = (id) => `${import.meta.env.BASE_URL}media/poses/${id}.webp`;
const holds = (seconds) => (seconds === 60 ? '1 minute' : `${seconds} seconds`);

export function initPoses() {
  const stage = document.querySelector('[data-pose-stage]');
  if (!stage) return;
  const shelf = document.querySelector('[data-pose-shelf]');
  const filter = document.querySelector('[data-pose-filter]');
  document.querySelector('[data-pose-count]').textContent = poses.length === 60 ? 'Sixty' : poses.length;

  const show = (pose) => {
    stage.innerHTML = `
      <div class="pose-sun"><img src="${picture(pose.id)}" alt="${pose.name}, drawn" /></div>
      <div class="pose-facts">
        <h3>${pose.name}</h3>
        ${pose.sanskrit ? `<p class="pose-sanskrit" lang="sa-Latn">${pose.sanskrit}</p>` : ''}
        <p>Hold for ${holds(pose.hold)}. On a computer, Sunfold watches: ${pose.watches.join(', ').toLowerCase()}.</p>
      </div>`;
    shelf.querySelectorAll('button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.pose === pose.id)));
  };

  shelf.innerHTML = Object.entries(KINDS).map(([kind, title]) => {
    const own = poses.filter((p) => p.category === kind);
    return own.length ? `
      <section class="pose-kind" data-kind="${kind}" aria-label="${title}">
        <h3>${title}</h3>
        <ul>${own.map((p) => `<li><button type="button" data-pose="${p.id}" aria-pressed="false"><span class="pose-figure"><img src="${picture(p.id)}" alt="" loading="lazy" /></span><span>${p.name}</span></button></li>`).join('')}</ul>
      </section>` : '';
  }).join('');

  const kinds = ['all', ...Object.keys(KINDS).filter((k) => poses.some((p) => p.category === k))];
  filter.innerHTML = kinds.map((k) => `<button type="button" class="seg seg-sun" aria-pressed="${k === 'all'}" data-kind="${k}">${KINDS[k] ?? 'All'}</button>`).join('');
  filter.addEventListener('click', (event) => {
    const kind = event.target.closest('button')?.dataset.kind;
    if (!kind) return;
    filter.querySelectorAll('button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.kind === kind)));
    shelf.querySelectorAll('.pose-kind').forEach((s) => { s.hidden = kind !== 'all' && s.dataset.kind !== kind; });
    window.dispatchEvent(new Event('poses:resized'));
  });
  shelf.addEventListener('click', (event) => {
    const id = event.target.closest('button')?.dataset.pose;
    if (id) show(poses.find((p) => p.id === id));
  });
  show(poses.find((p) => p.id === 'dancer_pose') ?? poses[0]);
}
