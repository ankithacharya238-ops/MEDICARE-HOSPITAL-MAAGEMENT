// Reveal elements as they enter the viewport
const revealItems = document.querySelectorAll('.reveal');
if ('IntersectionObserver' in window) {
  const observer = new IntersectionObserver(entries => entries.forEach(entry => {
    if (entry.isIntersecting) { entry.target.classList.add('visible'); observer.unobserve(entry.target); }
  }), { threshold: 0.12 });
  revealItems.forEach(el => observer.observe(el));
} else revealItems.forEach(el => el.classList.add('visible'));
// Subtle pointer glow
const glow = document.querySelector('.cursor-glow');
if (glow && matchMedia('(pointer:fine)').matches) {
  document.addEventListener('mousemove', e => { glow.style.opacity = '1'; glow.style.left = e.clientX + 'px'; glow.style.top = e.clientY + 'px'; });
  document.addEventListener('mouseleave', () => glow.style.opacity = '0');
}
// Responsive navigation
const toggle = document.querySelector('.menu-toggle');
const nav = document.querySelector('.nav nav');
if (toggle && nav) toggle.addEventListener('click', () => nav.classList.toggle('open'));
// Dismiss flash notifications
 document.querySelectorAll('.flash button').forEach(btn => btn.addEventListener('click', () => btn.parentElement.remove()));
// Button/card tilt, deliberately restrained
 document.querySelectorAll('.feature-card,.doctor-card,.stat-card,.auth-card').forEach(card => {
  card.addEventListener('mousemove', e => {
    if (!matchMedia('(pointer:fine)').matches) return;
    const r = card.getBoundingClientRect();
    const dx = (e.clientX-r.left-r.width/2)/(r.width/2);
    const dy = (e.clientY-r.top-r.height/2)/(r.height/2);
    card.style.transform = `translateY(-3px) perspective(900px) rotateX(${-dy*2}deg) rotateY(${dx*2}deg)`;
  });
  card.addEventListener('mouseleave', () => card.style.transform = '');
});
