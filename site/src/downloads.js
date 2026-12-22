import catalog from '../downloads.json';

const SYSTEMS = [
  { key: 'macos', label: 'macOS' },
  { key: 'windows', label: 'Windows' },
  { key: 'android', label: 'Android' },
  { key: 'iphone', label: 'iPhone' },
];

const ICONS = {
  macos: '<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8 20h8M12 16v4"/>',
  windows: '<rect x="3" y="3" width="8" height="8"/><rect x="13" y="3" width="8" height="8"/><rect x="3" y="13" width="8" height="8"/><rect x="13" y="13" width="8" height="8"/>',
  android: '<rect x="7" y="2" width="10" height="20" rx="2"/><path d="M11 18h2"/>',
  iphone: '<rect x="6" y="2" width="12" height="20" rx="3"/><path d="M11 18h2"/>',
};

const ARCH_LABELS = {
  arm64: 'Apple silicon (arm64)',
  x86_64: 'Intel (x86_64)',
  x64: '64-bit Intel or AMD (x64)',
  any: 'Any phone processor',
};

const SYSTEM_NAMES = { macos: 'a Mac', windows: 'Windows', android: 'Android', iphone: 'an iPhone', ipad: 'an iPad', linux: 'Linux' };

function icon(name) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox', '0 0 24 24');
  svg.setAttribute('aria-hidden', 'true');
  svg.innerHTML = ICONS[name] ?? '';
  return svg;
}

function el(tag, props = {}, children = []) {
  const node = document.createElement(tag);
  Object.entries(props).forEach(([key, value]) => {
    if (value === undefined || value === null) return;
    if (key === 'text') node.textContent = value;
    else if (key === 'class') node.className = value;
    else node.setAttribute(key, value);
  });
  children.forEach((child) => child && node.append(child));
  return node;
}

function formatSize(bytes) {
  if (!Number.isFinite(bytes) || bytes <= 0) return null;
  return bytes >= 1_000_000 ? `${(bytes / 1_000_000).toFixed(1)} MB` : `${Math.round(bytes / 1000)} KB`;
}

function formatDate(iso) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(iso ?? '')) return null;
  const [y, m, d] = iso.split('-').map(Number);
  return new Date(Date.UTC(y, m - 1, d)).toLocaleDateString('en-GB', { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' });
}

// Only https links are offered; anything else in the manifest is treated as a missing link.
function safeUrl(value) {
  try {
    const url = new URL(value);
    return url.protocol === 'https:' ? url.href : null;
  } catch {
    return null;
  }
}

export function detectSystem(nav = typeof navigator === 'undefined' ? {} : navigator) {
  const ua = nav.userAgent ?? '';
  const platform = nav.userAgentData?.platform ?? nav.platform ?? '';
  if (/android/i.test(ua)) return 'android';
  if (/iphone|ipod/i.test(ua)) return 'iphone';
  // iPadOS reports itself as a Mac; touch points tell them apart.
  if (/ipad/i.test(ua) || (/mac/i.test(platform) && nav.maxTouchPoints > 1)) return 'ipad';
  // The user agent is checked before navigator.platform, which some browsers leave unchanged when the agent string differs.
  if (/windows/i.test(ua)) return 'windows';
  if (/mac os x/i.test(ua) || /mac/i.test(platform)) return 'macos';
  if (/win/i.test(platform)) return 'windows';
  if (/linux|cros/i.test(`${platform} ${ua}`)) return 'linux';
  return null;
}

function readSelection() {
  const params = new URLSearchParams(window.location.search);
  return { app: params.get('app'), os: params.get('os') };
}

export function initDownloads() {
  const root = document.querySelector('[data-download-panel]');
  const selector = document.querySelector('[data-platform-selector]');
  const note = document.querySelector('[data-download-note]');
  const detectLine = document.querySelector('[data-download-detect]');
  const productButtons = [...document.querySelectorAll('[data-product]')];
  if (!root || !selector) return;

  const products = catalog?.products ?? {};
  const releaseUrl = safeUrl(catalog?.releaseUrl);
  const checksumsUrl = safeUrl(catalog?.checksumsUrl);

  if (!Object.keys(products).length) {
    productButtons.forEach((button) => { button.hidden = true; });
    document.querySelectorAll('[data-release-version]').forEach((node) => { node.textContent = 'version not listed'; });
    selector.replaceChildren();
    if (detectLine) detectLine.textContent = '';
    root.replaceChildren(
      el('h3', { text: 'Download details are not available' }),
      el('p', { class: 'dl-state' }, releaseUrl
        ? [document.createTextNode('The list of files could not be read. '), el('a', { href: releaseUrl, rel: 'noopener', text: 'The release page on GitHub' }), document.createTextNode(' has every file.')]
        : [document.createTextNode('The list of files could not be read, and no release page is listed. Please try again later.')]),
    );
    if (note) note.textContent = '';
    return;
  }

  const firstVersion = Object.values(products).flatMap((p) => Object.values(p.platforms ?? {})).map((p) => p.file?.version).find(Boolean);
  document.querySelectorAll('[data-release-version]').forEach((node) => {
    node.textContent = firstVersion ? `version ${firstVersion}` : 'version not yet set';
  });
  const isPreRelease = catalog.channel === 'pre-release';
  const detected = detectSystem();
  const requested = readSelection();

  let productKey = products[requested.app] ? requested.app : (detected === 'android' || detected === 'iphone') && products.sunfold ? 'sunfold' : Object.keys(products)[0];
  let platformKey = SYSTEMS.some((s) => s.key === requested.os) ? requested.os : SYSTEMS.some((s) => s.key === detected) ? detected : 'macos';

  const product = () => products[productKey];

  function offeredOn() {
    const names = SYSTEMS.filter(({ key }) => stateOf(key).kind === 'ready').map((s) => s.label);
    return names.length > 1 ? `${names.slice(0, -1).join(', ')} and ${names.at(-1)}` : names[0] ?? '';
  }

  function stateOf(key) {
    const platform = product().platforms?.[key];
    if (!platform) return { kind: 'unavailable' };
    if (platform.comingSoon) return { kind: 'soon', platform };
    const url = safeUrl(platform.file?.url);
    if (!url) return { kind: 'missing', platform };
    return { kind: 'ready', platform, url };
  }

  function renderDetectLine() {
    if (!detectLine) return;
    if (!detected) {
      detectLine.textContent = 'Choose the app and the system you want.';
      return;
    }
    let text = `This looks like ${SYSTEM_NAMES[detected]}, so it is chosen for you. You can pick any other system.`;
    if (detected === 'ipad') text = 'This looks like an iPad. There is no iPad version. You can still pick a system for another device.';
    if (detected === 'linux') text = 'This looks like Linux. There is no Linux version. You can still pick a system for another device.';
    // Browsers do not report a Mac's processor reliably, so the requirement is stated rather than detected.
    if (detected === 'macos') text += ' The Mac apps need Apple silicon (M1 or later); Intel Macs are not supported.';
    detectLine.textContent = text;
  }

  function renderPlatforms() {
    selector.replaceChildren();
    SYSTEMS.forEach(({ key, label }) => {
      const state = stateOf(key);
      const status = state.kind === 'soon' ? 'Coming soon' : state.kind === 'unavailable' ? 'Not available' : null;
      const button = el('button', {
        type: 'button',
        class: `seg${state.kind === 'unavailable' ? ' seg-off' : ''}`,
        'aria-pressed': String(key === platformKey),
        'data-platform': key,
      }, [icon(key), el('span', { text: label }), status ? el('small', { text: status }) : null]);
      button.addEventListener('click', () => {
        platformKey = key;
        render();
      });
      selector.append(button);
    });
  }

  function metaItem(label, value) {
    if (!value) return null;
    return el('div', {}, [el('dt', { text: label }), el('dd', { text: value })]);
  }

  function copyButton(value, label) {
    const button = el('button', { type: 'button', class: 'copy', text: label });
    button.addEventListener('click', async () => {
      try {
        await navigator.clipboard.writeText(value);
        button.textContent = 'Copied';
      } catch {
        button.textContent = 'Select and copy it';
      }
      setTimeout(() => { button.textContent = label; }, 2400);
    });
    return button;
  }

  function releaseLinks() {
    const links = el('p', { class: 'dl-links' });
    if (releaseUrl) links.append(el('a', { href: releaseUrl, rel: 'noopener', text: 'Release page on GitHub' }));
    if (checksumsUrl) links.append(el('a', { href: checksumsUrl, rel: 'noopener', text: 'SHA256SUMS.txt' }));
    return links.childElementCount ? links : null;
  }

  function renderPanel() {
    const state = stateOf(platformKey);
    const system = SYSTEMS.find((s) => s.key === platformKey);
    const name = product().name;
    const heading = el(`h${root.dataset.headingLevel ?? '3'}`, { text: `${name} for ${system.label}`, tabindex: '-1' });

    if (state.kind === 'unavailable') {
      const alternative = Object.entries(products).find(([key, p]) => key !== productKey && p.platforms?.[platformKey] && !p.platforms[platformKey].comingSoon);
      const body = [
        heading,
        el('p', { class: 'dl-state', text: `${name} is not available for ${system.label}.${offeredOn() ? ` ${name} is available for ${offeredOn()}.` : ''}` }),
      ];
      if (alternative) {
        const switchButton = el('button', { type: 'button', class: 'btn', text: `See ${alternative[1].name} for ${system.label}` });
        switchButton.addEventListener('click', () => {
          productKey = alternative[0];
          render();
          root.querySelector('h2, h3')?.focus();
        });
        body.push(el('div', { class: 'dl-actions' }, [switchButton]));
      }
      root.replaceChildren(...body);
      if (note) note.textContent = '';
      return;
    }

    if (state.kind === 'soon') {
      root.replaceChildren(
        el('div', { class: 'dl-head' }, [heading, el('div', { class: 'dl-badges' }, [el('span', { class: 'badge badge-soon', text: 'Coming soon' })])]),
        el('p', { class: 'dl-state', text: `${name} for ${system.label} is planned. There is no file or release date yet.` }),
        el('div', { class: 'dl-actions' }, [el('span', { class: 'btn', 'aria-disabled': 'true', text: 'Not yet available' })]),
      );
      if (note) note.textContent = '';
      return;
    }

    const { platform } = state;
    const file = platform.file ?? {};
    const badges = [];
    if (isPreRelease) badges.push(el('span', { class: 'badge badge-pre', text: 'Pre-release' }));
    if (/test/.test(platform.signing ?? file.signing ?? '')) badges.push(el('span', { class: 'badge badge-test', text: 'Test key' }));

    const meta = el('dl', { class: 'dl-meta' }, [
      metaItem('Version', file.version),
      metaItem('Released', formatDate(file.date)),
      metaItem('Format', file.format),
      metaItem('Size', formatSize(file.sizeBytes)),
      metaItem('Needs', file.minimumOS ? file.minimumOS.replace(/^([^,]+)(,.*)?$/, '$1 or later$2') : null),
      metaItem('Processor', file.architectures?.length ? file.architectures.map((a) => ARCH_LABELS[a] ?? a).join(', ') : null),
      metaItem('Signing', file.signing ? file.signing.charAt(0).toUpperCase() + file.signing.slice(1) : null),
    ]);


    const checksum = file.sha256
      ? el('div', { class: 'dl-sha' }, [
        el('p', {}, [el('strong', { text: 'SHA-256' })]),
        el('code', { text: file.sha256 }),
        copyButton(file.sha256, 'Copy checksum'),
      ])
      : el('p', { class: 'dl-sha', text: 'No checksum is listed for this file yet.' });

    const actions = el('div', { class: 'dl-actions' });
    if (state.kind === 'ready') {
      const size = formatSize(file.sizeBytes);
      actions.append(el('a', { class: 'btn', href: state.url, 'data-download-link': platformKey, text: `Download ${file.name ?? name}${size ? `, ${size}` : ''}` }));
    } else {
      actions.append(el('span', { class: 'btn', 'aria-disabled': 'true', text: 'Link unavailable' }));
    }
    actions.append(el('a', { href: `${root.dataset.installHref ?? '#install-'}${platformKey}`, text: `How to install on ${system.label}` }));
    if (state.kind === 'ready' && (platformKey === 'android' || platformKey === 'iphone') && detected !== platformKey) {
      actions.append(copyButton(state.url, 'Copy link for your phone'));
    }

    root.replaceChildren(...[
      el('div', { class: 'dl-head' }, [heading, el('div', { class: 'dl-badges' }, badges)]),
      meta,
      checksum,
      actions,
      releaseLinks(),
    ].filter(Boolean));

    if (!note) return;
    if (state.kind === 'ready') {
      const host = new URL(state.url).hostname.replace(/^www\./, '');
      note.textContent = file.sha256
        ? `The file downloads from ${host}. Compare its SHA-256 checksum with the one above before you open it.`
        : `The file downloads from ${host}. No checksum is listed for it yet.`;
    } else {
      note.replaceChildren(document.createTextNode('This file’s link is missing right now. '), releaseUrl
        ? el('a', { href: releaseUrl, rel: 'noopener', text: 'The release page lists every file.' })
        : document.createTextNode('Please check again later.'));
    }
  }

  function render() {
    // The system buttons are rebuilt on each change, so keyboard focus is carried over to the new button.
    const focusedPlatform = document.activeElement?.dataset?.platform;
    productButtons.forEach((button) => button.setAttribute('aria-pressed', String(button.dataset.product === productKey)));
    renderPlatforms();
    renderPanel();
    if (focusedPlatform) selector.querySelector(`[data-platform="${focusedPlatform}"]`)?.focus();
  }

  productButtons.forEach((button) => {
    button.addEventListener('click', () => {
      productKey = button.dataset.product;
      render();
    });
  });

  renderDetectLine();
  render();
  document.querySelector('[data-download-grid]')?.classList.remove('is-pending');
}
