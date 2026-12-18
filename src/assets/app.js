const form = document.querySelector('#chat-form');
const message = document.querySelector('#message');
const result = document.querySelector('#result');
const send = document.querySelector('#send');
let busy = false;

fetch('/health').then(r => { if (!r.ok) throw new Error(); return r.json(); }).then(data => {
  if (data.status !== 'ok' || data.business !== 'Advantage AI Solutions') throw new Error();
  document.querySelector('#health').textContent = '● API online';
  document.querySelector('#health').classList.add('online');
}).catch(() => { document.querySelector('#health').textContent = 'Status unavailable'; });

function line(text, className = '') {
  const element = document.createElement('p');
  element.textContent = text;
  if (className) element.className = className;
  result.append(element);
}

form.addEventListener('submit', async event => {
  event.preventDefault();
  if (busy || !form.reportValidity()) return;
  busy = true; send.disabled = true;
  result.replaceChildren(); line('Finding the relevant service information…');
  try {
    const response = await fetch('/chat', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message: message.value.trim() }),
      signal: AbortSignal.timeout(20000)
    });
    if (!response.ok) throw new Error('The request could not be completed. Try a question between 3 and 1,000 characters.');
    const data = await response.json();
    result.replaceChildren();
    line(data.supported ? 'From Advantage’s public service information' : 'Confirmation needed', 'answer-label');
    line(data.answer);
    const links = document.createElement('div'); links.className = 'source-links';
    const sources = data.sources.length ? data.sources : [{ title: 'Contact Advantage', url: data.contact_url }];
    for (const source of sources) {
      const url = new URL(source.url);
      if (url.origin !== 'https://advantageaisolutions.pro') continue;
      const link = document.createElement('a');
      link.href = url.href; link.textContent = source.title + ' ↗';
      link.target = '_blank'; link.rel = 'noopener noreferrer'; links.append(link);
    }
    result.append(links);
  } catch (error) {
    result.replaceChildren();
    line(error.name === 'TimeoutError' ? 'The service took too long to respond. Please try again.' : (error.message || 'Unable to reach the service. Please try again.'));
  } finally { busy = false; send.disabled = false; }
});

document.querySelectorAll('[data-question]').forEach(button => button.addEventListener('click', () => {
  if (busy) return;
  message.value = button.dataset.question;
  form.requestSubmit();
}));
