//Wrapping the code in Immediately Invoked Function Expression allowing the variables to remain private.
(function () {
     /*Helper function to check if the element is visible*/
    function getVisible(el) {
      return el && el.offsetParent !== null && el.offsetHeight > 0 && el.offsetWidth > 0;
        //returns true only if the function is visible
    }
// Function extracts email content from Gmail  
    function extractFromGmail() {
//Tries to get the email subject from the Gmail's header or uses document.title if not found.
      const subject = (document.querySelector('h2.hP')?.innerText || document.title || "").trim();
 //Gets the sender name and email address from Gmail's DOM structure 
      let senderName = document.querySelector('span.gD')?.getAttribute('name') || document.querySelector('span.gD')?.innerText || "";
      let senderEmail = document.querySelector('span.gD')?.getAttribute('email') || "";
//Combine name and email in readable format.
      const sender = [senderName, senderEmail].filter(Boolean).join(" <") + (senderEmail ? ">" : "");
  
      let bodyText = "";
      const bodyCandidates = Array.from(document.querySelectorAll('div.a3s'));
      const visible = bodyCandidates.find(getVisible) || bodyCandidates[0];
  //Extract plain text from the visible body
      if (visible) {
        bodyText = visible.innerText?.trim() || "";
      }
  //If body text is empty, check if the user has selected the text manually
      const sel = window.getSelection()?.toString()?.trim();
      if (!bodyText && sel && sel.length > 40) //use the selected text only if it long enough.
      {
        bodyText = sel;
      }
  
      if (!bodyText) //extract visible text from whole page.
      {
        bodyText = document.body?.innerText?.trim() || "";
      }
  
      const linkCount = visible //counts the number of hyperlinks present in the email.
          ? visible.querySelectorAll('a').length 
          : document.querySelectorAll('a').length;
  
      return { subject, sender, body: bodyText, linkCount };
    }
 //Wait for the message from pop.js
    chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
      if (msg?.type === 'PING') {
        sendResponse({ ok: true });
        return false;
      }

      if (msg?.type === 'EXTRACT_EMAIL') {
        try {
        //Run the extraction function and send back the data
          const data = extractFromGmail();
          sendResponse({ ok: true, data });
        } catch (e) {
         //If the extraction fails, send an error back to popup.js
          sendResponse({ ok: false, error: String(e) });
        }
        return false;
      }
    });
  })(); //Execute the function.
