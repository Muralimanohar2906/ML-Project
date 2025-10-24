const subjectEl = document.getElementById('subject'); //input field for email subject
const senderEl = document.getElementById('sender');   //Input field for sender info
const bodyEl = document.getElementById('emailText');  //Text area for email body
const resultEl = document.getElementById('result');   //Box for the result of the risk level
const badgeEl = document.getElementById('badge');     //Badge for low,medium and high risk
const explanationEl = document.getElementById('explanation'); //Area to display the explanation.


const BACKEND_URL = 'http://127.0.0.1:8000/predict'; //Fast API server address where the email data is sent for predition.

//Function updates the badge color and the text based on the result of the risk.
function setBadge(risk) {
  badgeEl.className = 'badge';
  if (!risk) return;
  const lvl = String(risk).toLowerCase();
  badgeEl.classList.add(lvl);
  badgeEl.textContent = lvl === 'low' ? 'Low Risk' : lvl === 'medium' ? 'Medium Risk' : 'High Risk';
}
//This helper function uses the Chrome Extensions API to find the currently active tab in the browser window.
async function getActiveTab() {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  return tab;
}
//This function sends a message to content.js to extract the information from the gmail. The content.js extracts the subject,
// sender, body, urls directly from the active Gmail page.
async function extractFromPage() {
  const tab = await getActiveTab();
  if (!tab?.id) return;
  try {
    const response = await chrome.tabs.sendMessage(tab.id, { type: 'EXTRACT_EMAIL' });//send a message to the content script running on that tab to perform the 
                                                                                      // extract email operation
    if (!response?.ok) throw new Error(response?.error || 'Extraction failed');

    const { subject, sender, body, linkCount} = response.data;//Destructure response data from content.js
//Updating popup UI with the extracted information.
    subjectEl.value = subject || '';
    senderEl.value = sender || '';
    bodyEl.value = body || '';
    //store extracted data
    window.extractedEmailData = { subject, sender, body, linkCount };

    explanationEl.textContent = linkCount ? `Found ${linkCount} link(s) in the email.` : '';
    //Hide the old result box until we analyze again
    resultEl.classList.add('hidden');
  } catch (err) {
    //Handling extraction failure
    console.error(err);
    alert('Could not extract content. You can paste the email text manually.');
  }
}
//This function sends the extracted (or) manually entered email data to your FASTAPI for prediction.
async function analyze() {
  const payload = {
    subject: subjectEl.value || null,   //Email subject
    sender: senderEl.value || null,   //Sender
    body: bodyEl.value || '',    //Email Text body
    number_of_urls: window.extractedEmailData?.linkCount || 0   //Link Count
  };
//Alerting the user to paste email data.
  if (!payload.body.trim()) {
    alert('Email body is empty. Please extract or paste content.');
    return;
  }

  try {
    //Make POST request to FastAPI/ predict endpoint
    const res = await fetch(BACKEND_URL, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
//Parse the JSON repsonse
    const data = await res.json();
    // Expecting: { risk: 'low|medium|high', label: 'scam|not_scam', confidence, reasons}

    setBadge(data.risk);//Update badge color
    resultEl.classList.remove('hidden');
//Reasons formatted into bullet points
    const reasons = Array.isArray(data.reasons)
      ? `\n• ${data.reasons.join('\n• ')}` 
      : '';

    //Display prediction result and confidence level.
    explanationEl.textContent = `Prediction: ${data.label?.toUpperCase()} ${reasons}`;
  } catch (e) {
    //Handle connection errors
    console.error(e);
    alert('Request to backend failed. Is FastAPI running?');
  }
}

// Connects the popup buttons to their respective functions. 
//So, when a user clicks them, the corresponding action happens.

document.getElementById('extractBtn').addEventListener('click', extractFromPage);
document.getElementById('analyzeBtn').addEventListener('click', analyze);


