const authTokenInput = document.getElementById("auth-token");
const tabButtons = [...document.querySelectorAll(".tab")];
const views = [...document.querySelectorAll(".view")];

function setTab(tabName) {
  tabButtons.forEach((button) => {
    const active = button.dataset.tab === tabName;
    button.classList.toggle("active", active);
    button.setAttribute("aria-selected", String(active));
  });
  views.forEach((view) => {
    const active = view.id === `view-${tabName}`;
    view.classList.toggle("active", active);
    view.hidden = !active;
  });
}

tabButtons.forEach((button) => {
  button.addEventListener("click", () => setTab(button.dataset.tab));
});

function setBusy(button, busy) {
  button.disabled = busy;
  button.classList.toggle("is-loading", busy);
}

function showMessage(element, text, kind = "info") {
  element.textContent = text;
  element.className = `message ${kind}`;
  element.hidden = false;
}

function apiErrorMessage(status, payload, operation) {
  const code = payload && typeof payload === "object" ? payload.error : "";
  if (operation === "stats" && status === 404) {
    return `Không tìm thấy sự kiện (HTTP ${status}).`;
  }
  if (operation === "revoke" && status === 404) {
    return `Không tìm thấy vé cần thu hồi (HTTP ${status}).`;
  }
  if (operation === "revoke" && (status === 401 || status === 403)) {
    return `API từ chối quyền thu hồi vé (HTTP ${status}). Kiểm tra Bearer token và Authorizer của route.`;
  }
  if (operation === "checkin" && status === 403 && payload?.result === "REVOKED") {
    return "API từ chối check-in vì vé đã bị thu hồi.";
  }
  if (operation === "register" && status === 409 && code === "EMAIL_ALREADY_REGISTERED") {
    return "Email này đã đăng ký vé cho sự kiện.";
  }
  if (operation === "register" && status === 400 && code === "EXPIRES_AT_BEFORE_ISSUED") {
    return "Thời điểm hết hạn phải bằng hoặc sau thời điểm Lambda phát hành vé.";
  }
  if (operation === "register" && status === 410 && code === "EVENT_TICKET_EXPIRY_PASSED") {
    return "Thời hạn vé của sự kiện đã qua; không thể phát hành vé mới.";
  }
  if (operation === "create-event" && status === 400 && code === "START_AT_IN_PAST") {
    return "Thời điểm bắt đầu sự kiện đã ở trong quá khứ theo giờ server.";
  }
  if (operation === "create-event" && status === 400 && code === "EVENT_END_BEFORE_START") {
    return "Thời điểm kết thúc phải sau thời điểm bắt đầu.";
  }
  if (operation === "create-event" && status === 400 && code === "INVALID_EVENT_CONFIGURATION") {
    return "Cấu hình ngày giờ hoặc sức chứa không hợp lệ.";
  }
  if (operation === "checkin" && status === 410) {
    return "Vé đã hết hạn. API AWS từ chối check-in.";
  }
  if (operation === "checkin" && status === 409) {
    return "Vé đã được check-in trước đó. Trạng thái này do API AWS trả về.";
  }
  if (status === 401) {
    return "API trả HTTP 401 Unauthorized. Kiểm tra cấu hình xác thực; nếu có Bearer token hợp lệ, nhập ở đầu trang.";
  }
  if (status === 500) {
    return "API AWS trả HTTP 500. Kiểm tra CloudWatch của Lambda được route gọi; giao diện không thể khẳng định thao tác đã hoàn tất.";
  }
  const safeCode = typeof code === "string" && code ? ` (${code})` : "";
  return `API trả HTTP ${status}${safeCode}.`;
}

function safeResponseText(payload, responseInfo = null) {
  const details = [];
  if (responseInfo) {
    details.push(
      `Nguồn response: ${responseInfo.source}`,
      `Server local: ${responseInfo.localVersion || "không nhận diện được"}${responseInfo.localPort ? ` · cổng ${responseInfo.localPort}` : ""}`,
      `Content-Type: ${responseInfo.contentType || "không có"}`,
      responseInfo.bodyBytes === 0
        ? "Body rỗng (0 byte)."
        : responseInfo.isJson
          ? `Body JSON (${responseInfo.bodyBytes} byte).`
          : `Body không phải JSON (${responseInfo.bodyBytes} byte); nội dung thô được ẩn.`,
    );
    if (responseInfo.upstreamRequestId) {
      details.push(`AWS request ID: ${responseInfo.upstreamRequestId}`);
    }
  }

  if (payload === null || payload === undefined) {
    details.push(responseInfo?.isJson
      ? "JSON body có giá trị null."
      : "Không có JSON body để hiển thị.");
    return details.join("\n");
  }
  if (typeof payload !== "object") {
    details.push(String(payload));
    return details.join("\n");
  }
  const sanitized = JSON.parse(JSON.stringify(payload, (key, value) => {
    if (/authorization|token|secret|qr.?payload|signature|hmac/i.test(key)) {
      return "[đã ẩn]";
    }
    return value;
  }));
  details.push(JSON.stringify(sanitized, null, 2));
  return details.join("\n\n");
}

async function requestApi(path, options = {}) {
  const headers = { Accept: "application/json" };
  const token = authTokenInput.value.trim();
  if (token) headers.Authorization = `Bearer ${token}`;
  if (options.body !== undefined) headers["Content-Type"] = "application/json";

  let response;
  try {
    response = await fetch(`/api${path}`, {
      method: options.method || "GET",
      headers,
      body: options.body === undefined ? undefined : JSON.stringify(options.body),
      cache: "no-store",
    });
  } catch {
    throw new Error("Không kết nối được proxy localhost hoặc API Gateway. Kiểm tra server và kết nối mạng.");
  }

  const responseText = await response.text();
  const contentType = response.headers.get("content-type") || "";
  const responseInfo = {
    source: response.headers.get("X-EventQR-Response-Source") || "không xác định (header nguồn vắng)",
    localVersion: response.headers.get("X-EventQR-Local-Version"),
    localPort: response.headers.get("X-EventQR-Local-Port"),
    contentType,
    bodyBytes: new TextEncoder().encode(responseText).length,
    upstreamRequestId: response.headers.get("X-EventQR-Upstream-Request-Id"),
    isJson: false,
  };
  let payload = null;
  if (responseText && contentType.includes("application/json")) {
    try {
      payload = JSON.parse(responseText);
      responseInfo.isJson = true;
    } catch {
      payload = null;
    }
  }
  if (!response.ok) {
    const error = new Error(apiErrorMessage(response.status, payload, options.operation));
    error.status = response.status;
    error.payload = payload;
    error.responseInfo = responseInfo;
    throw error;
  }
  return { payload, response, responseText, responseInfo };
}

async function getApiServerTime(blockedAction = "đăng ký") {
  const response = await fetch("/api/server-time", {
    headers: { Accept: "application/json" },
    cache: "no-store",
  });
  const payload = await response.json();
  if (!response.ok || !payload || !Number.isSafeInteger(payload.serverTime)) {
    throw new Error(`Không lấy được giờ server từ API AWS; chưa gửi yêu cầu ${blockedAction}.`);
  }
  return payload.serverTime;
}

const statsForm = document.getElementById("stats-form");
const statsButton = statsForm.querySelector("button");
const statsMessage = document.getElementById("stats-message");

function clearStats(eventId) {
  document.getElementById("stat-name").textContent = "—";
  document.getElementById("stat-event-id").textContent = eventId || "Chưa tải dữ liệu";
  document.getElementById("stat-registered").textContent = "—";
  document.getElementById("stat-capacity").textContent = "Sức chứa: —";
  document.getElementById("stat-checked-in").textContent = "—";
  document.getElementById("stat-rate").textContent = "—";
}

function isNonNegativeInteger(value) {
  return Number.isSafeInteger(value) && value >= 0;
}

statsForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const eventId = document.getElementById("stats-event-id").value.trim();
  if (!eventId) return;
  setBusy(statsButton, true);
  clearStats(eventId);
  showMessage(statsMessage, "Đang lấy thống kê từ API AWS…");
  try {
    const { payload } = await requestApi(
      `/stats?eventId=${encodeURIComponent(eventId)}`,
      { operation: "stats" },
    );
    if (
      !payload ||
      typeof payload.eventId !== "string" ||
      payload.eventId !== eventId ||
      !isNonNegativeInteger(payload.capacity) ||
      !isNonNegativeInteger(payload.registered) ||
      !isNonNegativeInteger(payload.checkedIn) ||
      typeof payload.checkInRate !== "number" ||
      !Number.isFinite(payload.checkInRate) ||
      payload.checkInRate < 0 ||
      payload.checkInRate > 1
    ) {
      throw new Error("Response GET /stats rỗng hoặc không đúng cấu trúc API hiện có.");
    }
    document.getElementById("stat-name").textContent =
      typeof payload.name === "string" && payload.name.trim() ? payload.name : "—";
    document.getElementById("stat-event-id").textContent = payload.eventId;
    document.getElementById("stat-registered").textContent = String(payload.registered);
    document.getElementById("stat-capacity").textContent = `Sức chứa: ${payload.capacity}`;
    document.getElementById("stat-checked-in").textContent = String(payload.checkedIn);
    document.getElementById("stat-rate").textContent =
      `${(payload.checkInRate * 100).toFixed(1)}%`;
    showMessage(statsMessage, "Đã tải response thành công từ GET /stats.", "success");
  } catch (error) {
    clearStats(eventId);
    showMessage(statsMessage, error.message, "error");
  } finally {
    setBusy(statsButton, false);
  }
});

const eventCreateForm = document.getElementById("event-create-form");
const eventCreateButton = eventCreateForm.querySelector("button");
const eventCreateMessage = document.getElementById("event-create-message");
const createdEvent = document.getElementById("created-event");
const eventStartInput = document.getElementById("event-start-at");
const eventEndInput = document.getElementById("event-end-at");

function hcmEpochToInputValue(epochSeconds) {
  const date = new Date((epochSeconds + 7 * 60 * 60) * 1000);
  const pad = (value) => String(value).padStart(2, "0");
  return `${String(date.getUTCFullYear()).padStart(4, "0")}-${pad(date.getUTCMonth() + 1)}-${pad(date.getUTCDate())}T${pad(date.getUTCHours())}:${pad(date.getUTCMinutes())}`;
}

function updateEventEndMinimum() {
  const start = hcmDatetimeInputToEpoch(eventStartInput.value);
  eventEndInput.min = start ? hcmEpochToInputValue(start.epochSeconds + 60) : "";
}

eventStartInput.addEventListener("input", updateEventEndMinimum);
updateEventEndMinimum();

eventCreateForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!authTokenInput.value.trim()) {
    showMessage(eventCreateMessage, "Nhập Bearer token quản trị trước khi tạo sự kiện.", "error");
    return;
  }

  const values = new FormData(eventCreateForm);
  const start = hcmDatetimeInputToEpoch(String(values.get("startAt")));
  const end = hcmDatetimeInputToEpoch(String(values.get("endAt")));
  const capacity = Number(values.get("capacity"));
  if (!start || !end || !Number.isSafeInteger(capacity) || capacity <= 0) {
    showMessage(eventCreateMessage, "Kiểm tra hai mốc ngày giờ theo GMT+7 và nhập sức chứa là số nguyên dương.", "error");
    return;
  }
  if (end.epochSeconds <= start.epochSeconds) {
    showMessage(eventCreateMessage, "Thời điểm kết thúc phải sau thời điểm bắt đầu.", "error");
    return;
  }

  const body = {
    name: String(values.get("name")).trim(),
    startAt: start.iso,
    endAt: end.iso,
    venue: String(values.get("venue")).trim(),
    capacity,
  };
  setBusy(eventCreateButton, true);
  createdEvent.hidden = true;
  showMessage(eventCreateMessage, "Đang kiểm tra giờ server AWS…");
  try {
    const serverTime = await getApiServerTime("tạo sự kiện");
    if (start.epochSeconds < serverTime) {
      showMessage(eventCreateMessage, "Thời điểm bắt đầu đã qua theo giờ server; chưa gửi POST /events.", "error");
      return;
    }

    showMessage(eventCreateMessage, "Đang gửi yêu cầu tạo sự kiện tới API Gateway…");
    const { payload } = await requestApi("/events", {
      method: "POST",
      body,
      operation: "create-event",
    });
    if (!payload || !payload.eventId) {
      throw new Error("Response 2xx không chứa eventId như hợp đồng API.");
    }
    document.getElementById("created-event-id").textContent = payload.eventId;
    document.getElementById("stats-event-id").value = payload.eventId;
    document.getElementById("register-event-id").value = payload.eventId;
    createdEvent.hidden = false;
    showMessage(eventCreateMessage, "Sự kiện đã được API AWS xác nhận.", "success");
  } catch (error) {
    showMessage(eventCreateMessage, error.message, "error");
  } finally {
    setBusy(eventCreateButton, false);
  }
});

const ticketRevokeForm = document.getElementById("ticket-revoke-form");
const ticketRevokeIdInput = document.getElementById("ticket-revoke-id");
const ticketRevokeButton = document.getElementById("ticket-revoke-button");
const ticketRevokeMessage = document.getElementById("ticket-revoke-message");
const ticketRevokeResponse = document.getElementById("ticket-revoke-response");
const revokedTicketCheckin = document.getElementById("revoked-ticket-checkin");
const revokedCheckinButton = document.getElementById("test-revoked-checkin");
const revokedCheckinMessage = document.getElementById("revoked-checkin-message");
const revokedCheckinResponse = document.getElementById("revoked-checkin-response");
let confirmedRevokedTicketId = "";

function renderAdminApiResponse(prefix, kind, title, detail, status, payload, responseInfo = null) {
  const card = document.getElementById(`${prefix}-response`);
  card.className = `response-card ${kind}`;
  document.getElementById(`${prefix}-result-title`).textContent = title;
  document.getElementById(`${prefix}-result-detail`).textContent = detail;
  document.getElementById(`${prefix}-http`).textContent = `HTTP ${status ?? "—"}`;
  document.getElementById(`${prefix}-response-body`).textContent = safeResponseText(payload, responseInfo);
  card.hidden = false;
}

function hasRevokedStatus(payload) {
  return Boolean(
    payload &&
    typeof payload === "object" &&
    (payload.result === "REVOKED" || payload.status === "REVOKED")
  );
}

async function getTicketQrPayload(ticketId) {
  const headers = { Accept: "image/png" };
  const token = authTokenInput.value.trim();
  if (token) headers.Authorization = `Bearer ${token}`;

  let response;
  try {
    response = await fetch(`/api/tickets/${encodeURIComponent(ticketId)}/qr`, {
      headers,
      cache: "no-store",
    });
  } catch {
    throw new Error("Không tải được ảnh QR từ proxy localhost hoặc API Gateway.");
  }
  if (!response.ok) {
    let payload = null;
    try {
      payload = await response.json();
    } catch {
      payload = null;
    }
    const error = new Error(apiErrorMessage(response.status, payload, "qr"));
    error.status = response.status;
    error.payload = payload;
    throw error;
  }

  const contentType = response.headers.get("content-type") || "";
  if (!contentType.startsWith("image/")) {
    throw new Error("Endpoint QR không trả về ảnh như hợp đồng API hiện có.");
  }
  if (typeof createImageBitmap !== "function" || typeof window.jsQR !== "function") {
    throw new Error("Trình duyệt chưa hỗ trợ giải mã ảnh QR cục bộ.");
  }

  const bitmap = await createImageBitmap(await response.blob());
  try {
    const canvas = document.createElement("canvas");
    canvas.width = bitmap.width;
    canvas.height = bitmap.height;
    const context = canvas.getContext("2d", { willReadFrequently: true });
    if (!context) throw new Error("Không thể đọc ảnh QR trong bộ nhớ trình duyệt.");
    context.drawImage(bitmap, 0, 0);
    const pixels = context.getImageData(0, 0, canvas.width, canvas.height);
    const decoded = window.jsQR(pixels.data, pixels.width, pixels.height, {
      inversionAttempts: "attemptBoth",
    });
    if (!decoded || typeof decoded.data !== "string") {
      throw new Error("Không giải mã được ảnh QR của vé từ API.");
    }
    const parts = decoded.data.split(".");
    if (parts.length !== 5 || parts[0] !== ticketId) {
      throw new Error("Ảnh QR trả về không khớp Ticket ID đã thu hồi.");
    }
    return decoded.data;
  } finally {
    bitmap.close();
  }
}

ticketRevokeIdInput.addEventListener("input", () => {
  if (ticketRevokeIdInput.value.trim() !== confirmedRevokedTicketId) {
    confirmedRevokedTicketId = "";
    revokedTicketCheckin.hidden = true;
    revokedCheckinResponse.hidden = true;
    revokedCheckinMessage.hidden = true;
  }
});

ticketRevokeForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const ticketId = ticketRevokeIdInput.value.trim();
  if (!ticketId || !/^[A-Za-z0-9_-]{1,80}$/.test(ticketId)) {
    showMessage(ticketRevokeMessage, "Nhập Ticket ID hợp lệ.", "error");
    return;
  }
  if (!authTokenInput.value.trim()) {
    showMessage(ticketRevokeMessage, "Nhập Bearer token quản trị trước khi thu hồi vé.", "error");
    return;
  }

  confirmedRevokedTicketId = "";
  revokedTicketCheckin.hidden = true;
  revokedCheckinResponse.hidden = true;
  ticketRevokeResponse.hidden = true;
  setBusy(ticketRevokeButton, true);
  showMessage(ticketRevokeMessage, "Đang gửi yêu cầu thu hồi tới API Gateway…");
  try {
    const { payload, response } = await requestApi(
      `/tickets/${encodeURIComponent(ticketId)}/revoke`,
      { method: "POST", operation: "revoke" },
    );
    const confirmed = response.status === 200 && hasRevokedStatus(payload);
    renderAdminApiResponse(
      "ticket-revoke",
      confirmed ? "success" : "error",
      confirmed ? "Vé đã được API xác nhận thu hồi" : "Response chưa xác nhận trạng thái REVOKED",
      "Response được hiển thị từ API; giao diện không tự đổi trạng thái vé.",
      response.status,
      payload,
    );
    if (confirmed) {
      confirmedRevokedTicketId = ticketId;
      revokedTicketCheckin.hidden = false;
      showMessage(ticketRevokeMessage, "API xác nhận HTTP 200 và trạng thái REVOKED.", "success");
    } else {
      showMessage(ticketRevokeMessage, "API trả HTTP 2xx nhưng response không xác nhận trạng thái REVOKED.", "error");
    }
  } catch (error) {
    renderAdminApiResponse(
      "ticket-revoke",
      "error",
      "Thu hồi không thành công",
      error.message,
      error.status,
      error.payload,
      error.responseInfo,
    );
    showMessage(ticketRevokeMessage, error.message, "error");
  } finally {
    setBusy(ticketRevokeButton, false);
  }
});

revokedCheckinButton.addEventListener("click", async () => {
  const ticketId = ticketRevokeIdInput.value.trim();
  if (!ticketId || ticketId !== confirmedRevokedTicketId) {
    showMessage(revokedCheckinMessage, "Hãy thu hồi vé thành công trước khi kiểm tra check-in.", "error");
    return;
  }

  setBusy(revokedCheckinButton, true);
  revokedCheckinResponse.hidden = true;
  showMessage(revokedCheckinMessage, "Đang tải QR thật và gửi check-in tới API AWS…");
  try {
    const qrPayload = await getTicketQrPayload(ticketId);
    try {
      const { payload, response } = await requestApi("/checkin", {
        method: "POST",
        body: { qrPayload, gateId: "gate-week4-revoke-test" },
        operation: "checkin",
      });
      renderAdminApiResponse(
        "revoked-checkin",
        "error",
        "API chấp nhận check-in",
        "Không đạt: vé đã thu hồi không bị từ chối như mong đợi.",
        response.status,
        payload,
      );
      showMessage(revokedCheckinMessage, "API không trả HTTP 403 với kết quả REVOKED.", "error");
    } catch (error) {
      const verified = error.status === 403 && error.payload?.result === "REVOKED";
      renderAdminApiResponse(
        "revoked-checkin",
        verified ? "success" : "error",
        verified ? "Đã xác nhận vé bị từ chối check-in" : "Check-in bị từ chối hoặc lỗi",
        error.message,
        error.status,
        error.payload,
        error.responseInfo,
      );
      showMessage(
        revokedCheckinMessage,
        verified ? "Đạt: API thực tế trả HTTP 403 và REVOKED." : error.message,
        verified ? "success" : "error",
      );
    }
  } catch (error) {
    renderAdminApiResponse(
      "revoked-checkin",
      "error",
      "Không hoàn tất kiểm tra check-in",
      error.message,
      error.status,
      error.payload,
    );
    showMessage(revokedCheckinMessage, error.message, "error");
  } finally {
    setBusy(revokedCheckinButton, false);
  }
});

const registerForm = document.getElementById("register-form");
const registerButton = registerForm.querySelector("button");
const registerMessage = document.getElementById("register-message");
const ticketEmpty = document.getElementById("ticket-empty");
const ticketResult = document.getElementById("ticket-result");
const qrImage = document.getElementById("ticket-qr");
const qrLoading = document.getElementById("qr-loading");
const retryQrButton = document.getElementById("retry-qr");
const qrFrame = document.getElementById("qr-frame");
const ticketTimeDetails = document.getElementById("ticket-time-details");
const ticketValidity = document.getElementById("ticket-validity");
const ticketLink = document.getElementById("ticket-link");
const ticketQrNote = document.getElementById("ticket-qr-note");
let currentTicketId = "";
let currentTicketCanDisplayQr = false;
let currentTicketExpiresAt = 0;
let qrRetryTimer = 0;
let qrRetryCount = 0;
let ticketValidityTimer = 0;
let ticketServerTimeAnchor = 0;
let ticketPerformanceAnchor = 0;

function formatHcmEpoch(epochSeconds) {
  return new Intl.DateTimeFormat("vi-VN", {
    timeZone: "Asia/Ho_Chi_Minh",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hour12: false,
  }).format(new Date(epochSeconds * 1000)) + " (GMT+7)";
}

function hcmDatetimeInputToEpoch(value) {
  const match = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})(?::(\d{2}))?$/.exec(value);
  if (!match) return null;
  const [, yearText, monthText, dayText, hourText, minuteText, secondText = "00"] = match;
  const parts = [yearText, monthText, dayText, hourText, minuteText, secondText].map(Number);
  const [year, month, day, hour, minute, second] = parts;
  const asUtc = Date.UTC(year, month - 1, day, hour, minute, second);
  const roundTrip = new Date(asUtc);
  if (roundTrip.getUTCFullYear() !== year ||
      roundTrip.getUTCMonth() !== month - 1 ||
      roundTrip.getUTCDate() !== day ||
      roundTrip.getUTCHours() !== hour ||
      roundTrip.getUTCMinutes() !== minute ||
      roundTrip.getUTCSeconds() !== second) {
    return null;
  }

  const epochSeconds = Math.floor((asUtc - 7 * 60 * 60 * 1000) / 1000);
  return {
    epochSeconds,
    iso: `${yearText}-${monthText}-${dayText}T${hourText}:${minuteText}:${secondText}+07:00`,
  };
}

function updateTicketValidity() {
  if (!currentTicketCanDisplayQr) return;
  const elapsedSeconds = Math.floor((performance.now() - ticketPerformanceAnchor) / 1000);
  const currentServerTime = ticketServerTimeAnchor + elapsedSeconds;
  const expiresAt = currentTicketExpiresAt;
  if (currentServerTime > expiresAt) {
    currentTicketCanDisplayQr = false;
    window.clearInterval(ticketValidityTimer);
    window.clearTimeout(qrRetryTimer);
    qrImage.hidden = true;
    qrLoading.hidden = true;
    qrFrame.hidden = true;
    ticketLink.hidden = true;
    retryQrButton.hidden = true;
    ticketValidity.className = "ticket-validity expired";
    ticketValidity.textContent = `Đã hết hạn lúc ${formatHcmEpoch(expiresAt)}. QR đã được ẩn; trạng thái được tính theo mốc giờ server.`;
    ticketQrNote.textContent = "Không sử dụng vé này để check-in.";
    return;
  }
  ticketValidity.className = "ticket-validity active";
  ticketValidity.textContent = `Còn hạn đến ${formatHcmEpoch(expiresAt)}. Thời gian được đối chiếu từ server, hiển thị theo Asia/Ho_Chi_Minh.`;
}

function showQrPending(ticket) {
  const issuedAt = ticket.issuedAt;
  const expiresAt = ticket.expiresAt;
  const serverTime = ticket.serverTime;
  const hasTrustedTimes =
    Number.isSafeInteger(issuedAt) &&
    Number.isSafeInteger(expiresAt) &&
    Number.isSafeInteger(serverTime) &&
    expiresAt >= issuedAt;

  window.clearInterval(ticketValidityTimer);
  window.clearTimeout(qrRetryTimer);
  currentTicketId = ticket.ticketId;
  currentTicketCanDisplayQr = false;
  currentTicketExpiresAt = 0;
  qrRetryCount = 0;
  ticketEmpty.hidden = true;
  ticketResult.hidden = false;
  qrImage.hidden = true;
  qrImage.removeAttribute("src");
  qrLoading.hidden = true;
  qrFrame.hidden = true;
  ticketLink.hidden = true;
  retryQrButton.hidden = true;
  document.getElementById("ticket-id").textContent = ticket.ticketId;
  ticketLink.href = `/api/tickets/${encodeURIComponent(ticket.ticketId)}/qr`;
  ticketTimeDetails.hidden = false;

  if (!hasTrustedTimes) {
    document.getElementById("ticket-issued-at").textContent =
      Number.isSafeInteger(issuedAt) ? formatHcmEpoch(issuedAt) : "Chưa được xác nhận";
    document.getElementById("ticket-expires-at").textContent =
      Number.isSafeInteger(expiresAt) ? formatHcmEpoch(expiresAt) : "Chưa được xác nhận";
    ticketValidity.className = "ticket-validity unverified";
    ticketValidity.textContent = "Không thể xác minh thời hạn từ response của Lambda; QR được giữ ẩn.";
    ticketQrNote.textContent = "Response đăng ký chưa cung cấp đủ mốc thời gian server.";
    return false;
  }

  document.getElementById("ticket-issued-at").textContent = formatHcmEpoch(issuedAt);
  document.getElementById("ticket-expires-at").textContent = formatHcmEpoch(expiresAt);
  currentTicketExpiresAt = expiresAt;
  ticketServerTimeAnchor = serverTime;
  ticketPerformanceAnchor = performance.now();
  currentTicketCanDisplayQr = true;
  qrFrame.hidden = false;
  qrLoading.hidden = false;
  ticketLink.hidden = false;
  retryQrButton.hidden = false;
  ticketQrNote.textContent = "Payload và chữ ký HMAC không được hiển thị trong giao diện.";
  updateTicketValidity();
  if (!currentTicketCanDisplayQr) return false;
  ticketValidityTimer = window.setInterval(updateTicketValidity, 1000);
  retryQr();
  return currentTicketCanDisplayQr;
}

function retryQr() {
  if (!currentTicketId || !currentTicketCanDisplayQr) return;
  window.clearTimeout(qrRetryTimer);
  const requestedTicketId = currentTicketId;
  qrImage.onload = () => {
    if (requestedTicketId !== currentTicketId || !currentTicketCanDisplayQr) return;
    qrLoading.hidden = true;
    qrImage.hidden = false;
  };
  qrImage.onerror = () => {
    if (requestedTicketId !== currentTicketId || !currentTicketCanDisplayQr) return;
    qrImage.hidden = true;
    if (qrRetryCount < 8) {
      qrRetryCount += 1;
      qrLoading.hidden = false;
      qrLoading.lastElementChild.textContent = `Đang đợi ảnh QR từ AWS… (${qrRetryCount}/8)`;
      qrRetryTimer = window.setTimeout(retryQr, 1500);
    } else {
      qrLoading.hidden = false;
      qrLoading.lastElementChild.textContent = "Chưa tải được ảnh. Có thể thử lại sau.";
    }
  };
  qrImage.src = `/api/tickets/${encodeURIComponent(currentTicketId)}/qr?attempt=${Date.now()}`;
}

retryQrButton.addEventListener("click", () => {
  qrRetryCount = 0;
  qrLoading.lastElementChild.textContent = "Đang tải lại ảnh QR từ AWS…";
  retryQr();
});

registerForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const values = new FormData(registerForm);
  const body = {
    eventId: String(values.get("eventId")).trim(),
    fullName: String(values.get("fullName")).trim(),
    email: String(values.get("email")).trim(),
  };
  setBusy(registerButton, true);
  showMessage(registerMessage, "Đang đồng bộ giờ AWS trước khi gửi yêu cầu…");
  ticketEmpty.hidden = false;
  ticketResult.hidden = true;
  window.clearInterval(ticketValidityTimer);
  window.clearTimeout(qrRetryTimer);
  currentTicketId = "";
  currentTicketCanDisplayQr = false;
  currentTicketExpiresAt = 0;
  try {
    showMessage(registerMessage, "Đang gửi yêu cầu đăng ký tới AWS…");
    const { payload } = await requestApi("/register", {
      method: "POST",
      body,
      operation: "register",
    });
    if (!payload || !payload.ticketId || !payload.qrUrl) {
      throw new Error("Response 2xx không chứa ticketId và qrUrl như hợp đồng API.");
    }
    const qrCanBeShown = showQrPending(payload);
    const timeFieldsAreValid =
      Number.isSafeInteger(payload.issuedAt) &&
      Number.isSafeInteger(payload.expiresAt) &&
      Number.isSafeInteger(payload.serverTime) &&
      payload.expiresAt >= payload.issuedAt;
    showMessage(
      registerMessage,
      qrCanBeShown
        ? "API xác nhận đăng ký thành công. Ảnh QR đang được tạo bất đồng bộ."
        : timeFieldsAreValid
          ? "Vé đã hết hạn theo giờ server; QR không được hiển thị."
          : "Đăng ký đã được API xác nhận, nhưng không hiển thị QR vì thời hạn chưa được xác minh.",
      qrCanBeShown ? "success" : "error",
    );
  } catch (error) {
    showMessage(registerMessage, error.message, "error");
  } finally {
    setBusy(registerButton, false);
  }
});

let cameraStream = null;
let cameraActive = false;
let detector = null;
let scanning = false;
let lastScanAt = 0;
const scanCanvas = document.createElement("canvas");
const scanContext = scanCanvas.getContext("2d", { willReadFrequently: true });
const video = document.getElementById("camera-video");
const cameraPlaceholder = document.getElementById("camera-placeholder");
const cameraMessage = document.getElementById("camera-message");
const startCameraButton = document.getElementById("start-camera");
const stopCameraButton = document.getElementById("stop-camera");

function stopCamera() {
  cameraActive = false;
  scanning = false;
  if (cameraStream) {
    cameraStream.getTracks().forEach((track) => track.stop());
    cameraStream = null;
  }
  video.pause();
  video.srcObject = null;
  video.hidden = true;
  cameraPlaceholder.hidden = false;
  document.querySelector(".camera-frame").classList.remove("camera-active");
  startCameraButton.disabled = false;
  stopCameraButton.disabled = true;
}

stopCameraButton.addEventListener("click", stopCamera);

async function scanFrame() {
  if (!cameraActive) return;
  if (scanning || video.readyState < HTMLMediaElement.HAVE_CURRENT_DATA ||
      performance.now() - lastScanAt < 180) {
    window.requestAnimationFrame(scanFrame);
    return;
  }

  scanning = true;
  lastScanAt = performance.now();
  try {
    let payload = "";
    if (detector) {
      const detections = await detector.detect(video);
      payload = detections[0]?.rawValue || "";
    } else if (video.videoWidth > 0 && video.videoHeight > 0) {
      scanCanvas.width = video.videoWidth;
      scanCanvas.height = video.videoHeight;
      scanContext.drawImage(video, 0, 0, scanCanvas.width, scanCanvas.height);
      const frame = scanContext.getImageData(0, 0, scanCanvas.width, scanCanvas.height);
      payload = window.jsQR(frame.data, frame.width, frame.height, {
        inversionAttempts: "dontInvert",
      })?.data || "";
    }

    if (payload) {
      document.getElementById("qr-payload").value = payload;
      stopCamera();
      await submitCheckin(payload);
      return;
    }
  } catch (error) {
    showMessage(cameraMessage, "Không đọc được QR từ khung hình camera.", "error");
  } finally {
    scanning = false;
  }
  if (cameraActive) window.requestAnimationFrame(scanFrame);
}

startCameraButton.addEventListener("click", async () => {
  const nativeScannerAvailable = "BarcodeDetector" in window;
  const localScannerAvailable = typeof window.jsQR === "function";
  if (!nativeScannerAvailable && !localScannerAvailable) {
    showMessage(cameraMessage, "Bộ giải mã QR chưa tải được. Dùng ô dán QR bên dưới.", "error");
    return;
  }
  if (!navigator.mediaDevices?.getUserMedia) {
    showMessage(cameraMessage, "Camera không khả dụng. Hãy mở trang qua localhost và kiểm tra quyền camera.", "error");
    return;
  }
  try {
    detector = null;
    if (nativeScannerAvailable) {
      try {
        detector = new BarcodeDetector({ formats: ["qr_code"] });
      } catch (error) {
        detector = null;
      }
    }
    if (!detector && !localScannerAvailable) {
      showMessage(cameraMessage, "Không khởi tạo được bộ giải mã QR. Dùng ô dán QR bên dưới.", "error");
      return;
    }
    cameraStream = await navigator.mediaDevices.getUserMedia({
      audio: false,
      video: { facingMode: { ideal: "environment" } },
    });
    video.srcObject = cameraStream;
    await video.play();
    cameraActive = true;
    video.hidden = false;
    cameraPlaceholder.hidden = true;
    document.querySelector(".camera-frame").classList.add("camera-active");
    startCameraButton.disabled = true;
    stopCameraButton.disabled = false;
    showMessage(cameraMessage, "Camera đang quét. Khung hình được xử lý cục bộ; chỉ QR được phát hiện mới được gửi tới API.", "info");
    window.requestAnimationFrame(scanFrame);
  } catch (error) {
    stopCamera();
    showMessage(cameraMessage, "Không thể mở camera. Kiểm tra quyền trình duyệt và thiết bị camera.", "error");
  }
});

const checkinForm = document.getElementById("checkin-form");
const checkinButton = checkinForm.querySelector("button");
const checkinMessage = document.getElementById("checkin-message");
const checkinResponse = document.getElementById("checkin-response");

async function submitCheckin(qrPayload) {
  if (!qrPayload) return;
  setBusy(checkinButton, true);
  checkinResponse.hidden = true;
  showMessage(checkinMessage, "Đang xác thực và gửi check-in tới API AWS…");
  try {
    const body = {
      qrPayload,
      gateId: document.getElementById("gate-id").value.trim() || "gate-1",
    };
    const { payload, response } = await requestApi("/checkin", {
      method: "POST",
      body,
      operation: "checkin",
    });
    showCheckinResponse(
      "success",
      "Check-in thành công",
      `Ticket ID: ${payload.ticketId ?? "—"} · Gate: ${payload.gateId ?? body.gateId}`,
      response.status,
    );
    showMessage(checkinMessage, "API AWS xác nhận HTTP 200.", "success");
  } catch (error) {
    const duplicate = error.status === 409;
    showCheckinResponse(
      "error",
      duplicate ? "Vé đã check-in" : "Check-in không thành công",
      error.message,
      error.status ?? "—",
    );
    showMessage(checkinMessage, error.message, "error");
  } finally {
    setBusy(checkinButton, false);
  }
}

function showCheckinResponse(kind, title, detail, status) {
  checkinResponse.className = `response-card ${kind}`;
  document.getElementById("checkin-result-title").textContent = title;
  document.getElementById("checkin-result-detail").textContent = detail;
  document.getElementById("checkin-http").textContent = `HTTP ${status}`;
  checkinResponse.hidden = false;
}

checkinForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  await submitCheckin(document.getElementById("qr-payload").value.trim());
});

window.addEventListener("beforeunload", stopCamera);
