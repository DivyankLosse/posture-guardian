import { defineConfig } from 'vite';
import { resolve } from 'node:path';

const page = (name) => resolve(import.meta.dirname, name);
const LIVE_URL = 'https://divyanklosse.github.io/posture-guardian/';

// The live site sits in a subfolder. Vite moves asset paths there itself, but not page links or social-card addresses.
function livePages(base) {
  return {
    name: 'live-pages',
    transformIndexHtml: {
      order: 'post',
      handler(html, { path }) {
        const address = LIVE_URL + path.replace(/^\//, '').replace(/^index\.html$/, '');
        const toBase = (_, start) => `${start}${base}`;
        const head = path.endsWith('404.html')
          ? '<meta name="robots" content="noindex" />'
          : `<link rel="canonical" href="${address}" />\n  <meta property="og:url" content="${address}" />`;
        return html
          .replace(new RegExp(`(<a\\b[^>]*?\\shref=")/(?!${base.slice(1)})`, 'g'), toBase)
          .replace(new RegExp(`(\\sdata-install-href=")/(?!${base.slice(1)})`, 'g'), toBase)
          .replace(/(<meta property="og:image" content=")[^"]*og\.png"/, `$1${LIVE_URL}og.png"`)
          .replace('</head>', `  ${head}\n</head>`);
      },
    },
  };
}

export default defineConfig(({ mode }) => {
  const live = mode === 'live';
  const base = live ? new URL(LIVE_URL).pathname : '/';
  return {
    base,
    plugins: live ? [livePages(base)] : [],
    build: {
      outDir: live ? 'dist-live' : 'dist',
      rollupOptions: {
        input: {
          main: page('index.html'),
          download: page('download.html'),
          releaseNotes: page('release-notes.html'),
          support: page('support.html'),
          privacy: page('privacy.html'),
          terms: page('terms.html'),
          notFound: page('404.html'),
        },
      },
    },
  };
});
