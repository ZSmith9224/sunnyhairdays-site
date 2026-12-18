/* sqs-lite: small stand-ins for the parts of Squarespace's JavaScript that the
   case-study pages relied on, now that Squarespace's own scripts are gone.
   - files: any image or video address on Squarespace's servers (including ones
     Zach's scripts build later) is pointed at the copy on this site
   - video blocks and background videos become plain <video> elements
   - focal points on cropped images
   - galleries: masonry, strips, reel (slider) and lightbox */
(function () {
  var MAP = window.SWB_ASSETS || {};
  var SITE_ID = '63e5b065c667006df33d8e73';

  var VAR = window.SWB_VAR || {}, HAS = {};
  [500, 1000, 1500].forEach(function (w) { HAS[w] = {}; (VAR[w] || []).forEach(function (n) { HAS[w][n] = 1; }); });
  // Squarespace's ?format=Nw asks for an N-pixel-wide copy: use the matching smaller file
  function variant(path, u) {
    var f = /[?&](?:amp;)?format=(\d+)w/.exec(u);
    if (!f || path.indexOf('/img/') !== 0) return path;
    var n = +f[1], name = path.slice(5), ws = [500, 1000, 1500];
    for (var k = 0; k < ws.length; k++) {
      var w = ws[k]; if (n > w) continue;
      if (HAS[w][name]) return '/img/w' + w + '/' + name;
      if (HAS[w][name + '.jpg']) return '/img/w' + w + '/' + name + '.jpg';
    }
    return path;
  }
  function local(u) {
    if (!u) return null;
    if (u.indexOf('/img/') === 0 && u.indexOf('format=') > 0) { var v = variant(u.split('?')[0], u); return v === u.split('?')[0] ? null : v; }
    if (u.indexOf('squarespace') < 0) return null;
    var base = u.replace(/&amp;/g, '&').split(/[?#]/)[0];
    if (base.indexOf('//') === 0) base = 'https:' + base;
    base = base.replace(/^http:/, 'https:');
    if (MAP[base]) return variant(MAP[base], u);
    var v = base.match(/video\.squarespace-cdn\.com\/content\/v1\/[0-9a-f]+\/([0-9a-f-]{36})/);
    if (v) return '/video/' + v[1] + '.mp4';
    return null;
  }
  window.SWB_local = local;

  /* Point Squarespace addresses at local copies as Zach's scripts write them, before the
     browser starts fetching (the MutationObserver below catches anything else). */
  var URLRE = /(?:https?:)?\/\/(?:images\.squarespace-cdn\.com|static1\.squarespace\.com|video\.squarespace-cdn\.com)\/[^\s"'()<>\\,]+/g;
  function rewrite(str) {
    if (typeof str !== 'string' || (str.indexOf('squarespace') < 0 && str.indexOf('format=') < 0)) return str;
    return str.replace(URLRE, function (u) { var n = local(u); return n || u; })
              .replace(/\/img\/[^\s"'()<>\\,?]+\?format=\d+w/g, function (u) { return local(u) || u; });
  }
  window.SWB_rewrite = rewrite;
  function wrapSetter(proto, prop) {
    var d = Object.getOwnPropertyDescriptor(proto, prop); if (!d || !d.set) return;
    Object.defineProperty(proto, prop, { configurable: true, enumerable: d.enumerable, get: d.get, set: function (v) { d.set.call(this, rewrite(v)); } });
  }
  try {
    wrapSetter(Element.prototype, 'innerHTML');
    wrapSetter(Element.prototype, 'outerHTML');
    wrapSetter(HTMLImageElement.prototype, 'src');
    wrapSetter(HTMLImageElement.prototype, 'srcset');
    wrapSetter(HTMLSourceElement.prototype, 'src');
    wrapSetter(HTMLSourceElement.prototype, 'srcset');
    wrapSetter(HTMLMediaElement.prototype, 'src');
    wrapSetter(HTMLVideoElement.prototype, 'poster');
    var iah = Element.prototype.insertAdjacentHTML;
    Element.prototype.insertAdjacentHTML = function (pos, html) { return iah.call(this, pos, rewrite(html)); };
    var sa = Element.prototype.setAttribute;
    Element.prototype.setAttribute = function (n, v) { return sa.call(this, n, /^(src|srcset|poster|href|style|data-src|data-image)$/i.test(n) ? rewrite(String(v)) : v); };
    var sp = CSSStyleDeclaration.prototype.setProperty;
    CSSStyleDeclaration.prototype.setProperty = function (n, v, pr) { return sp.call(this, n, rewrite(v), pr); };
    wrapSetter(CSSStyleDeclaration.prototype, 'backgroundImage');
    wrapSetter(CSSStyleDeclaration.prototype, 'background');
  } catch (e) { console.warn('sqs-lite hooks', e); }

  /* Zach's clip players stream Squarespace's HLS playlists (with hls.js). Answer those
     playlists with the site's own MP4 copy, and stand in for hls.js so nothing loads
     from Squarespace or a CDN. */
  // small 360p copies made for the clip tiles
  var LO = { '67f0127f-10b8-4a45-bbbc-9f12624f1614': 1, '481674b3-6980-45d7-bab8-d8734ff791c9': 1, 'a03097a8-f48a-4f25-84b4-cc984fb13a7b': 1 };
  var VRE = /video\.squarespace-cdn\.com\/content\/v1\/[0-9a-f]+\/([0-9a-f-]{36})/;
  if (window.fetch) {
    var realFetch = window.fetch.bind(window);
    window.fetch = function (u, o) {
      var m = typeof u === 'string' && u.match(VRE);
      if (m && /\.m3u8/.test(u)) {
        var mp4 = location.origin + '/video/' + m[1] + '.mp4', lo = LO[m[1]] ? location.origin + '/video/' + m[1] + '-lo.mp4' : mp4;
        return Promise.resolve(new Response('#EXTM3U\n#EXT-X-STREAM-INF:BANDWIDTH=1,RESOLUTION=864x360\n' + lo + '\n#EXT-X-STREAM-INF:BANDWIDTH=2,RESOLUTION=1920x1080\n' + location.origin + '/video/' + m[1] + '-720.mp4\n', { headers: { 'Content-Type': 'application/vnd.apple.mpegurl' } }));
      }
      return realFetch(u, o);
    };
  }
  if (!window.Hls) {
    var FakeHls = function (cfg) { this.cfg = cfg || {}; this.h = {}; };
    FakeHls.isSupported = function () { return true; };
    FakeHls.Events = { MANIFEST_PARSED: 'manifestParsed', ERROR: 'hlsError', LEVEL_LOADED: 'levelLoaded' };
    FakeHls.prototype.loadSource = function (u) { var m = String(u).match(VRE); this.u = m && /\.m3u8/.test(u) ? '/video/' + m[1] + (LO[m[1]] ? '-lo' : '-720') + '.mp4' : (local(u) || u); if (this.v) this.go(); };
    FakeHls.prototype.attachMedia = function (v) { this.v = v; if (this.u) this.go(); };
    FakeHls.prototype.go = function () {
      var self = this, v = this.v;
      v.preload = 'auto'; v.src = this.u; v.load();
      v.addEventListener('loadedmetadata', function () {
        if (self.cfg.startPosition > 0) v.currentTime = self.cfg.startPosition;
        (self.h.manifestParsed || []).forEach(function (f) { f('manifestParsed', {}); });
      }, { once: true });
    };
    FakeHls.prototype.on = function (e, f) { (this.h[e] = this.h[e] || []).push(f); };
    FakeHls.prototype.off = function () {};
    FakeHls.prototype.startLoad = function () {};
    FakeHls.prototype.stopLoad = function () {};
    FakeHls.prototype.destroy = function () {};
    window.Hls = FakeHls;
  }

  function fixEl(el) {
    if (el.nodeType !== 1) return;
    ['src', 'data-src', 'data-image', 'poster', 'href'].forEach(function (a) {
      var v = el.getAttribute(a), n = v && local(v);
      if (n && !(a === 'href' && el.tagName !== 'A' && el.tagName !== 'LINK')) el.setAttribute(a, n);
    });
    var ss = el.getAttribute('srcset');
    if (ss && (ss.indexOf('squarespace') >= 0 || ss.indexOf('format=') >= 0)) {
      var nss = rewrite(ss);
      if (nss !== ss) el.setAttribute('srcset', nss);
    }
    var st = el.getAttribute('style');
    if (st && st.indexOf('squarespace') >= 0) {
      el.setAttribute('style', st.replace(/url\((['"]?)([^'")]+)\1\)/g, function (m, q, u) { var n = local(u); return n ? 'url(' + q + n + q + ')' : m; }));
    }
    if (el.tagName === 'IMG') {
      if (!el.getAttribute('src') && el.getAttribute('data-src')) el.setAttribute('src', el.getAttribute('data-src'));
      var fp = el.getAttribute('data-image-focal-point');
      if (fp && !el.style.objectPosition) { var p = fp.split(','); el.style.objectPosition = (p[0] * 100) + '% ' + (p[1] * 100) + '%'; }
    }
  }
  function fixTree(root) { if (root.querySelectorAll) root.querySelectorAll('figure[class*="gallery-"]').forEach(function (f) { f.setAttribute('data-loaded', 'true'); f.setAttribute('data-show', 'true'); }); fixEl(root); if (root.querySelectorAll) root.querySelectorAll('img,source,video,a,[style],[data-src]').forEach(fixEl); }


  // every site video has a 720p copy (<id>-720.mp4): phones and small tiles use it
  function vsrc(id, small) { return '/video/' + id + ((small || window.innerWidth < 768) ? '-720' : '') + '.mp4'; }
  window.SWB_vsrc = vsrc;
  // set a video's source only when it comes near the screen, and pause it when it leaves
  function whenNear(v, src, autoplay) {
    if (!window.IntersectionObserver) { v.src = src; if (autoplay) { var p0 = v.play(); if (p0 && p0.catch) p0.catch(function () {}); } return; }
    new IntersectionObserver(function (es) {
      var e = es[0];
      if (e.isIntersecting) {
        if (!v.getAttribute('src')) v.src = src;
        if (autoplay && !matchMedia('(prefers-reduced-motion:reduce)').matches) { var p = v.play(); if (p && p.catch) p.catch(function () {}); }
      } else if (autoplay && !v.paused) v.pause();
    }, { rootMargin: '400px 0px' }).observe(v);
  }

  function cfg(el, attr) { try { return JSON.parse(el.getAttribute(attr)); } catch (e) { return null; } }

  function videos(root) {
    // video blocks: player with controls
    root.querySelectorAll('.sqs-native-video[data-config-video]:not([data-swb])').forEach(function (el) {
      el.setAttribute('data-swb', '1');
      var c = cfg(el, 'data-config-video') || {};
      var id = c.systemDataId || ((c.alexandriaUrl || '').match(/([0-9a-f-]{36})\/\{variant\}/) || [])[1];
      if (!id) return;
      var st = cfg(el, 'data-config-settings') || {};
      var v = document.createElement('video');
      // the block's own settings: autoplay (muted, while on screen), loop, and which controls to show.
      // iOS Safari only autoplays a video that is already muted and inline when its source is set.
      v.playsInline = true; v.setAttribute('playsinline', ''); v.setAttribute('webkit-playsinline', '');
      if (st.muted || st.autoPlay) { v.muted = true; v.defaultMuted = true; v.setAttribute('muted', ''); }
      if (st.autoPlay) { v.autoplay = true; v.setAttribute('autoplay', ''); }
      if (st.loop) { v.loop = true; v.setAttribute('loop', ''); }
      v.preload = st.autoPlay ? 'auto' : 'metadata';
      if (!st.autoPlay) v.src = vsrc(id);
      v.controls = st.controls === 'full' || !st.autoPlay;
      if (!v.controls) { v.style.cursor = 'pointer'; v.addEventListener('click', function () { if (v.paused) v.play().catch(function () {}); else v.pause(); }); }
      if (st.autoPlay) whenNear(v, vsrc(id), true);
      var thumb = el.querySelector('img'); v.poster = (thumb && thumb.getAttribute('src') && thumb.getAttribute('src').indexOf('squarespace') < 0) ? thumb.getAttribute('src') : '/video/' + id + '.jpg';
      v.className = 'swb-video';
      if (c.aspectRatio && !el.closest('.fe-block')) v.style.aspectRatio = c.aspectRatio;
      el.innerHTML = ''; el.appendChild(v);
    });
    // background videos: muted, looping, filling the section
    root.querySelectorAll('.sqs-video-background-native[data-config-native-video]:not([data-swb])').forEach(function (el) {
      el.setAttribute('data-swb', '1');
      var c = cfg(el, 'data-config-native-video') || {};
      if (!c.systemDataId) return;
      var v = document.createElement('video');
      v.muted = true; v.defaultMuted = true; v.loop = true; v.autoplay = true; v.playsInline = true;
      v.setAttribute('muted', ''); v.setAttribute('playsinline', ''); v.setAttribute('webkit-playsinline', ''); v.setAttribute('autoplay', ''); v.setAttribute('loop', '');
      v.poster = '/video/' + c.systemDataId + '.jpg'; v.preload = 'auto'; v.className = 'swb-bgvideo';
      el.innerHTML = ''; el.appendChild(v);
      whenNear(v, vsrc(c.systemDataId), true);
    });
  }

  /* galleries */
  // masonry: items placed left to right into the shortest column, like Squarespace's
  var masonSets = [];
  function layoutMasonry(w) {
    var W = w.clientWidth; if (!W) return;
    var n = window.innerWidth < 768 ? Math.min(w._cols, 2) : w._cols, gap = w._gap;
    var cw = (W - gap * (n - 1)) / n, hs = [];
    for (var k = 0; k < n; k++) hs.push(0);
    w._items.forEach(function (it) {
      var c = hs.indexOf(Math.min.apply(null, hs)), h = cw / it.r;
      it.el.style.cssText = 'position:absolute;left:' + (c * (cw + gap)) + 'px;top:' + hs[c] + 'px;width:' + cw + 'px;height:' + h + 'px;margin:0';
      hs[c] += h + gap;
    });
    w.style.height = Math.max(0, Math.max.apply(null, hs) - gap) + 'px';
  }
  function masonry(root) {
    root.querySelectorAll('.gallery-masonry-wrapper:not([data-swb])').forEach(function (w) {
      w.setAttribute('data-swb', '1'); w.classList.add('swb-masonry');
      var g = w.closest('.gallery-masonry'), pr = (g && cfg(g, 'data-props')) || {};
      w._cols = pr.numColumns || 3; w._gap = pr.gutter != null ? pr.gutter : 20;
      w._items = [].map.call(w.querySelectorAll('.gallery-masonry-item'), function (i) {
        var img = i.querySelector('img'), d = img && (img.getAttribute('data-image-dimensions') || '').split('x');
        return { el: i, r: d && +d[0] && +d[1] ? d[0] / d[1] : 1 };
      });
      masonSets.push(w); layoutMasonry(w);
    });
  }
  window.addEventListener('resize', function () { masonSets.forEach(layoutMasonry); });
  var NUM = { one: 1, two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, eight: 8, nine: 9, ten: 10, sixteen: 16, twenty: 20, twentyone: 21 };
  function ratioOf(name) {
    if (!name || name === 'original') return null;
    if (name === 'square') return '1/1';
    if (name === 'standard') return '4/3';
    if (name === 'standard-vertical') return '3/4';
    if (name === 'widescreen') return '16/9';
    var m = /^([a-z]+)-([a-z]+)/.exec(name);
    return m && NUM[m[1]] && NUM[m[2]] ? NUM[m[1]] + '/' + NUM[m[2]] : null;
  }
  var RATIO = { get: ratioOf };
  function grids(root) {
    root.querySelectorAll('.gallery-grid:not([data-swb])').forEach(function (g) {
      g.setAttribute('data-swb', '1');
      var w = g.querySelector('.gallery-grid-wrapper'), pr = cfg(g, 'data-props') || {};
      if (!w) return;
      w.classList.add('swb-grid');
      if (pr.numColumns) w.style.setProperty('--swb-cols', pr.numColumns);
      if (pr.gutter != null) w.style.setProperty('--swb-gap', pr.gutter + 'px');
      if (ratioOf(pr.aspectRatio)) w.style.setProperty('--swb-ratio', ratioOf(pr.aspectRatio));
      w.querySelectorAll('.gallery-grid-item').forEach(function (i) { i.removeAttribute('style'); });
    });
  }
  // strips: justified rows, like Squarespace's "strips" layout (rows near the target height, each filling the width)
  var stripSets = [];
  function layoutStrips(w) {
    var W = w.clientWidth, gap = w._gap, H = w._rowH;
    if (!W) return;
    if (window.innerWidth < 768) { // phones: one image per row, full width
      w._items.forEach(function (it) { it.el.style.width = W + 'px'; it.el.style.height = Math.round(W / it.r) + 'px'; });
      return;
    }
    var row = [], sum = 0;
    function flush(last) {
      if (!row.length) return;
      var h = (W - gap * (row.length - 1)) / sum;
      row.forEach(function (it) { it.el.style.width = Math.floor(it.r * h) + 'px'; it.el.style.height = Math.floor(h) + 'px'; });
      row = []; sum = 0;
    }
    w._items.forEach(function (it) {
      row.push(it); sum += it.r;
      if ((W - gap * (row.length - 1)) / sum <= H) flush(false);
    });
    flush(true);
  }
  function strips(root) {
    root.querySelectorAll('.gallery-strips-wrapper:not([data-swb])').forEach(function (w) {
      w.setAttribute('data-swb', '1'); w.classList.add('swb-strips');
      var g = w.closest('.gallery-strips'), pr = (g && cfg(g, 'data-props')) || {};
      w._gap = pr.gutter != null ? pr.gutter : 12; w._rowH = pr.rowHeight || 300;
      w.style.setProperty('--swb-gap', w._gap + 'px');
      w._items = [].map.call(w.querySelectorAll('.gallery-strips-item'), function (i) {
        var img = i.querySelector('img'), d = img && (img.getAttribute('data-image-dimensions') || '').split('x');
        i.removeAttribute('style');
        return { el: i, r: d && +d[0] && +d[1] ? d[0] / d[1] : 1.5 };
      });
      stripSets.push(w); layoutStrips(w);
    });
  }
  window.addEventListener('resize', function () { stripSets.forEach(layoutStrips); });
  // reel: a row of images at the gallery's height, scrolled with the arrow buttons
  function reels(root) {
    root.querySelectorAll('.gallery-reel:not([data-swb])').forEach(function (g) {
      g.setAttribute('data-swb', '1'); g.classList.add('swb-reel');
      var list = g.querySelector('.gallery-reel-list'); if (!list) return;
      var pr = cfg(g, 'data-props') || {};
      g.querySelectorAll('.gallery-reel-item').forEach(function (i) {
        i.removeAttribute('style');
        var img = i.querySelector('img'), d = img && (img.getAttribute('data-image-dimensions') || '').split('x');
        if (!pr.isCropping && d && +d[0] && +d[1]) i.style.aspectRatio = d[0] + '/' + d[1];
      });
      g.querySelectorAll('.gallery-reel-control-btn').forEach(function (b) {
        b.addEventListener('click', function () {
          var dir = b.hasAttribute('data-previous') ? -1 : 1;
          list.scrollBy({ left: dir * list.clientWidth * 0.8, behavior: 'smooth' });
        });
      });
      // when every image fits on screen, centre the row and hide the arrows (nothing to scroll to)
      function fit() { g.classList.toggle('swb-reel-fits', list.scrollWidth <= list.clientWidth + 2); }
      fit(); reelSets.push(fit);
      g.querySelectorAll('img').forEach(function (im) { if (!im.complete) im.addEventListener('load', fit); });
    });
  }
  var reelSets = [];
  window.addEventListener('resize', function () { reelSets.forEach(function (f) { f(); }); });
  // slideshows (simple and full-screen): one image at a time, arrows, dots or thumbnails, autoplay
  function slideshows(root) {
    root.querySelectorAll('.gallery-slideshow:not([data-swb]), .gallery-fullscreen-slideshow:not([data-swb])').forEach(function (g) {
      g.setAttribute('data-swb', '1'); g.classList.add('swb-show');
      var full = g.classList.contains('gallery-fullscreen-slideshow'), pre = full ? 'gallery-fullscreen-slideshow' : 'gallery-slideshow';
      var items = [].slice.call(g.querySelectorAll('.' + pre + '-item')), pr = cfg(g, 'data-props') || {};
      if (!items.length) return;
      var dots = [].slice.call(g.querySelectorAll('.' + pre + '-bullet'));
      var thumbs = [].slice.call(g.querySelectorAll('.gallery-slideshow-thumbnails-thumb'));
      var cur = -1, timer = 0, vis = false;
      items.forEach(function (it) { it.removeAttribute('style'); var im = it.querySelector('img'); if (im) im.style.removeProperty('display'); });
      function show(i) {
        i = (i + items.length) % items.length; if (i === cur) return;
        var prev = cur >= 0 ? items[cur] : null;
        items.forEach(function (it, k) { it.classList.toggle('swb-on', k === i); it.classList.toggle('swb-prev', it === prev); });
        if (prev) setTimeout(function () { prev.classList.remove('swb-prev'); }, 700);
        var im = items[i].querySelector('img'); if (im && im.loading === 'lazy') im.loading = 'eager';
        var nx = items[(i + 1) % items.length].querySelector('img'); if (nx && nx.loading === 'lazy') nx.loading = 'eager';
        dots.forEach(function (d, k) { d.classList.toggle('active', k === i); d.setAttribute('aria-current', k === i ? 'true' : 'false'); });
        thumbs.forEach(function (t, k) { t.classList.toggle('active', k === i); });
        cur = i;
      }
      function tick() {
        clearTimeout(timer);
        if (!pr.autoplayEnabled || !vis || matchMedia('(prefers-reduced-motion:reduce)').matches) return;
        timer = setTimeout(function () { show(cur + 1); tick(); }, Math.max(pr.slideDurationMs || 4000, 1500) + 600);
      }
      g.querySelectorAll('[data-previous],[data-next]').forEach(function (b) {
        b.addEventListener('click', function (e) { e.preventDefault(); show(cur + (b.hasAttribute('data-previous') ? -1 : 1)); tick(); });
      });
      dots.forEach(function (d, k) { d.addEventListener('click', function (e) { e.preventDefault(); show(k); tick(); }); });
      thumbs.forEach(function (t, k) { t.style.cursor = 'pointer'; t.addEventListener('click', function () { show(k); tick(); }); });
      show(0);
      if (window.IntersectionObserver) new IntersectionObserver(function (e) { vis = e[0].isIntersecting; tick(); }, { threshold: .3 }).observe(g);
    });
  }
  function lightbox(root) {
    root.querySelectorAll('[data-lightbox-theme], .gallery-grid-item a, .gallery-masonry-item a').forEach(function () {});
    root.querySelectorAll('.gallery-grid[data-lightbox], .gallery-masonry[data-lightbox], .gallery-strips[data-lightbox], .gallery-reel[data-lightbox], section.gallery-section').forEach(function (g) {
      if (g.getAttribute('data-swb-lb')) return; g.setAttribute('data-swb-lb', '1');
      var lb = g.querySelector('.gallery-lightbox'); if (!lb) return;
      var imgs = [].slice.call(g.querySelectorAll('.gallery-grid-item img, .gallery-masonry-item img, .gallery-strips-item img, .gallery-reel-item img'));
      imgs.forEach(function (img, n) {
        img.style.cursor = 'zoom-in';
        img.addEventListener('click', function (e) { e.preventDefault(); open(imgs, n); });
      });
    });
  }
  function open(imgs, n) {
    var o = document.createElement('div'); o.className = 'swb-lb'; o.setAttribute('role', 'dialog'); o.setAttribute('aria-modal', 'true');
    o.innerHTML = '<button class="swb-lb-x" aria-label="Close">&times;</button><button class="swb-lb-p" aria-label="Previous">&lsaquo;</button><img alt=""><button class="swb-lb-n" aria-label="Next">&rsaquo;</button>';
    var im = o.querySelector('img');
    function show(i) { n = (i + imgs.length) % imgs.length; im.src = imgs[n].currentSrc || imgs[n].src; im.alt = imgs[n].alt || ''; }
    function close() { o.remove(); document.removeEventListener('keydown', key); }
    function key(e) { if (e.key === 'Escape') close(); if (e.key === 'ArrowLeft') show(n - 1); if (e.key === 'ArrowRight') show(n + 1); }
    o.addEventListener('click', function (e) { if (e.target === o || e.target.classList.contains('swb-lb-x')) close(); });
    o.querySelector('.swb-lb-p').addEventListener('click', function () { show(n - 1); });
    o.querySelector('.swb-lb-n').addEventListener('click', function () { show(n + 1); });
    document.addEventListener('keydown', key);
    document.body.appendChild(o); show(n); o.querySelector('.swb-lb-x').focus();
  }

  function all(root) { fixTree(root); videos(root); grids(root); masonry(root); strips(root); reels(root); slideshows(root); }
  // parallax background photos drift a little as the page scrolls
  function parallax() {
    var list = [].slice.call(document.querySelectorAll('[data-controller="BackgroundImageFXParallax"] > img'));
    if (!list.length || matchMedia('(prefers-reduced-motion:reduce)').matches) return;
    var raf = 0;
    function upd() {
      raf = 0; var vh = innerHeight;
      list.forEach(function (im) {
        var r = im.parentElement.getBoundingClientRect(); if (r.bottom < 0 || r.top > vh) return;
        var p = (r.top + r.height / 2 - vh / 2) / (vh + r.height); // -0.5 .. 0.5
        im.style.transform = 'translate3d(0,' + (p * r.height * 0.25).toFixed(1) + 'px,0)';
      });
    }
    addEventListener('scroll', function () { if (!raf) raf = requestAnimationFrame(upd); }, { passive: true });
    addEventListener('resize', upd); upd();
  }
  // "fit" image blocks: the frame takes the photo's own shape, as large as the block allows, centred
  function fitImages() {
    var boxes = [].slice.call(document.querySelectorAll('.fluid-image-container'));
    function size(c) {
      if (!c.querySelector('.content-fit')) return;
      var w = c.parentElement, W = w.clientWidth, H = w.clientHeight;
      var img = c.querySelector('img'), d = img && (img.getAttribute('data-image-dimensions') || '').split('x');
      if (!W || !H || !d || !+d[0] || !+d[1]) return;
      var r = d[0] / d[1];
      if (W / H > r) { c.style.height = H + 'px'; c.style.width = Math.round(H * r) + 'px'; }
      else { c.style.width = W + 'px'; c.style.height = Math.round(W / r) + 'px'; }
    }
    boxes.forEach(size);
    if (window.ResizeObserver) { var ro = new ResizeObserver(function (es) { es.forEach(function (e) { var c = e.target.querySelector('.fluid-image-container'); if (c) size(c); }); }); boxes.forEach(function (c) { ro.observe(c.parentElement); }); }
  }
  function start() {
    parallax(); fitImages();
    all(document);
    lightbox(document);
    // Zach's scripts add sections, images and videos after load: treat those the same way
    new MutationObserver(function (ms) {
      ms.forEach(function (m) {
        if (m.type === 'attributes') { fixEl(m.target); return; }
        m.addedNodes.forEach(function (n) { if (n.nodeType === 1) all(n); });
      });
    }).observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ['src', 'style', 'srcset', 'data-src', 'poster'] });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
  // Squarespace's scripts set this flag; some of Zach's code waits for it
  document.documentElement.classList.add('swb-lite');
})();
