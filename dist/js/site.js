// Betsy Smith (sunnyhairdays.com): small stand-ins for Squarespace's own scripts.
(function () {
  // phone menu on the blog pages: the burger opens and closes Squarespace's menu panel
  var body = document.body;
  document.querySelectorAll('.header-burger-btn').forEach(function (b) {
    b.addEventListener('click', function (e) {
      e.preventDefault();
      var open = !body.classList.contains('header--menu-open');
      body.classList.toggle('header--menu-open', open);
      document.querySelectorAll('.header-burger-btn').forEach(function (x) { x.classList.toggle('burger--active', open); x.setAttribute('aria-expanded', String(open)); });
      document.querySelectorAll('.header-menu').forEach(function (m) { m.setAttribute('aria-hidden', String(!open)); });
    });
  });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && body.classList.contains('header--menu-open')) document.querySelector('.header-burger-btn').click(); });
})();
