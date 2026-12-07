// Anonymous visit feedback. No estimator logic is performed in the View.
let activeVisit = null;
let promptedVisit = null;
let reportMessage = '';
let visitVersion = 0;
let noticeMarkup = '';

function reportRequest(url, method, data) {
  return json(url, {
    method,
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify(data)
  });
}

function updateReportNotice() {
  const now = Date.now() / 1000;
  const notice = $('reportNotice');
  if (activeVisit && now >= activeVisit.expiresAt) {
    activeVisit = null;
    reportMessage = 'The feedback window has expired.';
    if ($('reportSubmit')) closeSheet();
  }

  let markup = esc(reportMessage);
  if (activeVisit) {
    const remaining = Math.max(0, Math.ceil((activeVisit.readyAt - now) / 60));
    markup = `<div><strong>Visiting ${esc(activeVisit.name)}</strong><br>
      <small>${esc(activeVisit.location)} · ${remaining
        ? `Feedback available in about ${remaining} min`
        : 'Can you see the queue? Tell us how it compares.'}</small></div>
      <div class="visit-actions">
        ${remaining ? '' : '<button class="visit-btn" id="openReport">Report wait</button>'}
        <button class="skip-report" id="skipVisit">Skip report</button>
      </div>`;
  }
  notice.hidden = !markup;
  if (markup !== noticeMarkup) {
    notice.innerHTML = markup;
    noticeMarkup = markup;
  }

  if (activeVisit && now >= activeVisit.readyAt &&
      promptedVisit !== activeVisit.visitID &&
      !document.hidden && !$('sheet').open) {
    openReport();
  }
}

async function restoreVisit() {
  const version = visitVersion;
  try {
    const result = await json('/api/visit');
    if (version !== visitVersion) return;
    activeVisit = result.visit;
    updateReportNotice();
  } catch (e) { console.warn('Feedback restore:', e.message); }
}

async function startVisit(id, button) {
  const option = options().find(o => o.establishmentID === id);
  if (!option?.reportToken) return;
  button.disabled = true;
  visitVersion++;
  try {
    const result = await reportRequest('/api/visit', 'POST', {
      token: option.reportToken
    });
    activeVisit = result.visit;
    promptedVisit = null;
    reportMessage = '';
    closeSheet();
    updateReportNotice();
  } catch (e) {
    alert(e.message);
    await restoreVisit();
  } finally { button.disabled = false; }
}

function openReport() {
  if (!activeVisit || Date.now()/1000 < activeVisit.readyAt) return;
  promptedVisit = activeVisit.visitID;
  showSheet('Help us improve DNTE', `
    <p>${esc(activeVisit.name)} · ${esc(activeVisit.location)}</p>
    <div class="detail-total"><small>Estimated queue time</small><br>
      <b>${fmt(activeVisit.expectedWait)}</b> min</div>
    <p>Once you can see the queue, how does it compare with our estimate?</p>
    <label class="diet-option"><input type="radio" name="reportAnswer"
      value="shorter"> Shorter than expected</label>
    <label class="diet-option"><input type="radio" name="reportAnswer"
      value="about_right"> About right</label>
    <label class="diet-option"><input type="radio" name="reportAnswer"
      value="longer"> Longer than expected</label>
    <button class="primary" id="reportSubmit">Submit report</button>
    <button class="skip-report" data-close>Skip for now</button>
    <p id="reportError" role="alert"></p>
    <small>Optional feedback is stored separately and used to identify locations for review.</small>
  `);
}

async function submitVisitReport(button) {
  if (!activeVisit) return;
  const answer = $('sheet').querySelector('input[name="reportAnswer"]:checked')?.value;
  if (!answer) {
    $('reportError').textContent = 'Please select one option.';
    return;
  }
  button.disabled = true;
  visitVersion++;
  try {
    const result = await reportRequest('/api/report', 'POST', {
      visitID: activeVisit.visitID, answer
    });
    activeVisit = null;
    reportMessage = result.message;
    closeSheet();
    updateReportNotice();
  } catch (e) {
    if ($('reportError')) $('reportError').textContent = e.message;
  } finally { button.disabled = false; }
}

async function skipVisit(button) {
  if (!activeVisit) return;
  button.disabled = true;
  visitVersion++;
  try {
    await reportRequest('/api/visit', 'DELETE', {visitID: activeVisit.visitID});
    activeVisit = null;
    reportMessage = '';
    closeSheet();
    updateReportNotice();
  } catch (e) { alert(e.message); }
  finally { button.disabled = false; }
}

setInterval(updateReportNotice, 5000);
document.addEventListener('visibilitychange', updateReportNotice);
restoreVisit();
