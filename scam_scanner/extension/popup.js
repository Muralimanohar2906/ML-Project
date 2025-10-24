console.log("IT WORKS!!!")
const subjectEl = document.getElementById('subject'); //input field for email subject
const senderEl = document.getElementById('sender'); //Input field for sender info
const bodyEl = document.getElementById('emailText'); //Text area for email body
const resultEl = document.getElementById('result'); //Box for the result of the risk level
const badgeEl = document.getElementById('badge'); //Badge for low,medium and high risk
const explanationEl = document.getElementById('explanation'); //Area to display the explanation.

const BACKEND_URL = 'http://127.0.0.1:8000/predict'; //Fast API server address where the email data is sent for predition.
//Risk Badge function
function setBadge(risk) {
  badgeEl.className = 'badge';
  if (!risk) return;
  const lvl = String(risk).toLowerCase();
  badgeEl.classList.add(lvl);
  badgeEl.textContent = lvl === 'low' ? 'Low Risk' : lvl === 'medium' ? 'Medium Risk' : 'High Risk';
}
//Active Tab function
async function getActiveTab() {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });//get currently active tab in Chrome window
  return tab;
}
// Ensure Contnet Script is Loaded
async function ensureContentScript(tabId) {
  try {
    await chrome.tabs.sendMessage(tabId, { type: 'PING' });//check if content.js is inhected and running
    return true;
  } catch (e) {
    try {
      await chrome.scripting.executeScript({ //pause for it to load fully
        target: { tabId },
        files: ['content.js']
      });
      await new Promise(resolve => setTimeout(resolve, 100));
      return true;
    } catch (err) {
      console.error('Failed to inject content script:', err);
      return false;
    }
  }
}
//Extract Email Content function
async function extractFromPage() {
  const tab = await getActiveTab(); //get active tab info
  if (!tab?.id) {
    showError('No active tab found'); //handle if no active tab is open
    return;
  }
//Ensure user is on gmail.
  if (!tab.url?.includes('mail.google.com')) {
    showError('Open a Gmail email to extract content'); 
    return;
  }

  try {
    //confirm or inject content script if needed
    const ready = await ensureContentScript(tab.id);
    if (!ready) {
      showError('Couldnt initialize email extraction');
      return;
    }
//send message to content.js asking it to extract data
    const response = await chrome.tabs.sendMessage(tab.id, { type: 'EXTRACT_EMAIL' });
    
    if (!response?.ok) {
      throw new Error(response?.error || 'Extraction failed');
    }
//unpack the extracted values from content.js
    const { subject, sender, body, linkCount } = response.data;
//if email body is empty or too short, show warning 
    if (!body || body.length < 10) {
      showError('No email content found. Make sure an email is open and try again.');
      return;
    }
//fill popup inputs with extracted info
    subjectEl.value = subject || '';
    senderEl.value = sender || '';
    bodyEl.value = body || '';
//show link count info or success message
    explanationEl.textContent = linkCount ? `Found ${linkCount} link(s) in the email.` : 'Email extracted successfully.';
    resultEl.classList.add('hidden'); //hide previous result until analysis.
  } catch (err) {
    console.error('Extraction error:', err);
    showError('Could not extract content. You can paste the email text manually.');
  }
}
//Error Display Function
function showError(message) {
  explanationEl.textContent = message; //display message in explanation box
  explanationEl.style.color = '#e74c3c';
  setTimeout(() => {
    explanationEl.style.color = '';
  }, 3000);
}
//Analyze Function
async function analyze() {
  const payload = {
    subject: subjectEl.value || null,
    sender: senderEl.value || null,
    body: bodyEl.value || ''
  };
//If no body, alert the user
  if (!payload.body.trim()) {
    alert('Email body is empty. Please extract or paste content.');
    return;
  }
//show loading text while waiting for backend
  explanationEl.textContent = 'Analyzing...';
  setBadge(null);

  try {
  //send POST request to backend for prediction
    const res = await fetch(BACKEND_URL, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
//if backend responds with an error status
    if (!res.ok) {
      throw new Error(`Server error: ${res.status}`);
    }
//parse the backend response
    const data = await res.json();
//set badge according to risk (low/medium/high)
    setBadge(data.risk);
    resultEl.classList.remove('hidden');
 //if reasons are provided, format them nicely as bullet points
    const reasons = Array.isArray(data.reasons) && data.reasons.length > 0 
      ? `\n\n• ${data.reasons.join('\n• ')}` 
      : '';
  //display prediction and reasoning  
    explanationEl.textContent = `Prediction: ${data.label?.toUpperCase() || 'UNKNOWN'}${reasons}`;
    explanationEl.style.color = '';
  } catch (e) {
    console.error('Analysis error:', e);
    showError('Request to backend failed. Is FastAPI running at ' + BACKEND_URL + '?');
  }
}
//Button Actions
document.getElementById('extractBtn').addEventListener('click', extractFromPage);
document.getElementById('analyzeBtn').addEventListener('click', analyze);
//Auto-detection on gmail
getActiveTab().then(tab => {
  if (tab?.url?.includes('mail.google.com')) {
    //extractFromPage();//auto-extracts
  }
});
