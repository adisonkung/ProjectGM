import { imageReady, pageImages } from './page-assets';

const PIXEL = 'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7';

describe('what a page still has to load', () => {
  let host: HTMLElement;
  beforeEach(() => { host = document.createElement('div'); document.body.appendChild(host); });
  afterEach(() => host.remove());

  it('finds images, posters and the pictures of styles, also on pseudo elements', () => {
    host.innerHTML = `<style>.pa-b { background: url(/small/portraits/aren.webp) } .pa-m { -webkit-mask-image: url(/small/portraits/fei.webp); mask-image: url(/small/portraits/fei.webp) }
      .pa-p::before { content: ''; background-image: linear-gradient(#000, #fff), url("/small/portraits/kael.webp") } .pa-n::after { background-image: url(/never.webp) }</style>
      <img src="/small/portraits/han.webp"><video poster="/small/banners/kael.webp"></video><i class="pa-b">b</i><i class="pa-m">m</i><i class="pa-p">p</i><i class="pa-n">n</i>`;
    const found = pageImages([host]).map(i => new URL(i.url).pathname).sort();
    expect(found).toEqual(['/small/banners/kael.webp', '/small/portraits/aren.webp', '/small/portraits/fei.webp', '/small/portraits/han.webp', '/small/portraits/kael.webp']);
  });

  it('leaves out what is hidden and lazy images far below the screen', () => {
    host.innerHTML = `<div style="display:none"><img src="/hidden.webp"></div>
      <img loading="lazy" src="/near.webp" style="position:fixed;top:0;left:0;width:9px;height:9px">
      <img loading="lazy" src="/far.webp" style="position:absolute;top:30000px;width:9px;height:9px">`;
    expect(pageImages([host]).map(i => new URL(i.url).pathname)).toEqual(['/near.webp']);
  });

  it('reads the styles of an element once, but looks at pictures again', () => {
    host.innerHTML = `<i style="background:url(/one.webp)">i</i><img src="/two.webp">`;
    const looked = new WeakSet<Element>(), paths = () => pageImages([host], looked).map(i => new URL(i.url).pathname);
    expect(paths()).toEqual(['/one.webp', '/two.webp']);
    host.insertAdjacentHTML('beforeend', '<i style="background:url(/three.webp)">i</i>');
    expect(paths()).toEqual(['/two.webp', '/three.webp']);
  });

  it('a broken picture counts as done: it never locks the page', async () => {
    await expectAsync(imageReady({ url: PIXEL })).toBeResolved();
    await expectAsync(imageReady({ url: 'data:image/png;base64,broken' })).toBeResolved();
  });
});
