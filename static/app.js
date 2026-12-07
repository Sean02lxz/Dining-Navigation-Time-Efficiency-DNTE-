
// DNTE View: the server owns filtering, ranking and time estimates.

const $ = id => document.getElementById(id);

const esc = value => String(value ?? '').replace(
  /[&<>"']/g,
  c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])
);

const fmt = value => Number(value).toFixed(1);

const tags = value => (
  Array.isArray(value) ? value : String(value || '').split('|')
).filter(Boolean).join(' · ');


// Application state

const state = {
  buildings: [],
  preferences: [],
  dietaryTags: [],
  loc: '',
  food: '',
  dietary: [],
  locationMode: 'manual',
  nearbyBuilding: '',
  budget: 0,
  sort: 'fastest',
  view: 'list',
  now: matchMedia('(max-width:700px)').matches,
  data: null,
  loading: false
};

let request, timer, locationVersion = 0;

const options = () => state.data?.diningOptions || [];

const building = () => state.buildings.find(
  b => b.buildingCode === state.loc
);

const origin = () => state.locationMode === 'gps'
  ? `Near ${state.nearbyBuilding}`
  : building()?.buildingName || 'Select a building';

const timeLabel = m =>
  `${Math.floor(m/60)%12 || 12}:${String(m%60).padStart(2,'0')} ${m>=720?'PM':'AM'}`;

const currentTime = () => new Intl.DateTimeFormat('en-US',{
  timeZone:'America/Toronto',
  hour:'numeric',
  minute:'2-digit'
}).format(new Date());

const clockValue = () => Number($('clock').value);


function safeURL(value) {
  try {
    const u = new URL(value);
    return ['https:','http:'].includes(u.protocol) ? esc(u.href) : '';
  }
  catch {
    return '';
  }
}

function link(url, label, cls) {
  const safe = safeURL(url);

  return safe
    ? `<a class="${cls}" href="${safe}" target="_blank" rel="noopener noreferrer">${label} ↗</a>`
    : '';
}

const directions = o => `
  <div class="visit-actions">

    ${o.reportToken ? `
      <button class="visit-btn"
        data-visit="${esc(o.establishmentID)}">
        I'm going here
      </button>
    ` : ''}

    ${link(o.googleMapLink, 'Directions', 'dir')}

  </div>
`;

async function json(url, init) {
  const res = await fetch(url,init);
  const data = await res.json();

  if (!res.ok) {
    throw new Error(data.error || 'Request failed.');
  }

  return data;
}


// Search controls and API communication

function renderHeader() {

  $('locName').textContent = state.locationMode === 'gps'
    ? 'My location'
    : origin();

  $('gpsBtn').querySelector('span').textContent =
    state.locationMode === 'gps'
      ? 'Update my location'
      : 'Use my location';

  $('cats').innerHTML = ['',...state.preferences].map(p =>
    `<button class="chip" data-food="${esc(p)}"
      aria-pressed="${state.food===p}">${esc(p || 'All')}</button>`
  ).join('');

  $('dietBtn').textContent = state.dietary.length
    ? `Dietary (${state.dietary.length})`
    : 'Dietary preferences';

  $('dietBtn').setAttribute('aria-pressed', state.dietary.length>0);

  $('budget').value = String(state.budget);
  $('sortSel').value = state.sort;

  $('phone').dataset.mode = state.view;

  document.querySelectorAll('button[data-view]').forEach(
    b => b.setAttribute('aria-pressed', b.dataset.view===state.view)
  );

  updateClock();
}


function updateClock() {

  $('demoTime').textContent =
    `${state.now ? 'Now · '+currentTime() : timeLabel(clockValue())} ▾`;

  $('sliderTime').textContent = timeLabel(clockValue());

  $('date').disabled = $('clock').disabled = state.now;

  $('nowBtn').setAttribute('aria-pressed',state.now);
  $('demoBtn').setAttribute('aria-pressed',!state.now);
}


async function loadFilters() {

  try {

    const data = await json('/api/filters');

    state.buildings = data.buildings || [];
    state.preferences = data.foodPreferences || [];
    state.dietaryTags = data.dietaryTags || [];

    state.loc = state.buildings.some(b=>b.buildingCode==='DB')
      ? 'DB'
      : state.buildings[0]?.buildingCode || '';

    renderHeader();
    await search();

  } catch (e) {

    $('searchStatus').textContent = e.message;

  }
}


function scheduleSearch() {

  clearTimeout(timer);
  request?.abort();

  state.data = null;
  state.loading = true;

  renderHeader();
  renderContent();

  $('searchStatus').textContent = 'Updating estimates…';

  timer = setTimeout(search,180);
}


async function search() {

  clearTimeout(timer);
  request?.abort();

  if (!state.loc || (!state.now && !$('date').value)) {

    state.data = null;
    state.loading = false;

    $('searchStatus').textContent =
      'Choose a starting location and departure date.';

    renderContent();
    return;
  }

  const active = new AbortController();
  request = active;

  state.loading = true;
  state.data = null;

  renderHeader();
  renderContent();

  $('searchStatus').textContent = 'Calculating dining estimates…';

  const params = new URLSearchParams({
    building: state.loc,
    sort: state.sort,
    budget: String(state.budget)
  });

  if (state.food) {
    params.set('foodPreference',state.food);
  }

  state.dietary.forEach(t=>params.append('dietaryTag',t));

  if (!state.now) {

    const m = clockValue();
    const pad = n => String(n).padStart(2,'0');

    params.set(
      'searchTime',
      `${$('date').value}T${pad(Math.floor(m/60))}:${pad(m%60)}`
    );
  }

  try {

    const data = await json(
      `/api/search?${params}`,
      {signal:active.signal}
    );

    if (active.signal.aborted || request!==active) return;

    state.data = data;

    $('searchStatus').textContent =
      `${data.availableCount} available / ${data.matchedCount} matching · ${data.searchTime} (Toronto)`;

  } catch (e) {

    if (!active.signal.aborted) {
      $('searchStatus').textContent = e.message;
    }

  } finally {

    if (request===active && !active.signal.aborted) {
      state.loading = false;
      renderContent();
    }
  }
}


// GPS location selection

function manualLocation(code) {

  if (!state.buildings.some(b=>b.buildingCode===code)) return;

  locationVersion++;
  $('gpsBtn').disabled = false;

  state.loc = code;
  state.locationMode = 'manual';
  state.nearbyBuilding = '';

  $('gpsStatus').textContent = '';
}


function detectLocation() {

  const button = $('gpsBtn');
  const status = $('gpsStatus');

  if (!window.isSecureContext || !navigator.geolocation) {

    status.textContent =
      'Location detection unavailable. Please select your starting location.';

    return;
  }

  const version = ++locationVersion;

  button.disabled = true;
  status.textContent = 'Finding your location…';

  navigator.geolocation.getCurrentPosition(

    async ({coords}) => {

      if (version!==locationVersion) return;

      try {

        const result = await json('/api/location',{

          method:'POST',

          headers:{
            'Content-Type':'application/json'
          },

          body:JSON.stringify({
            latitude:coords.latitude,
            longitude:coords.longitude,
            accuracy:coords.accuracy
          })

        });

        if (version!==locationVersion) return;

        if (!state.buildings.some(
          b=>b.buildingCode===result.buildingCode
        )) {
          throw new Error('Please select your starting location.');
        }

        state.loc = result.buildingCode;
        state.locationMode = 'gps';
        state.nearbyBuilding = result.buildingName;

        status.textContent =
          `Near ${result.buildingName} · approximate starting point`;

        scheduleSearch();

      } catch(e) {

        if (version===locationVersion) {
          status.textContent = e.message;
        }

      } finally {

        if (version===locationVersion) {
          button.disabled = false;
        }
      }
    },

    e => {

      if (version!==locationVersion) return;

      status.textContent = ({

        1:'Location permission denied.',
        2:'Location unavailable.',
        3:'Location request timed out.'

      }[e.code] || 'Location detection failed.')
        + ' Please select your starting location.';

      if (state.locationMode==='gps') {
        status.textContent += ' Previous approximate location retained.';
      }

      button.disabled = false;
    },

    {
      enableHighAccuracy:true,
      timeout:15000,
      maximumAge:0
    }
  );
}


// Restaurant cards and results

const parts = o => [
  ['Walk','walk',o.walkingTime],
  ['Line','queue',o.estimatedWaitTime],
  ['Prep','prep',o.prepTime]
];


function card(o) {

  const total = Number(o.estimatedTotalTime);

  const bar = parts(o).map(([,cls,v])=>
    `<i class="${cls}" style="width:${total>0 ? Math.max(0,Number(v)/total*100) : 0}%"></i>`
  ).join('');

  const legend = parts(o).map(([name,cls,v])=>
    `<span><i class="${cls}"></i>${name} <b>${fmt(v)} min</b></span>`
  ).join('');

  return `
    <article class="card${o.rank===1?' best':''}">

      <button class="card-main" data-open="${esc(o.establishmentID)}">

        <div class="card-top">

          <div>
            <div class="name">${esc(o.name)}</div>

            <div class="meta">
              ${esc(o.location)} · ${esc(tags(o.foodPreferences))}
            </div>

            ${o.rank===1?'<span class="pill">Fastest</span>':''}
          </div>

          <div class="total">
            <b>${fmt(total)}</b>
            <small>min</small>
          </div>
        </div>

        <div class="bar" aria-hidden="true">${bar}</div>

        <div class="legend">${legend}</div>

        ${o.dietaryTags?.length
          ? `<div class="meta">Listed options: ${esc(tags(o.dietaryTags))}</div>`
          : ''}

      </button>

      <div class="card-foot">
        <div>
          <b>Ready ~ ${esc(o.estimatedReadyTime)}</b>

          <div class="warning">
            ${o.openAtArrival==='assumed_open'
              ? 'Assumed hours'
              : 'Published weekly hours'}

            ${state.budget && o.withinBudget===false
              ? ' · Over time budget'
              : ''}
          </div>
        </div>

        ${directions(o)}
      </div>

    </article>
  `;
}


function renderList() {

  const list = options();

  const fits = list.filter(o=>o.withinBudget!==false);
  const over = list.filter(o=>o.withinBudget===false);

  const unavailable = state.data.unavailableOptions || [];

  const insight = state.data.insight || (
    list.length
      ? ''
      : 'No available options. Try a different preference or departure time.'
  );

  $('content').innerHTML = `
    <div class="list">

      ${insight
        ? `<div class="insight full">${esc(insight)}</div>`
        : ''}

      ${state.budget
        ? fits.map(card).join('') + (
            over.length
              ? `<div class="divider full">Over ${state.budget} minutes</div>${over.map(card).join('')}`
              : ''
          )
        : list.map(card).join('')}

      ${unavailable.length
        ? `<details class="unavailable full">

            <summary>
              ${unavailable.length} unavailable establishments
            </summary>

            ${unavailable.map(o=>`
              <p>
                <b>${esc(o.name)}</b> · ${esc(o.location)}
                <br>${esc(o.reason)}
              </p>
            `).join('')}

          </details>`
        : ''}

    </div>
  `;
}


// Campus schematic (display only, not walking routes)

function renderMap() {

  const bs = state.buildings.filter(b=>
    b.latitude!=null &&
    b.longitude!=null &&
    Number.isFinite(Number(b.latitude)) &&
    Number.isFinite(Number(b.longitude))
  );

  if (!bs.length) {

    $('content').innerHTML =
      '<div class="empty">No campus coordinates available.</div>';

    return;
  }

  const W = 720, H = 630, pad = 65;

  const lats = bs.map(b=>Number(b.latitude));
  const lons = bs.map(b=>Number(b.longitude));

  const midLat = (Math.min(...lats)+Math.max(...lats))/2;
  const midLon = (Math.min(...lons)+Math.max(...lons))/2;

  const lonScale = Math.cos(midLat*Math.PI/180);

  const scale = Math.min(
    (W-2*pad)/Math.max((Math.max(...lons)-Math.min(...lons))*lonScale,1e-8),
    (H-2*pad)/Math.max(Math.max(...lats)-Math.min(...lats),1e-8)
  );

  const point = b => [
    W/2+(Number(b.longitude)-midLon)*lonScale*scale,
    H/2-(Number(b.latitude)-midLat)*scale
  ];

  const dots = [];
  const pins = [];

  for (const b of bs) {

    const [x,y] = point(b);
    const code = esc(b.buildingCode);
    const name = esc(b.buildingName);

    const selected = b.buildingCode===state.loc;

    const fastestId =
      state.data.fastestByBuilding?.[b.buildingName];

    const fastest = options().find(
      o=>o.establishmentID===fastestId
    );

    dots.push(`
      <g role="button" tabindex="0"
        data-loc="${code}"
        aria-label="Start near ${name}">

        <title>${name}</title>

        <circle cx="${x}" cy="${y}"
          r="${selected?10:7}"
          fill="${selected?'#3767d1':'#67796b'}"/>

        <text x="${x}" y="${y+23}" text-anchor="middle">
          ${code}
        </text>
      </g>
    `);

    if (fastest) {

      pins.push(`
        <g class="pin${fastest.rank===1?' best':''}"
          role="button" tabindex="0"
          data-group="${code}"
          aria-label="${name}: fastest ${fmt(fastest.estimatedTotalTime)} minutes">

          <title>${name}</title>

          <rect x="${x-25}" y="${y-37}"
            width="50" height="25" rx="8"/>

          <text x="${x}" y="${y-20}" text-anchor="middle">
            ${fmt(fastest.estimatedTotalTime)}
          </text>
        </g>
      `);
    }
  }

  $('content').innerHTML = `
    <div class="mapwrap">

      <div class="map-hint">

        Approximate campus map · Blue dot: ${esc(origin())}.
        Select a time pin to see dining options,
        or a building dot to change your starting location.
        Not a walking route.

      </div>

      <svg viewBox="0 0 ${W} ${H}"
        role="group" aria-label="Campus building schematic">

        <text x="18" y="25">N ↑</text>

        ${dots.join('')}
        ${pins.join('')}

      </svg>

    </div>
  `;
}


function renderContent() {

  if (state.loading || !state.data) {

    $('content').innerHTML = `
      <div class="empty">
        ${state.loading
          ? 'Updating estimates…'
          : 'Select a location and refresh estimates.'}
      </div>
    `;

    return;
  }

  state.view==='map' ? renderMap() : renderList();
}


// Shared dialog: desktop side panel and mobile bottom sheet

function showSheet(title, html) {

  const sheet = $('sheet');

  sheet.innerHTML = `
    <div class="sheet-head">
      <h2>${esc(title)}</h2>
      <button class="close" data-close aria-label="Close">×</button>
    </div>

    <div class="sheet-body">${html}</div>
  `;

  if (!sheet.open) sheet.showModal();

  sheet.scrollTop = 0;
  sheet.querySelector('button')?.focus();
}


function closeSheet() {
  if ($('sheet').open) $('sheet').close();
}


function openLocations() {

  showSheet(
    'Starting location',

    '<p>Choose a campus building or use your approximate location from the header.</p>'

    + '<div class="location-list">'

    + state.buildings.map(b=>`
      <button data-loc="${esc(b.buildingCode)}"
        aria-current="${state.locationMode==='manual' && state.loc===b.buildingCode}">

        ${esc(b.buildingName)}

        <small>${esc(b.establishmentCount || 0)} food spots</small>

      </button>
    `).join('')

    + '</div>'
  );
}


function openDiet() {

  showSheet(

    'Dietary preferences',

    '<p>All selected tags must match. Listed options are not a guarantee of allergen safety.</p>'

    + state.dietaryTags.map(t=>`
      <label class="diet-option">

        <input type="checkbox" value="${esc(t)}"
          ${state.dietary.includes(t)?'checked':''}>

        ${esc(t)}

      </label>
    `).join('')

    + '<button class="primary" id="applyDiet">Apply filters</button>'
  );
}


function openGroup(code) {

  const b = state.buildings.find(b=>b.buildingCode===code);

  if (b) {

    showSheet(
      b.buildingName,
      options().filter(o=>o.location===b.buildingName).map(card).join('')
    );
  }
}


function openDetail(id) {

  const o = options().find(o=>o.establishmentID===id);

  if (!o) return;

  const explanations = [
    `From ${origin()}; approximate building-level distance`,
    `Estimated from synthetic historical observations at arrival (${o.arrivalTime})`,
    'Assumed preparation time for this establishment category'
  ];

  showSheet(o.name,`

    <p>${esc(o.location)} · ${esc(tags(o.foodPreferences))}</p>

    <div class="detail-total">
      <b>${fmt(o.estimatedTotalTime)}</b> min until food in hand
      <br>Estimated ready by ${esc(o.estimatedReadyTime)}
    </div>

    <div class="breakdown">

      ${parts(o).map(([name,,v],i)=>`
        <div>
          ${name}
          <b>${fmt(v)} min</b>
          <small>${esc(explanations[i])}</small>
        </div>
      `).join('')}

    </div>

    <p>
      ${o.openAtArrival==='assumed_open'
        ? 'Operating hours are simulated.'
        : 'Published weekly hours; holiday hours may differ.'}

      Confirm before visiting.
    </p>

    ${o.dietaryTags?.length
      ? `<p>Listed dietary options: ${esc(tags(o.dietaryTags))}</p>`
      : ''}

    ${state.locationMode==='gps'
      ? '<p>Walking estimates and directions start from your approximate campus location, not your exact GPS position.</p>'
      : ''}

    ${directions(o)}
    ${link(o.sourceURL,'Dining information','dir-alt')}

  `);
}


// User interactions

const presets = {
  example:[750,'DB',''],
  rush:[525,'VH','Coffee & Tea'],
  lull:[930,'VH','']
};


document.addEventListener('click', e=>{

  if (e.target===$('sheet')) {

    const r = $('sheet').getBoundingClientRect();

    if (
      e.clientX<r.left ||
      e.clientX>r.right ||
      e.clientY<r.top ||
      e.clientY>r.bottom
    ) closeSheet();
  }

  const t = e.target.closest('button,[data-loc],[data-group]');

  if (!t) return;

  const d = t.dataset;

  if (d.visit) return startVisit(d.visit, t);

  if (t.id === 'openReport') return openReport();

  if (t.id === 'reportSubmit') return submitVisitReport(t);

  if (t.id === 'skipVisit') return skipVisit(t);

  if ('close' in d) return closeSheet();

  if (t.id==='locBtn') return openLocations();

  if (t.id==='gpsBtn') return detectLocation();

  if (t.id==='dietBtn') return openDiet();


  if (t.id==='applyDiet') {

    state.dietary = [...$('sheet').querySelectorAll('input:checked')]
      .map(c=>c.value);

    closeSheet();
    return scheduleSearch();
  }


  if (t.id==='mobileFilterBtn') {

    const hidden = $('header').classList.toggle('collapsed');

    t.setAttribute('aria-expanded',!hidden);

    t.textContent = hidden
      ? 'Show search filters ▾'
      : 'Hide search filters ▴';

    return;
  }


  if ('food' in d) {

    state.food = d.food;
    return scheduleSearch();
  }


  if (d.view) {

    state.view = d.view;

    renderHeader();
    renderContent();

    if (t.closest('.mobile-nav')) {
      $('phone').scrollIntoView({block:'start'});
    }

    return;
  }


  if (d.open) return openDetail(d.open);

  if (d.group) return openGroup(d.group);


  if (d.loc) {

    manualLocation(d.loc);

    closeSheet();
    return scheduleSearch();
  }


  if (t.id==='nowBtn' || t.id==='demoBtn') {

    state.now = t.id==='nowBtn';
    return scheduleSearch();
  }


  if (t.id==='refreshBtn') {

    $('departure').open = false;
    return search();
  }


  if (d.preset && presets[d.preset]) {

    const [m,code,food] = presets[d.preset];

    state.now = false;

    $('date').value = '2026-12-07';
    $('clock').value = m;

    manualLocation(
      state.buildings.some(b=>b.buildingCode===code)
        ? code
        : state.loc
    );

    state.food = food;
    state.dietary = [];
    state.budget = 0;
    state.sort = 'fastest';

    $('departure').open = false;

    closeSheet();

    return scheduleSearch();
  }
});


$('clock').addEventListener('input',scheduleSearch);

$('date').addEventListener('change',scheduleSearch);


$('budget').addEventListener('change',e=>{

  state.budget = Number(e.target.value);

  scheduleSearch();
});


$('sortSel').addEventListener('change',e=>{

  state.sort = e.target.value;

  scheduleSearch();
});


document.addEventListener('keydown',e=>{

  if (
    ['Enter',' '].includes(e.key) &&
    e.target.matches('g[data-loc],g[data-group]')
  ) {

    e.preventDefault();

    e.target.dispatchEvent(
      new MouseEvent('click',{bubbles:true})
    );
  }
});


// Initialize application

setInterval(updateClock,30000);

loadFilters();
