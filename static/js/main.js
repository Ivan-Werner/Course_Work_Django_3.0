document.addEventListener('scroll', () => {
  const doc = document.documentElement;
  const total = doc.scrollHeight - doc.clientHeight;
  const scrolled = (doc.scrollTop / (total || 1)) * 100;
  const bar = document.getElementById('scrollProgress');
  if (bar) bar.style.width = scrolled + '%';
});

document.getElementById('backToTop')?.addEventListener('click', (e) => {
  e.preventDefault();
  window.scrollTo({ top: 0, behavior: 'smooth' });
});

const observer = new IntersectionObserver((entries) => {
  for (const entry of entries) {
    if (entry.isIntersecting) entry.target.classList.add('appear');
  }
}, { threshold: 0.1 });

document.querySelectorAll('.section-appear').forEach(el => observer.observe(el));

