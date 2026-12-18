(() => {
  'use strict';

  /* ======================================================================
     Constantes e utilidades
     ====================================================================== */

  const SIDES = ['left', 'right'];
  const SIDE_LABEL = { left: 'esquerdo', right: 'direito' };
  const SIDE_LABEL_CAP = { left: 'Esquerdo', right: 'Direito' };
  const TAU = Math.PI * 2;
  const MIN_OBSERVED_SPAN = 20;
  const SAVE_DEBOUNCE_MS = 150;
  const RECONNECT_DELAY_MS = 1000;
  const PREVIEW_HOLD_MS = 240;
  const MAX_BACKUPS_VISIBLE = 4;
  const MAX_LOGS = 5;
  const MAX_TOASTS = 4;
  const DEFAULT_STICK = Object.freeze({
    deadzone: 0,
    curve: 1,
    center_x: 128,
    center_y: 128,
    min_x: 0,
    max_x: 255,
    min_y: 0,
    max_y: 255,
  });

  const STICK_LIMITS = Object.freeze({
    deadzone: [0, 50],
    curve: [1, 3],
    center_x: [0, 255],
    center_y: [0, 255],
    min_x: [0, 255],
    max_x: [0, 255],
    min_y: [0, 255],
    max_y: [0, 255],
  });

  const CONFIG_CONTROLS = [
    { key: 'deadzone', numberId: 'deadzone-number', rangeId: 'deadzone-range', min: 0, max: 50, step: 0.5 },
    { key: 'curve', numberId: 'curve-number', rangeId: 'curve-range', min: 1, max: 3, step: 0.05 },
    { key: 'center_x', numberId: 'center-x', rangeId: null, min: 0, max: 255, step: 0.01 },
    { key: 'center_y', numberId: 'center-y', rangeId: null, min: 0, max: 255, step: 0.01 },
    { key: 'min_x', numberId: 'min-x', rangeId: null, min: 0, max: 255, step: 0.01 },
    { key: 'max_x', numberId: 'max-x', rangeId: null, min: 0, max: 255, step: 0.01 },
    { key: 'min_y', numberId: 'min-y', rangeId: null, min: 0, max: 255, step: 0.01 },
    { key: 'max_y', numberId: 'max-y', rangeId: null, min: 0, max: 255, step: 0.01 },
  ];

  const ACTION_BUTTON_IDS = {
    center_begin: 'center-begin-btn',
    center_sample: 'center-sample-btn',
    center_store: 'center-store-btn',
    range_begin: 'range-begin-btn',
    range_store: 'range-store-btn',
    backup_flash: 'backup-flash-btn',
    save_permanent: 'save-permanent-btn',
    reset_device: 'reset-device-btn',
    capture_center: 'capture-center-btn',
    reset_all: 'reset-all-btn',
    reset_stats: 'reset-stats-btn',
    query_nvs: 'query-nvs-btn',
  };

  const BUTTON_NAMES = {
    l1: 'L1',
    r1: 'R1',
    l2: 'L2',
    r2: 'R2',
    triangle: 'Triângulo',
    circle: 'Círculo',
    cross: 'X',
    square: 'Quadrado',
    share: 'Share',
    options: 'Options',
    ps: 'PS',
    touchpad: 'Touchpad',
    l3: 'L3',
    r3: 'R3',
  };
  const BUTTON_ORDER = ['l1', 'r1', 'l2', 'r2', 'triangle', 'circle', 'cross', 'square', 'share', 'options', 'ps', 'touchpad', 'l3', 'r3'];
  const DPAD_NAMES = {
    up: 'D-pad ↑',
    upright: 'D-pad ↗',
    right: 'D-pad →',
    downright: 'D-pad ↘',
    down: 'D-pad ↓',
    downleft: 'D-pad ↙',
    left: 'D-pad ←',
    upleft: 'D-pad ↖',
  };
  const DPAD_ACTIVE = {
    up: ['up', 'upleft', 'upright'],
    right: ['right', 'upright', 'downright'],
    down: ['down', 'downleft', 'downright'],
    left: ['left', 'upleft', 'downleft'],
  };
  const TOAST_ICONS = {
    success: 'i-check-circle',
    error: 'i-alert',
    warning: 'i-alert',
    info: 'i-info',
  };

  const $ = (id) => document.getElementById(id);

  function isFiniteNumber(value) {
    return typeof value === 'number' && Number.isFinite(value);
  }

  function toFiniteNumber(value) {
    if (value === null || value === undefined || value === '') return null;
    const number = Number(value);
    return Number.isFinite(number) ? number : null;
  }

  function numberOr(value, fallback) {
    const number = toFiniteNumber(value);
    return number === null ? fallback : number;
  }

  function clampNumber(value, min, max) {
    return Math.min(max, Math.max(min, value));
  }

  function cloneStick(source) {
    const input = source && typeof source === 'object' ? source : {};
    return {
      deadzone: numberOr(input.deadzone, DEFAULT_STICK.deadzone),
      curve: numberOr(input.curve, DEFAULT_STICK.curve),
      center_x: numberOr(input.center_x, DEFAULT_STICK.center_x),
      center_y: numberOr(input.center_y, DEFAULT_STICK.center_y),
      min_x: numberOr(input.min_x, DEFAULT_STICK.min_x),
      max_x: numberOr(input.max_x, DEFAULT_STICK.max_x),
      min_y: numberOr(input.min_y, DEFAULT_STICK.min_y),
      max_y: numberOr(input.max_y, DEFAULT_STICK.max_y),
    };
  }

  function normalizeStick(source, fallback = DEFAULT_STICK) {
    const base = cloneStick(fallback);
    const input = source && typeof source === 'object' ? source : {};
    const result = {};
    for (const key of Object.keys(DEFAULT_STICK)) {
      const value = numberOr(input[key], base[key]);
      const [min, max] = STICK_LIMITS[key];
      result[key] = clampNumber(value, min, max);
    }
    return result;
  }

  function normalizeConfig(source) {
    const input = source && typeof source === 'object' ? source : {};
    return {
      left: normalizeStick(input.left),
      right: normalizeStick(input.right),
    };
  }

  function cloneConfig(source) {
    return {
      left: cloneStick(source && source.left),
      right: cloneStick(source && source.right),
    };
  }

  function formatCompact(value, maxDecimals = 3) {
    const number = toFiniteNumber(value);
    if (number === null) return '';
    let text = number.toFixed(maxDecimals);
    if (text.indexOf('.') !== -1) {
      text = text.replace(/0+$/, '').replace(/\.$/, '');
    }
    if (text === '-0') text = '0';
    return text;
  }

  function formatRaw(value) {
    const number = toFiniteNumber(value);
    return number === null ? '—' : String(Math.round(number));
  }

  function formatSigned(value) {
    const number = toFiniteNumber(value);
    if (number === null) return '—';
    let fixed = number.toFixed(3);
    if (fixed === '-0.000') fixed = '0.000';
    if (number > 0.0005) return `+${fixed}`;
    return fixed;
  }

  function formatMagnitude(value) {
    const number = toFiniteNumber(value);
    if (number === null) return '—';
    const clamped = Math.abs(number) < 0.0005 ? 0 : number;
    const fixed = clamped.toFixed(3);
    return fixed === '-0.000' ? '0.000' : fixed;
  }

  function formatSpan(value) {
    const number = toFiniteNumber(value);
    if (number === null) return '—';
    const rounded = Math.round(Math.abs(number) * 10) / 10;
    return Number.isInteger(rounded) ? String(rounded) : rounded.toFixed(1);
  }

  function formatHex4(value) {
    if (value === null || value === undefined || value === '') return null;
    if (typeof value === 'number' && Number.isFinite(value)) {
      return Math.trunc(value).toString(16).toUpperCase().padStart(4, '0');
    }
    const text = String(value).trim().replace(/^0x/i, '');
    if (!/^[0-9a-f]+$/i.test(text)) return null;
    return text.toUpperCase().padStart(4, '0');
  }

  function formatBytes(value) {
    const number = toFiniteNumber(value);
    if (number === null) return '—';
    if (number < 1024) return `${Math.round(number)} B`;
    if (number < 1024 * 1024) {
      const kb = number / 1024;
      return `${kb.toLocaleString('pt-BR', { maximumFractionDigits: 1 })} KB`;
    }
    const mb = number / (1024 * 1024);
    return `${mb.toLocaleString('pt-BR', { maximumFractionDigits: 1 })} MB`;
  }

  function formatBackupDate(value) {
    if (!value) return 'Data não informada';
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return String(value);
    return date.toLocaleString('pt-BR', {
      day: '2-digit',
      month: '2-digit',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  }

  function displayText(value) {
    if (value === null || value === undefined || value === '') return '—';
    return String(value);
  }

  function shortenedSha(value) {
    const text = value ? String(value) : '';
    if (!text) return '—';
    return text.length > 12 ? `${text.slice(0, 12)}…` : text;
  }

  function createSvgUse(symbolId, className = 'icon') {
    const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.setAttribute('class', className);
    svg.setAttribute('aria-hidden', 'true');
    const use = document.createElementNS('http://www.w3.org/2000/svg', 'use');
    use.setAttribute('href', `#${symbolId}`);
    svg.appendChild(use);
    return svg;
  }

  function setText(node, text) {
    if (node && node.textContent !== text) node.textContent = text;
  }

  function setAttr(node, name, value) {
    if (!node) return;
    const text = String(value);
    if (node.getAttribute(name) !== text) node.setAttribute(name, text);
  }

  function removeAttr(node, name) {
    if (node && node.hasAttribute(name)) node.removeAttribute(name);
  }

  function setDisabled(node, disabled) {
    if (node && node.disabled !== !!disabled) node.disabled = !!disabled;
  }

  function setHidden(node, hidden) {
    if (node && node.hidden !== !!hidden) node.hidden = !!hidden;
  }

  function toggleClass(node, className, active) {
    if (node) node.classList.toggle(className, !!active);
  }

  function isTextEntry(target) {
    if (!(target instanceof Element)) return false;
    if (target.isContentEditable) return true;
    const tag = target.tagName;
    return tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT';
  }

  /* ======================================================================
     DOM e estado
     ====================================================================== */

  const ui = {
    app: $('app'),
    connectionPill: $('connection-pill'),
    connectionLabel: $('connection-label'),
    openHowtoBtn: $('open-howto-btn'),
    offlineBanner: $('offline-banner'),
    deviceDeck: $('device-deck'),
    deviceStateLabel: $('device-state-label'),
    deviceMessage: $('device-message'),
    specs: {
      model: $('spec-model'),
      vidpid: $('spec-vidpid'),
      hw: $('spec-hw'),
      sw: $('spec-sw'),
      board: $('spec-board'),
      origin: $('spec-origin'),
      nvs: $('spec-nvs'),
    },
    saveStatus: $('save-status'),
    saveStatusText: $('save-status-text'),
    tabs: { left: $('tab-left'), right: $('tab-right') },
    stickPanel: $('stick-panel'),
    resetStickBtn: $('reset-stick-btn'),
    resetAllBtn: $('reset-all-btn'),
    captureCenterBtn: $('capture-center-btn'),
    useObservedBtn: $('use-observed-btn'),
    resetStatsBtn: $('reset-stats-btn'),
    inputs: {
      'deadzone-range': $('deadzone-range'),
      'deadzone-number': $('deadzone-number'),
      'curve-range': $('curve-range'),
      'curve-number': $('curve-number'),
      'center-x': $('center-x'),
      'center-y': $('center-y'),
      'min-x': $('min-x'),
      'max-x': $('max-x'),
      'min-y': $('min-y'),
      'max-y': $('max-y'),
    },
    observedX: $('observed-x'),
    observedY: $('observed-y'),
    gauges: { left: $('gauge-left'), right: $('gauge-right') },
    zoneBadges: { left: $('zone-badge-left'), right: $('zone-badge-right') },
    zoneTexts: { left: $('zone-text-left'), right: $('zone-text-right') },
    readouts: {},
    triggers: {},
    buttonsSummary: $('buttons-summary'),
    inputMap: $('input-map'),
    virtualCard: null,
    virtualSwitch: $('virtual-switch'),
    virtualState: $('virtual-state'),
    virtualError: $('virtual-error'),
    virtualErrorText: $('virtual-error-text'),
    virtualInstallBtn: $('virtual-install-btn'),
    virtualInstallLabel: $('virtual-install-label'),
    dependenciesPanel: $('dependencies-panel'),
    depsAlert: $('deps-alert'),
    depsAlertText: $('deps-alert-text'),
    depsNote: $('deps-note'),
    recheckDepsBtn: $('recheck-deps-btn'),
    installVigemBtn: $('install-vigem-btn'),
    installVigemLabel: $('install-vigem-label'),
    depItems: {
      hidapi: {
        row: $('dep-hidapi'),
        status: $('dep-hidapi-status'),
        detail: $('dep-hidapi-detail'),
        hint: $('dep-hidapi-hint'),
      },
      vgamepad: {
        row: $('dep-vgamepad'),
        status: $('dep-vgamepad-status'),
        detail: $('dep-vgamepad-detail'),
        hint: $('dep-vgamepad-hint'),
      },
      vigem: {
        row: $('dep-vigem'),
        status: $('dep-vigem-status'),
        detail: $('dep-vigem-detail'),
        hint: $('dep-vigem-hint'),
      },
    },
    blockLiveFeedback: $('block-live-feedback'),
    blockLiveFeedbackText: $('block-live-feedback-text'),
    blockSettings: $('block-settings'),
    blockSettingsText: $('block-settings-text'),
    blockFirmware: $('block-firmware'),
    blockFirmwareText: $('block-firmware-text'),
    calAccessBadge: $('cal-access-badge'),
    calAccessText: $('cal-access-text'),
    centerStatus: $('center-status'),
    centerSamples: $('center-samples'),
    centerSamplesUnit: $('center-samples-unit'),
    rangeStatus: $('range-status'),
    rangeElapsed: $('range-elapsed'),
    rangeMotion: $('range-motion'),
    rangeMotionText: $('range-motion-text'),
    rangeReady: $('range-ready'),
    rangeReadyText: $('range-ready-text'),
    queryNvsBtn: $('query-nvs-btn'),
    nvsReadout: $('nvs-readout'),
    nvsLabel: $('nvs-label'),
    nvsDetail: $('nvs-detail'),
    backupFlashBtn: $('backup-flash-btn'),
    savePermanentBtn: $('save-permanent-btn'),
    resetDeviceBtn: $('reset-device-btn'),
    flashResult: $('flash-result'),
    flashResultTitle: $('flash-result-title'),
    flashResultSize: $('flash-result-size'),
    flashResultFile: $('flash-result-file'),
    flashResultSha: $('flash-result-sha'),
    backupsCount: $('backups-count'),
    backupList: $('backup-list'),
    eventLog: $('event-log'),
    toastRegion: $('toast-region'),
    howtoDialog: $('howto-dialog'),
    howtoCloseX: $('howto-close-x'),
    howtoDoneBtn: $('howto-done-btn'),
    confirmDialog: $('confirm-dialog'),
    confirmIcon: $('confirm-icon'),
    confirmIconUse: document.querySelector('#confirm-icon use'),
    confirmTitle: $('confirm-title'),
    confirmDescription: $('confirm-description'),
    confirmDetail: $('confirm-detail'),
    confirmCancelBtn: $('confirm-cancel-btn'),
    confirmOkBtn: $('confirm-ok-btn'),
    actionButtons: {},
    configInputs: [],
    keyEls: [],
    triggerEls: {},
  };

  for (const side of SIDES) {
    ui.readouts[side] = {
      rawX: $(`${side}-raw-x`),
      rawY: $(`${side}-raw-y`),
      calX: $(`${side}-cal-x`),
      calY: $(`${side}-cal-y`),
      outX: $(`${side}-out-x`),
      outY: $(`${side}-out-y`),
      outMag: $(`${side}-out-mag`),
    };
  }

  for (const triggerKey of ['l2', 'r2']) {
    const fill = $(`trigger-${triggerKey}-fill`);
    ui.triggers[triggerKey] = {
      meter: $(`trigger-${triggerKey}-meter`),
      fill,
      value: $(`trigger-${triggerKey}-value`),
      row: fill ? fill.closest('.trigger') : null,
    };
  }

  for (const [action, id] of Object.entries(ACTION_BUTTON_IDS)) {
    ui.actionButtons[action] = $(id);
  }
  for (const descriptor of CONFIG_CONTROLS) {
    ui.configInputs.push(ui.inputs[descriptor.numberId]);
    if (descriptor.rangeId) ui.configInputs.push(ui.inputs[descriptor.rangeId]);
  }
  ui.configInputs = ui.configInputs.filter(Boolean);
  ui.keyEls = Array.from(ui.inputMap.querySelectorAll('[data-button], [data-dpad]'));
  ui.virtualCard = ui.virtualSwitch ? ui.virtualSwitch.closest('.virtual') : null;

  const state = {
    link: 'connecting',
    socket: null,
    reconnectTimer: null,
    handshakeTimer: null,
    everConnected: false,
    wsState: null,
    config: normalizeConfig(null),
    configLoaded: false,
    configEpoch: 0,
    activeStick: 'left',
    busy: null,
    virtualTarget: null,
    save: {
      revision: 0,
      persistedRevision: 0,
      inFlight: false,
      queued: false,
      timer: null,
      promise: null,
      holdLocalUntil: 0,
    },
    backups: [],
    backupsLoaded: false,
    backupsFailed: false,
    flash: null,
    logs: [],
    preview: { left: null, right: null },
    canvasSizes: { left: { w: 0, h: 0, dpr: 1 }, right: { w: 0, h: 0, dpr: 1 } },
    layers: { left: { key: '', canvas: null }, right: { key: '', canvas: null } },
    confirmResolver: null,
    closing: false,
    resizeRaf: null,
    renderedButtonsSummary: '',
  };

  /* ======================================================================
     Estado derivado
     ====================================================================== */

  function linkOnline() {
    return state.link === 'online';
  }

  function getDevice() {
    if (!linkOnline() || !state.wsState) return null;
    const device = state.wsState.device;
    return device && typeof device === 'object' ? device : null;
  }

  function isConnected() {
    const device = getDevice();
    return !!(device && device.connected);
  }

  function isOriginal() {
    const device = getDevice();
    return !!(device && device.connected && device.info && device.info.device_type === 'original');
  }

  function getWsStick(side) {
    if (!linkOnline() || !state.wsState) return null;
    const sticks = state.wsState.sticks;
    if (!sticks || typeof sticks !== 'object') return null;
    const stick = sticks[side];
    return stick && typeof stick === 'object' ? stick : null;
  }

  function getInput() {
    if (!linkOnline() || !state.wsState) return null;
    const input = state.wsState.input;
    return input && typeof input === 'object' ? input : null;
  }

  function getCalibration() {
    if (!linkOnline() || !state.wsState) return {};
    const calibration = state.wsState.calibration;
    return calibration && typeof calibration === 'object' ? calibration : {};
  }

  function getVirtual() {
    if (!linkOnline() || !state.wsState) return {};
    const virtual = state.wsState.virtual;
    return virtual && typeof virtual === 'object' ? virtual : {};
  }

  function getDependencies() {
    if (!linkOnline() || !state.wsState) return null;
    const dependencies = state.wsState.dependencies;
    return dependencies && typeof dependencies === 'object' ? dependencies : null;
  }

  function getCapabilities() {
    if (!linkOnline() || !state.wsState) return null;
    const capabilities = state.wsState.capabilities;
    return capabilities && typeof capabilities === 'object' ? capabilities : null;
  }

  function capability(name, fallback = true) {
    const capabilities = getCapabilities();
    if (!capabilities || !(name in capabilities)) return fallback;
    return capabilities[name] !== false;
  }

  function centerSamplesCount() {
    const count = Math.trunc(numberOr(getCalibration().center_samples, 0));
    return Math.max(0, count);
  }

  /* ======================================================================
     Notificações, log e backups
     ====================================================================== */

  function addLog(message, tone = 'info') {
    const text = String(message === null || message === undefined ? '' : message).trim();
    if (!text) return;
    state.logs.unshift({ at: new Date(), message: text, tone });
    if (state.logs.length > MAX_LOGS) state.logs.length = MAX_LOGS;
    renderLog();
  }

  function renderLog() {
    const list = ui.eventLog;
    if (!list) return;
    list.textContent = '';
    if (!state.logs.length) {
      const empty = document.createElement('li');
      empty.className = 'event-log__empty';
      empty.textContent = 'Nenhum evento recente.';
      list.appendChild(empty);
      return;
    }
    for (const entry of state.logs) {
      const item = document.createElement('li');
      item.className = 'event-log__item';
      item.dataset.tone = entry.tone;
      const time = document.createElement('time');
      time.dateTime = entry.at.toISOString();
      time.textContent = entry.at.toLocaleTimeString('pt-BR', {
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit',
      });
      const dot = document.createElement('span');
      dot.className = 'event-log__dot';
      dot.setAttribute('aria-hidden', 'true');
      const message = document.createElement('span');
      message.className = 'event-log__msg';
      message.textContent = entry.message;
      item.append(time, dot, message);
      list.appendChild(item);
    }
  }

  function showToast(message, tone = 'info', options = {}) {
    const text = String(message === null || message === undefined ? '' : message).trim();
    if (!text) return;
    const safeTone = Object.prototype.hasOwnProperty.call(TOAST_ICONS, tone) ? tone : 'info';
    if (options.log !== false) addLog(text, safeTone);
    if (!ui.toastRegion) return;

    while (ui.toastRegion.children.length >= MAX_TOASTS) {
      ui.toastRegion.firstElementChild.remove();
    }

    const toast = document.createElement('div');
    toast.className = `toast toast--${safeTone}`;
    toast.setAttribute('role', safeTone === 'error' ? 'alert' : 'status');

    const icon = document.createElement('span');
    icon.className = 'toast__icon';
    icon.setAttribute('aria-hidden', 'true');
    icon.appendChild(createSvgUse(TOAST_ICONS[safeTone]));

    const paragraph = document.createElement('p');
    paragraph.className = 'toast__msg';
    paragraph.textContent = text;

    const closeButton = document.createElement('button');
    closeButton.type = 'button';
    closeButton.className = 'toast__close';
    closeButton.setAttribute('aria-label', 'Fechar notificação');
    closeButton.appendChild(createSvgUse('i-x'));

    toast.append(icon, paragraph, closeButton);
    ui.toastRegion.appendChild(toast);

    let removed = false;
    let autoTimer = null;
    const remove = () => {
      if (removed) return;
      removed = true;
      clearTimeout(autoTimer);
      if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
        toast.remove();
        return;
      }
      toast.classList.add('is-leaving');
      window.setTimeout(() => toast.remove(), 180);
    };
    closeButton.addEventListener('click', remove);
    autoTimer = window.setTimeout(remove, safeTone === 'error' ? 7000 : 5000);
  }

  function friendlyError(error) {
    if (!error) return 'Ocorreu um erro inesperado.';
    const message = error.message ? String(error.message) : String(error);
    return message || 'Ocorreu um erro inesperado.';
  }

  function sortBackups(backups) {
    return backups.slice().sort((a, b) => {
      const timeA = Date.parse(a.created_at);
      const timeB = Date.parse(b.created_at);
      if (Number.isFinite(timeA) && Number.isFinite(timeB) && timeA !== timeB) return timeB - timeA;
      return String(b.file || '').localeCompare(String(a.file || ''));
    });
  }

  function renderBackups() {
    const list = ui.backupList;
    if (!list) return;
    list.textContent = '';
    const backups = Array.isArray(state.backups) ? state.backups : [];
    const online = linkOnline();

    if (!backups.length) {
      let message = 'Nenhum backup ainda. Leia a memória ou salve permanentemente para criar o primeiro.';
      if (!online) message = 'Sem conexão com o servidor local. Os backups voltam a aparecer ao reconectar.';
      else if (state.backupsFailed) message = 'Não foi possível carregar os backups. Tente novamente ao reconectar.';
      const empty = document.createElement('li');
      empty.className = 'backup-empty';
      empty.textContent = message;
      list.appendChild(empty);
      setText(ui.backupsCount, '');
      return;
    }

    const visible = backups.slice(0, MAX_BACKUPS_VISIBLE);
    for (const backup of visible) {
      const file = String(backup.file || 'backup.json');
      const item = document.createElement('li');
      item.className = 'backup-item';

      const icon = document.createElement('span');
      icon.className = 'backup-item__icon';
      icon.setAttribute('aria-hidden', 'true');
      icon.appendChild(createSvgUse('i-file'));

      const meta = document.createElement('div');
      meta.className = 'backup-item__meta';
      const name = document.createElement('span');
      name.className = 'backup-item__name';
      name.textContent = file;
      name.title = file;
      const sub = document.createElement('span');
      sub.className = 'backup-item__sub';
      const parts = [formatBackupDate(backup.created_at)];
      if (backup.size !== null && backup.size !== undefined) parts.push(formatBytes(backup.size));
      sub.textContent = parts.join(' · ');
      if (backup.note) sub.title = String(backup.note);
      meta.append(name, sub);

      const download = document.createElement('a');
      download.className = 'backup-item__download';
      download.setAttribute('download', file);
      download.title = `Baixar ${file}`;
      if (online) {
        download.href = `/api/backups/${encodeURIComponent(file)}`;
      } else {
        download.setAttribute('aria-disabled', 'true');
        download.tabIndex = -1;
      }
      download.appendChild(createSvgUse('i-download'));
      const downloadLabel = document.createElement('span');
      downloadLabel.textContent = 'Baixar';
      download.appendChild(downloadLabel);

      item.append(icon, meta, download);
      list.appendChild(item);
    }

    setText(ui.backupsCount, backups.length === 1 ? '1 arquivo' : `${backups.length} arquivos`);
    if (backups.length > visible.length) {
      const more = document.createElement('li');
      more.className = 'backup-more';
      more.textContent = `Mostrando os ${visible.length} mais recentes de ${backups.length}.`;
      list.appendChild(more);
    }
  }

  async function fetchBackups(options = {}) {
    if (!linkOnline()) return;
    const silent = options.silent !== false;
    try {
      const data = await apiRequest('GET', '/api/backups');
      if (!data || data.ok !== true || !Array.isArray(data.backups)) {
        throw new Error((data && (data.error || data.message)) || 'Resposta inválida ao listar backups.');
      }
      const valid = data.backups.filter((item) => item && typeof item === 'object' && typeof item.file === 'string' && item.file);
      state.backups = sortBackups(valid);
      state.backupsLoaded = true;
      state.backupsFailed = false;
      renderBackups();
    } catch (error) {
      state.backupsFailed = true;
      renderBackups();
      if (!silent) showToast(`Não foi possível carregar os backups: ${friendlyError(error)}`, 'error');
    }
  }

  function setLastBackup(backup, title) {
    if (!backup || typeof backup !== 'object') return;
    state.flash = { backup, title: title || 'Backup lido da memória' };
    renderFlashResult();
  }

  function renderFlashResult() {
    if (!ui.flashResult) return;
    if (!state.flash || !state.flash.backup) {
      setHidden(ui.flashResult, true);
      return;
    }
    const backup = state.flash.backup;
    const file = displayText(backup.file);
    const sha = backup.sha256 ? String(backup.sha256) : '';
    setText(ui.flashResultTitle, state.flash.title);
    setText(ui.flashResultSize, backup.size !== null && backup.size !== undefined ? formatBytes(backup.size) : '—');
    setText(ui.flashResultFile, file);
    ui.flashResultFile.title = file;
    setText(ui.flashResultSha, shortenedSha(sha));
    if (sha) {
      ui.flashResultSha.title = sha;
      setAttr(ui.flashResultSha, 'aria-label', `SHA-256: ${sha}`);
    } else {
      removeAttr(ui.flashResultSha, 'title');
      ui.flashResultSha.removeAttribute('aria-label');
    }
    setHidden(ui.flashResult, false);
  }

  /* ======================================================================
     HTTP e comandos
     ====================================================================== */

  async function apiRequest(method, url, body) {
    let response;
    try {
      const options = {
        method,
        cache: 'no-store',
        headers: { Accept: 'application/json' },
      };
      if (body !== undefined) {
        options.headers['Content-Type'] = 'application/json';
        options.body = JSON.stringify(body);
      }
      response = await fetch(url, options);
    } catch (cause) {
      const error = new Error('Não foi possível conectar ao servidor local. Verifique se o DS4 Studio está em execução.');
      error.cause = cause;
      error.isNetworkError = true;
      throw error;
    }

    let data = null;
    try {
      data = await response.json();
    } catch (cause) {
      data = null;
    }

    if (!response.ok) {
      const message = (data && (data.error || data.message)) || `O servidor respondeu com erro ${response.status}.`;
      const error = new Error(String(message));
      error.status = response.status;
      error.payload = data;
      throw error;
    }
    if (!data || typeof data !== 'object') {
      throw new Error('O servidor enviou uma resposta inválida.');
    }
    return data;
  }

  async function postCommand(name, payload) {
    const body = payload === undefined ? { name } : { name, payload };
    const data = await apiRequest('POST', '/api/command', body);
    if (!data || data.ok !== true) {
      const message = (data && (data.error || data.message)) || 'O controle não executou o comando.';
      const error = new Error(String(message));
      error.payload = data;
      throw error;
    }
    return data;
  }

  function renderConnection() {
    if (!ui.app) return;
    ui.app.dataset.link = state.link;
    let pillState = 'connecting';
    let pillText = 'Conectando...';
    if (state.link === 'online') {
      const connected = isConnected();
      pillState = connected ? 'connected' : 'disconnected';
      pillText = connected ? 'Controle conectado' : 'Controle desconectado';
    } else if (state.link === 'reconnecting') {
      pillState = 'reconnecting';
      pillText = 'Reconectando...';
    }
    setAttr(ui.connectionPill, 'data-state', pillState);
    setText(ui.connectionLabel, pillText);

    const bannerVisible = state.link === 'reconnecting';
    setHidden(ui.offlineBanner, !bannerVisible);
    if (bannerVisible) {
      setText($('offline-banner-text'), 'Conexão com o servidor local perdida. Reconectando...');
    }
  }

  function setSpec(node, value) {
    if (!node) return;
    const text = displayText(value);
    setText(node, text);
    setAttr(node, 'data-empty', text === '—' ? 'true' : 'false');
    node.title = text;
  }

  function renderDevice() {
    const online = linkOnline();
    const device = online ? getDevice() : null;
    const connected = !!(device && device.connected);
    const info = device && device.info && typeof device.info === 'object' ? device.info : {};
    const deckState = !online ? 'offline' : connected ? 'connected' : 'disconnected';
    setAttr(ui.deviceDeck, 'data-state', deckState);
    setAttr(ui.deviceStateLabel, 'data-state', deckState);
    setText(ui.deviceStateLabel, !online ? 'Sem conexão' : connected ? 'Conectado' : 'Desconectado');

    let message;
    if (!online) {
      message = state.link === 'connecting'
        ? 'Conectando ao servidor local...'
        : 'Sem conexão com o servidor local. Reconectando...';
    } else if (connected) {
      const model = device && device.model ? String(device.model) : 'DualShock 4';
      message = `${model} detectado e pronto para calibração.`;
    } else if (device && device.error) {
      message = `Controle indisponível: ${device.error}`;
    } else {
      message = 'Nenhum controle detectado. Conecte um DualShock 4 via USB.';
    }
    setText(ui.deviceMessage, message);

    if (!online || !connected || !device) {
      for (const node of Object.values(ui.specs)) setSpec(node, null);
      ui.specs.vidpid.textContent = '—';
      return;
    }

    setSpec(ui.specs.model, device.model || info.board_model);
    const vendor = formatHex4(device.vendor_id);
    const product = formatHex4(device.product_id);
    setSpec(ui.specs.vidpid, vendor && product ? `${vendor}:${product}` : null);
    setSpec(ui.specs.hw, info.hw_version);
    setSpec(ui.specs.sw, info.sw_version);
    setSpec(ui.specs.board, info.board_model);

    const deviceType = info.device_type ? String(info.device_type).toLowerCase() : '';
    const origin = deviceType === 'original' ? 'Original' : deviceType === 'clone' ? 'Clone' : 'Não identificado';
    setSpec(ui.specs.origin, origin);
    setSpec(ui.specs.nvs, device.nvs && device.nvs.label ? device.nvs.label : 'Desconhecido');
  }

  /* ======================================================================
     Cálculo de preview e desenho dos gráficos
     ====================================================================== */

  function computeLocalPreview(side, stick) {
    const cfg = state.config[side];
    let raw = stick && stick.raw && typeof stick.raw === 'object' ? stick.raw : null;
    if (!raw || toFiniteNumber(raw.x) === null || toFiniteNumber(raw.y) === null) {
      const input = getInput();
      raw = input && input.raw && input.raw[side] ? input.raw[side] : null;
    }
    if (!raw) return null;
    const rawX = toFiniteNumber(raw.x);
    const rawY = toFiniteNumber(raw.y);
    if (rawX === null || rawY === null) return null;

    const dx = rawX - cfg.center_x;
    const denominatorX = dx >= 0 ? cfg.max_x - cfg.center_x : cfg.center_x - cfg.min_x;
    let calibratedX = denominatorX > 0 ? dx / denominatorX : 0;
    const dy = cfg.center_y - rawY;
    const denominatorY = dy >= 0 ? cfg.center_y - cfg.min_y : cfg.max_y - cfg.center_y;
    let calibratedY = denominatorY > 0 ? dy / denominatorY : 0;

    const unclampedMagnitude = Math.hypot(calibratedX, calibratedY);
    if (unclampedMagnitude > 1) {
      calibratedX /= unclampedMagnitude;
      calibratedY /= unclampedMagnitude;
    }
    const calibratedMagnitude = Math.hypot(calibratedX, calibratedY);
    const deadzone = cfg.deadzone / 100;
    const insideDeadzone = calibratedMagnitude <= deadzone;

    let outX = 0;
    let outY = 0;
    let outMagnitude = 0;
    if (!insideDeadzone && calibratedMagnitude > 0) {
      const scaled = (calibratedMagnitude - deadzone) / (1 - deadzone);
      const factor = Math.pow(Math.max(0, scaled), cfg.curve);
      outX = (calibratedX / calibratedMagnitude) * factor;
      outY = (calibratedY / calibratedMagnitude) * factor;
      outMagnitude = factor;
    }

    return {
      raw: { x: rawX, y: rawY },
      calibrated: { x: calibratedX, y: calibratedY, magnitude: calibratedMagnitude },
      processed: { x: outX, y: outY, magnitude: outMagnitude },
      inside_deadzone: insideDeadzone,
    };
  }

  function readServerPreview(side, stick) {
    if (!stick || !stick.raw || !stick.calibrated || !stick.processed) return null;
    const rawX = toFiniteNumber(stick.raw.x);
    const rawY = toFiniteNumber(stick.raw.y);
    const calX = toFiniteNumber(stick.calibrated.x);
    const calY = toFiniteNumber(stick.calibrated.y);
    const outX = toFiniteNumber(stick.processed.x);
    const outY = toFiniteNumber(stick.processed.y);
    if (rawX === null || rawY === null || calX === null || calY === null || outX === null || outY === null) return null;
    const calMagnitude = numberOr(stick.calibrated.magnitude, Math.hypot(calX, calY));
    const outMagnitude = numberOr(stick.processed.magnitude, Math.hypot(outX, outY));
    const deadzone = state.config[side].deadzone / 100;
    const inside = typeof stick.inside_deadzone === 'boolean' ? stick.inside_deadzone : calMagnitude <= deadzone;
    return {
      raw: { x: rawX, y: rawY },
      calibrated: { x: calX, y: calY, magnitude: calMagnitude },
      processed: { x: outX, y: outY, magnitude: outMagnitude },
      inside_deadzone: inside,
    };
  }

  function previewIsLocal() {
    return (
      state.save.inFlight ||
      state.save.revision !== state.save.persistedRevision ||
      performance.now() < state.save.holdLocalUntil
    );
  }

  function buildPreview(side) {
    const stick = getWsStick(side);
    if (!stick) return null;
    const local = computeLocalPreview(side, stick);
    if (!local) return null;
    if (!previewIsLocal()) {
      const server = readServerPreview(side, stick);
      if (server) return server;
    }
    return local;
  }

  function getGeometry(width, height) {
    const cx = width / 2;
    const cy = height / 2;
    const radius = Math.min(width, height) * 0.385;
    return { cx, cy, radius };
  }

  function drawGaugeBase(ctx, width, height, deadzonePercent) {
    const { cx, cy, radius } = getGeometry(width, height);
    const deadzone = clampNumber(deadzonePercent, 0, 100);

    ctx.save();
    ctx.beginPath();
    ctx.arc(cx, cy, radius, 0, TAU);
    ctx.clip();

    for (let index = -3; index <= 3; index += 1) {
      const offset = (index * radius) / 4;
      ctx.lineWidth = 1;
      ctx.strokeStyle = index === 0 ? 'rgba(163, 192, 227, 0.17)' : 'rgba(163, 192, 227, 0.06)';
      ctx.beginPath();
      ctx.moveTo(cx + offset, cy - radius);
      ctx.lineTo(cx + offset, cy + radius);
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(cx - radius, cy + offset);
      ctx.lineTo(cx + radius, cy + offset);
      ctx.stroke();
    }

    for (const magnitude of [0.25, 0.5, 0.75]) {
      ctx.beginPath();
      ctx.arc(cx, cy, radius * magnitude, 0, TAU);
      ctx.lineWidth = 1;
      ctx.strokeStyle = magnitude === 0.5 ? 'rgba(163, 192, 227, 0.125)' : 'rgba(163, 192, 227, 0.075)';
      ctx.stroke();
    }

    ctx.beginPath();
    ctx.arc(cx, cy, radius, 0, TAU);
    ctx.lineWidth = Math.max(1.15, radius * 0.012);
    ctx.strokeStyle = 'rgba(188, 214, 246, 0.46)';
    ctx.stroke();

    if (deadzone > 0.0001) {
      const deadzoneRadius = radius * (deadzone / 100);
      const fill = ctx.createRadialGradient(cx, cy, 0, cx, cy, deadzoneRadius);
      fill.addColorStop(0, 'rgba(255, 180, 94, 0.11)');
      fill.addColorStop(0.78, 'rgba(255, 180, 94, 0.045)');
      fill.addColorStop(1, 'rgba(255, 180, 94, 0.02)');
      ctx.beginPath();
      ctx.arc(cx, cy, deadzoneRadius, 0, TAU);
      ctx.fillStyle = fill;
      ctx.fill();

      ctx.save();
      ctx.beginPath();
      ctx.arc(cx, cy, deadzoneRadius, 0, TAU);
      ctx.lineWidth = Math.max(1.4, radius * 0.013);
      ctx.strokeStyle = 'rgba(255, 180, 94, 0.88)';
      ctx.setLineDash([Math.max(3.5, radius * 0.042), Math.max(3, radius * 0.035)]);
      ctx.stroke();
      ctx.restore();
    }

    ctx.restore();

    ctx.save();
    ctx.translate(cx, cy);
    for (let degree = 0; degree < 360; degree += 15) {
      const major = degree % 90 === 0;
      const medium = degree % 45 === 0;
      const angle = (degree * Math.PI) / 180;
      const inner = radius + (major ? 4.5 : 3.5);
      const outer = radius + (major ? 10 : medium ? 7 : 5);
      ctx.beginPath();
      ctx.moveTo(Math.cos(angle) * inner, Math.sin(angle) * inner);
      ctx.lineTo(Math.cos(angle) * outer, Math.sin(angle) * outer);
      ctx.lineWidth = major ? 1.2 : 1;
      ctx.strokeStyle = major ? 'rgba(197, 219, 246, 0.46)' : 'rgba(162, 188, 222, 0.22)';
      ctx.stroke();
    }
    ctx.restore();

    ctx.save();
    ctx.font = '600 8.5px "Cascadia Mono", "Cascadia Code", Consolas, monospace';
    ctx.fillStyle = 'rgba(190, 212, 240, 0.44)';
    ctx.textAlign = 'left';
    ctx.textBaseline = 'middle';
    ctx.fillText('+X', cx + radius + 11, cy + 0.5);
    ctx.textAlign = 'center';
    ctx.textBaseline = 'bottom';
    ctx.fillText('+Y', cx + 0.5, cy - radius - 11);
    ctx.restore();
  }

  function ensureStaticLayer(side) {
    const size = state.canvasSizes[side];
    if (!size || size.w < 10 || size.h < 10 || size.dpr <= 0) return null;
    const deadzone = state.config[side].deadzone;
    const key = `${size.w}x${size.h}@${size.dpr}|${Math.round(deadzone * 100) / 100}`;
    const cached = state.layers[side];
    if (cached && cached.key === key && cached.canvas) return cached.canvas;

    const layer = document.createElement('canvas');
    layer.width = Math.round(size.w * size.dpr);
    layer.height = Math.round(size.h * size.dpr);
    const layerContext = layer.getContext('2d');
    if (!layerContext) return null;
    layerContext.setTransform(size.dpr, 0, 0, size.dpr, 0, 0);
    drawGaugeBase(layerContext, size.w, size.h, deadzone);
    state.layers[side] = { key, canvas: layer };
    return layer;
  }

  function drawGauge(side, preview) {
    const canvas = ui.gauges[side];
    const size = state.canvasSizes[side];
    if (!canvas || !size || size.w < 10 || size.h < 10) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    const layer = ensureStaticLayer(side);
    if (!layer) return;
    ctx.drawImage(layer, 0, 0);
    ctx.setTransform(size.dpr, 0, 0, size.dpr, 0, 0);

    if (!preview) return;
    const { cx, cy, radius } = getGeometry(size.w, size.h);
    const raw = preview.raw;
    const calibrated = preview.calibrated;
    const processed = preview.processed;
    if (!raw || !calibrated || !processed) return;

    const outputX = cx + clampNumber(processed.x, -1.2, 1.2) * radius;
    const outputY = cy - clampNumber(processed.y, -1.2, 1.2) * radius;

    // Linha do centro até a saída final.
    ctx.save();
    ctx.beginPath();
    ctx.moveTo(cx, cy);
    ctx.lineTo(outputX, outputY);
    ctx.lineWidth = 1.4;
    ctx.lineCap = 'round';
    ctx.strokeStyle = 'rgba(117, 240, 174, 0.55)';
    ctx.stroke();
    ctx.restore();

    // Ponto bruto (normalizado por (raw - 128) / 127, com Y invertido).
    const rawX = toFiniteNumber(raw.x);
    const rawY = toFiniteNumber(raw.y);
    if (rawX !== null && rawY !== null) {
      const normalX = (rawX - 128) / 127;
      const normalY = (rawY - 128) / 127;
      const pointX = cx + normalX * radius;
      const pointY = cy - normalY * radius;

      ctx.beginPath();
      ctx.arc(pointX, pointY, Math.max(6.5, radius * 0.06), 0, TAU);
      ctx.fillStyle = 'rgba(255, 180, 94, 0.10)';
      ctx.fill();

      ctx.beginPath();
      ctx.arc(pointX, pointY, Math.max(3.2, radius * 0.031), 0, TAU);
      ctx.fillStyle = '#ffb45e';
      ctx.fill();
      ctx.lineWidth = 1.3;
      ctx.strokeStyle = 'rgba(7, 14, 25, 0.92)';
      ctx.stroke();
    }

    // Ponto calibrado (ciano, só contorno).
    const calX = toFiniteNumber(calibrated.x);
    const calY = toFiniteNumber(calibrated.y);
    if (calX !== null && calY !== null) {
      const pointX = cx + clampNumber(calX, -1.2, 1.2) * radius;
      const pointY = cy - clampNumber(calY, -1.2, 1.2) * radius;

      ctx.beginPath();
      ctx.arc(pointX, pointY, Math.max(8, radius * 0.074), 0, TAU);
      ctx.fillStyle = 'rgba(97, 215, 242, 0.12)';
      ctx.fill();

      ctx.beginPath();
      ctx.arc(pointX, pointY, Math.max(4.4, radius * 0.041), 0, TAU);
      ctx.fillStyle = 'rgba(8, 22, 36, 0.92)';
      ctx.fill();
      ctx.lineWidth = 2;
      ctx.strokeStyle = '#61d7f2';
      ctx.stroke();
    }

    // Saída final (verde brilhante).
    const outX = toFiniteNumber(processed.x);
    const outY = toFiniteNumber(processed.y);
    if (outX !== null && outY !== null) {
      const glowRadius = Math.max(16, radius * 0.145);
      const glow = ctx.createRadialGradient(outputX, outputY, 0, outputX, outputY, glowRadius);
      glow.addColorStop(0, 'rgba(117, 240, 174, 0.58)');
      glow.addColorStop(0.42, 'rgba(117, 240, 174, 0.22)');
      glow.addColorStop(1, 'rgba(117, 240, 174, 0)');
      ctx.beginPath();
      ctx.arc(outputX, outputY, glowRadius, 0, TAU);
      ctx.fillStyle = glow;
      ctx.fill();

      ctx.beginPath();
      ctx.arc(outputX, outputY, Math.max(3.8, radius * 0.039), 0, TAU);
      ctx.fillStyle = '#c3ffde';
      ctx.fill();
      ctx.lineWidth = 1.2;
      ctx.strokeStyle = 'rgba(7, 48, 32, 0.88)';
      ctx.stroke();
    }
  }

  function sizeCanvas(side) {
    const canvas = ui.gauges[side];
    if (!canvas) return;
    const rect = canvas.getBoundingClientRect();
    const width = Math.round(rect.width);
    const height = Math.round(rect.height);
    if (width < 10 || height < 10) return;
    const dpr = Math.min(Math.max(window.devicePixelRatio || 1, 1), 3);
    const pixelWidth = Math.max(1, Math.round(width * dpr));
    const pixelHeight = Math.max(1, Math.round(height * dpr));
    const previous = state.canvasSizes[side];
    if (canvas.width !== pixelWidth) canvas.width = pixelWidth;
    if (canvas.height !== pixelHeight) canvas.height = pixelHeight;
    const sameSize = previous && previous.w === width && previous.h === height && previous.dpr === dpr;
    state.canvasSizes[side] = { w: width, h: height, dpr };
    if (!sameSize) state.layers[side] = { key: '', canvas: null };
    drawGauge(side, state.preview[side]);
  }

  function setupCanvas(side) {
    const canvas = ui.gauges[side];
    if (!canvas) return;
    if ('ResizeObserver' in window) {
      const observer = new ResizeObserver(() => sizeCanvas(side));
      observer.observe(canvas);
    }
    sizeCanvas(side);
  }

  function setZoneBadge(side, badgeState, text) {
    const badge = ui.zoneBadges[side];
    const label = ui.zoneTexts[side];
    setAttr(badge, 'data-state', badgeState);
    setText(label, text);
  }

  function renderChannel(side, preview) {
    const refs = ui.readouts[side];
    if (!preview) {
      setText(refs.rawX, '—');
      setText(refs.rawY, '—');
      setText(refs.calX, '—');
      setText(refs.calY, '—');
      setText(refs.outX, '—');
      setText(refs.outY, '—');
      setText(refs.outMag, '—');
      const idleText = linkOnline() ? 'Aguardando sinal' : 'Sem conexão';
      setZoneBadge(side, 'idle', idleText);
      return;
    }
    setText(refs.rawX, formatRaw(preview.raw.x));
    setText(refs.rawY, formatRaw(preview.raw.y));
    setText(refs.calX, formatSigned(preview.calibrated.x));
    setText(refs.calY, formatSigned(preview.calibrated.y));
    setText(refs.outX, formatSigned(preview.processed.x));
    setText(refs.outY, formatSigned(preview.processed.y));
    setText(refs.outMag, formatMagnitude(preview.processed.magnitude));
    if (preview.inside_deadzone) {
      setZoneBadge(side, 'inside', 'Na zona morta');
    } else {
      setZoneBadge(side, 'active', 'Fora da zona morta');
    }
  }

  function renderTriggers(triggers) {
    const hasData = triggers && typeof triggers === 'object';
    for (const key of ['l2', 'r2']) {
      const refs = ui.triggers[key];
      if (!refs || !refs.fill) continue;
      const rawValue = hasData ? toFiniteNumber(triggers[key]) : null;
      const value = rawValue === null ? 0 : clampNumber(rawValue, 0, 255);
      const active = hasData && value > 0.5;
      refs.fill.style.transform = `scaleX(${(value / 255).toFixed(4)})`;
      setText(refs.value, hasData ? String(Math.round(value)) : '—');
      toggleClass(refs.row, 'is-active', active);
      setAttr(refs.meter, 'aria-valuenow', String(Math.round(value)));
      setAttr(refs.meter, 'aria-valuetext', hasData ? `${Math.round(value)} de 255` : 'Sem sinal');
    }
  }

  function renderButtons(input) {
    const buttons = input && input.buttons && typeof input.buttons === 'object' ? input.buttons : null;
    const dpad = input && typeof input.dpad === 'string' ? input.dpad : null;
    const connectionText = !linkOnline()
      ? 'Sem conexão'
      : isConnected()
        ? 'Aguardando sinal'
        : 'Aguardando controle';
    const summary = !input
      ? connectionText
      : buttons || dpad
        ? [
            ...(dpad && DPAD_NAMES[dpad] ? [DPAD_NAMES[dpad]] : []),
            ...BUTTON_ORDER.filter((key) => buttons && buttons[key]).map((key) => BUTTON_NAMES[key]),
          ].join(' · ') || 'Nenhum botão pressionado'
        : 'Nenhum botão pressionado';

    if (summary !== state.renderedButtonsSummary) {
      state.renderedButtonsSummary = summary;
      setText(ui.buttonsSummary, summary);
      setAttr(ui.buttonsSummary, 'data-active', summary !== 'Nenhum botão pressionado' && !!input ? 'true' : 'false');
    }

    for (const element of ui.keyEls) {
      const buttonKey = element.dataset.button;
      const direction = element.dataset.dpad;
      let active = false;
      if (buttonKey) active = !!(buttons && buttons[buttonKey]);
      else if (direction) active = !!dpad && DPAD_ACTIVE[direction].includes(dpad);
      toggleClass(element, 'is-active', active);
    }
  }

  function observedSpan(observed, axis) {
    if (!observed || typeof observed !== 'object') return null;
    const direct = observed.span && toFiniteNumber(observed.span[axis]);
    if (direct !== null) return direct;
    const minimum = observed.min && toFiniteNumber(observed.min[axis]);
    const maximum = observed.max && toFiniteNumber(observed.max[axis]);
    if (minimum !== null && maximum !== null) return maximum - minimum;
    return null;
  }

  function renderObserved() {
    const stick = getWsStick(state.activeStick);
    const observed = stick && stick.observed && typeof stick.observed === 'object' ? stick.observed : null;
    const spanX = observedSpan(observed, 'x');
    const spanY = observedSpan(observed, 'y');
    setText(ui.observedX, formatSpan(spanX));
    setText(ui.observedY, formatSpan(spanY));
  }

  function setSaveState(mode) {
    const saving = mode === 'saving';
    setAttr(ui.saveStatus, 'data-state', saving ? 'saving' : 'saved');
    setText(ui.saveStatusText, saving ? 'Salvando…' : 'Salvo');
  }

  function renderCalibrationState() {
    const online = linkOnline();
    const device = getDevice();
    const connected = !!(device && device.connected);
    const original = !!(connected && device.info && device.info.device_type === 'original');
    const calibration = getCalibration();
    const samples = centerSamplesCount();

    let accessState = 'idle';
    let accessText = 'Sem conexão';
    if (online && !connected) accessText = 'Aguardando controle';
    else if (online && connected && original) {
      accessState = 'ready';
      accessText = 'Calibração de fábrica disponível';
    } else if (online && connected) {
      accessState = 'blocked';
      accessText = 'Requer controle original';
    }
    setAttr(ui.calAccessBadge, 'data-state', accessState);
    setText(ui.calAccessText, accessText);

    let centerState = 'idle';
    let centerText = 'Sem conexão';
    if (online && !connected) centerText = 'Aguardando controle';
    else if (online && connected && !original) centerText = 'Requer controle original';
    else if (online && connected && original) {
      if (calibration.center_active) {
        centerState = 'active';
        centerText = 'Coleta ativa';
      } else {
        centerText = 'Sem coleta ativa';
      }
    }
    setAttr(ui.centerStatus, 'data-state', centerState);
    setText(ui.centerStatus, centerText);

    let rangeState = 'idle';
    let rangeText = 'Sem conexão';
    if (online && !connected) rangeText = 'Aguardando controle';
    else if (online && connected && !original) rangeText = 'Requer controle original';
    else if (online && connected && original) {
      if (calibration.range_active) {
        if (calibration.range_ready) {
          rangeState = 'ready';
          rangeText = 'Pronta para gravar';
        } else {
          rangeState = 'active';
          rangeText = 'Coleta em andamento';
        }
      } else {
        rangeText = 'Sem coleta ativa';
      }
    }
    setAttr(ui.rangeStatus, 'data-state', rangeState);
    setText(ui.rangeStatus, rangeText);

    setText(ui.centerSamples, String(samples));
    setText(ui.centerSamplesUnit, samples === 1 ? 'amostra' : 'amostras');

    const elapsed = toFiniteNumber(calibration.range_elapsed);
    setText(ui.rangeElapsed, online && connected && elapsed !== null ? `${Math.max(0, elapsed).toFixed(1)} s` : '—');

    const rangeActive = online && connected && original && !!calibration.range_active;
    let motionState = 'idle';
    let motionText = online && connected ? 'Aguardando' : '—';
    let readyState = 'idle';
    let readyText = online && connected ? 'Aguardando' : '—';
    if (rangeActive) {
      if (calibration.range_motion_ok) {
        motionState = 'ok';
        motionText = 'Adequado';
      } else {
        motionState = 'wait';
        motionText = 'Insuficiente';
      }
      if (calibration.range_ready) {
        readyState = 'ok';
        readyText = 'Pronta';
      } else {
        readyState = 'wait';
        readyText = 'Pendente';
      }
    }
    setAttr(ui.rangeMotion, 'data-state', motionState);
    setText(ui.rangeMotionText, motionText);
    setAttr(ui.rangeReady, 'data-state', readyState);
    setText(ui.rangeReadyText, readyText);

    renderNvs(online ? device : null, online, connected);
  }

  function renderNvs(device, online, connected) {
    if (!online) {
      setAttr(ui.nvsReadout, 'data-mode', 'unknown');
      setText(ui.nvsLabel, '—');
      setText(ui.nvsDetail, 'Sem conexão com o servidor');
      return;
    }
    if (!connected || !device) {
      setAttr(ui.nvsReadout, 'data-mode', 'unknown');
      setText(ui.nvsLabel, '—');
      setText(ui.nvsDetail, 'Nenhum controle conectado');
      return;
    }
    const nvs = device.nvs && typeof device.nvs === 'object' ? device.nvs : {};
    const mode = nvs.mode === 'permanent' || nvs.mode === 'temporary' ? nvs.mode : 'unknown';
    const fallbackLabel = mode === 'permanent' ? 'Permanente' : mode === 'temporary' ? 'Temporário' : 'Desconhecido';
    const label = nvs.label ? String(nvs.label) : fallbackLabel;
    const modeText = mode === 'permanent' ? 'permanente' : mode === 'temporary' ? 'temporário' : 'desconhecido';
    const code = nvs.code;
    let detail = `Modo: ${modeText}`;
    if (code !== null && code !== undefined && code !== '') detail += ` · código ${code}`;
    setAttr(ui.nvsReadout, 'data-mode', mode);
    setText(ui.nvsLabel, label);
    setText(ui.nvsDetail, detail);
  }

  function renderVirtual() {
    if (!ui.virtualSwitch) return;
    const online = linkOnline();
    const busy = state.busy === 'virtual';
    const virtual = getVirtual();
    const enabled = !!(online && virtual.enabled);
    const available = virtual.available === true && capability('virtual_pad', true);
    const hasState = linkOnline() && state.wsState && state.wsState.virtual && typeof state.wsState.virtual === 'object';

    toggleClass(ui.virtualCard, 'is-on', enabled);

    let stateText = enabled ? 'Ligado' : 'Desligado';
    if (busy) {
      stateText = state.virtualTarget ? 'Ativando…' : 'Desativando…';
    }
    setText(ui.virtualState, stateText);
    setAttr(ui.virtualSwitch, 'aria-checked', enabled ? 'true' : 'false');
    if (busy) setAttr(ui.virtualSwitch, 'aria-busy', 'true');
    else removeAttr(ui.virtualSwitch, 'aria-busy');

    const canToggle = online && state.configLoaded && !state.busy && (enabled || available);
    setDisabled(ui.virtualSwitch, !canToggle);

    let errorText = '';
    if (hasState && virtual.error) {
      errorText = String(virtual.error);
    } else if (hasState && online && !enabled && virtual.available === false) {
      errorText = 'ViGEmBus não está disponível neste computador. Instale o driver ViGEmBus para usar o controle virtual.';
    }
    setHidden(ui.virtualError, !errorText);
    setText(ui.virtualErrorText, errorText);
    setAttr(ui.virtualSwitch, 'aria-describedby', errorText ? 'virtual-desc virtual-error' : 'virtual-desc');
  }

  function renderDependencies() {
    if (!ui.dependenciesPanel) return;
    const online = linkOnline();
    const ws = online && state.wsState && typeof state.wsState === 'object' ? state.wsState : null;
    const deps = getDependencies();
    const caps = getCapabilities();
    const installer = ws && ws.installer && typeof ws.installer === 'object' ? ws.installer : {};
    const busy = state.busy !== null;

    for (const key of ['hidapi', 'vgamepad', 'vigem']) {
      const refs = ui.depItems[key];
      if (!refs || !refs.row) continue;
      const item = deps && deps[key] && typeof deps[key] === 'object' ? deps[key] : null;
      let visual = 'checking';
      if (online && item) {
        if (item.ok === true) visual = 'ok';
        else if (key === 'vigem' && item.installed === true) visual = 'warn';
        else visual = 'missing';
      }
      refs.row.setAttribute('data-state', visual);
      setText(
        refs.status,
        item
          ? String(item.status || (visual === 'ok' ? 'OK' : visual === 'warn' ? 'Instalado, parado' : 'Ausente'))
          : (online ? 'Verificando…' : 'Sem conexão'),
      );
      if (item) {
        if (item.detail) setText(refs.detail, String(item.detail));
        const hint = item.hint ? String(item.hint) : '';
        setHidden(refs.hint, !hint);
        setText(refs.hint, hint);
      } else {
        setHidden(refs.hint, true);
        setText(refs.hint, '');
      }
    }

    const hidItem = deps && deps.hidapi ? deps.hidapi : null;
    const vgpItem = deps && deps.vgamepad ? deps.vgamepad : null;
    const vigemItem = deps && deps.vigem ? deps.vigem : null;
    const installerBusy = busy || installer.busy === true;
    const showInstall = !!(
      online && vigemItem && vigemItem.can_install && !vigemItem.running
      && vgpItem && vgpItem.ok && installer.available !== false
    );
    const installLabel = vigemItem && vigemItem.installed ? 'Reparar ViGEmBus' : 'Instalar ViGEmBus';

    setHidden(ui.installVigemBtn, !showInstall);
    if (ui.installVigemBtn) {
      ui.installVigemBtn.disabled = installerBusy;
      ui.installVigemBtn.classList.toggle('is-busy', state.busy === 'install_dependency');
      if (state.busy === 'install_dependency') setAttr(ui.installVigemBtn, 'aria-busy', 'true');
      else removeAttr(ui.installVigemBtn, 'aria-busy');
    }
    setText(ui.installVigemLabel, installLabel);

    const showVirtualInstall = showInstall && !!(hidItem && hidItem.ok);
    setHidden(ui.virtualInstallBtn, !showVirtualInstall);
    if (ui.virtualInstallBtn) {
      ui.virtualInstallBtn.disabled = installerBusy;
      ui.virtualInstallBtn.classList.toggle('is-busy', state.busy === 'install_dependency');
    }
    setText(ui.virtualInstallLabel, installLabel);

    const alert = ws && ws.dependencies_alert ? String(ws.dependencies_alert).trim() : '';
    setHidden(ui.depsAlert, !alert);
    setText(ui.depsAlertText, alert);

    let note = '';
    let tone = 'info';
    if (installer.error) {
      note = String(installer.error);
      tone = 'error';
    } else if (installer.message && !(caps && caps.virtual_pad === true)) {
      note = String(installer.message);
    }
    setHidden(ui.depsNote, !note);
    setText(ui.depsNote, note);
    if (note) setAttr(ui.depsNote, 'data-tone', tone);

    if (!deps || !caps) ui.dependenciesPanel.setAttribute('data-state', 'checking');
    else if (caps.live_feedback === false) ui.dependenciesPanel.setAttribute('data-state', 'blocked');
    else if (alert || caps.virtual_pad === false) ui.dependenciesPanel.setAttribute('data-state', 'attention');
    else ui.dependenciesPanel.setAttribute('data-state', 'ok');

    const liveMessage = hidItem
      ? [hidItem.detail, hidItem.hint].filter(Boolean).join(' ')
      : 'HIDAPI ausente: o feedback ao vivo, os ajustes e a calibração ficam bloqueados até a dependência ser instalada.';
    const liveBlocked = !!(online && caps && caps.live_feedback === false);
    setHidden(ui.blockLiveFeedback, !liveBlocked);
    setText(ui.blockLiveFeedbackText, liveMessage);
    setHidden(ui.blockSettings, !liveBlocked);
    setText(ui.blockSettingsText, liveMessage);
    const firmwareBlocked = !!(online && caps && caps.firmware_calibration === false);
    setHidden(ui.blockFirmware, !firmwareBlocked);
    setText(ui.blockFirmwareText, liveMessage);

    if (ui.recheckDepsBtn) {
      ui.recheckDepsBtn.disabled = !online || busy || state.configLoaded === false;
      ui.recheckDepsBtn.classList.toggle('is-busy', state.busy === 'recheck_dependencies');
    }
  }

  /* ======================================================================
     Interatividade / estados desabilitados
     ====================================================================== */

  function setBusyButton(button, busy) {
    if (!button) return;
    toggleClass(button, 'is-busy', busy);
    if (busy) setAttr(button, 'aria-busy', 'true');
    else removeAttr(button, 'aria-busy');
  }

  function refreshInteractivity() {
    const online = linkOnline() && state.configLoaded && capability('live_feedback', true);
    const busy = state.busy !== null;
    const connected = online && isConnected();
    const original = online && isOriginal();
    const calibration = online ? getCalibration() : {};
    const samples = centerSamplesCount();
    const editLocked = !online || busy;

    for (const input of ui.configInputs) setDisabled(input, editLocked);
    setDisabled(ui.tabs.left, !online || busy);
    setDisabled(ui.tabs.right, !online || busy);
    setDisabled(ui.resetStickBtn, editLocked);
    setDisabled(ui.useObservedBtn, editLocked);
    setDisabled(ui.captureCenterBtn, editLocked || !connected || !getWsStick(state.activeStick));
    setDisabled(ui.resetAllBtn, !online || busy);
    setDisabled(ui.resetStatsBtn, !online || busy || !connected);
    setDisabled(ui.queryNvsBtn, !online || busy || !connected);
    setDisabled(ui.backupFlashBtn, !online || busy || !connected);
    setDisabled(ui.savePermanentBtn, !online || busy || !connected || !calibration.modified);
    setDisabled(ui.resetDeviceBtn, !online || busy || !connected);

    setDisabled(
      ui.actionButtons.center_begin,
      !online || busy || !connected || !original || !!calibration.center_active || !!calibration.range_active,
    );
    setDisabled(
      ui.actionButtons.center_sample,
      !online || busy || !connected || !original || !calibration.center_active,
    );
    setDisabled(
      ui.actionButtons.center_store,
      !online || busy || !connected || !original || !calibration.center_active || samples <= 0,
    );
    setDisabled(
      ui.actionButtons.range_begin,
      !online || busy || !connected || !original || !!calibration.range_active || !!calibration.center_active,
    );
    setDisabled(
      ui.actionButtons.range_store,
      !online || busy || !connected || !original || !calibration.range_active,
    );

    for (const [action, button] of Object.entries(ui.actionButtons)) {
      setBusyButton(button, state.busy === action);
    }

    renderVirtual();
  }

  function renderLive() {
    const previews = {
      left: buildPreview('left'),
      right: buildPreview('right'),
    };
    state.preview = previews;

    for (const side of SIDES) {
      renderChannel(side, previews[side]);
    }
    const input = getInput();
    renderTriggers(input ? input.triggers : null);
    renderButtons(input);
    renderObserved();
    renderCalibrationState();
    refreshInteractivity();
    renderDependencies();
    drawGauge('left', previews.left);
    drawGauge('right', previews.right);
  }

  /* ======================================================================
     Controles de configuração
     ====================================================================== */

  function fillPercent(descriptor, value) {
    return clampNumber(((value - descriptor.min) / (descriptor.max - descriptor.min)) * 100, 0, 100);
  }

  function syncRangeFill(descriptor, value) {
    if (!descriptor.rangeId) return;
    const rangeEl = ui.inputs[descriptor.rangeId];
    if (rangeEl) rangeEl.style.setProperty('--fill', `${fillPercent(descriptor, value).toFixed(2)}%`);
  }

  function syncControlsFromConfig(options = {}) {
    const skipFocused = options.skipFocused === true;
    const config = state.config[state.activeStick];
    for (const descriptor of CONFIG_CONTROLS) {
      const value = config[descriptor.key];
      const numberEl = ui.inputs[descriptor.numberId];
      if (numberEl && !(skipFocused && document.activeElement === numberEl)) {
        const text = formatCompact(value, 3);
        if (numberEl.value !== text) numberEl.value = text;
      }
      if (descriptor.rangeId) {
        const rangeEl = ui.inputs[descriptor.rangeId];
        if (rangeEl && !(skipFocused && document.activeElement === rangeEl)) {
          const text = String(value);
          if (rangeEl.value !== text) rangeEl.value = text;
        }
        syncRangeFill(descriptor, value);
      }
    }
  }

  function markConfigDirty() {
    state.save.revision += 1;
    state.save.holdLocalUntil = 0;
    setSaveState('saving');
    renderLive();
    clearTimeout(state.save.timer);
    state.save.timer = window.setTimeout(() => {
      state.save.timer = null;
      flushConfigSave();
    }, SAVE_DEBOUNCE_MS);
  }

  function applyConfigControl(descriptor, value, source) {
    const sideConfig = state.config[state.activeStick];
    let clamped = clampNumber(value, descriptor.min, descriptor.max);
    if (descriptor.key === 'deadzone') clamped = Number((Math.round(clamped / 0.5) * 0.5).toFixed(1));
    else if (descriptor.key === 'curve') clamped = Number((Math.round(clamped / 0.05) * 0.05).toFixed(2));
    if (sideConfig[descriptor.key] === clamped) return;
    sideConfig[descriptor.key] = clamped;
    const rangeEl = descriptor.rangeId ? ui.inputs[descriptor.rangeId] : null;
    if (rangeEl) {
      const rangeValue = String(clamped);
      if (rangeEl.value !== rangeValue) rangeEl.value = rangeValue;
      syncRangeFill(descriptor, clamped);
    }
    const numberEl = ui.inputs[descriptor.numberId];
    if (numberEl && !(source === 'number' && document.activeElement === numberEl)) {
      const text = formatCompact(clamped, 3);
      if (numberEl.value !== text) numberEl.value = text;
    }
    markConfigDirty();
  }

  function onConfigNumberInput(descriptor) {
    const input = ui.inputs[descriptor.numberId];
    if (!input || state.link !== 'online' || state.busy) return;
    const raw = String(input.value).trim();
    if (raw === '') return;
    const parsed = Number(raw.replace(',', '.'));
    if (!Number.isFinite(parsed)) return;
    applyConfigControl(descriptor, parsed, 'number');
  }

  function onConfigRangeInput(descriptor) {
    const rangeEl = ui.inputs[descriptor.rangeId];
    if (!rangeEl || state.link !== 'online' || state.busy) return;
    const parsed = Number(rangeEl.value);
    if (!Number.isFinite(parsed)) return;
    applyConfigControl(descriptor, parsed, 'range');
  }

  function setupConfigControls() {
    for (const descriptor of CONFIG_CONTROLS) {
      const numberEl = ui.inputs[descriptor.numberId];
      if (numberEl) {
        numberEl.addEventListener('input', () => onConfigNumberInput(descriptor));
        numberEl.addEventListener('blur', () => syncControlsFromConfig({ skipFocused: true }));
        numberEl.addEventListener('keydown', (event) => {
          if (event.key === 'Enter') {
            event.preventDefault();
            numberEl.blur();
          }
        });
      }
      if (descriptor.rangeId) {
        const rangeEl = ui.inputs[descriptor.rangeId];
        if (rangeEl) {
          rangeEl.addEventListener('input', () => onConfigRangeInput(descriptor));
        }
      }
      const rangeEl = descriptor.rangeId ? ui.inputs[descriptor.rangeId] : null;
      if (rangeEl) syncRangeFill(descriptor, state.config[state.activeStick][descriptor.key]);
    }
  }

  function syncTabs() {
    for (const side of SIDES) {
      const tab = ui.tabs[side];
      if (!tab) continue;
      const selected = state.activeStick === side;
      setAttr(tab, 'aria-selected', selected ? 'true' : 'false');
      setAttr(tab, 'tabindex', selected ? '0' : '-1');
    }
    setAttr(ui.stickPanel, 'aria-labelledby', state.activeStick === 'left' ? 'tab-left' : 'tab-right');
  }

  function selectStick(side, options = {}) {
    if (!SIDES.includes(side)) return;
    if (state.activeStick === side) {
      if (options.focus) ui.tabs[side].focus();
      return;
    }
    if (state.link !== 'online' || state.busy) return;
    state.activeStick = side;
    syncTabs();
    syncControlsFromConfig();
    if (options.focus) ui.tabs[side].focus();
    renderObserved();
    refreshInteractivity();
  }

  function setupTabs() {
    for (const side of SIDES) {
      const tab = ui.tabs[side];
      if (!tab) continue;
      tab.addEventListener('click', () => {
        if (tab.disabled) return;
        selectStick(side);
      });
      tab.addEventListener('keydown', (event) => {
        if (tab.disabled) return;
        const current = state.activeStick;
        let next = null;
        if (event.key === 'ArrowRight' || event.key === 'ArrowDown' || event.key === 'ArrowLeft' || event.key === 'ArrowUp' || event.key === 'Home' || event.key === 'End') {
          if (event.key === 'Home') next = 'left';
          else if (event.key === 'End') next = 'right';
          else next = current === 'left' ? 'right' : 'left';
        }
        if (!next) return;
        event.preventDefault();
        if (next !== current) selectStick(next, { focus: true });
        else ui.tabs[next].focus();
      });
    }
  }

  /* ======================================================================
     Persistência da configuração
     ====================================================================== */

  async function flushConfigSave() {
    clearTimeout(state.save.timer);
    state.save.timer = null;
    if (state.save.inFlight) {
      state.save.queued = true;
      return state.save.promise;
    }
    if (state.link !== 'online' || !state.configLoaded) return null;
    if (state.save.revision === state.save.persistedRevision) {
      setSaveState('saved');
      return null;
    }

    const revision = state.save.revision;
    const epoch = state.configEpoch;
    const payload = cloneConfig(state.config);
    state.save.inFlight = true;
    state.save.queued = false;
    setSaveState('saving');
    let failed = false;

    const run = (async () => {
      try {
        const data = await apiRequest('PUT', '/api/config', payload);
        if (!data || data.ok !== true || !data.config) {
          throw new Error((data && (data.error || data.message)) || 'O servidor não confirmou o salvamento da configuração.');
        }
        if (epoch !== state.configEpoch) return;
        if (state.save.revision === revision) {
          state.config = normalizeConfig(data.config);
          state.configLoaded = true;
          state.save.persistedRevision = revision;
          state.save.holdLocalUntil = performance.now() + PREVIEW_HOLD_MS;
          syncControlsFromConfig({ skipFocused: true });
          setSaveState('saved');
          renderLive();
        } else {
          state.save.persistedRevision = revision;
          state.save.holdLocalUntil = 0;
          setSaveState('saving');
        }
      } catch (error) {
        if (epoch !== state.configEpoch) return;
        failed = true;
        if (state.link === 'online') {
          showToast(`Não foi possível salvar os ajustes: ${friendlyError(error)}`, 'error');
          await reloadConfigFromServer({ announceError: false });
        }
      } finally {
        state.save.inFlight = false;
        state.save.promise = null;
        const pendingNewer = state.save.revision > state.save.persistedRevision;
        if (state.link === 'online' && state.configLoaded && pendingNewer && !(failed && epoch === state.configEpoch)) {
          if (!state.save.timer) {
            state.save.timer = window.setTimeout(() => {
              state.save.timer = null;
              flushConfigSave();
            }, 0);
          }
          setSaveState('saving');
        } else if (state.save.revision === state.save.persistedRevision || failed || epoch !== state.configEpoch) {
          if (state.link === 'online') setSaveState(state.save.revision === state.save.persistedRevision ? 'saved' : 'saved');
        }
      }
    })();

    state.save.promise = run;
    return run;
  }

  async function saveCurrentConfig() {
    clearTimeout(state.save.timer);
    state.save.timer = null;
    let attempts = 0;
    while (
      state.link === 'online' &&
      state.configLoaded &&
      state.save.revision > state.save.persistedRevision &&
      attempts < 6
    ) {
      clearTimeout(state.save.timer);
      state.save.timer = null;
      const beforeRevision = state.save.revision;
      const beforePersisted = state.save.persistedRevision;
      const promise = state.save.promise || flushConfigSave();
      if (!promise) break;
      await promise;
      attempts += 1;
      if (state.save.revision === beforeRevision && state.save.persistedRevision === beforePersisted) {
        break;
      }
    }
    return state.save.revision === state.save.persistedRevision;
  }

  async function reloadConfigFromServer(options = {}) {
    const announceError = options.announceError !== false;
    try {
      const data = await apiRequest('GET', '/api/config');
      if (!data || data.ok !== true || !data.config) {
        throw new Error((data && (data.error || data.message)) || 'O servidor não retornou a configuração.');
      }
      adoptServerConfig(data.config);
      return true;
    } catch (error) {
      if (announceError && state.link === 'online') {
        showToast(`Não foi possível recarregar a configuração: ${friendlyError(error)}`, 'error');
      }
      return false;
    }
  }

  function adoptServerConfig(rawConfig, options = {}) {
    state.config = normalizeConfig(rawConfig);
    state.configLoaded = true;
    state.configEpoch += 1;
    clearTimeout(state.save.timer);
    state.save.timer = null;
    state.save.revision = 0;
    state.save.persistedRevision = 0;
    state.save.queued = false;
    state.save.holdLocalUntil = options.holdLocalMs ? performance.now() + options.holdLocalMs : 0;
    setSaveState('saved');
    if (linkOnline()) syncControlsFromConfig({ skipFocused: options.skipFocused !== false });
    renderObserved();
    renderLive();
  }

  async function performAction(action, work) {
    if (state.busy) return;
    state.busy = action;
    renderLive();
    try {
      await saveCurrentConfig();
      if (state.link !== 'online') {
        throw new Error('Conexão com o servidor local perdida. Tente novamente.');
      }
      await work();
    } catch (error) {
      showToast(friendlyError(error), 'error');
    } finally {
      if (state.busy === action) state.busy = null;
      if (action === 'virtual') state.virtualTarget = null;
      renderLive();
    }
  }

  /* ======================================================================
     Ações de configuração
     ====================================================================== */

  function resetActiveStick() {
    if (state.busy || !linkOnline() || !state.configLoaded) return;
    const side = state.activeStick;
    const defaults = cloneStick(DEFAULT_STICK);
    const current = state.config[side];
    const alreadyDefault = Object.keys(DEFAULT_STICK).every((key) => current[key] === defaults[key]);
    if (alreadyDefault) {
      showToast(`O analógico ${SIDE_LABEL[side]} já está nos padrões.`, 'info');
      return;
    }
    state.config[side] = defaults;
    state.save.holdLocalUntil = 0;
    syncControlsFromConfig();
    markConfigDirty();
    showToast(`Analógico ${SIDE_LABEL[side]} redefinido para os padrões.`, 'success');
  }

  function resetAllConfig() {
    if (state.busy) return;
    performAction('reset_all', async () => {
      const data = await apiRequest('POST', '/api/config/reset');
      if (!data || data.ok !== true || !data.config) {
        throw new Error((data && (data.error || data.message)) || 'Não foi possível redefinir os ajustes.');
      }
      adoptServerConfig(data.config, { holdLocalMs: PREVIEW_HOLD_MS });
      showToast('Todos os ajustes foram redefinidos para os padrões.', 'success');
    });
  }

  function captureCenter() {
    if (state.busy) return;
    const side = state.activeStick;
    if (!isConnected() || !getWsStick(side)) {
      showToast('Conecte o controle e aguarde o sinal do analógico para usar o centro atual.', 'warning');
      return;
    }
    performAction('capture_center', async () => {
      const data = await postCommand('capture_center', { stick: side });
      if (data.config) {
        adoptServerConfig(data.config, { holdLocalMs: PREVIEW_HOLD_MS });
      } else {
        await reloadConfigFromServer({ announceError: true });
      }
      showToast(data.message || `Centro do analógico ${SIDE_LABEL[side]} atualizado com a média atual.`, 'success');
    });
  }

  function applyObservedRange() {
    if (state.busy || !linkOnline() || !state.configLoaded) return;
    const side = state.activeStick;
    const stick = getWsStick(side);
    const observed = stick && stick.observed && typeof stick.observed === 'object' ? stick.observed : null;
    if (!observed || !observed.min || !observed.max) {
      showToast(`Ainda não há movimento observado do analógico ${SIDE_LABEL[side]}. Mova-o e tente novamente.`, 'warning');
      return;
    }
    const minX = toFiniteNumber(observed.min.x);
    const maxX = toFiniteNumber(observed.max.x);
    const minY = toFiniteNumber(observed.min.y);
    const maxY = toFiniteNumber(observed.max.y);
    const values = [minX, maxX, minY, maxY];
    if (values.some((value) => value === null || value < 0 || value > 255)) {
      showToast('A faixa observada não é válida. Repita o movimento pelos extremos do analógico.', 'warning');
      return;
    }
    const spanX = maxX - minX;
    const spanY = maxY - minY;
    if (spanX < MIN_OBSERVED_SPAN || spanY < MIN_OBSERVED_SPAN) {
      showToast(
        `Curso insuficiente para usar a faixa observada: X ${formatSpan(spanX)} / Y ${formatSpan(spanY)}. Mova o analógico pelos extremos em ambos os eixos (mínimo ${MIN_OBSERVED_SPAN} pontos em cada um).`,
        'warning',
      );
      return;
    }
    if (!(minX < maxX) || !(minY < maxY)) {
      showToast('A faixa observada não é válida. Repita o movimento pelos extremos do analógico.', 'warning');
      return;
    }
    const cfg = state.config[side];
    if (!(minX < cfg.center_x && cfg.center_x < maxX && minY < cfg.center_y && cfg.center_y < maxY)) {
      showToast(
        'O centro atual precisa ficar dentro da faixa observada em X e Y. Ajuste o centro ou mova o analógico novamente.',
        'warning',
      );
      return;
    }
    const same = cfg.min_x === minX && cfg.max_x === maxX && cfg.min_y === minY && cfg.max_y === maxY;
    if (same) {
      showToast(`O analógico ${SIDE_LABEL[side]} já usa essa faixa observada.`, 'info');
      return;
    }
    cfg.min_x = minX;
    cfg.max_x = maxX;
    cfg.min_y = minY;
    cfg.max_y = maxY;
    state.save.holdLocalUntil = 0;
    syncControlsFromConfig();
    markConfigDirty();
    showToast(`Faixa observada aplicada ao analógico ${SIDE_LABEL[side]}.`, 'success');
  }

  /* ======================================================================
     Comandos de hardware e memória
     ====================================================================== */

  function resetStats() {
    performAction('reset_stats', async () => {
      const data = await postCommand('reset_stats');
      showToast(data.message || 'Estatísticas de movimento observado zeradas.', 'success');
    });
  }

  function queryNvs() {
    performAction('query_nvs', async () => {
      const data = await postCommand('query_nvs');
      const nvs = data.nvs || (data.state && data.state.nvs) || (data.device && data.device.nvs) || null;
      if (nvs && state.wsState && state.wsState.device) {
        state.wsState.device.nvs = nvs;
      }
      showToast(data.message || 'Status da memória NVS atualizado.', 'success');
      renderCalibrationState();
    });
  }

  function backupFlash() {
    performAction('backup_flash', async () => {
      const data = await postCommand('backup_flash');
      if (!data.backup) throw new Error('O servidor não retornou os dados do backup da memória.');
      setLastBackup(data.backup, 'Backup lido da memória');
      showToast(data.message || 'Backup da memória criado.', 'success');
      await fetchBackups({ silent: true });
    });
  }

  function runCalibration(action, fallbackMessage) {
    performAction(action, async () => {
      const data = await postCommand('calibration', { action });
      if (action === 'center_sample' && data.samples !== undefined && state.wsState && state.wsState.calibration) {
        const samples = toFiniteNumber(data.samples);
        if (samples !== null) {
          state.wsState.calibration.center_samples = samples;
          renderCalibrationState();
        }
      }
      showToast(data.message || fallbackMessage, 'success');
    });
  }

  async function requestSavePermanent() {
    const ready = () =>
      linkOnline() &&
      !state.busy &&
      !!state.wsState &&
      !!state.wsState.device &&
      !!state.wsState.device.connected &&
      !!(state.wsState.calibration && state.wsState.calibration.modified);
    if (!ready()) return;
    const confirmed = await openConfirm({
      icon: 'save',
      tone: 'save',
      title: 'Salvar permanentemente no controle?',
      description: 'O centro e a faixa atuais serão gravados na memória permanente do DualShock 4.',
      detail: 'Um backup da memória do controle será criado automaticamente antes da gravação. Não desconecte o cabo USB durante o processo.',
      confirmLabel: 'Gravar no controle',
      cancelLabel: 'Cancelar',
    });
    if (!confirmed) return;
    if (!ready()) {
      showToast('O controle não está mais pronto para salvar. Verifique a conexão e tente novamente.', 'warning');
      return;
    }
    performAction('save_permanent', async () => {
      const data = await postCommand('save_permanent');
      if (data.backup) setLastBackup(data.backup, 'Backup automático criado');
      if (data.nvs && state.wsState && state.wsState.device) state.wsState.device.nvs = data.nvs;
      if (state.wsState && state.wsState.calibration) state.wsState.calibration.modified = false;
      showToast(data.message || 'Calibração gravada permanentemente no controle. Backup automático criado.', 'success');
      renderCalibrationState();
      await fetchBackups({ silent: true });
    });
  }

  async function requestResetDevice() {
    if (!linkOnline() || state.busy || !isConnected()) return;
    const confirmed = await openConfirm({
      icon: 'power',
      tone: 'danger',
      title: 'Reiniciar o controle?',
      description: 'As alterações temporárias de calibração serão descartadas e o DualShock 4 será reiniciado.',
      detail: 'A calibração que ainda não foi salva permanentemente será perdida. O controle pode ficar indisponível por alguns instantes — não desconecte o cabo USB.',
      confirmLabel: 'Reiniciar controle',
      cancelLabel: 'Cancelar',
      danger: true,
    });
    if (!confirmed) return;
    if (!linkOnline() || !isConnected()) {
      showToast('O controle não está mais conectado.', 'warning');
      return;
    }
    performAction('reset_device', async () => {
      const data = await postCommand('reset_device');
      showToast(data.message || 'Controle reiniciado. As alterações temporárias foram descartadas.', 'success');
      await reloadConfigFromServer({ announceError: false });
    });
  }

  function recheckDependencies() {
    if (state.busy || !linkOnline()) return;
    performAction('recheck_dependencies', async () => {
      const data = await postCommand('recheck_dependencies');
      const message = String(data.message || '').trim();
      if (message && message !== 'Dependências verificadas.') showToast(message, 'warning');
      else showToast('Dependências verificadas: tudo certo.', 'success');
    });
  }

  async function requestInstallVigem() {
    if (state.busy || !linkOnline()) return;
    const deps = getDependencies();
    const vigem = deps && deps.vigem ? deps.vigem : null;
    if (!vigem || !vigem.can_install) {
      showToast('O instalador do ViGEmBus não está disponível neste pacote.', 'warning');
      return;
    }
    if (vigem.running) {
      showToast('O driver ViGEmBus já está instalado e em execução.', 'info');
      return;
    }
    const repair = vigem.installed === true;
    const confirmed = await openConfirm({
      title: repair ? 'Reparar o driver ViGEmBus?' : 'Instalar o driver ViGEmBus?',
      description: 'O controle virtual Xbox 360 precisa do driver ViGEmBus instalado e em execução. O instalador oficial incluído neste aplicativo será aberto.',
      detail: 'O Windows pedirá permissão de administrador (UAC). Conclua o instalador e aguarde a verificação automática; se necessário, reinicie o computador. Sem o driver, o controle virtual fica bloqueado. HIDAPI e vgamepad já vão incluídos no executável.',
      confirmLabel: repair ? 'Abrir instalador' : 'Instalar ViGEmBus',
      cancelLabel: 'Cancelar',
      icon: 'download',
      tone: 'amber',
    });
    if (!confirmed || state.busy) return;
    performAction('install_dependency', async () => {
      const data = await postCommand('install_dependency', { dependency: 'vigem' });
      if (data.installer && state.wsState && typeof state.wsState === 'object') {
        state.wsState.installer = data.installer;
      }
      showToast(data.message || 'Instalador do ViGEmBus aberto.', 'success');
    });
  }

  function toggleVirtual() {
    if (state.busy || !linkOnline() || !state.wsState) return;
    const virtual = getVirtual();
    const enabled = !!virtual.enabled;
    const available = virtual.available === true;
    if (!enabled && !available) {
      showToast(
        virtual.error || 'O controle virtual não está disponível. Instale o driver ViGEmBus para ativá-lo.',
        'warning',
      );
      return;
    }
    const target = !enabled;
    state.virtualTarget = target;
    performAction('virtual', async () => {
      const data = await postCommand(target ? 'enable_virtual' : 'disable_virtual');
      if (state.wsState && state.wsState.virtual) {
        state.wsState.virtual = { ...state.wsState.virtual, enabled: target };
      }
      showToast(data.message || (target ? 'Controle virtual Xbox 360 ativado.' : 'Controle virtual Xbox 360 desativado.'), 'success');
    });
  }

  /* ======================================================================
     Modais
     ====================================================================== */

  function syncScrollLock() {
    const open = (ui.howtoDialog && ui.howtoDialog.open) || (ui.confirmDialog && ui.confirmDialog.open);
    document.documentElement.classList.toggle('modal-open', !!open);
  }

  function openHowTo() {
    if (!ui.howtoDialog || ui.howtoDialog.open) return;
    ui.howtoDialog.showModal();
    syncScrollLock();
  }

  function closeHowTo() {
    if (ui.howtoDialog && ui.howtoDialog.open) ui.howtoDialog.close();
    syncScrollLock();
  }

  function resolveConfirm(value) {
    const resolver = state.confirmResolver;
    state.confirmResolver = null;
    if (ui.confirmDialog && ui.confirmDialog.open) {
      ui.confirmDialog.close(value ? 'confirm' : 'cancel');
    }
    syncScrollLock();
    if (resolver) resolver(!!value);
  }

  function openConfirm(options) {
    return new Promise((resolve) => {
      if (!ui.confirmDialog) {
        resolve(false);
        return;
      }
      if (ui.confirmDialog.open) resolveConfirm(false);
      state.confirmResolver = resolve;
      const tone = options.tone || 'amber';
      const icon = options.icon || 'alert';
      setAttr(ui.confirmIcon, 'data-tone', tone);
      if (ui.confirmIconUse) setAttr(ui.confirmIconUse, 'href', `#i-${icon}`);
      setText(ui.confirmTitle, options.title || 'Confirmar ação');
      setText(ui.confirmDescription, options.description || '');
      const hasDetail = !!options.detail;
      setHidden(ui.confirmDetail, !hasDetail);
      if (hasDetail) {
        ui.confirmDetail.textContent = options.detail;
        setAttr(ui.confirmDetail, 'data-tone', tone);
      }
      setText(ui.confirmCancelBtn, options.cancelLabel || 'Cancelar');
      setText(ui.confirmOkBtn, options.confirmLabel || 'Confirmar');
      ui.confirmOkBtn.className = options.danger ? 'btn btn--danger-solid' : 'btn btn--primary';
      ui.confirmDialog.showModal();
      syncScrollLock();
      ui.confirmCancelBtn.focus();
    });
  }

  function setupDialogs() {
    ui.openHowtoBtn.addEventListener('click', openHowTo);
    ui.howtoCloseX.addEventListener('click', closeHowTo);
    ui.howtoDoneBtn.addEventListener('click', closeHowTo);
    ui.howtoDialog.addEventListener('close', syncScrollLock);
    ui.howtoDialog.addEventListener('click', (event) => {
      if (event.target === ui.howtoDialog) closeHowTo();
    });

    ui.confirmCancelBtn.addEventListener('click', () => resolveConfirm(false));
    ui.confirmOkBtn.addEventListener('click', () => resolveConfirm(true));
    ui.confirmDialog.addEventListener('cancel', (event) => {
      event.preventDefault();
      resolveConfirm(false);
    });
    ui.confirmDialog.addEventListener('close', () => {
      syncScrollLock();
      if (state.confirmResolver) {
        const resolver = state.confirmResolver;
        state.confirmResolver = null;
        resolver(false);
      }
    });
    ui.confirmDialog.addEventListener('click', (event) => {
      if (event.target === ui.confirmDialog) resolveConfirm(false);
    });
  }

  /* ======================================================================
     WebSocket
     ====================================================================== */

  function handleHello(message) {
    clearTimeout(state.handshakeTimer);
    state.handshakeTimer = null;
    clearTimeout(state.reconnectTimer);
    state.reconnectTimer = null;
    const reconnected = state.everConnected;
    state.link = 'online';
    state.everConnected = true;
    state.wsState = message.state && typeof message.state === 'object' ? message.state : {};
    if (message.config) {
      adoptServerConfig(message.config);
    } else {
      reloadConfigFromServer({ announceError: false });
    }
    renderConnection();
    renderDevice();
    renderLive();
    renderBackups();
    fetchBackups({ silent: true });
    if (reconnected) {
      showToast('Conexão com o servidor local restabelecida.', 'success');
    } else {
      addLog('Conexão com o servidor local estabelecida.', 'info');
    }
  }

  function handleStateMessage(message) {
    if (state.link !== 'online') return;
    const previous = state.wsState;
    state.wsState = message;
    if (previous && typeof previous === 'object') {
      const previousDevice = previous.device && typeof previous.device === 'object' ? previous.device : {};
      const nextDevice = message.device && typeof message.device === 'object' ? message.device : {};
      const wasConnected = !!previousDevice.connected;
      const nowConnected = !!nextDevice.connected;
      const previousError = previousDevice.error ? String(previousDevice.error) : '';
      const nextError = nextDevice.error ? String(nextDevice.error) : '';
      if (!wasConnected && nowConnected) {
        showToast(nextDevice.model ? `Controle conectado: ${nextDevice.model}.` : 'Controle conectado.', 'success');
      } else if (wasConnected && !nowConnected) {
        showToast(
          nextError ? `Controle desconectado: ${nextError}` : 'Controle desconectado. Conecte-o por USB para continuar.',
          'warning',
        );
      } else if (nextError && nextError !== previousError) {
        showToast(`Erro do controle: ${nextError}`, 'error');
      }

      const previousVirtual = previous.virtual && typeof previous.virtual === 'object' ? previous.virtual : {};
      const nextVirtual = message.virtual && typeof message.virtual === 'object' ? message.virtual : {};
      const previousVirtualError = previousVirtual.error ? String(previousVirtual.error) : '';
      const nextVirtualError = nextVirtual.error ? String(nextVirtual.error) : '';
      if (nextVirtualError && nextVirtualError !== previousVirtualError) {
        showToast(`Controle virtual: ${nextVirtualError}`, 'error');
      }
    }
    renderConnection();
    renderDevice();
    renderLive();
  }

  function handleSocketDown() {
    const wasOnline = state.link === 'online';
    const wasConnecting = state.link === 'connecting';
    clearTimeout(state.handshakeTimer);
    state.handshakeTimer = null;
    state.link = 'reconnecting';
    state.configEpoch += 1;
    state.configLoaded = false;
    clearTimeout(state.save.timer);
    state.save.timer = null;
    state.save.revision = 0;
    state.save.persistedRevision = 0;
    state.save.queued = false;
    state.save.holdLocalUntil = 0;
    setSaveState('saved');
    state.wsState = null;
    state.preview = { left: null, right: null };
    state.virtualTarget = null;
    syncScrollLock();

    renderConnection();
    renderDevice();
    renderLive();
    renderBackups();

    if (wasOnline) {
      showToast('Conexão com o servidor local perdida. Reconectando...', 'warning');
    } else if (wasConnecting) {
      addLog('Servidor local indisponível. Tentando reconectar a cada segundo.', 'warning');
    }

    clearTimeout(state.reconnectTimer);
    if (!state.closing) {
      state.reconnectTimer = window.setTimeout(connectWebSocket, RECONNECT_DELAY_MS);
    }
  }

  function connectWebSocket() {
    if (state.closing) return;
    clearTimeout(state.reconnectTimer);
    state.reconnectTimer = null;
    let socket;
    try {
      const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
      const url = `${protocol}//${window.location.host}/ws`;
      socket = new WebSocket(url);
    } catch (error) {
      state.socket = null;
      handleSocketDown();
      return;
    }
    state.socket = socket;

    socket.addEventListener('open', () => {
      if (state.socket !== socket) return;
      clearTimeout(state.handshakeTimer);
      state.handshakeTimer = window.setTimeout(() => {
        if (state.socket === socket && state.link !== 'online') {
          try { socket.close(); } catch (error) { /* fecha e reconecta */ }
        }
      }, 5000);
    });

    socket.addEventListener('message', (event) => {
      if (state.socket !== socket || typeof event.data !== 'string') return;
      let message;
      try {
        message = JSON.parse(event.data);
      } catch (error) {
        return;
      }
      if (!message || typeof message !== 'object') return;
      if (message.type === 'hello') handleHello(message);
      else if (message.type === 'state') handleStateMessage(message);
    });

    socket.addEventListener('error', () => {
      if (state.socket !== socket) return;
      try { socket.close(); } catch (error) { /* o evento close agenda a reconexão */ }
    });

    socket.addEventListener('close', () => {
      if (state.socket !== socket) return;
      state.socket = null;
      if (state.closing) return;
      handleSocketDown();
    });
  }

  /* ======================================================================
     Eventos e inicialização
     ====================================================================== */

  function setupActionHandlers() {
    ui.resetStickBtn.addEventListener('click', resetActiveStick);
    ui.resetAllBtn.addEventListener('click', resetAllConfig);
    ui.captureCenterBtn.addEventListener('click', captureCenter);
    ui.useObservedBtn.addEventListener('click', applyObservedRange);
    ui.resetStatsBtn.addEventListener('click', resetStats);
    ui.queryNvsBtn.addEventListener('click', queryNvs);
    ui.backupFlashBtn.addEventListener('click', backupFlash);
    ui.savePermanentBtn.addEventListener('click', requestSavePermanent);
    ui.resetDeviceBtn.addEventListener('click', requestResetDevice);
    ui.virtualSwitch.addEventListener('click', toggleVirtual);
    if (ui.recheckDepsBtn) ui.recheckDepsBtn.addEventListener('click', recheckDependencies);
    if (ui.installVigemBtn) ui.installVigemBtn.addEventListener('click', requestInstallVigem);
    if (ui.virtualInstallBtn) ui.virtualInstallBtn.addEventListener('click', requestInstallVigem);
    for (const button of document.querySelectorAll('[data-focus-deps]')) {
      button.addEventListener('click', () => {
        if (!ui.dependenciesPanel) return;
        ui.dependenciesPanel.scrollIntoView({ behavior: 'smooth', block: 'center' });
        window.setTimeout(() => {
          const target = ui.installVigemBtn && !ui.installVigemBtn.hidden ? ui.installVigemBtn : ui.recheckDepsBtn;
          if (target) target.focus({ preventScroll: true });
        }, 300);
      });
    }
    ui.actionButtons.center_begin.addEventListener('click', () =>
      runCalibration('center_begin', 'Coleta de centro iniciada. Posicione os analógicos no repouso e capture as amostras.'),
    );
    ui.actionButtons.center_sample.addEventListener('click', () =>
      runCalibration('center_sample', 'Amostra de centro capturada.'),
    );
    ui.actionButtons.center_store.addEventListener('click', () =>
      runCalibration('center_store', 'Centro gravado no controle.'),
    );
    ui.actionButtons.range_begin.addEventListener('click', () =>
      runCalibration('range_begin', 'Coleta de faixa iniciada. Gire os dois analógicos por todo o curso.'),
    );
    ui.actionButtons.range_store.addEventListener('click', () =>
      runCalibration('range_store', 'Faixa gravada no controle.'),
    );

    document.addEventListener('keydown', (event) => {
      if (event.defaultPrevented || event.repeat || event.ctrlKey || event.metaKey || event.altKey) return;
      if (isTextEntry(event.target)) return;
      if ((ui.howtoDialog && ui.howtoDialog.open) || (ui.confirmDialog && ui.confirmDialog.open)) return;
      if (state.busy || !linkOnline()) return;
      const key = String(event.key).toLowerCase();
      if (key === 's') {
        const button = ui.actionButtons.center_sample;
        if (button && !button.disabled) {
          event.preventDefault();
          button.click();
        }
      } else if (key === 'w') {
        const button = ui.actionButtons.center_store;
        if (button && !button.disabled) {
          event.preventDefault();
          button.click();
        }
      }
    });

    window.addEventListener('resize', () => {
      if (state.resizeRaf !== null) return;
      state.resizeRaf = window.requestAnimationFrame(() => {
        state.resizeRaf = null;
        sizeCanvas('left');
        sizeCanvas('right');
        drawGauge('left', state.preview.left);
        drawGauge('right', state.preview.right);
      });
    });

    window.addEventListener('beforeunload', () => {
      state.closing = true;
      clearTimeout(state.reconnectTimer);
      clearTimeout(state.handshakeTimer);
      clearTimeout(state.save.timer);
      if (state.socket) {
        try { state.socket.close(); } catch (error) { /* página sendo descarregada */ }
      }
    });
  }

  function init() {
    setupDialogs();
    setupTabs();
    setupConfigControls();
    setupActionHandlers();

    syncTabs();
    syncControlsFromConfig();
    setSaveState('saved');
    renderLog();
    renderFlashResult();
    renderBackups();
    renderConnection();
    renderDevice();
    renderLive();

    setupCanvas('left');
    setupCanvas('right');
    drawGauge('left', state.preview.left);
    drawGauge('right', state.preview.right);

    // Garante um primeiro desenho mesmo se o layout ainda estiver assentando.
    window.requestAnimationFrame(() => {
      sizeCanvas('left');
      sizeCanvas('right');
      drawGauge('left', state.preview.left);
      drawGauge('right', state.preview.right);
    });

    connectWebSocket();
  }

  init();
})();
