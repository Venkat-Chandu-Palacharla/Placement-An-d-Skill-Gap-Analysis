document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('[data-chart]').forEach((canvas) => {
    const config = JSON.parse(canvas.dataset.chart);
    new Chart(canvas, {
      type: config.type || 'bar',
      data: { labels: config.labels, datasets: [{
        data: config.values,
        backgroundColor: config.colors || '#3478d4',
        borderColor: config.borderColor || '#3478d4',
        borderWidth: 1,
        borderRadius: config.type === 'bar' ? 5 : 0,
        tension: 0.35,
        fill: config.type === 'line',
      }] },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: config.legend || false } },
        scales: config.type === 'doughnut' ? {} : { y: { beginAtZero: true, grid: { color: '#edf1f6' } }, x: { grid: { display: false } } },
      },
    });
  });
  document.querySelectorAll('[data-confirm]').forEach((form) => {
    form.addEventListener('submit', (event) => {
      if (!window.confirm(form.dataset.confirm)) event.preventDefault();
    });
  });

  const chat = document.querySelector('[data-career-chat]');
  if (chat) {
    const messages = chat.querySelector('[data-chat-messages]');
    const form = chat.querySelector('[data-chat-form]');
    const input = form.querySelector('textarea');
    const send = form.querySelector('[data-chat-send]');
    const status = chat.querySelector('[data-chat-status]');
    const suggestions = chat.querySelector('[data-chat-suggestions]');
    const welcomePanel = chat.querySelector('[data-chat-welcome-panel]');
    const welcome = chat.dataset.chatWelcome || 'Hi! I can help you make a practical plan from your current skills and career goal. What would you like to work on?';
    const responseStatus = chat.dataset.chatResponseStatus || 'Replies use your saved portal skills and goal. Chat history is not saved in the portal.';
    const initialStatus = status.textContent;
    let history = [];

    const appendMessage = (role, content) => {
      const bubble = document.createElement('div');
      bubble.className = `career-chat__message career-chat__message--${role}`;
      const label = document.createElement('strong');
      label.textContent = role === 'assistant' ? 'Pathway assistant' : 'You';
      const body = document.createElement('div');
      body.textContent = content;
      bubble.append(label, body);
      messages.appendChild(bubble);
      messages.scrollTop = messages.scrollHeight;
      return bubble;
    };

    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      const message = input.value.trim();
      if (!message || send.disabled) return;
      const previousHistory = history;
      appendMessage('user', message);
      input.value = '';
      send.disabled = true;
      status.textContent = 'Thinking...';
      suggestions.hidden = true;
      welcomePanel.hidden = true;
      const pending = appendMessage('assistant', 'Thinking...');
      try {
        const response = await fetch(chat.dataset.endpoint, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json', 'X-CSRFToken': chat.dataset.csrf },
          body: JSON.stringify({ message, history: previousHistory }),
        });
        const result = await response.json();
        if (!response.ok) throw new Error(result.error || 'The assistant could not respond.');
        pending.querySelector('div').textContent = result.reply;
        history = [...previousHistory, { role: 'user', content: message }, { role: 'assistant', content: result.reply }].slice(-12);
        status.textContent = responseStatus;
      } catch (error) {
        pending.querySelector('div').textContent = error.message;
        status.textContent = 'Check your connection or API configuration, then try again.';
      } finally {
        send.disabled = false;
        input.focus();
      }
    });

    input.addEventListener('keydown', (event) => {
      if (event.key === 'Enter' && !event.shiftKey) {
        event.preventDefault();
        form.requestSubmit();
      }
    });

    chat.querySelectorAll('[data-chat-prompt]').forEach((button) => {
      button.addEventListener('click', () => {
        input.value = button.dataset.chatPrompt;
        form.requestSubmit();
      });
    });

    chat.querySelectorAll('[data-chat-clear]').forEach((button) => {
      button.addEventListener('click', () => {
        history = [];
        messages.replaceChildren();
        appendMessage('assistant', welcome);
        input.value = '';
        welcomePanel.hidden = false;
        suggestions.hidden = false;
        status.textContent = initialStatus;
        input.focus();
      });
    });
  }
});
