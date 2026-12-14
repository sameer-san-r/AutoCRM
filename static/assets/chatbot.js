/* =============================================
   AutoCRM - Chatbot Logic (chatbot.js)
   ============================================= */

const BOT_RESPONSES = {
  hello:    'Hello! Welcome to AutoCRM. Ask me about our car models, test drives, offers, timings, or contact details.',
  hi:       'Hi there! How can I help you today?',
  hey:      'Hey! Welcome to AutoCRM. How can I assist you?',
  models:   'We offer three models: <strong>SUV Z</strong> (powerful & spacious), <strong>Sedan X</strong> (sleek & efficient), and <strong>Hatchback A</strong> (compact & city-friendly). Want details on any?',
  cars:     'Our lineup: SUV Z, Sedan X, and Hatchback A. Which one interests you?',
  vehicles: 'We carry the SUV Z, Sedan X, and Hatchback A. Ask me about any of them!',
  'test drive': 'Booking a test drive is easy! Go to our <a href="/testdrive">Test Drive</a> page, enter your Customer ID and preferred date. We\'ll confirm within 24 hours.',
  drive:    'You can book a test drive on our Test Drive page. Need the link?',
  offers:   'This month\'s offers: 0% financing on select models, free 1st-year servicing on new purchases, and loyalty discounts for returning customers!',
  discount: 'We have special discounts this month — ask about our 0% financing and free first-year servicing deals.',
  promo:    'Current promotions include 0% EMI options and complimentary accessories on select bookings!',
  timing:   'Showroom hours: Mon–Sat 9:00 AM – 7:00 PM, Sunday 10:00 AM – 5:00 PM (IST).',
  hours:    'We are open Mon–Sat 9 AM to 7 PM and Sunday 10 AM to 5 PM.',
  open:     'Our showroom is open Monday to Saturday, 9 AM – 7 PM, and Sunday 10 AM – 5 PM.',
  contact:  'Reach us at <strong>+91 98000 00000</strong> or email <strong>hello@autocrm.in</strong>. You can also submit an <a href="/enquiry">Enquiry</a>.',
  phone:    'Call us on +91 98000 00000 — we\'re available during showroom hours.',
  email:    'Email us at hello@autocrm.in and we\'ll reply within a business day.',
  price:    'Prices: Hatchback A from ₹7,50,000 · Sedan X from ₹12,00,000 · SUV Z from ₹18,00,000. EMI options available!',
  cost:     'Starting prices: ₹7.5L (Hatchback A), ₹12L (Sedan X), ₹18L (SUV Z). Want to know about financing?',
  budget:   'We have options for every budget — from ₹7.5L to ₹25L+. Tell me your range and I\'ll suggest a model!',
  service:  'We offer comprehensive after-sales service: maintenance, warranty repairs, and genuine spare parts.',
  emi:      'Yes! We offer flexible EMI options starting from 0% interest on select models. Visit us or call +91 98000 00000 for details.',
};

const DEFAULT_RESPONSE = "Thanks for asking! I can help with our <strong>car models</strong>, <strong>test drives</strong>, <strong>offers</strong>, <strong>timings</strong>, <strong>pricing</strong>, or <strong>contact details</strong>. What would you like to know?";

let msgCounter = 0;

function getBotReply(input) {
  const lower = input.toLowerCase();
  for (const [keyword, reply] of Object.entries(BOT_RESPONSES)) {
    if (lower.includes(keyword)) return reply;
  }
  return DEFAULT_RESPONSE;
}

function getTime() {
  return new Date().toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit' });
}

function appendMessage(role, text) {
  const window_ = document.getElementById('chat-window');
  if (!window_) return;

  const isUser = role === 'user';
  const id = ++msgCounter;

  const html = isUser ? `
    <div class="msg-row user" id="msg-${id}">
      <div>
        <div class="msg-bubble user-bubble">${text}</div>
        <div class="msg-time">${getTime()}</div>
      </div>
      <div class="msg-avatar user-av">👤</div>
    </div>
  ` : `
    <div class="msg-row bot" id="msg-${id}">
      <div class="msg-avatar bot-av">🤖</div>
      <div>
        <div class="msg-bubble bot-bubble">${text}</div>
        <div class="msg-time">${getTime()}</div>
      </div>
    </div>
  `;

  window_.insertAdjacentHTML('beforeend', html);
  window_.scrollTop = window_.scrollHeight;
}

function sendMessage(inputText) {
  const inputEl = document.getElementById('chat-input');
  const text = (inputText || (inputEl && inputEl.value) || '').trim();
  if (!text) return;

  appendMessage('user', text);
  if (inputEl) inputEl.value = '';

  // Simulate bot thinking
  setTimeout(() => {
    appendMessage('bot', getBotReply(text));
  }, 600);
}

function initChatbot() {
  // Send button
  const sendBtn = document.getElementById('send-btn');
  if (sendBtn) sendBtn.addEventListener('click', () => sendMessage());

  // Enter key
  const inputEl = document.getElementById('chat-input');
  if (inputEl) {
    inputEl.addEventListener('keydown', e => {
      if (e.key === 'Enter') sendMessage();
    });
  }

  // Suggestion chips
  document.querySelectorAll('.suggestion-chip').forEach(chip => {
    chip.addEventListener('click', () => {
      sendMessage(chip.textContent.trim());
    });
  });

  // Welcome message
  setTimeout(() => {
    appendMessage('bot', "Hello! I'm <strong>AutoBot</strong>, your virtual assistant at AutoCRM 🇮🇳. Ask me about our car models, test drives, offers, showroom timing, or how to contact us!");
  }, 300);
}

document.addEventListener('DOMContentLoaded', initChatbot);
