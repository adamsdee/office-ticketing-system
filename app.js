const STORAGE_KEY = "buyBetterDeskState.v3";
const LEGACY_STORAGE_KEY = "buyBetterDeskState.v2";
const SESSION_KEY = "buyBetterDeskCurrentUser.v1";
const REMEMBER_KEY = "buyBetterDeskRememberedUsername.v1";
const TREATMENT_HOURS = 24;
const REOPEN_HOURS = 24;
const API_BASE = "";
const SYNC_INTERVAL_MS = 3000;
const TIME_ZONES = [
  "Africa/Lagos",
  "Africa/Accra",
  "Africa/Nairobi",
  "Africa/Johannesburg",
  "Europe/London",
  "Europe/Paris",
  "America/New_York",
  "America/Chicago",
  "America/Los_Angeles",
  "Asia/Dubai",
  "Asia/Kolkata",
  "Asia/Shanghai",
  "Asia/Tokyo",
  "Australia/Sydney",
];

const roles = {
  super_admin: {
    label: "Super Admin",
    views: ["dashboard", "backend", "tickets", "assets", "users", "knowledge", "settings"],
    permissions: ["Full system setup", "Role access", "Ticket customization", "Asset register", "All dashboards", "All tickets", "Edit ticket history"],
  },
  admin: {
    label: "Admin",
    views: ["dashboard", "backend", "tickets", "assets", "users", "knowledge", "settings"],
    permissions: ["Ticket customization", "Asset register", "All non-superadmin activity", "People management", "Knowledge base"],
  },
  team_lead: {
    label: "Team Lead",
    views: ["dashboard", "tickets", "users", "knowledge"],
    permissions: ["Team members only", "Team tickets", "Team activity logs", "Ticket assignment"],
  },
  user: {
    label: "User",
    views: ["dashboard", "tickets", "knowledge"],
    permissions: ["Raise ticket", "Track own requests", "Reply to support", "Read knowledge base"],
  },
};

const viewLabels = {
  dashboard: "Dashboard",
  backend: "Activity Log",
  tickets: "Tickets",
  assets: "Assets",
  users: "People",
  knowledge: "Knowledge Base",
  settings: "Settings",
};

const defaultState = {
  activeView: "dashboard",
  activeTicketId: "TK-1004",
  activeArticleTitle: "How to request software access",
  activePersonId: null,
  assetSearch: "",
  assetViewMode: "table",
  assetFilters: { device: "all", status: "all", condition: "all", assignment: "all" },
  peopleViewMode: "tiles",
  peopleSearch: "",
  knowledgeSearch: "",
  ticketFilter: "all",
  editingUserId: null,
  editingAssetId: null,
  activeActivityLogId: null,
  activityLogFilters: {
    search: "",
    status: "all",
    activity: "all",
    user: "all",
    dateFrom: "",
    dateTo: "",
    sortOrder: "desc",
    page: 1,
  },
  activeHistoryTicketId: null,
  notifications: [],
  assetCounterConfig: ["Laptop", "Mobile Phone", "POS"],
  slaSettings: { treatmentHours: 24, treatmentMinutes: 0 },
  notificationSettings: {
    emailEnabled: false,
    smtpHost: "",
    smtpPort: "587",
    senderName: "BuyBetter Service Desk",
    senderEmail: "",
    recipients: "",
    emailNewTicket: true,
    emailLateTicket: true,
    emailAssignedTicket: true,
    soundEnabled: true,
  },
  timeSettings: {
    timeZone: "Africa/Lagos",
    manualEnabled: false,
    manualDateTime: "",
    manualSetAt: "",
  },
  lookups: {
    category: ["Hardware", "Software", "Network", "Access", "Facilities", "General"],
    priority: ["Critical", "High", "Medium", "Low"],
    impact: ["High", "Medium", "Low"],
    urgency: ["High", "Medium", "Low"],
    channel: ["Portal", "Email", "Phone", "Walk-in", "Teams"],
    status: ["Waiting", "Open", "Waiting for User", "Resolved", "Reopened", "Closed"],
    team: ["IT Support", "Infrastructure", "Applications", "Facilities", "HR Services", "Finance", "Operations"],
    department: ["Executive Support", "IT", "Applications", "Finance", "Operations", "Facilities", "HR"],
  },
  people: [
    makePerson("U-001", "superadmin", "", "Amara", "Okafor", "super_admin", "Executive Support", "Executive Support", "amara@buybetter.local"),
    makePerson("U-002", "admin", "", "Daniel", "Cole", "admin", "IT", "IT Support", "daniel@buybetter.local"),
    makePerson("U-007", "admin2", "", "Ada", "Nwosu", "admin", "IT", "IT Support", "ada@buybetter.local"),
    makePerson("U-003", "lead", "", "Mina", "Yusuf", "team_lead", "Applications", "Applications", "mina@buybetter.local"),
    makePerson("U-004", "tara", "", "Tara", "James", "user", "Applications", "Applications", "tara@buybetter.local", "U-003"),
    makePerson("U-005", "victor", "", "Victor", "Ade", "user", "Applications", "Applications", "victor@buybetter.local", "U-003"),
    makePerson("U-006", "nora", "", "Nora", "Bello", "user", "Finance", "Finance", "nora@buybetter.local"),
  ],
  tickets: [
    makeTicket({
      id: "TK-1001",
      title: "Laptop battery drains within one hour",
      description: "Assigned laptop loses charge quickly and interrupts field work.",
      requesterId: "U-004",
      team: "Applications",
      assignedToId: "U-002",
      category: "Hardware",
      priority: "High",
      impact: "High",
      urgency: "Medium",
      channel: "Portal",
      status: "Open",
      createdAt: "2026-06-24 09:10",
      comments: [{ authorId: "U-002", body: "Battery health report requested.", internal: false, at: "2026-06-24 10:00" }],
      history: [
        historyItem("2026-06-24 09:10", "U-004", "Created ticket"),
        historyItem("2026-06-24 10:00", "U-002", "Assigned to Daniel Cole"),
        historyItem("2026-06-24 10:05", "U-002", "Status changed from Waiting to Open when ticket was opened"),
      ],
    }),
    makeTicket({
      id: "TK-1002",
      title: "Unable to access payroll folder",
      description: "Access denied after department transfer.",
      requesterId: "U-005",
      team: "Applications",
      assignedToId: "U-003",
      category: "Access",
      priority: "Critical",
      impact: "High",
      urgency: "High",
      channel: "Email",
      status: "Open",
      createdAt: "2026-06-25 08:40",
      comments: [],
      history: [historyItem("2026-06-25 08:40", "U-005", "Created ticket"), historyItem("2026-06-25 08:45", "U-003", "Routed to Applications")],
    }),
    makeTicket({
      id: "TK-1003",
      title: "Conference room display not connecting",
      description: "HDMI and wireless display are both failing in Boardroom A.",
      requesterId: "U-006",
      team: "Facilities",
      assignedToId: null,
      category: "Facilities",
      priority: "Medium",
      impact: "Medium",
      urgency: "Medium",
      channel: "Walk-in",
      status: "Waiting for User",
      createdAt: "2026-06-25 15:05",
      comments: [{ authorId: "U-002", body: "Awaiting room availability for inspection.", internal: false, at: "2026-06-25 16:20" }],
      history: [historyItem("2026-06-25 15:05", "U-006", "Created ticket"), historyItem("2026-06-25 16:20", "U-002", "Status changed to Waiting for User")],
    }),
    makeTicket({
      id: "TK-1004",
      title: "New staff software setup",
      description: "Install accounting, VPN, and email profile for new Applications hire.",
      requesterId: "U-004",
      team: "Applications",
      assignedToId: "U-002",
      category: "Software",
      priority: "Low",
      impact: "Low",
      urgency: "Low",
      channel: "Portal",
      status: "Resolved",
      createdAt: "2026-06-23 11:30",
      treatedAt: "2026-06-24 12:15",
      comments: [{ authorId: "U-002", body: "Setup completed and verified.", internal: false, at: "2026-06-24 12:15" }],
      history: [historyItem("2026-06-23 11:30", "U-004", "Created ticket"), historyItem("2026-06-24 12:15", "U-002", "Resolved ticket")],
    }),
  ],
  assets: [
    makeAsset({
      id: "AS-1001",
      device: "Laptop",
      brandModel: "Dell Latitude 5420",
      serialNumber: "DL5420-BB-001",
      os: "Windows 11 Pro",
      status: "assigned",
      condition: "good",
      remark: "Assigned to Applications team lead.",
      currentUser: "Mina Yusuf",
      assignedDate: "2026-06-10",
      returnedDate: "",
      history: [assetHistoryItem("2026-06-10", "Mina Yusuf", "Assigned to Mina Yusuf")],
    }),
    makeAsset({
      id: "AS-1002",
      device: "Laptop",
      brandModel: "HP EliteBook 840",
      serialNumber: "HP840-BB-014",
      os: "Windows 10 Pro",
      status: "unassigned",
      condition: "fair",
      remark: "Battery replacement recommended before reassignment.",
      currentUser: "",
      assignedDate: "",
      returnedDate: "2026-06-20",
      history: [assetHistoryItem("2026-06-20", "Store", "Returned to store")],
    }),
    makeAsset({
      id: "AS-1003",
      device: "Mobile Phone",
      brandModel: "Samsung Galaxy A54",
      serialNumber: "SAMA54-BB-021",
      os: "Android 14",
      status: "assigned",
      condition: "good",
      remark: "Sales support line.",
      currentUser: "Tara James",
      assignedDate: "2026-06-12",
      returnedDate: "",
      history: [assetHistoryItem("2026-06-12", "Tara James", "Assigned to Tara James")],
    }),
    makeAsset({
      id: "AS-1004",
      device: "POS",
      brandModel: "PAX A920",
      serialNumber: "PAX920-BB-008",
      os: "Android",
      status: "unassigned",
      condition: "faulty",
      remark: "Screen flickers during startup.",
      currentUser: "",
      assignedDate: "",
      returnedDate: "",
      history: [assetHistoryItem("2026-06-22", "Support Store", "Marked faulty")],
    }),
  ],
  articles: [
    {
      title: "How to connect a device to the internet",
      category: "Network",
      visibility: "All employees",
      content: "Use this guide when your laptop, phone, or POS device is not connected to the internet.\n\n1. Confirm Wi-Fi is turned on.\n\n2. Select the approved office Wi-Fi network.\n\n3. Enter the current office Wi-Fi password carefully.\n\n4. If it says connected but there is no internet, turn Wi-Fi off and on again.\n\n5. Restart the device if the connection still does not work.\n\n6. Raise a ticket only if the device still cannot connect after these steps, and include the device name and the Wi-Fi network you tried.",
    },
    {
      title: "How to restart a system safely",
      category: "Hardware",
      visibility: "All employees",
      content: "Use this guide when your system is slow, frozen, or not responding properly.\n\n1. Save any open work if the system still responds.\n\n2. Close applications you are not using.\n\n3. Click Start, then Power, then Restart.\n\n4. Wait for the device to fully shut down and come back on.\n\n5. Sign in again and reopen the application you were using.\n\n6. If the same issue returns immediately, raise a ticket and describe what you were doing before the issue started.",
    },
    {
      title: "Basic printer troubleshooting",
      category: "Hardware",
      visibility: "All employees",
      content: "Use this guide before raising a printer ticket.\n\n1. Confirm the printer is powered on.\n\n2. Check that paper is loaded correctly.\n\n3. Check that there is no paper jam.\n\n4. Confirm your document is being sent to the correct printer.\n\n5. Restart the printer if it is not responding.\n\n6. If the issue continues, raise a ticket with the printer location, error message, and whether other users are affected.",
    },
  ],
  activityLogs: [
    activityItem("2026-06-24 09:10", "U-004", "ticket_created", "Created TK-1001"),
    activityItem("2026-06-24 10:05", "U-002", "ticket_updated", "Opened TK-1001"),
    activityItem("2026-06-25 08:40", "U-005", "ticket_created", "Created TK-1002"),
    activityItem("2026-06-25 16:20", "U-002", "ticket_updated", "Moved TK-1003 to Waiting for User"),
  ],
};

let state = loadState();
let ticketDetailOpen = false;
let lastTicketTrigger = null;
let ticketCommentDraft = { ticketId: null, internal: false, body: "" };
let activityDetailOpen = false;
let expandedKnowledgeArticleTitle = null;
let clockTimer = null;
let syncTimer = null;
const pendingTicketDeletes = new Map();
let backendAvailable = location.protocol.startsWith("http");
let backendVersion = null;
let applyingRemoteState = false;
let notificationsInitialized = false;
let knownNotificationIds = new Set();
let audioContext = null;
let csrfToken = "";
let attachmentsEnabled = false;
let syncCursor = "";
let syncInFlight = false;
let lookupOptions = {};
let lookupLists = [];
let editingLookupId = null;
let openAssetMenuId = null;
let appActionResolver = null;
const openingWaitingTicketIds = new Set();

const ticketStatusTransitions = {
  Waiting: ["Open"],
  Open: ["Waiting for User", "Resolved", "Closed"],
  "Waiting for User": ["Open", "Resolved", "Closed"],
  Resolved: ["Reopened", "Closed"],
  Reopened: ["Open", "Waiting for User", "Resolved", "Closed"],
  Closed: [],
};

function makePerson(id, username, password, firstName, lastName, role, department, team, email, leadId = "") {
  return { id, username, firstName, lastName, role, department, team, email, leadId, active: true, archived: false };
}

function makeTicket(ticket) {
  const createdAt = ticket.createdAt || nowText();
  const status = ticket.status === "In Progress" ? "Waiting" : (ticket.status || "Waiting");
  const resolvedAt = ticket.resolvedAt || (status === "Resolved" ? ticket.treatedAt || ticket.updatedAt || "" : "");
  const closedAt = ticket.closedAt || (status === "Closed" ? ticket.treatedAt || nowText() : "");
  return {
    ...ticket,
    createdAt,
    status,
    dueAt: ticket.dueAt || addHours(createdAt, TREATMENT_HOURS),
    treatedAt: ticket.treatedAt || (["Resolved", "Closed"].includes(status) ? resolvedAt || ticket.dueAt || addHours(createdAt, TREATMENT_HOURS) : ""),
    resolvedAt,
    reopenUntil: ticket.reopenUntil || ((status === "Closed" ? closedAt : resolvedAt) ? addHours(status === "Closed" ? closedAt : resolvedAt, REOPEN_HOURS) : ""),
    closedAt,
    slaPaused: ticket.slaPaused === true,
    slaPausedAt: ticket.slaPausedAt || "",
    slaPausedBy: ticket.slaPausedBy || "",
    slaPauseReason: ticket.slaPauseReason || "",
    slaPausedRemainingMs: Number(ticket.slaPausedRemainingMs || 0),
    totalPausedMs: Number(ticket.totalPausedMs || 0),
  };
}

function makeAsset(asset) {
  return {
    id: asset.id,
    device: asset.device || "",
    brandModel: asset.brandModel || "",
    serialNumber: asset.serialNumber || "",
    os: asset.os || "",
    status: (asset.status || "unassigned").toLowerCase(),
    condition: (asset.condition || "good").toLowerCase(),
    remark: asset.remark || "",
    currentUser: asset.currentUser || "",
    assignedUserId: asset.assignedUserId || asset.assigned_user_id || "",
    assignedDate: asset.assignedDate || "",
    returnedDate: asset.returnedDate || "",
    archived: asset.archived === true,
    history: asset.history?.length ? asset.history : [],
    version: Number(asset.version || 1),
  };
}

function historyItem(at, actorId, action) {
  return { at, actorId, action };
}

function assetHistoryItem(at, user, action) {
  return { at, user, action };
}

function activityItem(at, actorId, action, details) {
  return { id: `LOG-${Math.random().toString(36).slice(2, 9)}`, at, actorId, action, details };
}

function loadState() {
  const saved = localStorage.getItem(STORAGE_KEY) || localStorage.getItem(LEGACY_STORAGE_KEY);
  return saved ? normalizeState(JSON.parse(saved)) : structuredClone(defaultState);
}

function normalizeState(savedState, includePrototypeData = true) {
  const base = structuredClone(defaultState);
  const peopleSource = includePrototypeData
    ? (savedState.people?.length ? savedState.people : base.people)
    : (savedState.people || []);
  const savedPeople = peopleSource.map(normalizePerson);
  const people = includePrototypeData
    ? [...savedPeople, ...base.people.filter((defaultPerson) => !savedPeople.some((person) => person.id === defaultPerson.id))]
    : savedPeople;
  const ticketsSource = includePrototypeData
    ? (savedState.tickets?.length ? savedState.tickets : base.tickets)
    : (savedState.tickets || []);
  const assetsSource = includePrototypeData
    ? (savedState.assets?.length ? savedState.assets : base.assets)
    : (savedState.assets || []);
  const tickets = ticketsSource.map((ticket) => normalizeTicket(ticket, people));
  const assets = assetsSource.map(normalizeAsset);
  const lookups = includePrototypeData ? { ...base.lookups, ...(savedState.lookups || {}) } : (savedState.lookups || {});
  if (includePrototypeData) lookups.status = uniqueValues([...base.lookups.status, ...(lookups.status || [])]).filter((status) => status !== "In Progress");
  return {
    ...base,
    ...savedState,
    lookups,
    notificationSettings: { ...base.notificationSettings, ...(savedState.notificationSettings || {}) },
    timeSettings: { ...base.timeSettings, ...(savedState.timeSettings || {}) },
    activityLogFilters: { ...base.activityLogFilters, ...(savedState.activityLogFilters || {}) },
    slaSettings: { ...base.slaSettings, ...(savedState.slaSettings || {}) },
    assetCounterConfig: savedState.assetCounterConfig?.length ? savedState.assetCounterConfig : base.assetCounterConfig,
    people,
    tickets,
    assets,
    notifications: savedState.notifications || [],
    activityLogs: includePrototypeData
      ? (savedState.activityLogs?.length ? savedState.activityLogs : base.activityLogs)
      : (savedState.activityLogs || []),
  };
}

function normalizePerson(person) {
  const parts = (person.name || "").split(" ");
  return {
    ...person,
    firstName: person.firstName || parts[0] || "",
    lastName: person.lastName || parts.slice(1).join(" ") || "",
    department: person.department || person.team || "",
    active: person.active !== false,
    archived: person.archived === true,
  };
}

function normalizeTicket(ticket, peopleForLookup = defaultState.people) {
  const createdAt = ticket.createdAt || nowText();
  const status = ticket.status === "In Progress" ? "Waiting" : (ticket.status || "Waiting");
  const requesterId = ticket.requesterId || personByNameFromList(ticket.requester, peopleForLookup)?.id || "U-004";
  const assignedToId = ticket.assignedToId || personByNameFromList(ticket.assignedTo, peopleForLookup)?.id || null;
  const resolvedAt = ticket.resolvedAt || (status === "Resolved" ? ticket.treatedAt || ticket.updatedAt || "" : "");
  const closedAt = ticket.closedAt || (status === "Closed" ? ticket.treatedAt || ticket.updatedAt || "" : "");
  const history = (ticket.history || []).map((entry) =>
    typeof entry === "string" ? historyItem(ticket.createdAt || nowText(), assignedToId || requesterId, entry) : entry,
  );
  return {
    ...ticket,
    requesterId,
    assignedToId,
    createdAt,
    status,
    dueAt: ticket.dueAt || addHours(createdAt, TREATMENT_HOURS),
    treatedAt: ticket.treatedAt || (["Resolved", "Closed"].includes(status) ? ticket.updatedAt || ticket.dueAt : ""),
    resolvedAt,
    reopenUntil: ticket.reopenUntil || ((status === "Closed" ? closedAt : resolvedAt) ? addHours(status === "Closed" ? closedAt : resolvedAt, REOPEN_HOURS) : ""),
    closedAt,
    slaPaused: ticket.slaPaused === true,
    slaPausedAt: ticket.slaPausedAt || "",
    slaPausedBy: ticket.slaPausedBy || "",
    slaPauseReason: ticket.slaPauseReason || "",
    slaPausedRemainingMs: Number(ticket.slaPausedRemainingMs || 0),
    totalPausedMs: Number(ticket.totalPausedMs || 0),
    history,
    comments: ticket.comments || [],
    attachments: ticket.attachments || [],
  };
}

function normalizeAsset(asset) {
  return makeAsset({
    ...asset,
    brandModel: asset.brandModel || asset["brand/model"] || asset.brand || asset.model || "",
    serialNumber: asset.serialNumber || asset.serial || asset["serial number"] || "",
    currentUser: asset.currentUser || asset.user || asset["current user"] || "",
    assignedDate: asset.assignedDate || asset["assigned date"] || "",
    returnedDate: asset.returnedDate || asset["returned date"] || asset["date returned"] || "",
    history: (asset.history || asset.assetUserHistory || asset["asset user history"] || []).map((entry) =>
      typeof entry === "string" ? assetHistoryItem(nowText(), asset.currentUser || "", entry) : entry,
    ),
  });
}

function saveState() {
  const localOnlyState = {
    activeView: state.activeView,
    activeTicketId: state.activeTicketId,
    activeArticleTitle: state.activeArticleTitle,
    activePersonId: state.activePersonId,
    assetSearch: state.assetSearch,
    assetViewMode: state.assetViewMode,
    assetFilters: state.assetFilters,
    peopleViewMode: state.peopleViewMode,
    peopleSearch: state.peopleSearch,
    knowledgeSearch: state.knowledgeSearch,
    ticketFilter: state.ticketFilter,
    activityLogFilters: state.activityLogFilters,
    slaSettings: state.slaSettings,
  };
  localStorage.setItem(STORAGE_KEY, JSON.stringify(localOnlyState));
}

function byId(id) {
  return document.getElementById(id);
}

function currentUser() {
  const userId = sessionStorage.getItem(SESSION_KEY);
  return state.people.find((person) => person.id === userId && person.active && !person.archived) || null;
}

function currentRole() {
  return currentUser()?.role || "user";
}

function canManage() {
  return ["super_admin", "admin"].includes(currentRole());
}

function canPermanentlyDelete() {
  return currentRole() === "super_admin";
}

function canEditUser(person) {
  if (!canManage()) return false;
  if (currentRole() === "admin" && person.role === "super_admin") return false;
  return true;
}

function canArchiveOrDeleteUser(person) {
  if (!canEditUser(person)) return false;
  return person.id !== currentUser()?.id;
}

function canWorkTickets() {
  return ["super_admin", "admin", "team_lead"].includes(currentRole());
}

function teamMemberIdsForLead(leadId) {
  return state.people
    .filter((person) => person.active && !person.archived && person.leadId === leadId && person.role === "user")
    .map((person) => person.id);
}

function visiblePeople() {
  const user = currentUser();
  if (!user) return [];
  if (canManage()) return state.people;
  if (user.role === "team_lead") return state.people.filter((person) => person.active && !person.archived && person.leadId === user.id && person.role === "user");
  return [user];
}

function visibleActivityLogs() {
  const user = currentUser();
  if (!user) return [];
  if (user.role === "super_admin") return state.activityLogs;
  if (user.role === "admin") return state.activityLogs.filter((log) => personById(log.actorId)?.role !== "super_admin");
  if (user.role === "team_lead") {
    const ids = [user.id, ...visiblePeople().map((person) => person.id)];
    return state.activityLogs.filter((log) => ids.includes(log.actorId));
  }
  return state.activityLogs.filter((log) => log.actorId === user.id);
}

function filteredActivityLogs(logs = visibleActivityLogs()) {
  const filters = state.activityLogFilters || defaultState.activityLogFilters;
  const search = filters.search.trim().toLowerCase();
  const dateFrom = parseActivityDate(filters.dateFrom);
  const dateTo = parseActivityDate(filters.dateTo);
  return logs.filter((log) => {
    const actorName = personName(log.actorId);
    const searchable = [log.id, log.at, formatActionName(log.action), log.action, log.details, actorName].join(" ").toLowerCase();
    const logTime = parseActivityDate(log.at);
    const statusText = `${log.action} ${log.details}`.toLowerCase();
    if (search && !searchable.includes(search)) return false;
    if (filters.status !== "all" && !statusText.includes(filters.status.toLowerCase())) return false;
    if (filters.activity !== "all" && log.action !== filters.activity) return false;
    if (filters.user !== "all" && log.actorId !== filters.user) return false;
    if (dateFrom && (!logTime || logTime < dateFrom)) return false;
    if (dateTo && (!logTime || logTime > dateTo)) return false;
    return true;
  });
}

function parseActivityDate(value) {
  if (!value) return null;
  const parsed = new Date(String(value).replace(" ", "T"));
  return Number.isNaN(parsed.getTime()) ? null : parsed;
}

function visibleTickets() {
  processResolvedTicketClosures();
  let tickets = scopedTickets();
  if (state.ticketFilter !== "all") {
    tickets = tickets.filter((ticket) => ticket.status.toLowerCase().replaceAll(" ", "_") === state.ticketFilter);
  }
  const term = byId("ticketSearch")?.value?.trim().toLowerCase();
  if (term) {
    tickets = tickets.filter((ticket) => {
      const requester = personName(ticket.requesterId);
      const assigned = personName(ticket.assignedToId, "Unassigned");
      return `${Object.values(ticket).join(" ")} ${requester} ${assigned}`.toLowerCase().includes(term);
    });
  }
  return tickets.sort(ticketCreatedSort);
}

function scopedTickets() {
  const user = currentUser();
  if (!user) return [];
  let tickets = state.tickets.filter((ticket) => !pendingTicketDeletes.has(ticket.id));
  if (user.role === "user") tickets = tickets.filter((ticket) => ticket.requesterId === user.id);
  if (user.role === "team_lead") {
    const memberIds = teamMemberIdsForLead(user.id);
    tickets = tickets.filter((ticket) => ticket.requesterId === user.id || memberIds.includes(ticket.requesterId) || ticket.assignedToId === user.id);
  }
  return tickets;
}

function ticketCreatedSort(a, b) {
  const createdDifference = dateFromText(b.createdAt).getTime() - dateFromText(a.createdAt).getTime();
  return createdDifference || String(b.displayId || b.id).localeCompare(String(a.displayId || a.id), undefined, { numeric: true });
}

function priorityRank(priority) {
  return { Critical: 0, High: 1, Medium: 2, Low: 3 }[priority] ?? 4;
}

function isActiveTicket(ticket) {
  return !["Resolved", "Closed"].includes(ticket.status);
}

async function init() {
  bindEvents();
  renderDemoUsers();
  const remembered = localStorage.getItem(REMEMBER_KEY);
  if (remembered) {
    byId("loginUsername").value = remembered;
    byId("rememberMe").checked = true;
  }
  showLogin();
  await hydrateFromBackend();
}

async function hydrateFromBackend() {
  if (!backendAvailable) return;
  try {
    csrfToken = readCookie("buybetter_csrf");
    const response = await fetch(`${API_BASE}/api/bootstrap`, { cache: "no-store", credentials: "same-origin" });
    if (response.status === 401 || response.status === 403) return showLogin();
    if (!response.ok) throw new Error("Backend unavailable");
    applyBootstrap(await response.json());
    startRealtimeSync();
  } catch (error) {
    byId("loginError").textContent = "The service is currently unavailable. Please try again.";
  }
}

function startRealtimeSync() {
  if (!backendAvailable || syncTimer) return;
  syncTimer = setInterval(fetchRealtimeUpdates, SYNC_INTERVAL_MS);
}

function stopRealtimeSync() {
  if (syncTimer) clearInterval(syncTimer);
  syncTimer = null;
  syncCursor = "";
  syncInFlight = false;
}

async function fetchRealtimeUpdates() {
  if (!backendAvailable || syncInFlight || !syncCursor) return;
  syncInFlight = true;
  try {
    const response = await fetch(`${API_BASE}/api/sync?since=${encodeURIComponent(syncCursor)}`, { cache: "no-store", credentials: "same-origin" });
    if (response.status === 401) return logout(false);
    if (!response.ok) throw new Error("Incremental synchronization failed");
    applyIncrementalSync(await response.json());
  } catch (_error) {
    // Keep the interval alive; transient network and proxy failures should recover automatically.
  } finally {
    syncInFlight = false;
  }
}

function mergeRecords(existing, changed) {
  const records = new Map((existing || []).map((item) => [item.id, item]));
  (changed || []).forEach((item) => records.set(item.id, item));
  return [...records.values()];
}

function applyIncrementalSync(payload) {
  const archivedAssets = new Set(payload.archivedAssetIds || []);
  const archivedArticles = new Set(payload.archivedArticleIds || []);
  const settingsUpdate = payload.settings || {};
  const hasRenderableChanges = Boolean(
    payload.people?.length || payload.tickets?.length || payload.assets?.length || payload.articles?.length || payload.archivedArticleIds?.length
    || payload.archivedAssetIds?.length || payload.activityLogs?.length || payload.lookups !== null
    || payload.settings !== null || payload.notifications?.length
  );
  syncCursor = payload.serverTime || syncCursor;
  if (!hasRenderableChanges) return;
  applyingRemoteState = true;
  if (payload.lookupOptions !== null && payload.lookupOptions !== undefined) lookupOptions = payload.lookupOptions;
  if (settingsUpdate.lookupLists) lookupLists = settingsUpdate.lookupLists;
  state = normalizeState({
    ...state,
    people: mergeRecords(state.people, payload.people),
    tickets: mergeRecords(state.tickets, payload.tickets),
    assets: mergeRecords(state.assets.filter((item) => !archivedAssets.has(item.id)), payload.assets),
    articles: mergeRecords(state.articles.filter((item) => !archivedArticles.has(item.id)), payload.articles),
    lookups: payload.lookups || state.lookups,
    activityLogs: mergeRecords(state.activityLogs, payload.activityLogs).slice(-250),
    notifications: mergeRecords(state.notifications, payload.notifications).slice(-100),
    notificationSettings: settingsUpdate.notificationSettings || state.notificationSettings,
    timeSettings: settingsUpdate.timeSettings || state.timeSettings,
    assetCounterConfig: settingsUpdate.assetCounterConfig || state.assetCounterConfig,
    slaSettings: settingsUpdate.slaSettings || state.slaSettings,
  }, false);
  localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
  applyingRemoteState = false;
  if (currentUser()) renderCurrentView();
}

function applyBootstrap(payload) {
  const userId = payload.currentUser.id;
  const localUiState = {
    assetSearch: state.assetSearch || "",
    assetViewMode: state.assetViewMode || "table",
    assetFilters: { ...defaultState.assetFilters, ...(state.assetFilters || {}) },
    peopleSearch: state.peopleSearch || "",
    knowledgeSearch: state.knowledgeSearch || "",
    activityLogFilters: { ...defaultState.activityLogFilters, ...(state.activityLogFilters || {}) },
  };
  applyingRemoteState = true;
  attachmentsEnabled = payload.capabilities?.attachments === true;
  lookupOptions = payload.lookupOptions || {};
  lookupLists = payload.lookupLists || [];
  syncCursor = payload.serverTime || new Date().toISOString();
  state = {
    ...normalizeState({
      ...state,
      people: payload.people,
      tickets: payload.tickets,
      assets: payload.assets,
      articles: payload.articles,
      lookups: payload.lookups,
      activityLogs: payload.activityLogs,
      notifications: payload.notifications,
      notificationSettings: payload.notificationSettings,
      timeSettings: payload.timeSettings,
      assetCounterConfig: payload.assetCounterConfig,
      slaSettings: payload.slaSettings,
    }, false),
    ...localUiState,
  };
  localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
  applyingRemoteState = false;
    if (userId && state.people.some((person) => person.id === userId && person.active && !person.archived)) {
    sessionStorage.setItem(SESSION_KEY, userId);
    showApp();
  } else {
    sessionStorage.removeItem(SESSION_KEY);
    renderDemoUsers();
    showLogin();
  }
}

function bindEvents() {
  bindTooltips();
  window.addEventListener("pagehide", () => {
    pendingTicketDeletes.forEach((finish) => finish());
  });
  byId("loginButton").addEventListener("click", login);
  byId("showLoginPassword").addEventListener("change", () => {
    byId("loginPassword").type = byId("showLoginPassword").checked ? "text" : "password";
  });
  byId("loginPassword").addEventListener("keydown", (event) => {
    if (event.key === "Enter") login();
  });
  byId("forgotPassword").addEventListener("click", requestPasswordReset);
  byId("logoutButton").addEventListener("click", logout);
  byId("openMonthlyReport").addEventListener("click", openMonthlyReportDialog);
  byId("downloadMonthlyReport").addEventListener("click", downloadMonthlyReport);
  byId("brandHomeButton").addEventListener("click", () => {
    closeMobileMenu();
    closeNotifications();
    switchView("dashboard");
  });
  byId("savePasswordChange").addEventListener("click", changeRequiredPassword);
  byId("showPasswordChange").addEventListener("change", () => {
    const type = byId("showPasswordChange").checked ? "text" : "password";
    ["currentPassword", "newPassword", "confirmNewPassword"].forEach((id) => { byId(id).type = type; });
  });
  byId("newTicketTop").addEventListener("click", openTicketDialog);
  byId("resetDemo").addEventListener("click", resetDemoData);
  byId("globalSearch").addEventListener("input", renderGlobalSearchResults);
  byId("globalSearch").addEventListener("focus", renderGlobalSearchResults);
  byId("globalSearch").addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
      const firstResult = byId("globalSearchResults").querySelector("[data-global-result]");
      if (firstResult) openGlobalSearchResult(firstResult.dataset.globalResult);
    }
    if (event.key === "Escape") closeGlobalSearchResults();
  });
  byId("globalSearchResults").addEventListener("click", (event) => {
    const result = event.target.closest("[data-global-result]");
    if (result) openGlobalSearchResult(result.dataset.globalResult);
  });
  byId("ticketSearch").addEventListener("input", renderTickets);
  byId("ticketSearchButton").addEventListener("click", renderTickets);
  byId("ticketSearch").addEventListener("keydown", (event) => {
    if (event.key === "Enter") renderTickets();
  });
  byId("closeTicketDetail").addEventListener("click", closeTicketDetailLayer);
  byId("ticketDetailLayer").querySelector("[data-close-ticket-detail]").addEventListener("click", closeTicketDetailLayer);
  byId("closeActivityDetail").addEventListener("click", closeActivityDetailLayer);
  byId("activityDetailLayer").querySelector("[data-close-activity-detail]").addEventListener("click", closeActivityDetailLayer);
  byId("saveTicket").addEventListener("click", saveTicket);
  byId("ticketCreateAttachment").addEventListener("change", renderSelectedTicketAttachment);
  byId("removeTicketCreateAttachment").addEventListener("click", clearSelectedTicketAttachment);
  byId("addAsset").addEventListener("click", openCreateAssetDialog);
  byId("saveAsset").addEventListener("click", saveAsset);
  byId("assetStatus").addEventListener("change", updateAssetRequiredState);
  byId("assetSearch").addEventListener("input", () => {
    state.assetSearch = byId("assetSearch").value.trim();
    renderAssets();
  });
  byId("assetFilterToggle").addEventListener("click", toggleAssetFilters);
  byId("resetAssetFilters").addEventListener("click", resetAssetFilters);
  ["assetDeviceFilter", "assetStatusFilter", "assetConditionFilter", "assetAssignmentFilter"].forEach((id) => {
    byId(id).addEventListener("change", updateAssetFilters);
  });
  byId("assetViewMode").addEventListener("change", () => {
    state.assetViewMode = byId("assetViewMode").value;
    saveState();
    renderAssets();
  });
  byId("bulkUploadAssets").addEventListener("click", () => byId("assetUploadInput").click());
  byId("assetUploadInput").addEventListener("change", importAssetRegister);
  byId("downloadAssets").addEventListener("click", downloadAssetRegister);
  byId("customizeAssetCounters").addEventListener("click", customizeAssetCounters);
  byId("addLookup").addEventListener("click", () => openLookupDialog());
  byId("saveLookup").addEventListener("click", saveLookup);
  byId("lookupAction").addEventListener("change", updateLookupDialogFields);
  byId("addUser").addEventListener("click", openCreateUserDialog);
  byId("saveUser").addEventListener("click", saveUserProfile);
  byId("showUserPassword").addEventListener("change", toggleUserPasswordVisibility);
  byId("userPassword").addEventListener("input", updateUserPasswordCriteria);
  byId("bulkUploadPeople").addEventListener("click", () => byId("peopleUploadInput").click());
  byId("downloadPeopleTemplate").addEventListener("click", downloadPeopleTemplate);
  byId("peopleUploadInput").addEventListener("change", importPeopleRegister);
  byId("peopleSearch").addEventListener("input", () => {
    state.peopleSearch = byId("peopleSearch").value.trim();
    renderPeople();
  });
  byId("peopleViewMode").addEventListener("change", () => {
    state.peopleViewMode = byId("peopleViewMode").value;
    saveState();
    renderPeople();
  });
  byId("closePeopleDetail").addEventListener("click", closePeopleDetailLayer);
  byId("closeAppAction").addEventListener("click", () => settleAppAction(null));
  byId("cancelAppAction").addEventListener("click", () => settleAppAction(null));
  byId("confirmAppAction").addEventListener("click", confirmCurrentAppAction);
  byId("appActionDialog").addEventListener("cancel", (event) => {
    event.preventDefault();
    settleAppAction(null);
  });
  document.querySelectorAll("[data-notification-toggle]").forEach((button) => button.addEventListener("click", toggleNotifications));
  byId("mobileMenuToggle").addEventListener("click", toggleMobileMenu);
  document.querySelectorAll(".metric-toggle").forEach((button) => button.addEventListener("click", toggleMetricDropdown));
  document.addEventListener("click", closeNotificationsFromOutside);
  document.addEventListener("click", closeMobileMenuFromOutside);
  document.addEventListener("click", closeMetricDropdownsFromOutside);
  document.addEventListener("click", closeAssetMenusFromOutside);
  document.addEventListener("click", closeAssetFiltersFromOutside);
  document.addEventListener("click", closeArticleMenusFromOutside);
  window.addEventListener("scroll", () => closeOtherAssetMenus(), { capture: true, passive: true });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      if (byId("appActionDialog").open) return;
      closePeopleDetailLayer();
      closeTicketDetailLayer();
      closeActivityDetailLayer();
      closeMobileMenu();
      closeMetricDropdowns();
    }
  });
  byId("addArticle").addEventListener("click", createKnowledgeArticle);
  byId("saveArticle").addEventListener("click", saveKnowledgeArticle);
  byId("knowledgeSearch").addEventListener("input", () => {
    state.knowledgeSearch = byId("knowledgeSearch").value.trim();
    renderKnowledge();
  });
  byId("knowledgeSearch").addEventListener("focus", renderKnowledgeSuggestions);
  byId("knowledgeSuggestions").addEventListener("click", (event) => {
    const suggestion = event.target.closest("[data-knowledge-suggestion]");
    if (!suggestion) return;
    state.knowledgeSearch = suggestion.dataset.knowledgeSuggestion;
    renderKnowledge();
  });
  document.addEventListener("click", closeKnowledgeSuggestionsFromOutside);
  document.addEventListener("click", closeGlobalSearchFromOutside);
  byId("downloadLogs").addEventListener("click", downloadVisibleLogs);
  byId("activityFilterToggle").addEventListener("click", (event) => {
    event.stopPropagation();
    toggleActivityFilterDropdown();
  });
  byId("activityFilterDropdown").addEventListener("click", (event) => event.stopPropagation());
  byId("activitySearchButton").addEventListener("click", applyActivitySearch);
  byId("activitySortOrder").addEventListener("change", () => {
    state.activityLogFilters.sortOrder = byId("activitySortOrder").value;
    state.activityLogFilters.page = 1;
    saveState();
    renderBackend();
  });
  byId("activitySearch").addEventListener("input", () => {
    state.activityLogFilters.search = byId("activitySearch").value.trim();
  });
  ["activityStatusFilter", "activityActionFilter", "activityUserFilter"].forEach((id) => {
    byId(id).addEventListener("change", updateActivityFilterDraft);
  });
  ["activityDateFrom", "activityDateTo"].forEach((id) => {
    byId(id).addEventListener("input", updateActivityFilterDraft);
    byId(id).addEventListener("change", updateActivityFilterDraft);
  });
  byId("activitySearch").addEventListener("keydown", (event) => {
    if (event.key === "Enter") applyActivitySearch();
  });
  byId("applyActivityFilters").addEventListener("click", applyActivityFilters);
  document.addEventListener("click", closeActivityFilterDropdown);
  byId("editHistory").addEventListener("click", editActiveHistory);
  byId("downloadHistory").addEventListener("click", downloadActiveHistory);
  byId("saveEmailSettings").addEventListener("click", saveEmailSettings);
  byId("testEmailSetup").addEventListener("click", testEmailSetup);
  byId("saveTimeSettings").addEventListener("click", saveTimeSettings);
  byId("resetTimeSettings").addEventListener("click", resetTimeSettings);
  byId("saveSlaSettings").addEventListener("click", saveSlaSettings);
  byId("manualTimeEnabled").addEventListener("change", () => {
    byId("manualDateTime").disabled = !canManage() || !byId("manualTimeEnabled").checked;
  });
  byId("playChim").addEventListener("click", playNotificationSound);
  bindMinimizableDialogs();
  document.querySelectorAll("[data-view-jump]").forEach((button) => button.addEventListener("click", () => switchView(button.dataset.viewJump)));
}

function bindMinimizableDialogs() {
  document.querySelectorAll("dialog").forEach((dialog) => {
    dialog.addEventListener("click", (event) => {
      if (event.target === dialog) minimizeDialog(dialog);
    });
    dialog.addEventListener("cancel", (event) => {
      event.preventDefault();
      minimizeDialog(dialog);
    });
    dialog.querySelectorAll("[value='cancel']").forEach((button) => {
      button.addEventListener("click", () => clearDialogDraft(dialog));
    });
  });
}

function minimizeDialog(dialog) {
  dialog.dataset.minimized = "true";
  dialog.close("minimized");
}

function clearDialogDraft(dialog) {
  delete dialog.dataset.minimized;
  delete dialog.dataset.context;
}

function showDialog(dialogId, context = "") {
  const dialog = byId(dialogId);
  if (context) dialog.dataset.context = context;
  if (!dialog.open) dialog.showModal();
}

function renderDemoUsers() {
  byId("demoUsers").innerHTML = `<p class="meta">Sign in with your assigned service desk account.</p>`;
}

async function login() {
  const username = byId("loginUsername").value.trim().toLowerCase();
  const password = byId("loginPassword").value;
  byId("loginError").textContent = "";
  if (!username) {
    byId("loginError").textContent = "Username is required.";
    byId("loginUsername").focus();
    return;
  }
  if (!password) {
    byId("loginError").textContent = "Password is required.";
    byId("loginPassword").focus();
    return;
  }
  try {
    const payload = await apiRequest("/api/auth/login", { method: "POST", body: JSON.stringify({ username, password }) });
    csrfToken = payload.csrf_token;
    if (byId("rememberMe").checked) localStorage.setItem(REMEMBER_KEY, username);
    else localStorage.removeItem(REMEMBER_KEY);
    const user = normalizePerson({
      ...payload.user,
      firstName: payload.user.first_name,
      lastName: payload.user.last_name,
      leadId: payload.user.lead_id || "",
      mustChangePassword: payload.user.must_change_password,
    });
    state.people = [user];
    sessionStorage.setItem(SESSION_KEY, user.id);
    if (user.mustChangePassword) {
      byId("currentPassword").value = "";
      byId("newPassword").value = "";
      byId("confirmNewPassword").value = "";
      byId("showPasswordChange").checked = false;
      ["currentPassword", "newPassword", "confirmNewPassword"].forEach((id) => { byId(id).type = "password"; });
      byId("passwordChangeError").textContent = "";
      byId("passwordChangeDialog").showModal();
      return;
    }
    await hydrateFromBackend();
  } catch (error) {
    byId("loginError").textContent = error.message;
  }
}

async function logout(callBackend = true) {
  if (callBackend) {
    await Promise.all([...pendingTicketDeletes.values()].map((finish) => finish()));
    await apiRequest("/api/auth/logout", { method: "POST" }).catch(() => null);
  }
  sessionStorage.removeItem(SESSION_KEY);
  csrfToken = "";
  byId("loginPassword").value = "";
  showLogin();
}

async function changeRequiredPassword() {
  const currentPassword = byId("currentPassword").value;
  const newPassword = byId("newPassword").value;
  const confirmation = byId("confirmNewPassword").value;
  if (newPassword !== confirmation) {
    byId("passwordChangeError").textContent = "The new passwords do not match.";
    return;
  }
  try {
    await apiRequest("/api/auth/change-password", {
      method: "POST",
      body: JSON.stringify({ current_password: currentPassword, new_password: newPassword }),
    });
    byId("passwordChangeDialog").close();
    await hydrateFromBackend();
  } catch (error) {
    byId("passwordChangeError").textContent = error.message;
  }
}

function showLogin() {
  stopRealtimeSync();
  stopClock();
  notificationsInitialized = false;
  knownNotificationIds = new Set();
  byId("loginScreen").classList.remove("is-hidden");
  byId("loginPassword").type = "password";
  byId("showLoginPassword").checked = false;
  byId("appShell").classList.add("is-hidden");
}

function showApp() {
  byId("loginScreen").classList.add("is-hidden");
  byId("appShell").classList.remove("is-hidden");
  const user = currentUser();
  byId("resetDemo").classList.add("is-hidden");
  byId("signedInName").textContent = fullName(user);
  byId("signedInRole").textContent = `${roles[user.role].label} | ${user.department}`;
  if (!roles[user.role].views.includes(state.activeView)) state.activeView = "dashboard";
  startClock();
  renderNav();
  renderCurrentView();
}

function resetDemoData() {
  notify("Demo resets are disabled on the production backend.");
}

async function requestPasswordReset() {
  const identity = byId("loginUsername").value.trim();
  if (!identity) {
    byId("loginError").textContent = "Enter your username or email first.";
    return;
  }
  try {
    const response = await apiRequest("/api/auth/request-password-reset", {
      method: "POST", body: JSON.stringify({ identity }),
    });
    byId("loginError").textContent = response.message;
  } catch (error) {
    byId("loginError").textContent = error.message;
  }
}

function renderNav() {
  const user = currentUser();
  if (!user) return;
  byId("nav").innerHTML = roles[user.role].views
    .map((view) => `<button type="button" class="${state.activeView === view ? "active" : ""}" data-view="${view}">${viewLabels[view]}</button>`)
    .join("");
  byId("nav").querySelectorAll("button").forEach((button) => button.addEventListener("click", () => {
    closeMobileMenu();
    switchView(button.dataset.view);
  }));
}

function toggleMobileMenu(event) {
  event.stopPropagation();
  closeNotifications();
  const sidebar = document.querySelector(".sidebar");
  const willOpen = !sidebar.classList.contains("mobile-menu-open");
  sidebar.classList.toggle("mobile-menu-open", willOpen);
  byId("mobileMenuToggle").setAttribute("aria-expanded", String(willOpen));
  byId("mobileMenuToggle").setAttribute("aria-label", willOpen ? "Close navigation menu" : "Open navigation menu");
}

function closeMobileMenu() {
  document.querySelector(".sidebar")?.classList.remove("mobile-menu-open");
  byId("mobileMenuToggle")?.setAttribute("aria-expanded", "false");
  byId("mobileMenuToggle")?.setAttribute("aria-label", "Open navigation menu");
}

function closeMobileMenuFromOutside(event) {
  if (event.target.closest(".sidebar")) return;
  closeMobileMenu();
}

function toggleMetricDropdown(event) {
  event.stopPropagation();
  const dropdown = event.currentTarget.closest(".metric-dropdown");
  const willOpen = !dropdown.classList.contains("is-open");
  closeMetricDropdowns();
  dropdown.classList.toggle("is-open", willOpen);
  event.currentTarget.setAttribute("aria-expanded", String(willOpen));
}

function closeMetricDropdowns() {
  document.querySelectorAll(".metric-dropdown.is-open").forEach((dropdown) => dropdown.classList.remove("is-open"));
  document.querySelectorAll(".metric-toggle[aria-expanded='true']").forEach((button) => button.setAttribute("aria-expanded", "false"));
}

function closeMetricDropdownsFromOutside(event) {
  if (event.target.closest(".metric-dropdown")) return;
  closeMetricDropdowns();
}

function switchView(view) {
  const user = currentUser();
  if (!roles[user.role].views.includes(view)) return;
  closeMetricDropdowns();
  state.activeView = view;
  saveState();
  renderNav();
  renderCurrentView();
}

function globalSearchResults(query) {
  const term = query.trim().toLowerCase();
  if (term.length < 2) return [];
  const matches = (values) => values.filter(Boolean).join(" ").toLowerCase().includes(term);
  const results = [];

  scopedTickets().forEach((ticket) => {
    if (matches([JSON.stringify(ticket), personName(ticket.requesterId), personName(ticket.assignedToId)])) {
      results.push({ key: `ticket:${ticket.id}`, type: "Ticket", title: `${ticket.id} · ${ticket.title}`, meta: `${ticket.status} · ${personName(ticket.requesterId)}` });
    }
  });
  visiblePeople().forEach((person) => {
    if (matches([JSON.stringify(person), fullName(person), roles[person.role]?.label])) {
      results.push({ key: `person:${person.id}`, type: "User", title: fullName(person), meta: `${person.email} · ${person.department || "No department"}` });
    }
  });
  state.assets.filter((asset) => !asset.archived).forEach((asset) => {
    if (matches([JSON.stringify(asset), asset.currentUser])) {
      results.push({ key: `asset:${asset.id}`, type: "Asset", title: `${asset.device} · ${asset.brandModel}`, meta: `${asset.serialNumber} · ${asset.status}` });
    }
  });
  state.articles.map(normalizeArticle).filter((article) => canManage() || article.published !== false).forEach((article) => {
    if (matches([article.title, article.category, article.visibility, article.content])) {
      results.push({ key: `article:${encodeURIComponent(article.title)}`, type: "Knowledge", title: article.title, meta: `${article.category} · ${article.visibility}` });
    }
  });
  visibleActivityLogs().forEach((log) => {
    if (matches([log.id, log.at, log.action, formatActionName(log.action), log.details, personName(log.actorId)])) {
      results.push({ key: `log:${log.id}`, type: "Activity", title: formatActionName(log.action), meta: `${personName(log.actorId)} · ${formatDisplayDateTime(log.at)}` });
    }
  });
  if (canManage()) {
    Object.entries(lookupOptions).forEach(([kind, options]) => {
      (options || []).forEach((option) => {
        const value = typeof option === "string" ? option : option.value;
        if (matches([kind, value])) results.push({ key: `setting:${encodeURIComponent(kind)}`, type: "Setting", title: value, meta: `${formatActionName(kind)} option` });
      });
    });
  }
  return results.slice(0, 30);
}

function renderGlobalSearchResults() {
  const input = byId("globalSearch");
  const container = byId("globalSearchResults");
  const query = input.value;
  const results = globalSearchResults(query);
  if (query.trim().length < 2) {
    closeGlobalSearchResults();
    return;
  }
  container.innerHTML = results.map((result, index) => `<button class="global-search-result" type="button" role="option" data-global-result="${escapeAttribute(result.key)}">
    <span class="global-search-result-icon" aria-hidden="true">${globalSearchResultIcon(result.type)}</span>
    <span><strong>${escapeHtml(result.title)}</strong><small>${escapeHtml(result.meta)}</small></span>
    <em>${escapeHtml(result.type)}</em>
  </button>`).join("") || emptyState("No matching records found.");
  container.classList.remove("is-hidden");
  input.setAttribute("aria-expanded", "true");
}

function globalSearchResultIcon(type) {
  const icons = { Ticket: "#", User: "U", Asset: "A", Knowledge: "K", Activity: "L", Setting: "S" };
  return icons[type] || "·";
}

function openGlobalSearchResult(key) {
  const [type, ...idParts] = String(key).split(":");
  const id = idParts.join(":");
  byId("globalSearch").value = "";
  closeGlobalSearchResults();
  if (type === "ticket") {
    state.activeTicketId = id;
    ticketDetailOpen = true;
    state.ticketFilter = "all";
    byId("ticketSearch").value = "";
    switchView("tickets");
  } else if (type === "person") {
    state.peopleSearch = "";
    switchView("users");
    openPeopleDetailLayer(id);
  } else if (type === "asset") {
    const asset = state.assets.find((item) => item.id === id);
    state.assetSearch = asset?.serialNumber || asset?.device || id;
    switchView("assets");
  } else if (type === "article") {
    const title = decodeURIComponent(id);
    state.knowledgeSearch = "";
    state.activeArticleTitle = title;
    expandedKnowledgeArticleTitle = title;
    switchView("knowledge");
  } else if (type === "log") {
    state.activityLogFilters.search = "";
    switchView("backend");
    selectActivityLog(id);
  } else if (type === "setting") {
    switchView("settings");
  }
}

function closeGlobalSearchResults() {
  byId("globalSearchResults").classList.add("is-hidden");
  byId("globalSearch").setAttribute("aria-expanded", "false");
}

function closeGlobalSearchFromOutside(event) {
  if (event.target.closest(".global-search-wrap")) return;
  closeGlobalSearchResults();
}

function renderCurrentView() {
  document.querySelectorAll(".view").forEach((view) => view.classList.remove("active-view"));
  byId(`view-${state.activeView}`).classList.add("active-view");
  const managerDashboardActive = canManage() && state.activeView === "dashboard";
  byId("pageTitle").textContent = viewLabels[state.activeView];
  byId("pageTitle").classList.toggle("is-hidden", ["dashboard", "backend", "tickets", "assets", "users", "knowledge", "settings"].includes(state.activeView));
  byId("globalSearchWrap").classList.toggle("is-hidden", !managerDashboardActive);
  if (!managerDashboardActive) closeGlobalSearchResults();
  byId("newTicketTop").hidden = state.activeView === "settings" || state.activeView === "backend";
  byId("monthlyReportCard").hidden = !canManage();
  byId("monthlyReportCard").classList.toggle("is-hidden", !canManage());
  byId("resetDemo").hidden = !canManage();
  renderClock();
  renderDashboard();
  renderTickets();
  renderAssets();
  renderPeople();
  renderKnowledge();
  renderSettings();
  renderBackend();
  renderNotifications();
}

function renderClock() {
  const now = appNow();
  const timeZone = state.timeSettings?.timeZone || Intl.DateTimeFormat().resolvedOptions().timeZone;
  const time = formatDisplayTime(now);
  const date = formatDisplayDate(now);
  const markup = `<strong>${time}</strong><span>${date} | ${timeZone}</span>`;
  byId("dashboardClock").innerHTML = markup;
  byId("assetClock").innerHTML = markup;
  byId("backendClock").innerHTML = `<span class="welcome-date-icon" aria-hidden="true"><svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2" /></svg></span><span><strong>${escapeHtml(time)}</strong><b class="welcome-date-separator" aria-hidden="true">|</b>${escapeHtml(date)}</span>`;
  if (byId("dashboardWelcomeDate")) {
    byId("dashboardWelcomeDate").innerHTML = `<span class="welcome-date-icon" aria-hidden="true"><svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2" /></svg></span><span><strong>${escapeHtml(time)}</strong><b class="welcome-date-separator" aria-hidden="true">|</b>${escapeHtml(date)}</span>`;
  }
}

function readCookie(name) {
  const prefix = `${encodeURIComponent(name)}=`;
  const item = document.cookie.split("; ").find((part) => part.startsWith(prefix));
  return item ? decodeURIComponent(item.slice(prefix.length)) : "";
}

async function apiRequest(path, options = {}) {
  const isForm = options.body instanceof FormData;
  const headers = { ...(options.body && !isForm ? { "Content-Type": "application/json" } : {}), ...(options.headers || {}) };
  if (!['GET', 'HEAD'].includes((options.method || 'GET').toUpperCase())) headers["X-CSRF-Token"] = csrfToken || readCookie("buybetter_csrf");
  const response = await fetch(`${API_BASE}${path}`, { credentials: "same-origin", ...options, headers });
  if (!response.ok) {
    const payload = await response.json().catch(() => ({}));
    throw new Error(apiErrorMessage(payload.detail));
  }
  return response.status === 204 ? null : response.json();
}

function apiErrorMessage(detail) {
  if (typeof detail === "string" && detail.trim()) return detail;
  if (Array.isArray(detail)) {
    const messages = detail
      .map((item) => {
        if (typeof item === "string") return item;
        const field = item?.loc?.at?.(-1);
        if (field === "password" && item?.type === "string_too_short") return "Password is required.";
        const label = typeof field === "string" ? `${titleCase(field.replaceAll("_", " "))}: ` : "";
        return item?.msg ? `${label}${item.msg}` : "";
      })
      .filter(Boolean);
    if (messages.length) return messages.join(" ");
  }
  if (detail && typeof detail === "object" && typeof detail.message === "string") return detail.message;
  return "The request could not be completed.";
}

function notificationItems() {
  return (state.notifications || []).filter((item) => !item.readAt).sort((a, b) => new Date(b.createdAt) - new Date(a.createdAt));
}

function renderNotifications() {
  const items = notificationItems();
  const dropdown = byId("notificationDropdown");
  const newItems = items.filter((item) => !knownNotificationIds.has(item.id));
  if (currentUser() && notificationsInitialized && newItems.length) playNotificationSound();
  notificationsInitialized = true;
  knownNotificationIds = new Set((state.notifications || []).map((item) => item.id));
  document.querySelectorAll(".notification-count").forEach((count) => {
    count.textContent = items.length > 99 ? "99+" : String(items.length);
    count.classList.toggle("is-hidden", items.length === 0);
  });
  dropdown.innerHTML = items.length
    ? `<div class="notification-heading"><strong>Notifications</strong><span>${items.length} unread</span></div>
      <div class="notification-list">
        ${items
          .map(
            (item) => `<button type="button" class="notification-item" data-notification-id="${escapeAttribute(item.id)}" data-notification-ticket="${escapeAttribute(item.entityId || "")}" role="menuitem">
              <strong>${escapeHtml(item.title)}</strong>
              <span>${escapeHtml(item.body)}${item.entityId ? ` · ${escapeHtml(ticketLabel(state.tickets.find((ticket) => ticket.id === item.entityId) || { id: item.entityId }))}` : ""}</span>
            </button>`,
          )
          .join("")}
      </div>`
    : `<div class="notification-heading"><strong>Notifications</strong><span>All clear</span></div>
      <div class="notification-empty">You have no unread notifications.</div>`;
  dropdown.querySelectorAll("[data-notification-ticket]").forEach((button) => {
    button.addEventListener("click", async () => {
      const item = state.notifications.find((notification) => notification.id === button.dataset.notificationId);
      if (item) {
        item.readAt = new Date().toISOString();
        renderNotifications();
        await apiRequest(`/api/notifications/${encodeURIComponent(item.id)}/read`, { method: "POST" }).catch(() => null);
      }
      closeNotifications();
      if (button.dataset.notificationTicket) openTicketFromQueue(button.dataset.notificationTicket);
    });
  });
}

function toggleNotifications(event) {
  event.stopPropagation();
  closeMobileMenu();
  const dropdown = byId("notificationDropdown");
  const isOpen = !dropdown.classList.contains("is-hidden");
  dropdown.classList.toggle("is-hidden", isOpen);
  document.querySelectorAll("[data-notification-toggle]").forEach((button) => button.setAttribute("aria-expanded", String(!isOpen)));
}

function closeNotifications() {
  byId("notificationDropdown").classList.add("is-hidden");
  document.querySelectorAll("[data-notification-toggle]").forEach((button) => button.setAttribute("aria-expanded", "false"));
}

function closeNotificationsFromOutside(event) {
  if (event.target.closest(".notification-wrap")) return;
  closeNotifications();
}

function startClock() {
  stopClock();
  renderClock();
  clockTimer = setInterval(() => {
    renderClock();
    refreshTimeSensitiveUi();
  }, 1000);
}

function refreshTimeSensitiveUi() {
  document.querySelectorAll("[data-ticket-countdown]").forEach((element) => {
    const ticket = state.tickets.find((item) => item.id === element.dataset.ticketCountdown);
    if (!ticket) return;
    element.textContent = countdownLabel(ticket);
    element.classList.remove("late-flag", "sla-paused", "sla-resolved", "sla-closed", "sla-running");
    const statusClass = slaPillClass(ticket);
    if (statusClass) element.classList.add(statusClass);
  });
  document.querySelectorAll("[data-reopen-ticket]").forEach((button) => {
    const ticket = state.tickets.find((item) => item.id === button.dataset.reopenTicket);
    button.hidden = !canReopenTicket(ticket);
  });
  const tickets = state.activeView === "dashboard" ? dashboardTickets() : visibleTickets();
  const metricValues = dashboardMetricValues(tickets);
  document.querySelectorAll("[data-dashboard-metric]").forEach((element) => {
    const value = metricValues[element.dataset.dashboardMetric];
    if (value !== undefined) element.querySelector("strong").textContent = value;
  });
  if (byId("slaHealth")) byId("slaHealth").textContent = metricValues.late ? `${metricValues.late} late` : "Healthy";
}

function dashboardMetricValues(tickets) {
  return {
    new: tickets.filter((ticket) => ticket.status === "Waiting").length,
    waiting: tickets.filter((ticket) => ticket.status === "Waiting").length,
    open: tickets.filter((ticket) => currentRole() === "user"
      ? ["Open", "Reopened"].includes(ticket.status)
      : !isTreated(ticket)).length,
    late: tickets.filter(isLate).length,
    assigned: tickets.filter((ticket) => ticket.assignedToId).length,
    treated: tickets.filter(isTreated).length,
    pending: tickets.filter((ticket) => !isTreated(ticket)).length,
  };
}

function dashboardTickets() {
  const user = currentUser();
  return (canManage() ? scopedTickets() : state.tickets.filter((ticket) => ticket.requesterId === user?.id)).slice().sort(ticketCreatedSort);
}

function stopClock() {
  if (clockTimer) clearInterval(clockTimer);
  clockTimer = null;
}

function renderDashboard() {
  const managerMode = canManage();
  const user = currentUser();
  const tickets = dashboardTickets();
  const values = dashboardMetricValues(tickets);
  const late = values.late;
  const metrics = currentRole() === "user"
    ? [
        ["waiting", "Waiting", values.waiting, "var(--primary)"],
        ["open", "Open", values.open, "var(--teal)"],
        ["late", "Late", values.late, "var(--red)"],
        ["treated", "Treated", values.treated, "var(--green)"],
      ]
    : [
        ["open", "Open Tickets", values.open, "var(--primary)"],
        ["late", "Late Tickets", values.late, "var(--red)"],
        ["assigned", "Assigned", values.assigned, "var(--teal)"],
        ["treated", "Treated", values.treated, "var(--green)"],
      ];
  byId("metricGrid").innerHTML = metrics
    .map(([key, label, value, color]) => `<article class="metric-card" data-dashboard-metric="${key}" style="border-left-color:${color}"><strong>${value}</strong><span>${label}</span></article>`)
    .join("");
  byId("view-dashboard").classList.add("manager-dashboard-view");
  byId("managerDashboard").classList.remove("is-hidden");
  byId("standardDashboardOverview").classList.add("is-hidden");
  byId("dashboardAssetsPanel").classList.toggle("is-hidden", !managerMode);
  byId("dashboardActivityTitle").textContent = "Recent Activity";
  byId("slaHealth").classList.add("is-hidden");
  renderManagerDashboard(tickets, values, managerMode);
  byId("workQueue").innerHTML = tickets.slice(0, 5).map(renderQueueItem).join("") || emptyState("No visible tickets.");
  byId("workQueue").querySelectorAll("[data-queue-ticket]").forEach((item) => {
    item.addEventListener("click", () => openTicketFromQueue(item.dataset.queueTicket));
    item.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        openTicketFromQueue(item.dataset.queueTicket);
      }
    });
  });
  const dashboardActivity = managerMode ? visibleActivityLogs() : visibleActivityLogs().filter((log) => log.actorId === user?.id);
  const recentActivity = [...dashboardActivity]
    .sort((a, b) => dateFromText(b.at).getTime() - dateFromText(a.at).getTime())
    .slice(0, 6);
  byId("activityFeed").innerHTML = recentActivity.map(renderDashboardActivityItem).join("") || emptyState("No activity in your scope.");
  byId("slaHealth").textContent = late ? `${late} late` : "Healthy";
}

function renderManagerDashboard(tickets, values, managerMode = canManage()) {
  const user = currentUser();
  byId("dashboardWelcome").textContent = `Welcome Back, ${user?.firstName || "User"}!`;

  const primaryCount = managerMode ? values.new : values.pending;
  const primaryLabel = managerMode ? "New" : "Pending";
  const comparisonTotal = primaryCount + values.treated;
  const treatedPercent = comparisonTotal ? Math.round((values.treated / comparisonTotal) * 100) : 0;
  byId("ticketGauge").style.setProperty("--gauge-value", `${treatedPercent * 1.8}deg`);
  byId("ticketGauge").setAttribute("aria-label", `${primaryCount} ${primaryLabel.toLowerCase()} tickets and ${values.treated} treated tickets; ${treatedPercent}% treated`);
  byId("ticketGaugePercent").textContent = `${treatedPercent}%`;
  byId("gaugeNewCount").textContent = primaryCount;
  byId("gaugePrimaryLabel").textContent = primaryLabel;
  byId("gaugeTreatedCount").textContent = values.treated;

  const legend = managerMode ? [
    ["open", "Open", values.open, "var(--primary)"],
    ["late", "Late", values.late, "var(--red)"],
    ["assigned", "Assigned", values.assigned, "var(--teal)"],
    ["treated", "Treated", values.treated, "var(--green)"],
  ] : [
    ["pending", "Pending", values.pending, "var(--primary)"],
    ["late", "Late", values.late, "var(--red)"],
    ["open", "Open", values.open, "var(--teal)"],
    ["treated", "Treated", values.treated, "var(--green)"],
  ];
  byId("managerTicketLegend").innerHTML = legend.map(([key, label, value, color]) => `
    <article class="ticket-legend-item" data-dashboard-metric="${key}">
      <span class="ticket-legend-color" style="--legend-color:${color}" aria-hidden="true"></span>
      <span>${escapeHtml(label)}</span><strong>${value}</strong>
    </article>`).join("");

  const timing = dashboardTimingValues(tickets);
  const timingRows = [
    ["average", "Average Resolution Time", timing.average],
    ["quickest", "Shortest Resolution Time", timing.quickest],
    ["latest", "Latest Resolution Time", timing.latest],
    ["paused", "Timers Paused", String(timing.pausedCount)],
    ["longest", "Longest Timer Pause", timing.longestPause],
  ];
  byId("managerTimingMetrics").innerHTML = timingRows.map(([icon, label, value]) => `
    <article class="timing-metric-item">
      <span class="timing-icon timing-${icon}" aria-hidden="true">${dashboardMetricIcon(icon)}</span>
      <span><small>${escapeHtml(label)}</small><strong>${escapeHtml(value)}</strong></span>
    </article>`).join("");

  if (managerMode) {
    byId("usageLeaderboardTitle").textContent = "Usage Leaderboard";
    const requesterCounts = new Map();
    tickets.forEach((ticket) => requesterCounts.set(ticket.requesterId, (requesterCounts.get(ticket.requesterId) || 0) + 1));
    const leaders = [...requesterCounts.entries()]
      .map(([personId, count]) => ({ person: personById(personId), personId, count }))
      .sort((a, b) => b.count - a.count || fullName(a.person).localeCompare(fullName(b.person)));
    byId("usageLeaderboard").innerHTML = leaders.map((leader, index) => `
    <article class="leaderboard-row" role="listitem">
      <span class="leaderboard-rank">${index + 1}</span>
      <span class="leaderboard-avatar">${escapeHtml(leader.person ? personInitials(leader.person) : "?")}</span>
      <span class="leaderboard-person"><strong>${escapeHtml(leader.person ? fullName(leader.person) : personName(leader.personId))}</strong><small>${escapeHtml(leader.person?.department || "User")}</small></span>
      <span class="leaderboard-total"><strong>${leader.count}</strong><small>${leader.count === 1 ? "ticket" : "tickets"}</small></span>
    </article>`).join("") || emptyState("No ticket usage yet.");
  } else {
    byId("usageLeaderboardTitle").textContent = "Assigned Assets";
    const assignedAssets = state.assets.filter((asset) => !asset.archived && assetAssignedToUser(asset, user));
    byId("usageLeaderboard").innerHTML = assignedAssets.map((asset) => `<article class="assigned-asset-row"><span class="asset-summary-icon assets-total" aria-hidden="true">${dashboardMetricIcon("assets-total")}</span><span><strong>${escapeHtml(asset.device || "Asset")}</strong><small>${escapeHtml(asset.brandModel || asset.serialNumber || "Assigned to you")}</small></span></article>`).join("") || emptyState("No assets assigned to you.");
  }

  const activeAssets = state.assets.filter((asset) => !asset.archived);
  const assetCounts = {
    total: activeAssets.length,
    laptops: activeAssets.filter((asset) => assetDeviceMatches(asset, ["laptop", "notebook"])).length,
    phones: activeAssets.filter((asset) => assetDeviceMatches(asset, ["phone", "mobile", "smartphone"])).length,
    pos: activeAssets.filter((asset) => assetDeviceMatches(asset, ["pos", "point of sale", "payment terminal"])).length,
  };
  const assetRows = [
    ["Total Assets", assetCounts.total, "assets-total"],
    ["Laptops", assetCounts.laptops, "assets-laptop"],
    ["Phones", assetCounts.phones, "assets-phone"],
    ["POS", assetCounts.pos, "assets-pos"],
  ];
  byId("dashboardAssetSummary").innerHTML = assetRows.map(([label, value, icon]) => `
    <article class="asset-summary-row"><span class="asset-summary-icon ${icon}" aria-hidden="true">${dashboardMetricIcon(icon)}</span><span>${escapeHtml(label)}</span><strong>${value}</strong></article>`).join("");
}

function assetAssignedToUser(asset, user) {
  if (!user) return false;
  if (asset.assignedUserId === user.id) return true;
  const assigned = String(asset.currentUser || "").trim().toLowerCase();
  return [user.id, user.email, user.username, fullName(user)].filter(Boolean).some((value) => assigned === String(value).trim().toLowerCase());
}

function dashboardTimingValues(tickets) {
  const treated = tickets
    .filter(isTreated)
    .map((ticket) => {
      const completedAt = ticket.resolvedAt || ticket.closedAt || ticket.treatedAt;
      const duration = completedAt ? Math.max(0, dateFromText(completedAt).getTime() - dateFromText(ticket.createdAt).getTime() - Number(ticket.totalPausedMs || 0)) : 0;
      return { ticket, completedAt, duration };
    })
    .filter((item) => item.completedAt);
  const durations = treated.map((item) => item.duration);
  const average = durations.length ? durations.reduce((sum, value) => sum + value, 0) / durations.length : null;
  const quickest = durations.length ? Math.min(...durations) : null;
  const latest = treated.sort((a, b) => dateFromText(b.completedAt).getTime() - dateFromText(a.completedAt).getTime())[0]?.duration ?? null;
  const pauseDurations = tickets.map(ticketPauseDuration).filter((value) => value > 0);
  return {
    average: formatDashboardDuration(average),
    quickest: formatDashboardDuration(quickest),
    latest: formatDashboardDuration(latest),
    pausedCount: pauseDurations.length,
    longestPause: formatDashboardDuration(pauseDurations.length ? Math.max(...pauseDurations) : null),
  };
}

function ticketPauseDuration(ticket) {
  const currentPause = ticket.slaPaused && ticket.slaPausedAt
    ? Math.max(0, appNow().getTime() - dateFromText(ticket.slaPausedAt).getTime())
    : 0;
  return Number(ticket.totalPausedMs || 0) + currentPause;
}

function formatDashboardDuration(milliseconds) {
  if (milliseconds === null || milliseconds === undefined) return "No data";
  const totalMinutes = Math.max(0, Math.round(milliseconds / 60000));
  const days = Math.floor(totalMinutes / 1440);
  const hours = Math.floor((totalMinutes % 1440) / 60);
  const minutes = totalMinutes % 60;
  if (days) return `${days}d ${hours}h`;
  if (hours) return `${hours}h ${minutes}m`;
  return `${minutes}m`;
}

function assetDeviceMatches(asset, names) {
  const device = String(asset.device || "").trim().toLowerCase();
  return names.some((name) => device === name || device.includes(name));
}

function dashboardMetricIcon(name) {
  const icons = {
    average: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="8"/><path d="M12 8v5l3 2"/></svg>',
    quickest: '<svg viewBox="0 0 24 24"><path d="M13 2 5 14h6l-1 8 8-12h-6z"/></svg>',
    latest: '<svg viewBox="0 0 24 24"><path d="M4 5h16v15H4zM8 3v4M16 3v4M4 9h16"/></svg>',
    paused: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M9 8v8M15 8v8"/></svg>',
    longest: '<svg viewBox="0 0 24 24"><path d="M5 4h14v16H5zM8 8h8M8 12h8M8 16h5"/></svg>',
    "assets-total": '<svg viewBox="0 0 24 24"><path d="M4 7 12 3l8 4-8 4zM4 7v10l8 4 8-4V7M12 11v10"/></svg>',
    "assets-laptop": '<svg viewBox="0 0 24 24"><rect x="4" y="5" width="16" height="11" rx="1"/><path d="M2 19h20"/></svg>',
    "assets-phone": '<svg viewBox="0 0 24 24"><rect x="7" y="2" width="10" height="20" rx="2"/><path d="M10 5h4M11 19h2"/></svg>',
    "assets-pos": '<svg viewBox="0 0 24 24"><rect x="5" y="2" width="14" height="20" rx="2"/><path d="M8 5h8v5H8zM8 14h2M12 14h2M16 14h1M8 17h2M12 17h2M16 17h1"/></svg>',
  };
  return icons[name] || icons.average;
}

function renderDashboardActivityItem(log) {
  const actor = personById(log.actorId);
  return `<article class="dashboard-activity-item">
    <span class="activity-avatar">${escapeHtml(actor ? personInitials(actor) : "?")}</span>
    <span class="activity-copy"><strong>${escapeHtml(personName(log.actorId, "System"))}</strong><span>${escapeHtml(formatActionName(log.action))}</span><small>${escapeHtml(formatActivityDetails(log))}</small></span>
    <time datetime="${escapeAttribute(log.at)}">${escapeHtml(formatDisplayDateTime(log.at))}</time>
  </article>`;
}

function renderQueueItem(ticket) {
  return `<article class="queue-item" data-queue-ticket="${escapeAttribute(ticket.id)}" tabindex="0" role="button" data-tooltip="Open ${escapeAttribute(ticket.id)} in the ticket detail view.">
    <div><strong>${escapeHtml(ticket.title)}</strong><div class="meta">${escapeHtml(ticketLabel(ticket))} | ${escapeHtml(ticket.team)} | ${escapeHtml(personName(ticket.requesterId))}</div></div>
    <span class="countdown-pill ${slaPillClass(ticket)}" data-ticket-countdown="${escapeAttribute(ticket.id)}">${escapeHtml(countdownLabel(ticket))}</span>
  </article>`;
}

function openTicketFromQueue(ticketId) {
  state.activeTicketId = ticketId;
  ticketDetailOpen = true;
  markTicketNotificationsRead(ticketId);
  state.ticketFilter = "all";
  if (byId("ticketSearch")) byId("ticketSearch").value = "";
  switchView("tickets");
  openWaitingTicketForManager(ticketId);
}

async function openWaitingTicketForManager(ticketId) {
  const ticket = state.tickets.find((item) => item.id === ticketId);
  if (!ticket || ticket.status !== "Waiting" || !["super_admin", "admin"].includes(currentRole()) || openingWaitingTicketIds.has(ticketId)) return;
  openingWaitingTicketIds.add(ticketId);
  try {
    await apiRequest(`/api/tickets/${encodeURIComponent(ticketId)}/open`, {
      method: "POST",
      body: JSON.stringify({ version: ticket.version }),
    });
    await hydrateFromBackend();
  } catch (error) {
    if (error.message.includes("another user")) await hydrateFromBackend();
    else notify(error.message);
  } finally {
    openingWaitingTicketIds.delete(ticketId);
  }
}

function renderTickets() {
  if (document.activeElement?.id === "ticketAssignee") return;
  renderFilters();
  const tickets = visibleTickets();
  const tbody = byId("ticketRows");
  tbody.innerHTML = tickets
    .map(
      (ticket) => `<tr class="${ticketDetailOpen && state.activeTicketId === ticket.id ? "selected" : ""}" data-ticket="${escapeAttribute(ticket.id)}" tabindex="0" role="button" aria-label="Open ${escapeAttribute(ticketLabel(ticket))}: ${escapeAttribute(ticket.title)}">
        <td data-label="Ticket"><div class="ticket-list-identity">
          <span class="ticket-state-dot ${isActiveTicket(ticket) ? "active" : "inactive"}" title="${isActiveTicket(ticket) ? "Active ticket" : "Resolved or closed ticket"}" aria-hidden="true"></span>
          <div><strong class="ticket-list-title">${escapeHtml(ticket.title)}</strong><div class="ticket-list-id">${escapeHtml(ticketLabel(ticket))}</div><div class="ticket-list-date">Created ${escapeHtml(formatDisplayDateTime(ticket.createdAt))}</div></div>
        </div></td>
        <td data-label="Requester">${escapeHtml(personName(ticket.requesterId))}</td>
        <td data-label="Category">${escapeHtml(ticket.category)}</td>
        <td data-label="Priority"><span class="priority ${priorityClass(ticket.priority)}">${escapeHtml(ticket.priority)}</span></td>
        <td data-label="Assigned">${escapeHtml(personName(ticket.assignedToId, "Unassigned"))}</td>
        <td data-label="SLA"><span class="sla ${slaPillClass(ticket)}" data-ticket-countdown="${escapeAttribute(ticket.id)}">${escapeHtml(countdownLabel(ticket))}</span></td>
        <td data-label="Status">${escapeHtml(ticket.status)}${ticket.slaPaused ? " | Paused" : isLate(ticket) ? " | Late" : ""}</td>
      </tr>`,
    )
    .join("");
  tbody.querySelectorAll("tr").forEach((row) => {
    const openRow = () => {
      state.activeTicketId = row.dataset.ticket;
      ticketDetailOpen = true;
      markTicketNotificationsRead(row.dataset.ticket);
      lastTicketTrigger = row;
      saveState();
      renderTickets();
      byId("closeTicketDetail").focus();
      openWaitingTicketForManager(row.dataset.ticket);
    };
    row.addEventListener("click", openRow);
    row.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        openRow();
      }
    });
  });
  if (!tickets.some((ticket) => ticket.id === state.activeTicketId)) closeTicketDetailLayer(false);
  renderTicketDetail();
}

function markTicketNotificationsRead(ticketId) {
  const unreadItems = (state.notifications || []).filter((item) => !item.readAt && item.entityType === "ticket" && item.entityId === ticketId);
  if (!unreadItems.length) return;
  const readAt = new Date().toISOString();
  unreadItems.forEach((item) => { item.readAt = readAt; });
  localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
  renderNotifications();
  apiRequest(`/api/notifications/ticket/${encodeURIComponent(ticketId)}/read`, { method: "POST" }).catch(() => {
    unreadItems.forEach((item) => { item.readAt = null; });
    renderNotifications();
  });
}

function closeTicketDetailLayer(restoreFocus = true) {
  ticketDetailOpen = false;
  byId("ticketDetailLayer").classList.add("is-hidden");
  byId("ticketDetailLayer").setAttribute("aria-hidden", "true");
  byId("ticketDetail").innerHTML = "";
  if (restoreFocus && lastTicketTrigger?.isConnected) lastTicketTrigger.focus();
}

function renderFilters() {
  const filters = ["all", ...state.lookups.status.map((item) => item.toLowerCase().replaceAll(" ", "_"))];
  byId("ticketFilters").innerHTML = filters
    .map((filter) => `<button type="button" class="${state.ticketFilter === filter ? "active" : ""}" data-filter="${escapeAttribute(filter)}">${escapeHtml(filter.replaceAll("_", " "))}</button>`)
    .join("");
  byId("ticketFilters").querySelectorAll("button").forEach((button) => {
    button.addEventListener("click", () => {
      state.ticketFilter = button.dataset.filter;
      saveState();
      renderTickets();
    });
  });
}

function renderTicketDetail() {
  const ticket = visibleTickets().find((item) => item.id === state.activeTicketId);
  if (!ticket || !ticketDetailOpen) return closeTicketDetailLayer(false);
  if (ticketCommentDraft.ticketId && ticketCommentDraft.ticketId !== ticket.id) resetTicketCommentDraft();
  byId("ticketDetailLayer").classList.remove("is-hidden");
  byId("ticketDetailLayer").setAttribute("aria-hidden", "false");
  const assignmentControls = canAssignTicket(ticket)
    ? `<div class="detail-actions">
        <label class="assignment-control" data-tooltip="${assignmentTooltip()}">Assign ticket<select id="ticketAssignee">${assigneeOptions(ticket)}</select></label>
        <button class="secondary-action compact-assignment-action" type="button" data-assign-user data-tooltip="Confirm this ticket assignment.">Assign</button>
      </div>`
    : "";
  const allowedStatuses = editableStatusesForTicket(ticket);
  const supportControls = allowedStatuses.length || canAssignTicketToSelf(ticket)
    ? `<div class="detail-actions">
        ${allowedStatuses.map((status) => `<button class="secondary-action" type="button" data-status="${escapeAttribute(status)}" data-tooltip="Set this ticket status to ${escapeAttribute(status)}.">${escapeHtml(status)}</button>`).join("")}
        ${canAssignTicketToSelf(ticket) ? `<button class="quiet-action" type="button" data-assign data-tooltip="Assign this ticket to yourself.">Assign to me</button>` : ""}
        ${canPauseTicketTimer(ticket) ? `<button class="quiet-action" type="button" data-pause-timer data-tooltip="Pause the SLA timer with a required reason.">Pause Timer</button>` : ""}
        ${canResumeTicketTimer(ticket) ? `<button class="quiet-action" type="button" data-resume-timer data-tooltip="Resume the paused SLA timer.">Resume Timer</button>` : ""}
      </div>`
    : "";
  const requesterControls = canConfirmResolution(ticket)
    ? `<div class="detail-actions"><button class="primary-action" type="button" data-confirm-resolution="${escapeAttribute(ticket.id)}">Confirm Resolution &amp; Close</button>${canReopenTicket(ticket) ? `<button class="secondary-action" type="button" data-reopen-ticket="${escapeAttribute(ticket.id)}">Reopen Ticket</button>` : ""}</div>`
    : canReopenTicket(ticket) ? `<div class="detail-actions"><button class="primary-action" type="button" data-reopen-ticket="${escapeAttribute(ticket.id)}">Reopen Ticket</button></div>` : "";
  const deleteTicketControl = canPermanentlyDelete()
    ? `<div class="detail-actions"><button class="danger-action" type="button" data-delete-ticket>Delete Ticket</button></div>`
    : "";
  const commentButtons = canCommentOnTicket(ticket)
    ? ticketCommentControls(ticket)
    : "";
  const attachmentUpload = attachmentsEnabled && canAccessTicketAttachments(ticket)
    ? `<input class="is-hidden" type="file" data-attachment-file accept=".png,.jpg,.jpeg,.pdf,.csv,.xlsx" />
       <button class="secondary-action" type="button" data-attachment-upload>Add Attachment</button>`
    : "";
  byId("ticketDetail").innerHTML = `<div class="detail-stack">
    <section class="ticket-summary" aria-label="Ticket details">
      <div class="ticket-summary-heading">
        <div><span class="ticket-detail-id">${escapeHtml(ticketLabel(ticket))}</span> <span class="status-pill">${escapeHtml(ticket.status)}</span></div>
        <span class="countdown-pill ${slaPillClass(ticket)}" data-ticket-countdown="${escapeAttribute(ticket.id)}">${countdownLabel(ticket)}</span>
      </div>
      <div class="ticket-meta-grid">
        ${ticketMetaItem("Requester", personName(ticket.requesterId))}
        ${ticketMetaItem("Assigned", personName(ticket.assignedToId, "Unassigned"))}
        ${ticketMetaItem("Team", ticket.team)}
        ${ticketMetaItem("Category / Channel", `${ticket.category} / ${ticket.channel}`)}
        ${ticketMetaItem("Impact / Urgency", `${ticket.impact} / ${ticket.urgency}`)}
        ${ticketMetaItem("Created", formatDisplayDateTime(ticket.createdAt))}
        ${ticketMetaItem("SLA deadline", formatDisplayDateTime(ticket.dueAt))}
        ${ticketMetaItem("SLA", `${slaStatusText(ticket)}${ticket.slaPauseReason ? ` — ${ticket.slaPauseReason}` : ""}`)}
        ${ticket.resolvedAt ? ticketMetaItem("Resolved", formatDisplayDateTime(ticket.resolvedAt)) : ""}
        ${ticket.reopenUntil ? ticketMetaItem("Reopen until", formatDisplayDateTime(ticket.reopenUntil)) : ""}
        ${ticket.closedAt ? ticketMetaItem("Closed", formatDisplayDateTime(ticket.closedAt)) : ""}
      </div>
    </section>
    ${supportControls}
    ${requesterControls}
    ${assignmentControls}
    ${deleteTicketControl}
    <section class="ticket-content-focus" aria-label="Ticket content">
      <h2>${escapeHtml(ticket.title)}</h2>
      <p>${escapeHtml(ticket.description)}</p>
    </section>
    <div class="detail-section">
      <h2>Comments</h2>
      ${
        ticket.comments
          .map((comment) => `<article class="ticket-comment ${comment.internal ? "internal-ticket-comment" : ""}">
            <p><strong>${escapeHtml(comment.authorName || personName(comment.authorId))}</strong>${comment.internal ? ' <span class="internal-note-tag">Internal Note</span>' : ""}: ${escapeHtml(comment.body)}</p>
            <span class="meta">${escapeHtml(formatDisplayDateTime(comment.at))}</span>
          </article>`)
          .join("") || "<p class='meta'>No comments yet.</p>"
      }
      ${commentButtons || "<p class='meta'>Commenting is not available for your role on this ticket.</p>"}
    </div>
    ${attachmentsEnabled || canAccessTicketAttachments(ticket) ? `<div class="detail-section">
      <div class="panel-heading"><h2>Attachments</h2>${attachmentUpload}</div>
      <div class="ticket-attachment-list">${!attachmentsEnabled ? "<p class='attachment-unavailable'>Attachment storage is currently disabled. Ask an administrator to enable the attachment service.</p>" : (ticket.attachments || []).map((item) => renderTicketAttachment(ticket, item)).join("") || "<p class='meta'>No attachments.</p>"}</div>
    </div>` : ""}
    <div class="detail-section history-action-row"><button class="secondary-action" type="button" data-history data-tooltip="Open, download, or Super Admin edit this ticket history.">Open History</button></div>
  </div>`;
  byId("ticketDetail").querySelectorAll("[data-status]").forEach((button) => {
    button.addEventListener("click", () => updateTicketStatus(ticket.id, button.dataset.status));
  });
  byId("ticketDetail").querySelector("[data-assign]")?.addEventListener("click", () => assignTicket(ticket.id));
  byId("ticketDetail").querySelector("[data-assign-user]")?.addEventListener("click", () => assignTicketToUser(ticket.id));
  byId("ticketDetail").querySelector("[data-pause-timer]")?.addEventListener("click", () => pauseTicketTimer(ticket.id));
  byId("ticketDetail").querySelector("[data-resume-timer]")?.addEventListener("click", () => resumeTicketTimer(ticket.id));
  byId("ticketDetail").querySelector("[data-reopen-ticket]")?.addEventListener("click", () => reopenTicket(ticket.id));
  byId("ticketDetail").querySelector("[data-confirm-resolution]")?.addEventListener("click", () => confirmTicketResolution(ticket.id));
  byId("ticketDetail").querySelector("[data-delete-ticket]")?.addEventListener("click", () => deleteTicket(ticket.id));
  byId("ticketDetail").querySelector("[data-comment]")?.addEventListener("click", () => openTicketCommentComposer(ticket.id, false));
  byId("ticketDetail").querySelector("[data-internal-note]")?.addEventListener("click", () => openTicketCommentComposer(ticket.id, true));
  byId("ticketDetail").querySelector("[data-ticket-comment-body]")?.addEventListener("input", (event) => { ticketCommentDraft.body = event.target.value; });
  byId("ticketDetail").querySelector("[data-comment-file]")?.addEventListener("change", () => renderSelectedCommentAttachment());
  byId("ticketDetail").querySelector("[data-remove-comment-file]")?.addEventListener("click", clearSelectedCommentAttachment);
  byId("ticketDetail").querySelector("[data-send-ticket-comment]")?.addEventListener("click", () => {
    const file = byId("ticketDetail").querySelector("[data-comment-file]")?.files?.[0] || null;
    addComment(ticket.id, ticketCommentDraft.internal, ticketCommentDraft.body, file);
  });
  byId("ticketDetail").querySelector("[data-cancel-ticket-comment]")?.addEventListener("click", () => {
    resetTicketCommentDraft();
    renderTicketDetail();
  });
  byId("ticketDetail").querySelector("[data-attachment-upload]")?.addEventListener("click", () => byId("ticketDetail").querySelector("[data-attachment-file]").click());
  byId("ticketDetail").querySelector("[data-attachment-file]")?.addEventListener("change", (event) => uploadAttachment(ticket.id, event.target.files[0]));
  byId("ticketDetail").querySelectorAll("[data-delete-attachment]").forEach((button) => button.addEventListener("click", () => deleteTicketAttachment(ticket.id, button.dataset.deleteAttachment)));
  byId("ticketDetail").querySelector("[data-history]").addEventListener("click", () => openHistoryDialog(ticket.id));
}

function renderTicketAttachment(ticket, attachment) {
  const baseUrl = `/api/tickets/${encodeURIComponent(ticket.id)}/attachments/${encodeURIComponent(attachment.id)}`;
  return `<article class="ticket-attachment-card">
    <span class="ticket-attachment-icon" aria-hidden="true">${attachmentFileIcon(attachment.contentType)}</span>
    <span class="ticket-attachment-copy"><strong>${escapeHtml(attachment.name)}</strong><small>${formatFileSize(attachment.sizeBytes)} | ${escapeHtml(personName(attachment.uploadedById))} | ${escapeHtml(formatDisplayDateTime(attachment.createdAt))}</small></span>
    <span class="ticket-attachment-actions"><a class="secondary-action" href="${baseUrl}?view=true" target="_blank" rel="noopener">View</a><a class="primary-action" href="${baseUrl}" download>Download</a>${canPermanentlyDelete() ? `<button class="danger-action" type="button" data-delete-attachment="${escapeAttribute(attachment.id)}">Delete</button>` : ""}</span>
  </article>`;
}

async function deleteTicket(ticketId) {
  if (!canPermanentlyDelete()) return notify("Only Super Admin can permanently delete tickets.");
  const ticket = state.tickets.find((item) => item.id === ticketId);
  if (!ticket || pendingTicketDeletes.has(ticketId)) return;
  const actorId = currentUser().id;
  if (!await confirmAppAction({
    title: "Delete Ticket",
    message: `Delete ${ticketLabel(ticket)} and all of its comments, history, and attachments? You can undo this while the notification is visible.`,
    confirmLabel: "Delete",
    danger: true,
  }) || currentUser()?.id !== actorId || pendingTicketDeletes.has(ticketId)) return;

  const finish = notify(`${ticketLabel(ticket)} deleted.`, "success", {
    label: "Undo",
    onClick: () => {
      pendingTicketDeletes.delete(ticketId);
      if (currentUser()?.id !== actorId) return;
      renderCurrentView();
      notify("Ticket deletion undone.", "success");
    },
    onExpire: async () => {
      try {
        if (currentUser()?.id !== actorId || !canPermanentlyDelete()) return;
        await apiRequest(`/api/tickets/${encodeURIComponent(ticketId)}`, { method: "DELETE", keepalive: true });
        await hydrateFromBackend();
      } catch (error) {
        notify(error.message, "error");
      } finally {
        pendingTicketDeletes.delete(ticketId);
        if (currentUser()?.id === actorId) renderCurrentView();
      }
    },
  });
  pendingTicketDeletes.set(ticketId, finish);
  closeTicketDetailLayer(false);
  closeGlobalSearchResults();
  renderCurrentView();
}

async function deleteTicketAttachment(ticketId, attachmentId) {
  if (!canPermanentlyDelete()) return notify("Only Super Admin can permanently delete attachments.");
  if (!await confirmAppAction({ title: "Delete Attachment", message: "Permanently delete this attachment? This cannot be undone.", confirmLabel: "Delete", danger: true })) return;
  try {
    await apiRequest(`/api/tickets/${encodeURIComponent(ticketId)}/attachments/${encodeURIComponent(attachmentId)}`, { method: "DELETE" });
    await hydrateFromBackend();
    notify("Attachment deleted.", "success");
  } catch (error) {
    notify(error.message, "error");
  }
}

function canAccessTicketAttachments(ticket) {
  return Boolean(ticket && (canManage() || ticket.requesterId === currentUser()?.id));
}

function attachmentFileIcon(contentType) {
  if (String(contentType).startsWith("image/")) return "IMG";
  if (contentType === "application/pdf") return "PDF";
  if (String(contentType).includes("sheet") || String(contentType).includes("excel")) return "XLS";
  return "FILE";
}

async function updateTicketStatus(ticketId, status) {
  const ticket = state.tickets.find((item) => item.id === ticketId);
  if (!editableStatusesForTicket(ticket).includes(status)) return notify("You cannot set this status for this ticket.");
  try {
    await apiRequest(`/api/tickets/${encodeURIComponent(ticketId)}`, {
      method: "PATCH",
      body: JSON.stringify({ version: ticket.version, status }),
    });
    await hydrateFromBackend();
  } catch (error) {
    notify(error.message);
  }
}

function ticketMetaItem(label, value) {
  return `<div class="ticket-meta-item"><span>${escapeHtml(label)}</span><strong>${escapeHtml(value || "-")}</strong></div>`;
}

function displayDateValue(value) {
  if (value instanceof Date) return value;
  const text = String(value || "").trim();
  if (!text) return null;
  const normalized = (text.includes("T") ? text : text.replace(" ", "T")).replace(/(\.\d{3})\d+/, "$1");
  const date = new Date(normalized);
  return Number.isNaN(date.getTime()) ? null : date;
}

function formatDisplayDate(value) {
  const text = String(value || "").trim();
  const dateOnly = text.match(/^(\d{4})-(\d{2})-(\d{2})$/);
  if (dateOnly) return `${dateOnly[3]}/${dateOnly[2]}/${dateOnly[1]}`;
  const date = displayDateValue(value);
  if (!date) return text || "-";
  const timeZone = state.timeSettings?.timeZone || Intl.DateTimeFormat().resolvedOptions().timeZone;
  return date.toLocaleDateString("en-GB", { day: "2-digit", month: "2-digit", year: "numeric", timeZone });
}

function formatDisplayTime(value) {
  const date = displayDateValue(value);
  if (!date) return "-";
  const timeZone = state.timeSettings?.timeZone || Intl.DateTimeFormat().resolvedOptions().timeZone;
  return date.toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit", hour12: true, timeZone }).toLowerCase();
}

function formatDisplayDateTime(value) {
  const date = displayDateValue(value);
  if (!date) return String(value || "-");
  return `${formatDisplayDate(date)}, ${formatDisplayTime(date)}`;
}

function markTicketResolved(ticket) {
  const at = nowText();
  ticket.status = "Resolved";
  ticket.treatedAt = at;
  ticket.resolvedAt = at;
  ticket.reopenUntil = addHours(at, REOPEN_HOURS);
  ticket.closedAt = "";
  ticket.slaPaused = false;
  ticket.slaPausedAt = "";
  ticket.slaPauseReason = "";
  ticket.slaPausedRemainingMs = 0;
  addTicketHistory(ticket, `Resolved ticket. Requester can reopen until ${formatDisplayDateTime(ticket.reopenUntil)}`);
}

function markTicketClosed(ticket, action = "Closed ticket") {
  const at = nowText();
  ticket.status = "Closed";
  ticket.treatedAt = ticket.treatedAt || at;
  ticket.closedAt = at;
  ticket.slaPaused = false;
  ticket.slaPausedAt = "";
  ticket.slaPauseReason = "";
  ticket.slaPausedRemainingMs = 0;
  addTicketHistory(ticket, action);
}

async function assignTicket(ticketId) {
  const ticket = state.tickets.find((item) => item.id === ticketId);
  if (!canAssignTicketToSelf(ticket)) return notify("You cannot assign this ticket to yourself.");
  try {
    await apiRequest(`/api/tickets/${encodeURIComponent(ticketId)}`, {
      method: "PATCH", body: JSON.stringify({ version: ticket.version, assigned_to_id: currentUser().id }),
    });
    await hydrateFromBackend();
  } catch (error) {
    notify(error.message);
  }
}

function canAssignTicket(ticket) {
  if (!ticket) return false;
  if (["super_admin", "admin"].includes(currentRole())) return true;
  return currentRole() === "team_lead" && ticket.assignedToId === currentUser().id;
}

function canAssignTicketToSelf(ticket) {
  if (!ticket) return false;
  return ["super_admin", "admin"].includes(currentRole()) && ticket.assignedToId !== currentUser().id;
}

function assignablePeopleForTicket(ticket) {
  const role = currentRole();
  if (["super_admin", "admin"].includes(role)) {
    return state.people.filter((person) => person.active && !person.archived && ["admin", "team_lead"].includes(person.role));
  }
  if (role === "team_lead" && ticket.assignedToId === currentUser().id) {
    return state.people.filter((person) => person.active && !person.archived && person.role === "admin");
  }
  return [];
}

function assigneeOptions(ticket) {
  const people = assignablePeopleForTicket(ticket);
  if (!people.length) return `<option value="">No eligible assignee available</option>`;
  return people.map((person) => `<option value="${escapeAttribute(person.id)}" ${ticket.assignedToId === person.id ? "selected" : ""}>${escapeHtml(fullName(person))}</option>`).join("");
}

function assignmentTooltip() {
  return currentRole() === "team_lead" ? "Assign this ticket back to an Admin." : "Assign this ticket to an Admin or Team Lead.";
}

async function assignTicketToUser(ticketId) {
  const assigneeId = byId("ticketAssignee")?.value;
  const assignee = personById(assigneeId);
  const ticket = state.tickets.find((item) => item.id === ticketId);
  if (!assignee || !assignablePeopleForTicket(ticket).some((person) => person.id === assignee.id)) return;
  try {
    await apiRequest(`/api/tickets/${encodeURIComponent(ticketId)}`, {
      method: "PATCH", body: JSON.stringify({ version: ticket.version, assigned_to_id: assignee.id }),
    });
    await hydrateFromBackend();
  } catch (error) {
    notify(error.message);
  }
}

function ticketCommentControls(ticket) {
  const composerOpen = ticketCommentDraft.ticketId === ticket.id;
  const buttons = `<div class="detail-actions">
    <button class="secondary-action" type="button" data-comment>Reply</button>
    ${canWorkTickets() ? `<button class="quiet-action" type="button" data-internal-note>Add Internal Note</button>` : ""}
  </div>`;
  if (!composerOpen) return buttons;
  const internal = ticketCommentDraft.internal;
  return `${buttons}<div class="ticket-comment-composer">
    <div><strong>${internal ? "Internal Note" : "Reply to Requester"}</strong><p class="meta">${internal ? "Visible only to support staff." : "This reply will be visible to the requester."}</p></div>
    <label>${internal ? "Note" : "Reply"}<textarea data-ticket-comment-body maxlength="10000" placeholder="${internal ? "Write a private internal note" : "Write your reply"}">${escapeHtml(ticketCommentDraft.body)}</textarea></label>
    ${attachmentsEnabled ? `<div class="ticket-create-attachment-field">
      <label>Attachment (optional)<input type="file" data-comment-file accept=".png,.jpg,.jpeg,.pdf,.csv,.xlsx" /></label>
      <div class="selected-attachment is-hidden" data-comment-file-preview>
        <span><strong data-comment-file-name></strong><small data-comment-file-size></small></span>
        <button class="quiet-action danger-text" type="button" data-remove-comment-file>Remove</button>
      </div>
    </div>` : ""}
    <div class="dialog-actions"><button class="quiet-action" type="button" data-cancel-ticket-comment>Cancel</button><button class="primary-action" type="button" data-send-ticket-comment>${internal ? "Add Note" : "Send Reply"}</button></div>
  </div>`;
}

function openTicketCommentComposer(ticketId, internal) {
  ticketCommentDraft = { ticketId, internal, body: "" };
  renderTicketDetail();
  byId("ticketDetail").querySelector("[data-ticket-comment-body]")?.focus();
}

function resetTicketCommentDraft() {
  ticketCommentDraft = { ticketId: null, internal: false, body: "" };
}

function renderSelectedCommentAttachment() {
  const detail = byId("ticketDetail");
  const file = detail.querySelector("[data-comment-file]")?.files?.[0];
  detail.querySelector("[data-comment-file-preview]")?.classList.toggle("is-hidden", !file);
  const name = detail.querySelector("[data-comment-file-name]");
  const size = detail.querySelector("[data-comment-file-size]");
  if (name) name.textContent = file?.name || "";
  if (size) size.textContent = file ? formatFileSize(file.size) : "";
}

function clearSelectedCommentAttachment() {
  const input = byId("ticketDetail").querySelector("[data-comment-file]");
  if (input) input.value = "";
  renderSelectedCommentAttachment();
}

async function addComment(ticketId, internal = false, draftBody = "", file = null) {
  const ticket = state.tickets.find((item) => item.id === ticketId);
  if (!canCommentOnTicket(ticket)) return notify("You cannot comment on this ticket.");
  if (internal && !canWorkTickets()) return notify("Internal notes require support access.");
  const body = String(draftBody).trim();
  if (!body) return notify(internal ? "Write the internal note before submitting." : "Write a reply before submitting.", "error");
  try {
    await apiRequest(`/api/tickets/${encodeURIComponent(ticketId)}/comments`, {
      method: "POST", body: JSON.stringify({ body, internal }),
    });
    if (file) await uploadAttachment(ticketId, file, false);
    resetTicketCommentDraft();
    await hydrateFromBackend();
  } catch (error) {
    notify(error.message);
  }
}

async function uploadAttachment(ticketId, file, refresh = true) {
  if (!file) return true;
  const body = new FormData();
  body.append("file", file);
  try {
    await apiRequest(`/api/tickets/${encodeURIComponent(ticketId)}/attachments`, { method: "POST", body });
    if (refresh) await hydrateFromBackend();
    notify("Attachment uploaded.");
    return true;
  } catch (error) {
    notify(`Attachment upload failed: ${error.message}`);
    return false;
  }
}

function formatFileSize(size) {
  const bytes = Number(size || 0);
  return bytes < 1024 * 1024 ? `${Math.max(1, Math.round(bytes / 1024))} KB` : `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function editableStatusesForTicket(ticket) {
  if (!ticket) return [];
  const allowed = ticketStatusTransitions[ticket.status] || [];
  if (["super_admin", "admin"].includes(currentRole())) {
    return ticket.status === "Waiting" ? [] : allowed;
  }
  if (currentRole() === "team_lead" && ticket.assignedToId === currentUser().id) {
    return allowed.filter((status) => ["Resolved", "Closed"].includes(status));
  }
  return [];
}

function canCommentOnTicket(ticket) {
  if (!ticket) return false;
  if (["super_admin", "admin"].includes(currentRole())) return true;
  if (currentRole() === "team_lead") return teamMemberIdsForLead(currentUser().id).includes(ticket.requesterId);
  return ticket.requesterId === currentUser().id;
}

function renderAssets() {
  if (!canManage()) return;
  renderAssetCounters();
  const query = (state.assetSearch || "").toLowerCase();
  const assets = state.assets.filter((asset) => assetMatchesSearch(asset, query) && assetMatchesFilters(asset));
  byId("assetSearch").value = state.assetSearch || "";
  renderAssetFilterControls();
  byId("assetViewMode").value = state.assetViewMode || "table";
  const tableWrap = byId("assetRows").closest(".asset-table-wrap");
  const alternativeView = byId("assetAlternativeView");
  const alternative = state.assetViewMode !== "table";
  tableWrap.classList.toggle("is-hidden", alternative);
  alternativeView.classList.toggle("is-hidden", !alternative);
  alternativeView.classList.toggle("compact-mode", state.assetViewMode === "compact");
  byId("assetRows").innerHTML =
    assets
      .map(
        (asset) => `<tr class="${asset.archived ? "archived-asset-row" : ""}">
          <td><strong>${escapeHtml(asset.device)}</strong></td>
          <td>${escapeHtml(asset.brandModel)}</td>
          <td>${escapeHtml(asset.serialNumber)}</td>
          <td>${escapeHtml(asset.os)}</td>
          <td><span class="status-pill">${escapeHtml(titleCase(asset.status))}</span></td>
          <td><span class="condition-pill condition-${escapeAttribute(asset.condition)}">${escapeHtml(titleCase(asset.condition))}</span></td>
          <td>${escapeHtml(asset.remark || "-")}</td>
          <td>${escapeHtml(asset.currentUser || "-")}</td>
          <td>${escapeHtml(formatDisplayDate(asset.assignedDate))}</td>
          <td>${escapeHtml(formatDisplayDate(asset.returnedDate))}</td>
          <td>${assetActionMenu(asset)}</td>
          <td>${escapeHtml(asset.history.map((item) => `${formatDisplayDateTime(item.at)} | ${item.user || "-"} | ${item.action}`).join("; ") || "-")}</td>
        </tr>`,
      )
      .join("") || `<tr><td colspan="12">${emptyState(query || assetFiltersActive() ? "No assets matched the current search and filters." : "No assets have been added.")}</td></tr>`;
  alternativeView.innerHTML = alternative
    ? assets.map((asset) => state.assetViewMode === "cards" ? assetCardMarkup(asset) : assetCompactMarkup(asset)).join("")
      || emptyState(query || assetFiltersActive() ? "No assets matched the current search and filters." : "No assets have been added.")
    : "";
  bindAssetActionMenus(alternative ? alternativeView : byId("assetRows"));
}

function assetActionMenu(asset) {
  return `<details class="row-action-menu" data-asset-menu-id="${escapeAttribute(asset.id)}">
    <summary aria-label="Asset actions" data-tooltip="Open asset actions.">&#8942;</summary>
    <div class="row-action-list">
      <button type="button" data-asset-action="edit" data-asset-id="${escapeAttribute(asset.id)}">Edit</button>
      <button type="button" data-asset-action="archive" data-asset-id="${escapeAttribute(asset.id)}">Archive</button>
      <button type="button" data-asset-action="download-history" data-asset-id="${escapeAttribute(asset.id)}">Download History</button>
      ${canPermanentlyDelete() ? `<button type="button" data-asset-action="delete" data-asset-id="${escapeAttribute(asset.id)}">Delete</button>` : ""}
    </div>
  </details>`;
}

function assetCardMarkup(asset) {
  return `<article class="asset-view-card">
    <div class="asset-view-heading"><div><strong>${escapeHtml(asset.device)}</strong><p class="meta">${escapeHtml(asset.brandModel)} | ${escapeHtml(asset.serialNumber)}</p></div>${assetActionMenu(asset)}</div>
    <div class="asset-view-pills"><span class="status-pill">${escapeHtml(titleCase(asset.status))}</span><span class="condition-pill condition-${escapeAttribute(asset.condition)}">${escapeHtml(titleCase(asset.condition))}</span></div>
    <p>${escapeHtml(asset.remark || "No remark")}</p><p class="meta">User: ${escapeHtml(asset.currentUser || "Unassigned")} | OS: ${escapeHtml(asset.os || "-")}</p>
  </article>`;
}

function assetCompactMarkup(asset) {
  return `<article class="asset-compact-row"><div><strong>${escapeHtml(asset.device)} — ${escapeHtml(asset.brandModel)}</strong><p class="meta">${escapeHtml(asset.serialNumber)} | ${escapeHtml(titleCase(asset.status))} | ${escapeHtml(titleCase(asset.condition))} | ${escapeHtml(asset.currentUser || "Unassigned")}</p></div>${assetActionMenu(asset)}</article>`;
}

function bindAssetActionMenus(container) {
  container.querySelectorAll("[data-asset-action]").forEach((button) => {
    button.addEventListener("click", () => handleAssetAction(button.dataset.assetAction, button.dataset.assetId));
  });
  container.querySelectorAll(".row-action-menu").forEach((menu) => {
    menu.addEventListener("toggle", () => {
      if (menu.open) {
        openAssetMenuId = menu.dataset.assetMenuId;
        closeOtherAssetMenus(menu);
      } else if (openAssetMenuId === menu.dataset.assetMenuId) {
        openAssetMenuId = null;
      }
      updateAssetMenuState(menu.open ? menu : null);
    });
  });
  if (openAssetMenuId) {
    const menu = [...container.querySelectorAll(".row-action-menu")].find((item) => item.dataset.assetMenuId === openAssetMenuId);
    if (menu) {
      menu.open = true;
      requestAnimationFrame(() => updateAssetMenuState(menu));
    }
  }
}

function assetMatchesFilters(asset) {
  const filters = { ...defaultState.assetFilters, ...(state.assetFilters || {}) };
  if (filters.device !== "all" && asset.device !== filters.device) return false;
  if (filters.status !== "all" && asset.status !== filters.status) return false;
  if (filters.condition !== "all" && asset.condition !== filters.condition) return false;
  if (filters.assignment === "assigned" && !asset.currentUser) return false;
  if (filters.assignment === "unassigned" && asset.currentUser) return false;
  return true;
}

function renderAssetFilterControls() {
  const filters = { ...defaultState.assetFilters, ...(state.assetFilters || {}) };
  populateSelect("assetDeviceFilter", ["All devices", ...uniqueValues(state.assets.map((asset) => asset.device))]);
  byId("assetDeviceFilter").value = filters.device === "all" ? "All devices" : filters.device;
  populateSelect("assetStatusFilter", ["All statuses", ...uniqueValues(state.assets.map((asset) => asset.status))]);
  byId("assetStatusFilter").value = filters.status === "all" ? "All statuses" : filters.status;
  populateSelect("assetConditionFilter", ["All conditions", ...uniqueValues(state.assets.map((asset) => asset.condition))]);
  byId("assetConditionFilter").value = filters.condition === "all" ? "All conditions" : filters.condition;
  byId("assetAssignmentFilter").value = filters.assignment;
  byId("assetFilterToggle").classList.toggle("active", assetFiltersActive());
}

function updateAssetFilters() {
  state.assetFilters = {
    device: byId("assetDeviceFilter").value === "All devices" ? "all" : byId("assetDeviceFilter").value,
    status: byId("assetStatusFilter").value === "All statuses" ? "all" : byId("assetStatusFilter").value,
    condition: byId("assetConditionFilter").value === "All conditions" ? "all" : byId("assetConditionFilter").value,
    assignment: byId("assetAssignmentFilter").value,
  };
  saveState();
  renderAssets();
}

function assetFiltersActive() {
  return Object.values({ ...defaultState.assetFilters, ...(state.assetFilters || {}) }).some((value) => value !== "all");
}

function resetAssetFilters() {
  state.assetFilters = { ...defaultState.assetFilters };
  saveState();
  renderAssets();
}

function canPauseTicketTimer(ticket) {
  if (!ticket || ticket.slaPaused || !isActiveTicket(ticket)) return false;
  if (["super_admin", "admin"].includes(currentRole())) return true;
  return currentRole() === "team_lead" && ticket.assignedToId === currentUser().id;
}

function canResumeTicketTimer(ticket) {
  if (!ticket || !ticket.slaPaused || !isActiveTicket(ticket)) return false;
  if (["super_admin", "admin"].includes(currentRole())) return true;
  return currentRole() === "team_lead" && ticket.assignedToId === currentUser().id;
}

async function pauseTicketTimer(ticketId) {
  const ticket = state.tickets.find((item) => item.id === ticketId);
  if (!canPauseTicketTimer(ticket)) return notify("You cannot pause this ticket timer.");
  const reason = await requestAppText({ title: "Pause Ticket Timer", message: "Explain why the SLA timer should be paused.", label: "Pause reason", confirmLabel: "Pause Timer", required: true });
  if (reason === null) return;
  try {
    await apiRequest(`/api/tickets/${encodeURIComponent(ticketId)}/pause`, {
      method: "POST", body: JSON.stringify({ version: ticket.version, reason: reason.trim() }),
    });
    await hydrateFromBackend();
  } catch (error) { notify(error.message); }
}

async function resumeTicketTimer(ticketId) {
  const ticket = state.tickets.find((item) => item.id === ticketId);
  if (!canResumeTicketTimer(ticket)) return notify("You cannot resume this ticket timer.");
  try {
    await apiRequest(`/api/tickets/${encodeURIComponent(ticketId)}/resume`, {
      method: "POST", body: JSON.stringify({ version: ticket.version }),
    });
    await hydrateFromBackend();
  } catch (error) { notify(error.message); }
}

function canReopenTicket(ticket) {
  if (!ticket || !["Resolved", "Closed"].includes(ticket.status)) return false;
  if (ticket.requesterId !== currentUser()?.id) return false;
  const anchor = ticket.status === "Closed" ? ticket.closedAt : ticket.resolvedAt;
  if (!anchor) return false;
  return dateFromText(ticket.reopenUntil || addHours(anchor, REOPEN_HOURS)) > appNow();
}

function canConfirmResolution(ticket) {
  return Boolean(ticket && ticket.status === "Resolved" && ticket.requesterId === currentUser()?.id);
}

async function confirmTicketResolution(ticketId) {
  const ticket = state.tickets.find((item) => item.id === ticketId);
  if (!canConfirmResolution(ticket)) return notify("Only the requester can confirm this resolution.");
  try {
    await apiRequest(`/api/tickets/${encodeURIComponent(ticketId)}/confirm-resolution`, {
      method: "POST", body: JSON.stringify({ version: ticket.version }),
    });
    await hydrateFromBackend();
    notify("Resolution confirmed. The ticket is closed.");
  } catch (error) { notify(error.message); }
}

async function reopenTicket(ticketId) {
  const ticket = state.tickets.find((item) => item.id === ticketId);
  if (!canReopenTicket(ticket)) return notify("This ticket can no longer be reopened.");
  const reason = await requestAppText({ title: "Reopen Ticket", message: "Add a reason for reopening this ticket, if needed.", label: "Reason", confirmLabel: "Reopen Ticket" });
  if (reason === null) return;
  try {
    await apiRequest(`/api/tickets/${encodeURIComponent(ticketId)}/reopen`, {
      method: "POST", body: JSON.stringify({ version: ticket.version, reason }),
    });
    await hydrateFromBackend();
  } catch (error) { notify(error.message); }
}

function assetMatchesSearch(asset, query) {
  if (!query) return true;
  return [
    asset.device,
    asset.brandModel,
    asset.serialNumber,
    asset.os,
    asset.status,
    titleCase(asset.status),
    asset.condition,
    titleCase(asset.condition),
    asset.remark,
    asset.currentUser,
    asset.assignedDate,
    asset.returnedDate,
    asset.history.map((item) => `${item.at} ${item.user || ""} ${item.action}`).join(" "),
  ]
    .join(" ")
    .toLowerCase()
    .includes(query);
}

function renderAssetCounters() {
  const laptopAssets = state.assets.filter((asset) => isDeviceType(asset, "Laptop"));
  const counters = [
    ["Total Assets", state.assets.length, "var(--primary)"],
    ["Total Laptops", laptopAssets.length, "var(--teal)"],
    ["Assigned Laptops", laptopAssets.filter((asset) => asset.status === "assigned").length, "var(--green)"],
    ["Unassigned Laptops", laptopAssets.filter((asset) => asset.status === "unassigned").length, "var(--amber)"],
    ["Faulty Laptops", laptopAssets.filter((asset) => asset.condition === "faulty").length, "var(--red)"],
    ["Fair Laptops", laptopAssets.filter((asset) => asset.condition === "fair").length, "var(--amber)"],
    ["Missing Laptops", laptopAssets.filter((asset) => asset.condition === "missing").length, "var(--red)"],
  ];
  state.assetCounterConfig.forEach((deviceType) => {
    if (deviceType.toLowerCase() === "laptop") return;
    counters.push([`Total ${titleCase(deviceType)}`, state.assets.filter((asset) => isDeviceType(asset, deviceType)).length, "var(--primary-dark)"]);
  });
  byId("assetMetricGrid").innerHTML = counters
    .map(([label, value, color]) => `<article class="metric-card" style="border-left-color:${color}"><strong>${value}</strong><span>${escapeHtml(label)}</span></article>`)
    .join("");
}

function handleAssetAction(action, assetId) {
  closeOtherAssetMenus();
  if (action === "edit") return openEditAssetDialog(assetId);
  if (action === "archive") return archiveAsset(assetId);
  if (action === "download-history") return downloadAssetHistory(assetId);
  if (action === "delete") return deleteAsset(assetId);
}

function closeOtherAssetMenus(activeMenu = null) {
  document.querySelectorAll(".row-action-menu[open]").forEach((menu) => {
    if (menu !== activeMenu) menu.removeAttribute("open");
  });
  openAssetMenuId = activeMenu?.dataset.assetMenuId || null;
  updateAssetMenuState(activeMenu?.open ? activeMenu : null);
}

function closeAssetMenusFromOutside(event) {
  if (!event.target.closest?.(".row-action-menu")) closeOtherAssetMenus();
}

function toggleAssetFilters(event) {
  event.stopPropagation();
  closeOtherAssetMenus();
  const dropdown = byId("assetFilterDropdown");
  const willOpen = dropdown.classList.contains("is-hidden");
  dropdown.classList.toggle("is-hidden", !willOpen);
  byId("assetFilterToggle").setAttribute("aria-expanded", String(willOpen));
}

function closeAssetFiltersFromOutside(event) {
  if (event.target.closest?.(".asset-filter-menu")) return;
  byId("assetFilterDropdown")?.classList.add("is-hidden");
  byId("assetFilterToggle")?.setAttribute("aria-expanded", "false");
}

function updateAssetMenuState(activeMenu = null) {
  const wrap = byId("assetRows")?.closest(".asset-table-wrap");
  const openMenu = activeMenu || document.querySelector(".row-action-menu[open]");
  document.querySelectorAll(".row-action-menu.opens-upward").forEach((menu) => menu.classList.remove("opens-upward"));
  if (openMenu) positionAssetActionMenu(openMenu);
  wrap?.classList.toggle("menu-open", !!openMenu);
  byId("assetRows")?.querySelectorAll("tr").forEach((row) => {
    row.classList.toggle("action-menu-active", !!openMenu && row.contains(openMenu));
  });
}

function positionAssetActionMenu(menu) {
  const list = menu.querySelector(".row-action-list");
  const summary = menu.querySelector("summary");
  if (!list || !summary) return;
  const gap = 6;
  const summaryRect = summary.getBoundingClientRect();
  const viewportPadding = 8;
  const listWidth = list.offsetWidth;
  const listHeight = list.offsetHeight;
  const left = Math.min(
    window.innerWidth - listWidth - viewportPadding,
    Math.max(viewportPadding, summaryRect.right - listWidth),
  );
  const fitsBelow = summaryRect.bottom + gap + listHeight <= window.innerHeight - viewportPadding;
  const top = fitsBelow
    ? summaryRect.bottom + gap
    : Math.max(viewportPadding, summaryRect.top - gap - listHeight);
  list.style.left = `${left}px`;
  list.style.top = `${top}px`;
}

async function archiveAsset(assetId) {
  if (!canManage()) return notify("Only Super Admin and Admin can archive assets.");
  const asset = state.assets.find((item) => item.id === assetId);
  if (!asset) return notify("Asset not found.");
  if (!await confirmAppAction({ title: "Archive Asset", message: `Archive asset ${asset.serialNumber}? It will leave the active register, but its audit and custody history will be retained.`, confirmLabel: "Archive" })) return;
  try {
    await apiRequest(`/api/assets/${encodeURIComponent(assetId)}/archive`, { method: "POST" });
    await hydrateFromBackend();
  } catch (error) {
    notify(error.message);
  }
}

async function deleteAsset(assetId) {
  if (!canPermanentlyDelete()) return notify("Only Super Admin can permanently delete assets.");
  const asset = state.assets.find((item) => item.id === assetId);
  if (!asset) return notify("Asset not found.");
  if (!await confirmAppAction({ title: "Delete Asset", message: `Permanently delete asset ${asset.serialNumber}? The asset and its custody history cannot be recovered.`, confirmLabel: "Delete", danger: true })) return;
  try {
    await apiRequest(`/api/assets/${encodeURIComponent(assetId)}`, { method: "DELETE" });
    await hydrateFromBackend();
  } catch (error) {
    notify(error.message);
  }
}

function downloadAssetHistory(assetId) {
  if (!canManage()) return notify("Only Super Admin and Admin can download asset history.");
  const asset = state.assets.find((item) => item.id === assetId);
  if (!asset) return notify("Asset not found.");
  const lines = [
    `${asset.serialNumber} - ${asset.device} ${asset.brandModel}`.trim(),
    "",
    ...asset.history.map((item) => `${formatDisplayDateTime(item.at)} | ${item.user || "-"} | ${item.action}`),
  ];
  downloadText(`${asset.serialNumber || asset.id}-asset-history.txt`, lines.join("\n"));
  logActivity(currentUser().id, "asset_history_downloaded", `Downloaded history for asset ${asset.serialNumber}`);
}

function openCreateAssetDialog() {
  state.editingAssetId = null;
  openAssetDialog();
}

function openEditAssetDialog(assetId) {
  state.editingAssetId = assetId;
  openAssetDialog();
}

function openAssetDialog() {
  if (!canManage()) return notify("Only Super Admin and Admin can edit the asset register.");
  const dialog = byId("assetDialog");
  const asset = state.assets.find((item) => item.id === state.editingAssetId) || null;
  const context = asset ? `asset-${asset.id}` : "asset-new";
  if (dialog.dataset.minimized === "true" && dialog.dataset.context === context) return showDialog("assetDialog", context);
  clearDialogDraft(dialog);
  byId("assetDialogTitle").textContent = asset ? `Edit ${asset.serialNumber}` : "Add Asset";
  byId("assetDevice").value = asset?.device || "";
  byId("assetBrandModel").value = asset?.brandModel || "";
  byId("assetSerialNumber").value = asset?.serialNumber || "";
  byId("assetOs").value = asset?.os || "";
  byId("assetStatus").value = asset?.status || "unassigned";
  byId("assetCondition").value = asset?.condition || "good";
  byId("assetRemark").value = asset?.remark || "";
  populateAssetUserOptions(asset);
  byId("assetAssignedDate").value = asset?.assignedDate || "";
  byId("assetReturnedDate").value = asset?.returnedDate || "";
  byId("assetHistory").value = asset?.history?.map((item) => `${formatDisplayDateTime(item.at)} | ${item.user || "-"} | ${item.action}`).join("\n") || "";
  updateAssetRequiredState();
  showDialog("assetDialog", context);
}

function updateAssetRequiredState() {
  const returnedDate = byId("assetReturnedDate");
  const isUnassigned = byId("assetStatus").value === "unassigned";
  returnedDate.required = isUnassigned;
  returnedDate.closest("label").firstChild.textContent = isUnassigned ? "Returned Date (required)" : "Returned Date";
  returnedDate.closest("label").classList.toggle("required-when-unassigned", isUnassigned);
}

function populateAssetUserOptions(asset = null) {
  const select = byId("assetCurrentUser");
  const employees = state.people
    .filter((person) => person.active && !person.archived)
    .sort((left, right) => fullName(left).localeCompare(fullName(right)));
  select.innerHTML = `<option value="">Select staff member</option>${employees
    .map((person) => `<option value="${escapeAttribute(person.id)}">${escapeHtml(fullName(person))}</option>`)
    .join("")}`;
  const matchedByName = employees.find((person) => fullName(person).toLowerCase() === String(asset?.currentUser || "").toLowerCase());
  select.value = asset?.assignedUserId || matchedByName?.id || "";
}

async function saveAsset() {
  if (!canManage()) return notify("Only Super Admin and Admin can edit the asset register.");
  const device = byId("assetDevice").value.trim();
  const brandModel = byId("assetBrandModel").value.trim();
  const serialNumber = byId("assetSerialNumber").value.trim();
  const operatingSystem = byId("assetOs").value.trim();
  const status = byId("assetStatus").value;
  const condition = byId("assetCondition").value;
  const assignedUserId = byId("assetCurrentUser").value;
  const assignedDateValue = byId("assetAssignedDate").value;
  const returnedDateValue = byId("assetReturnedDate").value;
  const requiredValues = [
    ["Device", device], ["Brand/Model", brandModel], ["Serial Number", serialNumber], ["OS", operatingSystem],
    ["Status", status], ["Condition", condition], ["Current User", assignedUserId], ["Assigned Date", assignedDateValue],
  ];
  const missing = requiredValues.find(([, value]) => !value);
  if (missing) return notify(`${missing[0]} is required.`);
  if (status === "unassigned" && !returnedDateValue) return notify("Returned Date is required when Status is Unassigned.");
  const duplicate = state.assets.find((asset) => asset.serialNumber.toLowerCase() === serialNumber.toLowerCase() && asset.id !== state.editingAssetId);
  if (duplicate) return notify("That serial number already exists in the asset register.");
  const existing = state.assets.find((asset) => asset.id === state.editingAssetId);
  const assignedPerson = state.people.find((person) => person.active && !person.archived && person.id === assignedUserId);
  if (!assignedPerson) return notify("Current User must match an active employee in People.");
  const payload = {
    asset_tag: existing?.assetTag || null,
    device, brand_model: brandModel, serial_number: serialNumber,
    operating_system: operatingSystem, status,
    condition, remark: byId("assetRemark").value.trim(),
    assigned_user_id: assignedPerson.id, assigned_date: assignedDateValue || null,
    returned_date: returnedDateValue || null,
  };
  try {
    await apiRequest(existing ? `/api/assets/${encodeURIComponent(existing.id)}` : "/api/assets", {
      method: existing ? "PUT" : "POST",
      body: JSON.stringify(existing ? { ...payload, version: existing.version } : payload),
    });
  } catch (error) {
    return notify(error.message);
  }
  state.editingAssetId = null;
  clearDialogDraft(byId("assetDialog"));
  byId("assetDialog").close();
  await hydrateFromBackend();
}

function downloadAssetRegister() {
  if (!canManage()) return notify("Only Super Admin and Admin can download the asset register.");
  const header = ["DEVICE", "BRAND/MODEL", "SERIAL NUMBER", "OS", "STATUS", "CONDITION", "REMARK", "CURRENT USER", "ASSIGNED DATE", "RETURNED DATE", "ASSET USER HISTORY"];
  const rows = state.assets.map((asset) =>
    [asset.device, asset.brandModel, asset.serialNumber, asset.os, asset.status, asset.condition, asset.remark, asset.currentUser, formatDisplayDate(asset.assignedDate), formatDisplayDate(asset.returnedDate), asset.history.map((item) => `${formatDisplayDateTime(item.at)} | ${item.user || "-"} | ${item.action}`).join("; ")]
      .map(csvEscape)
      .join(","),
  );
  downloadText("asset-register.csv", [header.join(","), ...rows].join("\n"));
  logActivity(currentUser().id, "asset_register_downloaded", "Downloaded asset register");
}

async function importAssetRegister(event) {
  if (!canManage()) return notify("Only Super Admin and Admin can bulk upload assets.");
  const file = event.target.files?.[0];
  if (!file) return;
  let imported = [];
  if (file.name.toLowerCase().endsWith(".xlsx")) {
    if (!backendAvailable) {
      event.target.value = "";
      return notify("XLSX upload requires the backend server. You can also save the Excel sheet as CSV and upload it.");
    }
    const response = await fetch(`${API_BASE}/api/parse-assets`, { method: "POST", body: await file.arrayBuffer() });
    const payload = await response.json();
    if (!payload.ok) {
      event.target.value = "";
      return notify(`Could not read Excel file: ${payload.error}`);
    }
    imported = parseAssetUploadRows(payload.rows || []);
  } else {
    imported = parseAssetUpload(await file.text());
  }
  if (!imported.length) {
    event.target.value = "";
    return notify("No valid asset rows found. Use Excel to save the register as CSV or TSV, then upload it.");
  }
  const rows = imported.map((asset) => {
    const assigned = state.people.find((person) => fullName(person).toLowerCase() === asset.currentUser.toLowerCase());
    return {
      device: asset.device, brand_model: asset.brandModel, serial_number: asset.serialNumber,
      operating_system: asset.os || "", status: ["assigned", "unassigned", "repair", "lost", "retired", "disposed"].includes(asset.status) ? asset.status : "unassigned",
      condition: ["good", "fair", "faulty", "missing"].includes(asset.condition) ? asset.condition : "good",
      remark: asset.remark || "", assigned_user_id: assigned?.id || null,
      assigned_date: asset.assignedDate || null, returned_date: asset.returnedDate || null,
    };
  });
  try {
    const preview = await apiRequest("/api/imports/assets", { method: "POST", body: JSON.stringify({ rows, commit: false }) });
    if (!await confirmAppAction({ title: "Import Assets", message: `Import preview: ${preview.created} new, ${preview.updated} updates. Commit all ${preview.rows.length} rows?`, confirmLabel: "Import" })) return;
    const result = await apiRequest("/api/imports/assets", { method: "POST", body: JSON.stringify({ rows: preview.rows, commit: true }) });
    await hydrateFromBackend();
    notify(`Bulk import complete. ${result.created} added, ${result.updated} updated.`);
  } catch (error) { notify(error.message); }
  finally { event.target.value = ""; }
}

function parseAssetUpload(text) {
  const delimiter = text.includes("\t") ? "\t" : ",";
  return parseAssetUploadRows(parseDelimitedRows(text, delimiter));
}

function parseAssetUploadRows(rows) {
  rows = rows.filter((row) => row.some(Boolean));
  if (rows.length < 2) return [];
  const headerIndex = findAssetHeaderRow(rows);
  if (headerIndex < 0) return [];
  const headers = rows[headerIndex].map((cell) => normalizeHeader(cell));
  return rows.slice(headerIndex + 1).map((row) => {
    const record = Object.fromEntries(headers.map((header, index) => [header, row[index] || ""]));
    const brand = assetRecordValue(record, ["brand"]);
    const model = assetRecordValue(record, ["model"]);
    const explicitBrandModel = assetRecordValue(record, ["brandmodel", "brand/model"]);
    const serialNumber = assetRecordValue(record, ["serialnumber", "deviceidserialno", "deviceidserialnumber", "serialno", "serial"]);
    const previousUser = assetRecordValue(record, ["previoususer", "assetuserhistory", "userhistory"]);
    const extraRemark = assetRemarkDetails(record);
    const history = parseAssetHistoryText(previousUser || assetRecordValue(record, ["assetuserhistory", "history"]));
    const asset = makeAsset({
      id: "",
      device: assetRecordValue(record, ["device"]) || "Unspecified Device",
      brandModel: explicitBrandModel || [brand, model].filter(Boolean).join(" ") || "Unspecified Brand/Model",
      serialNumber,
      os: assetRecordValue(record, ["os"]),
      status: assetRecordValue(record, ["status"]),
      condition: assetRecordValue(record, ["condition"]),
      remark: [assetRecordValue(record, ["remark"]), extraRemark].filter(Boolean).join(" | "),
      currentUser: assetRecordValue(record, ["currentuser", "user"]),
      assignedDate: formatAssetDate(assetRecordValue(record, ["assigneddate"])),
      returnedDate: formatAssetDate(assetRecordValue(record, ["returneddate", "datereturned", "returndate", "returnedon"])),
      history,
    });
    if (!asset.serialNumber) return null;
    if (!asset.history.length) asset.history.push(assetHistoryItem(nowText(), asset.currentUser || "Bulk upload", "Imported from bulk upload"));
    return asset;
  }).filter(Boolean);
}

function findAssetHeaderRow(rows) {
  return rows.findIndex((row) => {
    const headers = row.map((cell) => normalizeHeader(cell));
    const hasDevice = headers.includes("device");
    const hasSerial = headers.some((header) => ["serialnumber", "deviceidserialno", "deviceidserialnumber", "serialno", "serial"].includes(header));
    const hasOwner = headers.includes("currentuser") || headers.includes("previoususer") || headers.includes("userhistory");
    const hasCondition = headers.includes("condition") || headers.includes("status");
    return hasDevice && hasSerial && hasOwner && hasCondition;
  });
}

function assetRecordValue(record, keys) {
  for (const key of keys) {
    const normalizedKey = normalizeHeader(key);
    if (record[normalizedKey] !== undefined && String(record[normalizedKey]).trim() !== "") return String(record[normalizedKey]).trim();
  }
  return "";
}

function assetRemarkDetails(record) {
  const details = [
    ["RAM/ROM", assetRecordValue(record, ["ramrom"])],
    ["Position", assetRecordValue(record, ["position"])],
    ["Admin Access", assetRecordValue(record, ["adminaccess"])],
    ["Asset Form", assetRecordValue(record, ["assetform"])],
  ];
  return details
    .filter(([, value]) => value)
    .map(([label, value]) => `${label}: ${value}`)
    .join(" | ");
}

function formatAssetDate(value) {
  const text = String(value || "").trim();
  if (!text) return "";
  const displayDate = text.match(/^(\d{2})\/(\d{2})\/(\d{4})$/);
  if (displayDate) return `${displayDate[3]}-${displayDate[2]}-${displayDate[1]}`;
  if (/^\d{4}-\d{2}-\d{2}/.test(text)) return text.slice(0, 10);
  const serial = Number(text);
  if (Number.isFinite(serial) && serial > 20000 && serial < 80000) {
    const excelEpoch = Date.UTC(1899, 11, 30);
    return new Date(excelEpoch + serial * 86400000).toISOString().slice(0, 10);
  }
  const parsed = new Date(text);
  return Number.isNaN(parsed.getTime()) ? text : parsed.toISOString().slice(0, 10);
}

function parseDelimitedRows(text, delimiter) {
  const rows = [];
  let row = [];
  let cell = "";
  let quoted = false;
  for (let index = 0; index < text.length; index += 1) {
    const char = text[index];
    const next = text[index + 1];
    if (char === '"' && quoted && next === '"') {
      cell += '"';
      index += 1;
    } else if (char === '"') {
      quoted = !quoted;
    } else if (char === delimiter && !quoted) {
      row.push(cell.trim());
      cell = "";
    } else if ((char === "\n" || char === "\r") && !quoted) {
      if (char === "\r" && next === "\n") index += 1;
      row.push(cell.trim());
      rows.push(row);
      row = [];
      cell = "";
    } else {
      cell += char;
    }
  }
  row.push(cell.trim());
  rows.push(row);
  return rows;
}

function parseAssetHistoryText(value) {
  return String(value || "")
    .split(/\n|;/)
    .map((line) => line.trim())
    .filter(Boolean)
    .map((line) => {
      const parts = line.split("|").map((item) => item.trim());
      return parts.length >= 3 ? assetHistoryItem(parts[0], parts[1], parts.slice(2).join(" | ")) : assetHistoryItem(nowText(), "", line);
    });
}

async function customizeAssetCounters() {
  if (!canManage()) return notify("Only Super Admin and Admin can customize asset counters.");
  const current = state.assetCounterConfig.join(", ");
  const next = await requestAppText({ title: "Customize Asset Counters", message: "Enter the device types that should appear in the asset counters.", label: "Device types, separated by commas", value: current, confirmLabel: "Save Counters", required: true });
  if (next === null) return;
  state.assetCounterConfig = next.split(",").map((item) => item.trim()).filter(Boolean);
  if (!state.assetCounterConfig.some((item) => item.toLowerCase() === "laptop")) state.assetCounterConfig.unshift("Laptop");
  try {
    await apiRequest("/api/settings/assetCounterConfig", {
      method: "PUT", body: JSON.stringify({ value: { values: state.assetCounterConfig } }),
    });
    await hydrateFromBackend();
  } catch (error) { notify(error.message); }
}

function isDeviceType(asset, deviceType) {
  return asset.device.toLowerCase().includes(deviceType.toLowerCase());
}

function renderPeople() {
  const query = (state.peopleSearch || "").toLowerCase();
  const people = visiblePeople().filter((person) => personMatchesSearch(person, query));
  const mode = state.peopleViewMode || "tiles";
  byId("peopleSearch").value = state.peopleSearch || "";
  byId("peopleViewMode").value = mode;
  byId("addUser").hidden = !canManage();
  byId("bulkUploadPeople").hidden = !canManage();
  byId("peopleGrid").className = `people-grid people-view-${mode}`;
  byId("peopleGrid").innerHTML =
    people
      .map(
        (person) => `<article class="person-card ${person.archived ? "archived-person" : ""}" data-person-id="${escapeAttribute(person.id)}" tabindex="0" role="button" data-tooltip="Open full profile, history, and activity.">
        <div class="person-avatar">${escapeHtml(personInitials(person))}</div>
        <div class="person-card-title">
          <strong>${escapeHtml(fullName(person))}</strong>
          ${person.archived ? `<span class="status-pill archived-pill">Archived</span>` : ""}
        </div>
        <p class="meta">${escapeHtml(roles[person.role].label)} | ${escapeHtml(person.department)} | ${escapeHtml(person.team)}</p>
        <p class="person-card-content">${escapeHtml(person.email)}<br><span class="meta">Username: ${escapeHtml(person.username)}</span><br><span class="meta">Lead: ${escapeHtml(person.leadId ? personName(person.leadId) : "None")}</span></p>
        <div class="person-card-actions">
          ${
            canEditUser(person)
              ? `<button class="secondary-action" type="button" data-edit-user="${escapeAttribute(person.id)}" data-tooltip="Edit this user's profile and login information.">Edit Profile</button>`
              : ""
          }
          ${
            canArchiveOrDeleteUser(person)
              ? `<button class="${person.archived ? "secondary-action" : "quiet-action"}" type="button" data-toggle-user-archive="${escapeAttribute(person.id)}" data-tooltip="${person.archived ? "Unarchive this user and restore login access." : "Archive this user and disable login access."}">${person.archived ? "Unarchive" : "Archive"}</button>`
              : ""
          }
          ${
            canPermanentlyDelete() && canArchiveOrDeleteUser(person) && person.archived
              ? `<button class="danger-action" type="button" data-delete-user="${escapeAttribute(person.id)}" data-tooltip="Permanently delete this archived account while retaining anonymized service history.">Delete</button>`
              : ""
          }
        </div>
      </article>`,
      )
      .join("") || emptyState("No people are visible for this account.");
  byId("peopleGrid").querySelectorAll("[data-person-id]").forEach((card) => {
    card.addEventListener("click", (event) => {
      if (event.target.closest("button")) return;
      openPeopleDetailLayer(card.dataset.personId);
    });
    card.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        openPeopleDetailLayer(card.dataset.personId);
      }
    });
  });
  byId("peopleGrid").querySelectorAll("[data-edit-user]").forEach((button) => button.addEventListener("click", () => openEditUserDialog(button.dataset.editUser)));
  byId("peopleGrid").querySelectorAll("[data-toggle-user-archive]").forEach((button) => button.addEventListener("click", () => toggleUserArchive(button.dataset.toggleUserArchive)));
  byId("peopleGrid").querySelectorAll("[data-delete-user]").forEach((button) => button.addEventListener("click", () => deleteUser(button.dataset.deleteUser)));
  if (state.activePersonId && canViewPersonDetail(state.activePersonId)) renderPeopleDetailLayer();
  else closePeopleDetailLayer(false);
}

function personMatchesSearch(person, query) {
  if (!query) return true;
  return [
    fullName(person),
    person.email,
    person.username,
    person.department,
    person.team,
    roles[person.role]?.label,
    person.leadId ? personName(person.leadId) : "",
  ]
    .join(" ")
    .toLowerCase()
    .includes(query);
}

function personInitials(person) {
  return `${person.firstName?.[0] || ""}${person.lastName?.[0] || ""}`.toUpperCase() || "U";
}

function canViewPersonDetail(personId) {
  return visiblePeople().some((person) => person.id === personId);
}

function openPeopleDetailLayer(personId) {
  if (!canViewPersonDetail(personId)) return notify("You cannot view this user's details.");
  state.activePersonId = personId;
  renderPeopleDetailLayer();
}

function closePeopleDetailLayer(clearActive = true) {
  if (clearActive) state.activePersonId = null;
  byId("peopleDetailLayer").classList.add("is-hidden");
  byId("peopleDetailContent").innerHTML = "";
}

function renderPeopleDetailLayer() {
  const person = state.people.find((item) => item.id === state.activePersonId);
  if (!person || !canViewPersonDetail(person.id)) return closePeopleDetailLayer();
  const tickets = userTickets(person.id);
  const logs = userActivityLogs(person.id);
  byId("peopleDetailContent").innerHTML = `<div class="people-detail-header">
      <div class="person-avatar large-avatar">${escapeHtml(personInitials(person))}</div>
      <div>
        <span class="status-pill">${escapeHtml(roles[person.role].label)}</span>
        <h2>${escapeHtml(fullName(person))}</h2>
        <p class="meta">${escapeHtml(person.email || "No email")} | ${escapeHtml(person.department || "No department")}</p>
      </div>
    </div>
    <div class="detail-actions">
      <button class="secondary-action" type="button" data-download-user>Download All Details</button>
      ${canManage() ? `<button class="primary-action" type="button" data-reset-password="${escapeAttribute(person.id)}">Send Password Reset</button>` : ""}
    </div>
    <section class="detail-section">
      ${personDetailRows(person).map(([label, value]) => `<div class="detail-row"><strong>${escapeHtml(label)}</strong><span>${escapeHtml(value || "-")}</span></div>`).join("")}
    </section>
    <section class="detail-section">
      <h3>User History</h3>
      <div class="history-list compact-history">${tickets.map((ticket) => `<article class="history-item"><strong>${escapeHtml(ticketLabel(ticket))} | ${escapeHtml(ticket.status)}</strong><p class="meta">${escapeHtml(formatDisplayDateTime(ticket.createdAt))} | ${escapeHtml(ticket.title)}</p></article>`).join("") || emptyState("No ticket history for this user.")}</div>
    </section>
    <section class="detail-section">
      <h3>Activity</h3>
      <div class="history-list compact-history">${logs.map((log) => `<article class="history-item"><strong>${escapeHtml(formatActionName(log.action))}</strong><p>${escapeHtml(log.details)}</p><p class="meta">${escapeHtml(formatDisplayDateTime(log.at))}</p></article>`).join("") || emptyState("No activity logs for this user.")}</div>
    </section>`;
  byId("peopleDetailLayer").classList.remove("is-hidden");
  byId("peopleDetailContent").querySelector("[data-download-user]")?.addEventListener("click", () => downloadUserDetail(person.id));
  byId("peopleDetailContent").querySelector("[data-reset-password]")?.addEventListener("click", () => sendPasswordResetLink(person.id));
}

function personDetailRows(person) {
  return [
    ["User ID", person.id],
    ["First Name", person.firstName],
    ["Last Name", person.lastName],
    ["Username", person.username],
    ["Email", person.email],
    ["Role", roles[person.role]?.label || person.role],
    ["Department", person.department],
    ["Team", person.team],
    ["Team Lead", person.leadId ? personName(person.leadId) : "None"],
    ["Status", person.archived ? "Archived" : person.active === false ? "Inactive" : "Active"],
  ];
}

function userTickets(personId) {
  return state.tickets.filter((ticket) => ticket.requesterId === personId || ticket.assignedToId === personId);
}

function userActivityLogs(personId) {
  return visibleActivityLogs().filter((log) => log.actorId === personId);
}

function downloadUserDetail(personId) {
  const person = state.people.find((item) => item.id === personId);
  if (!person || !canViewPersonDetail(personId)) return notify("You cannot download this user's details.");
  const filename = `${person.username || person.id}-all-details.txt`;
  downloadText(filename, userDetailText(person));
  logActivity(currentUser().id, "user_detail_downloaded", `Downloaded all details for ${fullName(person)}`);
}

function userDetailText(person) {
  const detailLines = [`${fullName(person)} (${person.id})`, "", ...personDetailRows(person).map(([label, value]) => `${label}: ${value || "-"}`)];
  const historyLines = ["", "Ticket History", ...userTickets(person.id).map((ticket) => `${ticket.id} | ${ticket.status} | ${formatDisplayDateTime(ticket.createdAt)} | ${ticket.title}`)];
  const activityLines = ["", "Activity", ...userActivityLogs(person.id).map((log) => `${formatDisplayDateTime(log.at)} | ${formatActionName(log.action)} | ${log.details}`)];
  return [...detailLines, ...historyLines, ...activityLines].join("\n");
}

async function sendPasswordResetLink(personId) {
  const person = state.people.find((item) => item.id === personId);
  if (!person || !canEditUser(person)) return notify("You cannot send a password reset to this user.");
  if (!person.email) return notify("This user does not have an email address.");
  try {
    const response = await apiRequest("/api/auth/request-password-reset", {
      method: "POST", body: JSON.stringify({ identity: person.email }),
    });
    notify(response.message);
  } catch (error) {
    notify(error.message);
  }
}

function openCreateUserDialog() {
  state.editingUserId = null;
  openUserDialog();
}

function openEditUserDialog(userId) {
  state.editingUserId = userId;
  openUserDialog();
}

function openUserDialog() {
  if (!canManage()) return;
  const dialog = byId("userDialog");
  const person = state.people.find((item) => item.id === state.editingUserId) || null;
  const context = person ? `user-${person.id}` : "user-new";
  if (dialog.dataset.minimized === "true" && dialog.dataset.context === context) return showDialog("userDialog", context);
  clearDialogDraft(dialog);
  if (person && !canEditUser(person)) return notify("Admin cannot edit Super Admin profiles.");
  byId("userDialogTitle").textContent = person ? `Edit ${fullName(person)}` : "Create User";
  populateSelect("userRole", allowedRoleKeys().map((key) => roles[key].label));
  populateSelect("userTeam", state.lookups.team);
  populateSelect("userLead", ["No Team Lead", ...state.people.filter((item) => item.active && !item.archived && item.role === "team_lead").map(fullName)]);
  byId("userFirstName").value = person?.firstName || "";
  byId("userLastName").value = person?.lastName || "";
  byId("userEmail").value = person?.email || "";
  byId("userDepartment").value = person?.department || "";
  byId("userUsername").value = person?.username || "";
  byId("userPassword").value = "";
  byId("userPassword").type = "password";
  byId("showUserPassword").checked = false;
  byId("userPasswordField").hidden = false;
  byId("showUserPasswordField").hidden = false;
  byId("userPasswordLabel").textContent = person ? "New temporary password (optional)" : "Password";
  updateUserPasswordCriteria();
  byId("userRole").value = person ? roles[person.role].label : roles.user.label;
  byId("userTeam").value = person?.team || state.lookups.team[0];
  byId("userLead").value = person?.leadId ? fullName(personById(person.leadId)) : "No Team Lead";
  showDialog("userDialog", context);
}

function toggleUserPasswordVisibility() {
  byId("userPassword").type = byId("showUserPassword").checked ? "text" : "password";
}

function userPasswordMeetsCriteria(password) {
  return password.length >= 6 && /\d/.test(password);
}

function updateUserPasswordCriteria(showInvalid = false) {
  const password = byId("userPassword").value;
  const criteria = byId("userPasswordCriteria");
  const blankAllowed = Boolean(state.editingUserId) && !password;
  const valid = userPasswordMeetsCriteria(password);
  criteria.classList.toggle("is-valid", valid);
  criteria.classList.toggle("is-invalid", showInvalid && !valid && !blankAllowed);
  criteria.textContent = blankAllowed
    ? "Leave blank to keep the current password. Enter a value to issue a temporary password."
    : valid
    ? "Password criteria met: at least 6 characters with at least one number."
    : "Password must be at least 6 characters and include at least one number.";
  return blankAllowed || valid;
}

async function saveUserProfile() {
  const roleKey = roleKeyFromLabel(byId("userRole").value);
  if (currentRole() === "admin" && roleKey === "super_admin") return notify("Admin cannot create or edit Super Admin profiles.");
  const existingPerson = state.people.find((person) => person.id === state.editingUserId);
  const temporaryPassword = byId("userPassword").value;
  const username = byId("userUsername").value.trim().toLowerCase();
  if (!byId("userFirstName").value.trim() || !byId("userLastName").value.trim() || !username) return notify("First name, last name, and username are required.");
  const duplicate = state.people.find((person) => person.username === username && person.id !== state.editingUserId);
  if (duplicate) return notify("That username is already in use.");
  const lead = state.people.find((person) => fullName(person) === byId("userLead").value);
  const data = {
    first_name: byId("userFirstName").value.trim(),
    last_name: byId("userLastName").value.trim(),
    email: byId("userEmail").value.trim(),
    department: byId("userDepartment").value.trim(),
    role: roleKey,
    username,
    team: byId("userTeam").value,
    lead_id: lead?.id || null,
    active: existingPerson ? existingPerson.active !== false : true,
    archived: existingPerson ? existingPerson.archived === true : false,
  };
  if ((!existingPerson || temporaryPassword) && !updateUserPasswordCriteria(true)) {
    byId("userPassword").focus();
    return;
  }
  try {
    await apiRequest(existingPerson ? `/api/users/${encodeURIComponent(existingPerson.id)}` : "/api/users", {
      method: existingPerson ? "PATCH" : "POST",
      body: JSON.stringify(existingPerson
        ? { ...data, username: undefined, version: existingPerson.version }
        : { ...data, temporary_password: temporaryPassword }),
    });
    if (existingPerson && temporaryPassword) {
      await apiRequest(`/api/users/${encodeURIComponent(existingPerson.id)}/reset-password`, {
        method: "POST",
        body: JSON.stringify({ temporary_password: temporaryPassword }),
      });
    }
  } catch (error) {
    return notify(error.message);
  }
  state.editingUserId = null;
  clearDialogDraft(byId("userDialog"));
  byId("userDialog").close();
  await hydrateFromBackend();
}

async function importPeopleRegister(event) {
  if (!canManage()) return notify("Only Super Admin and Admin can bulk upload users.");
  const file = event.target.files?.[0];
  if (!file) return;
  let imported = [];
  if (file.name.toLowerCase().endsWith(".xlsx")) {
    if (!backendAvailable) {
      event.target.value = "";
      return notify("XLSX upload requires the backend server. You can also save the user sheet as CSV and upload it.");
    }
    const response = await fetch(`${API_BASE}/api/parse-assets`, { method: "POST", body: await file.arrayBuffer() });
    const payload = await response.json();
    if (!payload.ok) {
      event.target.value = "";
      return notify(`Could not read Excel file: ${payload.error}`);
    }
    imported = parsePeopleUploadRows(payload.rows || []);
  } else {
    imported = parsePeopleUpload(await file.text());
  }
  if (!imported.length) {
    event.target.value = "";
    return notify("No valid user rows found. Include at least first name, last name, and username.");
  }
  const rows = imported.map((person) => ({
    username: person.username, first_name: person.firstName, last_name: person.lastName,
    email: person.email, role: person.role, department: person.department, team: person.team,
    lead_id: person.leadId || null, temporary_password: person.password || null,
  }));
  try {
    const preview = await apiRequest("/api/imports/users", { method: "POST", body: JSON.stringify({ rows, commit: false }) });
    if (!await confirmAppAction({ title: "Import People", message: `Import preview: ${preview.created} new, ${preview.updated} updates. Commit all ${preview.rows.length} rows?`, confirmLabel: "Import" })) return;
    const result = await apiRequest("/api/imports/users", { method: "POST", body: JSON.stringify({ rows: preview.rows, commit: true }) });
    await hydrateFromBackend();
    notify(`People import complete. ${result.created} created, ${result.updated} updated.`);
  } catch (error) { notify(error.message); }
  finally { event.target.value = ""; }
}

function parsePeopleUpload(text) {
  const delimiter = text.includes("\t") ? "\t" : ",";
  return parsePeopleUploadRows(parseDelimitedRows(text, delimiter));
}

function parsePeopleUploadRows(rows) {
  rows = rows.filter((row) => row.some(Boolean));
  if (rows.length < 2) return [];
  const headerIndex = findPeopleHeaderRow(rows);
  if (headerIndex < 0) return [];
  const headers = rows[headerIndex].map((cell) => normalizeHeader(cell));
  return rows.slice(headerIndex + 1).map((row) => {
    const record = Object.fromEntries(headers.map((header, index) => [header, row[index] || ""]));
    const firstName = peopleRecordValue(record, ["firstname", "first"]);
    const lastName = peopleRecordValue(record, ["lastname", "surname", "last"]);
    const username = peopleRecordValue(record, ["username", "user name", "user", "login"]).toLowerCase();
    const roleKey = roleKeyFromText(peopleRecordValue(record, ["role"]) || roles.user.label);
    if (!firstName || !lastName || !username) return null;
    if (currentRole() === "admin" && roleKey === "super_admin") return null;
    const leadName = peopleRecordValue(record, ["teamlead", "lead", "manager"]);
    const lead = state.people.find((person) => person.role === "team_lead" && fullName(person).toLowerCase() === leadName.toLowerCase());
    return {
      firstName,
      lastName,
      email: peopleRecordValue(record, ["email", "emailaddress"]),
      department: peopleRecordValue(record, ["department"]) || peopleRecordValue(record, ["team"]) || "General",
      role: roleKey,
      username,
      password: peopleRecordValue(record, ["password"]),
      team: peopleRecordValue(record, ["team"]) || state.lookups.team[0],
      leadId: lead?.id || "",
    };
  }).filter(Boolean);
}

function roleKeyFromText(value) {
  const normalized = normalizeHeader(value);
  return Object.keys(roles).find((key) => normalizeHeader(key) === normalized || normalizeHeader(roles[key].label) === normalized) || "user";
}

function findPeopleHeaderRow(rows) {
  return rows.findIndex((row) => {
    const headers = row.map((cell) => normalizeHeader(cell));
    return headers.includes("firstname") && headers.includes("lastname") && (headers.includes("username") || headers.includes("user") || headers.includes("login"));
  });
}

function downloadPeopleTemplate() {
  const headers = ["First Name", "Last Name", "Email", "Department", "Role", "Username", "Team", "Team Lead", "Password"];
  downloadText("people-import-template.csv", headers.map(csvEscape).join(","));
  notify("People import template downloaded.");
}

function peopleRecordValue(record, keys) {
  for (const key of keys) {
    const normalizedKey = normalizeHeader(key);
    if (record[normalizedKey] !== undefined && String(record[normalizedKey]).trim() !== "") return String(record[normalizedKey]).trim();
  }
  return "";
}

async function archiveUser(userId) {
  const person = state.people.find((item) => item.id === userId);
  if (!person || !canArchiveOrDeleteUser(person)) return notify("You cannot archive this user.");
  try {
    await apiRequest(`/api/users/${encodeURIComponent(userId)}`, {
      method: "PATCH", body: JSON.stringify({ version: person.version, active: false, archived: true }),
    });
    await hydrateFromBackend();
  } catch (error) { notify(error.message); }
}

function toggleUserArchive(userId) {
  const person = state.people.find((item) => item.id === userId);
  if (!person || !canArchiveOrDeleteUser(person)) return notify("You cannot change this user's archive status.");
  return person.archived ? restoreUser(userId) : archiveUser(userId);
}

async function restoreUser(userId) {
  const person = state.people.find((item) => item.id === userId);
  if (!person || !canArchiveOrDeleteUser(person)) return notify("You cannot restore this user.");
  try {
    await apiRequest(`/api/users/${encodeURIComponent(userId)}`, {
      method: "PATCH", body: JSON.stringify({ version: person.version, active: true, archived: false }),
    });
    await hydrateFromBackend();
  } catch (error) { notify(error.message); }
}

async function deleteUser(userId) {
  if (!canPermanentlyDelete()) return notify("Only Super Admin can permanently delete users.");
  const person = state.people.find((item) => item.id === userId);
  if (!person || !canArchiveOrDeleteUser(person)) return notify("You cannot delete this user.");
  if (!person.archived) return notify("Archive this account before deleting it.");
  if (!await confirmAppAction({ title: "Delete User", message: `Permanently delete ${fullName(person)}? The account cannot be recovered. Ticket and audit history will be retained without the account identity.`, confirmLabel: "Delete", danger: true })) return;
  try {
    await apiRequest(`/api/users/${encodeURIComponent(userId)}`, { method: "DELETE" });
    if (state.activePersonId === userId) closePeopleDetailLayer();
    await hydrateFromBackend();
  } catch (error) { notify(error.message); }
}

function renderKnowledge() {
  byId("addArticle").hidden = !canManage();
  byId("knowledgeSearch").value = state.knowledgeSearch || "";
  const query = (state.knowledgeSearch || "").toLowerCase();
  const articles = state.articles.map(normalizeArticle).filter((article) => canManage() || article.published !== false);
  const visibleArticles = articles.filter((article) => knowledgeArticleMatchesSearch(article, query));
  const selected = visibleArticles.find((article) => article.title === state.activeArticleTitle) || visibleArticles[0];
  state.activeArticleTitle = selected?.title || "";
  byId("articleList").innerHTML = visibleArticles
    .map(
      (article, index) => {
        const expanded = article.title === expandedKnowledgeArticleTitle;
        return `<article class="article-card knowledge-topic ${article.title === state.activeArticleTitle ? "selected-topic" : ""} ${expanded ? "accordion-expanded" : ""} ${article.published === false ? "archived-article" : ""}"><button class="knowledge-topic-main" type="button" data-article-index="${index}" aria-expanded="${expanded}" aria-controls="knowledgeAccordion${index}" data-tooltip="Open this knowledge article."><strong>${escapeHtml(article.title)}</strong><p class="meta">${escapeHtml(article.category)} | ${escapeHtml(article.visibility)}${article.published === false ? " | Archived" : ""}</p></button>${canManage() ? articleActionMenu(article) : ""}<div id="knowledgeAccordion${index}" class="knowledge-accordion-content ${expanded ? "is-expanded" : ""}" aria-hidden="${!expanded}">${expanded ? knowledgeArticleDetail(article) : ""}</div></article>`;
      },
    )
    .join("") || emptyState(query ? "No article matched that keyword." : "No knowledge articles yet.");
  byId("articleDetail").innerHTML = selected ? knowledgeArticleDetail(selected) : emptyState("Select an article to view its content.");
  byId("articleList").querySelectorAll("[data-article-index]").forEach((button) => {
    button.addEventListener("click", () => {
      const title = visibleArticles[Number(button.dataset.articleIndex)]?.title || "";
      if (window.matchMedia("(max-width: 720px)").matches) {
        expandedKnowledgeArticleTitle = expandedKnowledgeArticleTitle === title ? null : title;
      }
      state.activeArticleTitle = title;
      renderKnowledge();
    });
  });
  byId("articleList").querySelectorAll("[data-article-action]").forEach((button) => button.addEventListener("click", () => handleArticleAction(button.dataset.articleAction, button.dataset.articleId)));
  renderKnowledgeSuggestions();
}

function knowledgeArticleMatchesSearch(article, query) {
  if (!query) return true;
  return knowledgeSearchText(article).includes(query);
}

function knowledgeSearchText(article) {
  return [article.title, article.category, article.visibility, article.content].join(" ").toLowerCase();
}

function knowledgeKeywordSuggestions(query = state.knowledgeSearch || "") {
  const term = query.toLowerCase().trim();
  if (!term) return [];
  const suggestions = new Map();
  state.articles.map(normalizeArticle).forEach((article) => {
    [article.title, article.category, article.visibility, ...String(article.content || "").split(/[^a-z0-9]+/i)]
      .map((item) => String(item || "").trim())
      .filter((item) => item.length >= 3 && item.toLowerCase().includes(term))
      .slice(0, 8)
      .forEach((item) => suggestions.set(item.toLowerCase(), item));
  });
  return [...suggestions.values()].slice(0, 6);
}

function renderKnowledgeSuggestions() {
  const box = byId("knowledgeSuggestions");
  const suggestions = knowledgeKeywordSuggestions();
  if (!suggestions.length || document.activeElement !== byId("knowledgeSearch")) {
    box.classList.add("is-hidden");
    box.innerHTML = "";
    return;
  }
  box.innerHTML = suggestions.map((item) => `<button type="button" data-knowledge-suggestion="${escapeAttribute(item)}">${escapeHtml(item)}</button>`).join("");
  box.classList.remove("is-hidden");
}

function closeKnowledgeSuggestionsFromOutside(event) {
  if (event?.target?.closest?.(".keyword-search")) return;
  byId("knowledgeSuggestions")?.classList.add("is-hidden");
}

function normalizeArticle(article) {
  return {
    ...article,
    category: article.category || "General",
    visibility: article.visibility || "All employees",
    content: article.content || `${article.title} guidance is ready for your internal process notes. Add the exact steps, approval requirements, expected response time, and escalation path for this topic.`,
  };
}

function knowledgeArticleDetail(article) {
  return `<div>
    <span class="status-pill">${escapeHtml(article.category)}</span>
    <h2>${escapeHtml(article.title)}</h2>
    <p class="meta">${escapeHtml(article.visibility)}${article.published === false ? " | Archived" : ""}</p>
  </div>
  <div class="knowledge-content">${paragraphsFromText(article.content)}</div>`;
}

function articleActionMenu(article) {
  return `<details class="article-action-menu"><summary aria-label="Article actions">&#8942;</summary><div class="article-action-list">
    <button type="button" data-article-action="edit" data-article-id="${escapeAttribute(article.id)}">Edit</button>
    <button type="button" data-article-action="archive" data-article-id="${escapeAttribute(article.id)}">${article.published === false ? "Unarchive" : "Archive"}</button>
    ${canPermanentlyDelete() ? `<button type="button" class="danger-text" data-article-action="delete" data-article-id="${escapeAttribute(article.id)}">Delete</button>` : ""}
  </div></details>`;
}

function closeArticleMenusFromOutside(event) {
  if (event.target.closest?.(".article-action-menu")) return;
  document.querySelectorAll(".article-action-menu[open]").forEach((menu) => menu.removeAttribute("open"));
}

function handleArticleAction(action, articleId) {
  const article = state.articles.map(normalizeArticle).find((item) => item.id === articleId);
  if (!article) return notify("Article not found.");
  if (action === "edit") return editKnowledgeArticle(article);
  if (action === "archive") return setKnowledgeArticlePublished(article, article.published === false);
  if (action === "delete") return deleteKnowledgeArticle(article);
}

function editKnowledgeArticle(article) {
  return openKnowledgeArticleDialog(article);
}

async function setKnowledgeArticlePublished(article, published) {
  if (!published && !await confirmAppAction({ title: "Archive Article", message: `Archive “${article.title}”? It will no longer be visible to employees.`, confirmLabel: "Archive" })) return;
  await updateKnowledgeArticle(article, { published });
}

async function updateKnowledgeArticle(article, changes) {
  try {
    await apiRequest(`/api/knowledge/${encodeURIComponent(article.id)}`, {
      method: "PUT",
      body: JSON.stringify({ title: article.title, category: article.category, visibility: article.visibility, content: article.content, published: article.published !== false, version: article.version, ...changes }),
    });
    await hydrateFromBackend();
  } catch (error) { notify(error.message); }
}

async function deleteKnowledgeArticle(article) {
  if (!canPermanentlyDelete()) return notify("Only Super Admin can permanently delete knowledge articles.");
  if (!await confirmAppAction({ title: "Delete Article", message: `Permanently delete “${article.title}”? This cannot be undone.`, confirmLabel: "Delete", danger: true })) return;
  try {
    await apiRequest(`/api/knowledge/${encodeURIComponent(article.id)}`, { method: "DELETE" });
    await hydrateFromBackend();
  } catch (error) { notify(error.message); }
}

function createKnowledgeArticle() {
  if (!canManage()) return notify("Only Super Admin and Admin can add knowledge articles.");
  openKnowledgeArticleDialog();
}

function openKnowledgeArticleDialog(article = null) {
  if (!canManage()) return notify("Only Super Admin and Admin can manage knowledge articles.");
  const dialog = byId("articleDialog");
  const context = article ? `article-edit-${article.id}` : "article-new";
  if (dialog.dataset.minimized === "true" && dialog.dataset.context === context) return showDialog("articleDialog", context);
  clearDialogDraft(dialog);
  dialog.dataset.articleId = article?.id || "";
  byId("articleDialogTitle").textContent = article ? "Edit Article" : "New Article";
  byId("saveArticle").textContent = article ? "Save Changes" : "Save Article";
  const categories = [...new Set([...(state.lookups.category || []), article?.category].filter(Boolean))];
  populateSelect("articleCategory", categories, article?.category || "General");
  byId("articleTitle").value = article?.title || "";
  byId("articleVisibility").value = article?.visibility || "All employees";
  byId("articleContent").value = article?.content || "";
  byId("articleFormError").textContent = "";
  showDialog("articleDialog", context);
  byId("articleTitle").focus();
}

async function saveKnowledgeArticle() {
  if (!canManage()) return notify("Only Super Admin and Admin can manage knowledge articles.");
  const dialog = byId("articleDialog");
  const article = dialog.dataset.articleId ? state.articles.map(normalizeArticle).find((item) => item.id === dialog.dataset.articleId) : null;
  const title = byId("articleTitle").value.trim();
  const category = byId("articleCategory").value.trim();
  const visibility = byId("articleVisibility").value.trim();
  const content = byId("articleContent").value.trim();
  const error = !title ? "Article title is required."
    : title.length < 3 ? "Article title must contain at least 3 characters."
      : !category ? "Category is required."
        : !visibility ? "Visibility is required."
          : !content ? "Article content is required." : "";
  byId("articleFormError").textContent = error;
  if (error) return;
  try {
    if (article) {
      await apiRequest(`/api/knowledge/${encodeURIComponent(article.id)}`, {
        method: "PUT",
        body: JSON.stringify({ title, category, visibility, content, published: article.published !== false, version: article.version }),
      });
    } else {
      await apiRequest("/api/knowledge", {
        method: "POST",
        body: JSON.stringify({ title, category, visibility, content, published: true }),
      });
    }
    state.activeArticleTitle = title;
    expandedKnowledgeArticleTitle = title;
    clearDialogDraft(dialog);
    delete dialog.dataset.articleId;
    dialog.close();
    await hydrateFromBackend();
  } catch (error) {
    byId("articleFormError").textContent = error.message;
  }
}

function paragraphsFromText(text) {
  return String(text || "")
    .split(/\n{2,}/)
    .map((paragraph) => `<p>${escapeHtml(paragraph.trim())}</p>`)
    .join("");
}

function escapeHtml(value) {
  return String(value || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function escapeAttribute(value) {
  return escapeHtml(value);
}

function renderSettings() {
  const builtInOrder = ["category", "channel", "department", "impact", "priority", "status", "team", "urgency"];
  const builtInLists = builtInOrder.map((kind) => ({ kind, label: titleCase(kind), protected: true }));
  const lists = [...builtInLists, ...lookupLists.map((item) => ({ ...item, protected: false }))];
  byId("lookupList").innerHTML = lists.map((list) => {
    const options = lookupOptions[list.kind] || (state.lookups[list.kind] || []).map((value) => ({ id: "", value, locked: list.kind === "status" }));
    const workflowControlled = list.kind === "status";
    return `<div class="lookup-row lookup-manager-row">
      <div class="lookup-heading"><strong>${escapeHtml(list.label)}</strong><div>${workflowControlled ? '<span class="status-pill">Workflow controlled</span>' : ""}${canPermanentlyDelete() && !list.protected ? `<button class="text-action danger-text" type="button" data-delete-lookup-list="${escapeAttribute(list.kind)}">Delete List</button>` : ""}</div></div>
      <div class="lookup-control-row">
        <select data-lookup-select="${escapeAttribute(list.kind)}" aria-label="${escapeAttribute(list.label)} values">${options.length ? options.map((option) => `<option value="${escapeAttribute(option.id)}">${escapeHtml(option.value)}</option>`).join("") : '<option value="">No values yet</option>'}</select>
        <button class="secondary-action" type="button" data-add-lookup-value="${escapeAttribute(list.kind)}" ${workflowControlled ? "disabled" : ""}>Add Value</button>
        <button class="quiet-action" type="button" data-rename-lookup-value="${escapeAttribute(list.kind)}" ${workflowControlled || !options.some((option) => option.id) ? "disabled" : ""}>Rename Selected</button>
        ${canPermanentlyDelete() ? `<button class="quiet-action danger-text" type="button" data-delete-lookup-value="${escapeAttribute(list.kind)}" ${workflowControlled || !options.some((option) => option.id) ? "disabled" : ""}>Delete Selected</button>` : ""}
      </div>
    </div>`;
  }).join("");
  byId("lookupList").querySelectorAll("[data-add-lookup-value]").forEach((button) => button.addEventListener("click", () => openLookupDialog(null, button.dataset.addLookupValue)));
  byId("lookupList").querySelectorAll("[data-rename-lookup-value]").forEach((button) => button.addEventListener("click", () => openLookupDialog(selectedLookupId(button.dataset.renameLookupValue))));
  byId("lookupList").querySelectorAll("[data-delete-lookup-value]").forEach((button) => button.addEventListener("click", () => deleteLookup(selectedLookupId(button.dataset.deleteLookupValue))));
  byId("lookupList").querySelectorAll("[data-delete-lookup-list]").forEach((button) => button.addEventListener("click", () => deleteLookupList(button.dataset.deleteLookupList)));
  byId("roleMatrix").innerHTML = Object.entries(roles)
    .map(([key, role]) => `<div class="role-row"><div><strong>${role.label}</strong><ul>${role.permissions.map((item) => `<li>${item}</li>`).join("")}</ul></div><span class="status-pill">${role.views.length} modules</span></div>`)
    .join("");
  renderEmailSettings();
  renderTimeSettings();
  renderSlaSettings();
}

function renderEmailSettings() {
  const settings = state.notificationSettings;
  byId("emailEnabled").checked = settings.emailEnabled;
  byId("smtpHost").value = settings.smtpHost;
  byId("smtpPort").value = settings.smtpPort;
  byId("senderName").value = settings.senderName;
  byId("senderEmail").value = settings.senderEmail;
  byId("notificationRecipients").value = settings.recipients;
  byId("emailNewTicket").checked = settings.emailNewTicket;
  byId("emailLateTicket").checked = settings.emailLateTicket;
  byId("emailAssignedTicket").checked = settings.emailAssignedTicket;
  byId("soundEnabled").checked = settings.soundEnabled;
  byId("emailSetupStatus").textContent = settings.emailEnabled ? "Email notifications are enabled." : "Email notifications are disabled.";
}

async function saveEmailSettings() {
  if (!canManage()) return notify("Only Super Admin and Admin can update email notification setup.");
  try {
    const value = readEmailSettingsFromForm();
    await apiRequest("/api/settings/notificationSettings", { method: "PUT", body: JSON.stringify({ value }) });
    await hydrateFromBackend();
    notify("Email notification setup saved.");
  } catch (error) { notify(error.message); }
}

function testEmailSetup() {
  if (!canManage()) return notify("Only Super Admin and Admin can test email notification setup.");
  const settings = readEmailSettingsFromForm();
  const missing = [];
  if (!settings.smtpHost) missing.push("SMTP host");
  if (!settings.smtpPort) missing.push("SMTP port");
  if (!settings.senderEmail) missing.push("sender email");
  if (!settings.recipients) missing.push("recipients");
  byId("emailSetupStatus").textContent = missing.length
    ? `Setup needs: ${missing.join(", ")}.`
    : "Setup looks ready. Connect production SMTP credentials on the backend before live email sending.";
  if (!missing.length) playNotificationSound();
}

function readEmailSettingsFromForm() {
  return {
    emailEnabled: byId("emailEnabled").checked,
    smtpHost: byId("smtpHost").value.trim(),
    smtpPort: byId("smtpPort").value.trim() || "587",
    senderName: byId("senderName").value.trim() || "BuyBetter Service Desk",
    senderEmail: byId("senderEmail").value.trim(),
    recipients: byId("notificationRecipients").value.trim(),
    emailNewTicket: byId("emailNewTicket").checked,
    emailLateTicket: byId("emailLateTicket").checked,
    emailAssignedTicket: byId("emailAssignedTicket").checked,
    soundEnabled: byId("soundEnabled").checked,
  };
}

function renderTimeSettings() {
  const settings = state.timeSettings || defaultState.timeSettings;
  populateSelect("timeZoneSelect", TIME_ZONES);
  byId("timeZoneSelect").value = settings.timeZone || "Africa/Lagos";
  byId("manualTimeEnabled").checked = settings.manualEnabled === true;
  byId("manualDateTime").value = settings.manualDateTime || "";
  byId("timeZoneSelect").disabled = !canManage();
  byId("manualTimeEnabled").disabled = !canManage();
  byId("manualDateTime").disabled = !canManage() || settings.manualEnabled !== true;
  byId("saveTimeSettings").hidden = !canManage();
  byId("resetTimeSettings").hidden = !canManage();
  byId("timeSettingsStatus").textContent = `${settings.manualEnabled ? "Custom dashboard time is active." : "Using device time."} Current zone: ${settings.timeZone || "Africa/Lagos"}.`;
}

async function saveTimeSettings() {
  if (!canManage()) return notify("Only Super Admin and Admin can update time and date settings.");
  const manualEnabled = byId("manualTimeEnabled").checked;
  const manualDateTime = byId("manualDateTime").value;
  if (manualEnabled && !manualDateTime) return notify("Select a date and time or turn off custom time.");
  const value = {
    timeZone: byId("timeZoneSelect").value || "Africa/Lagos",
    manualEnabled,
    manualDateTime,
    manualSetAt: manualEnabled ? new Date().toISOString() : "",
  };
  try {
    await apiRequest("/api/settings/timeSettings", { method: "PUT", body: JSON.stringify({ value }) });
    await hydrateFromBackend();
    notify("Time and date settings saved.");
  } catch (error) { notify(error.message); }
}

async function resetTimeSettings() {
  if (!canManage()) return notify("Only Super Admin and Admin can update time and date settings.");
  const value = { ...defaultState.timeSettings, timeZone: byId("timeZoneSelect").value || "Africa/Lagos" };
  try {
    await apiRequest("/api/settings/timeSettings", { method: "PUT", body: JSON.stringify({ value }) });
    await hydrateFromBackend();
  } catch (error) { notify(error.message); }
}

function renderSlaSettings() {
  const hours = Number(state.slaSettings?.treatmentHours ?? 24);
  const minutes = Number(state.slaSettings?.treatmentMinutes || 0);
  byId("slaTreatmentHours").value = hours;
  byId("slaTreatmentMinutes").value = minutes;
  byId("slaTreatmentHours").disabled = !canManage();
  byId("slaTreatmentMinutes").disabled = !canManage();
  byId("saveSlaSettings").hidden = !canManage();
  const duration = [hours ? `${hours} hour${hours === 1 ? "" : "s"}` : "", minutes ? `${minutes} minute${minutes === 1 ? "" : "s"}` : ""].filter(Boolean).join(" and ");
  byId("slaSettingsStatus").textContent = `New tickets receive ${duration || "0 minutes"} before becoming late.`;
}

async function saveSlaSettings() {
  if (!canManage()) return notify("Only Super Admin and Admin can update SLA time.");
  const treatmentHours = Number(byId("slaTreatmentHours").value);
  const treatmentMinutes = Number(byId("slaTreatmentMinutes").value);
  if (!Number.isInteger(treatmentHours) || treatmentHours < 0 || treatmentHours > 720 || !Number.isInteger(treatmentMinutes) || treatmentMinutes < 0 || treatmentMinutes > 59 || treatmentHours + treatmentMinutes === 0) return notify("Enter an SLA between 1 minute and 720 hours 59 minutes.");
  try {
    await apiRequest("/api/settings/slaSettings", { method: "PUT", body: JSON.stringify({ value: { treatmentHours, treatmentMinutes } }) });
    await hydrateFromBackend();
    notify("Ticket SLA time saved.");
  } catch (error) { notify(error.message); }
}

function playNotificationSound() {
  const soundToggle = byId("soundEnabled");
  const soundEnabled = soundToggle ? soundToggle.checked : state.notificationSettings?.soundEnabled;
  if (!soundEnabled) return;
  const AudioContextClass = window.AudioContext || window.webkitAudioContext;
  if (!AudioContextClass) return;
  audioContext = audioContext || new AudioContextClass();
  if (audioContext.state === "suspended") audioContext.resume();
  const now = audioContext.currentTime;
  playChimTone(880, now, 0.12);
  playChimTone(1320, now + 0.11, 0.16);
}

function playChimTone(frequency, startAt, duration) {
  const oscillator = audioContext.createOscillator();
  const gain = audioContext.createGain();
  oscillator.type = "sine";
  oscillator.frequency.setValueAtTime(frequency, startAt);
  gain.gain.setValueAtTime(0.0001, startAt);
  gain.gain.exponentialRampToValueAtTime(0.16, startAt + 0.02);
  gain.gain.exponentialRampToValueAtTime(0.0001, startAt + duration);
  oscillator.connect(gain);
  gain.connect(audioContext.destination);
  oscillator.start(startAt);
  oscillator.stop(startAt + duration + 0.02);
}

function renderBackend() {
  if (!canManage()) return;
  const visibleLogs = visibleActivityLogs();
  renderActivityLogFilters(visibleLogs);
  const logs = filteredActivityLogs(visibleLogs);
  const sortOrder = state.activityLogFilters.sortOrder || "desc";
  byId("activitySortOrder").value = sortOrder;
  const orderedLogs = logs.slice().sort((a, b) => {
    const difference = dateFromText(b.at).getTime() - dateFromText(a.at).getTime();
    return sortOrder === "asc" ? -difference : difference;
  });
  const pageSize = 10;
  const pageCount = Math.max(1, Math.ceil(orderedLogs.length / pageSize));
  const currentPage = Math.min(pageCount, Math.max(1, Number(state.activityLogFilters.page || 1)));
  state.activityLogFilters.page = currentPage;
  const pageLogs = orderedLogs.slice((currentPage - 1) * pageSize, currentPage * pageSize);
  if (activityDetailOpen && !orderedLogs.some((log) => log.id === state.activeActivityLogId)) closeActivityDetailLayer(false);
  byId("activityLogList").innerHTML = pageLogs.map((log) => renderActivityLogItem(log, log.id === state.activeActivityLogId)).join("") || emptyState("No activity logs visible.");
  byId("activityLogList").querySelectorAll("[data-log-id]").forEach((button) => button.addEventListener("click", () => selectActivityLog(button.dataset.logId)));
  renderActivityLogPagination(currentPage, pageCount, orderedLogs.length);
  renderActivityLogDetail(activityDetailOpen ? orderedLogs.find((log) => log.id === state.activeActivityLogId) : null);
  byId("operationsSummary").innerHTML = [
    ["Backend Scope", currentRole() === "super_admin" ? "All users, tickets, history, and logs" : "All non-Super Admin users, tickets, and logs"],
    ["History Control", currentRole() === "super_admin" ? "Can edit and download ticket history" : "Can download ticket history only"],
    ["Asset Register", "Super Admin and Admin can add, edit, bulk upload, download, and audit assets"],
    ["Queue Assignment", "New tickets route to the active Admin with the lowest active workload; category remains for reporting and filtering"],
    ["Late Rule", `Any untreated ticket after ${formatSlaDuration()} is flagged late`],
  ]
    .map(([title, value]) => `<article class="article-card"><strong>${title}</strong><p class="meta">${value}</p></article>`)
    .join("");
  byId("operationsTotals").innerHTML = [
    ["Total Users", visiblePeople().length],
    ["All Tickets", scopedTickets().length],
    ["Total Activity Logs", visibleActivityLogs().length],
  ].map(([label, value]) => `<article><span>${escapeHtml(label)}</span><strong>${value}</strong></article>`).join("");
}

function formatSlaDuration() {
  const hours = Number(state.slaSettings?.treatmentHours ?? 24);
  const minutes = Number(state.slaSettings?.treatmentMinutes || 0);
  return [hours ? `${hours} hour${hours === 1 ? "" : "s"}` : "", minutes ? `${minutes} minute${minutes === 1 ? "" : "s"}` : ""].filter(Boolean).join(" and ") || "24 hours";
}

function renderActivityLogPagination(currentPage, pageCount, totalLogs) {
  const pagination = byId("activityLogPagination");
  if (!totalLogs || pageCount <= 1) {
    pagination.innerHTML = "";
    pagination.classList.toggle("is-hidden", pageCount <= 1);
    return;
  }
  pagination.classList.remove("is-hidden");
  const windowStart = Math.floor((currentPage - 1) / 5) * 5 + 1;
  const windowEnd = Math.min(pageCount, windowStart + 4);
  const pages = [];
  for (let page = windowStart; page <= windowEnd; page += 1) pages.push(`<button type="button" class="${page === currentPage ? "active" : ""}" data-activity-page="${page}" aria-label="Page ${page}" ${page === currentPage ? "aria-current=\"page\"" : ""}>${page}</button>`);
  pagination.innerHTML = `${windowStart > 1 ? `<button type="button" data-activity-page="${windowStart - 1}" aria-label="Previous pages">‹</button>` : ""}${pages.join("")}${windowEnd < pageCount ? `<button type="button" data-activity-page="${windowEnd + 1}" aria-label="Next pages">›</button>` : ""}`;
  pagination.querySelectorAll("[data-activity-page]").forEach((button) => button.addEventListener("click", () => {
    state.activityLogFilters.page = Number(button.dataset.activityPage);
    saveState();
    renderBackend();
  }));
}

function renderActivityLogFilters(logs) {
  const filters = state.activityLogFilters;
  byId("activitySearch").value = filters.search;
  byId("activityDateFrom").value = filters.dateFrom;
  byId("activityDateTo").value = filters.dateTo;
  const statusOptions = uniqueValues([...state.lookups.status, "Late", "Assigned", "Unassigned", "Archived", "Deleted", "Created", "Updated"]);
  populateFilterSelect("activityStatusFilter", [["all", "All Statuses"], ...statusOptions.map((status) => [status.toLowerCase(), status])], filters.status);
  const activities = uniqueValues(logs.map((log) => log.action)).sort();
  populateFilterSelect("activityActionFilter", [["all", "All Activities"], ...activities.map((action) => [action, formatActionName(action)])], filters.activity);
  const users = uniqueValues(logs.map((log) => log.actorId)).map((id) => [id, personName(id)]).sort((a, b) => a[1].localeCompare(b[1]));
  populateFilterSelect("activityUserFilter", [["all", "All Users"], ...users], filters.user);
}

function toggleActivityFilterDropdown() {
  byId("activityFilterDropdown").classList.toggle("is-hidden");
}

function closeActivityFilterDropdown(event) {
  if (event?.target?.closest?.(".activity-filter-menu")) return;
  byId("activityFilterDropdown")?.classList.add("is-hidden");
}

function updateActivityFilterDraft() {
  state.activityLogFilters.status = byId("activityStatusFilter").value;
  state.activityLogFilters.activity = byId("activityActionFilter").value;
  state.activityLogFilters.user = byId("activityUserFilter").value;
  state.activityLogFilters.dateFrom = byId("activityDateFrom").value;
  state.activityLogFilters.dateTo = byId("activityDateTo").value;
}

function applyActivitySearch() {
  state.activityLogFilters.search = byId("activitySearch").value.trim();
  state.activityLogFilters.page = 1;
  state.activeActivityLogId = null;
  renderBackend();
}

function applyActivityFilters() {
  state.activityLogFilters.status = byId("activityStatusFilter").value;
  state.activityLogFilters.activity = byId("activityActionFilter").value;
  state.activityLogFilters.user = byId("activityUserFilter").value;
  state.activityLogFilters.dateFrom = byId("activityDateFrom").value;
  state.activityLogFilters.dateTo = byId("activityDateTo").value;
  state.activityLogFilters.page = 1;
  state.activeActivityLogId = null;
  closeActivityFilterDropdown();
  renderBackend();
}

function populateFilterSelect(id, options, selectedValue) {
  const select = byId(id);
  const hasSelected = options.some(([value]) => value === selectedValue);
  const finalOptions = hasSelected || !selectedValue || selectedValue === "all" ? options : [...options, [selectedValue, selectedValue]];
  select.innerHTML = finalOptions.map(([value, label]) => `<option value="${escapeAttribute(value)}">${escapeHtml(label)}</option>`).join("");
  select.value = hasSelected ? selectedValue : "all";
  if (!hasSelected && selectedValue !== "all") state.activityLogFilters[id === "activityUserFilter" ? "user" : id === "activityActionFilter" ? "activity" : "status"] = "all";
}

function uniqueValues(values) {
  return [...new Set(values.filter(Boolean))];
}

function renderActivityLogItem(log, selected = false) {
  return `<button class="activity-log-item ${selected ? "selected-log" : ""}" type="button" data-log-id="${escapeAttribute(log.id)}" data-tooltip="Show the full activity log details."><strong>${escapeHtml(personName(log.actorId, "System"))}</strong><span>${escapeHtml(formatActionName(log.action))}</span><span class="meta">${escapeHtml(formatDisplayDateTime(log.at))}</span></button>`;
}

function selectActivityLog(logId) {
  state.activeActivityLogId = logId;
  activityDetailOpen = true;
  renderBackend();
  byId("closeActivityDetail").focus();
}

function closeActivityDetailLayer(restoreFocus = true) {
  const selectedId = state.activeActivityLogId;
  activityDetailOpen = false;
  state.activeActivityLogId = null;
  byId("activityDetailLayer").classList.add("is-hidden");
  byId("activityDetailLayer").setAttribute("aria-hidden", "true");
  byId("activityLogDetail").innerHTML = "";
  const trigger = selectedId ? [...byId("activityLogList").querySelectorAll("[data-log-id]")].find((item) => item.dataset.logId === selectedId) : null;
  trigger?.classList.remove("selected-log");
  if (restoreFocus) trigger?.focus();
}

function renderActivityLogDetail(log) {
  if (!log) {
    byId("activityDetailLayer").classList.add("is-hidden");
    byId("activityDetailLayer").setAttribute("aria-hidden", "true");
    byId("activityLogDetail").innerHTML = "";
    return;
  }
  byId("activityDetailLayer").classList.remove("is-hidden");
  byId("activityDetailLayer").setAttribute("aria-hidden", "false");
  const actor = personById(log.actorId);
  const rows = [
    ["ID", shortLogId(log.id)],
    ["Activity", formatActionName(log.action)],
    ["User", personName(log.actorId)],
    ["Role", actor ? roles[actor.role]?.label || titleCase(actor.role) : "Unknown"],
    ["Department", actor?.department || "-"],
    ["Team", actor?.team || "-"],
    ["Date & Time", formatDisplayDateTime(log.at)],
    ["Details", formatActivityDetails(log)],
  ];
  byId("activityLogDetail").innerHTML = rows
    .map(([label, value]) => `<div class="detail-row"><span>${escapeHtml(label)}</span><strong>${escapeHtml(value || "-")}</strong></div>`)
    .join("") + (canPermanentlyDelete() ? `<div class="dialog-actions"><button class="quiet-action" type="button" data-archive-log>Archive Log</button></div>` : "");
  byId("activityLogDetail").querySelector("[data-archive-log]")?.addEventListener("click", () => archiveActivityLog(log.id));
}

async function archiveActivityLog(logId) {
  if (!canPermanentlyDelete()) return notify("Only Super Admin can archive activity logs.");
  if (!await confirmAppAction({ title: "Archive Activity Log", message: "Archive this log entry? It will be removed from the active log list but retained in the database.", confirmLabel: "Archive" })) return;
  try {
    await apiRequest(`/api/audit/${encodeURIComponent(logId)}/archive`, { method: "POST" });
    closeActivityDetailLayer(false);
    await hydrateFromBackend();
    notify("Activity log archived.", "success");
  } catch (error) {
    notify(error.message, "error");
  }
}

function shortLogId(logId) {
  const value = String(logId || "");
  return value.length > 12 ? `${value.slice(0, 4)}…${value.slice(-6)}` : value;
}

function formatActionName(action) {
  const actionKey = String(action || "").trim().toLowerCase();
  const names = {
    "auth.login": "Login",
    "auth.logout": "Logout",
    "auth.password_changed": "Changed Password",
    "auth.password_reset_requested": "Requested Password Reset",
    "auth.password_reset_completed": "Completed Password Reset",
    "ticket.created": "Created Ticket",
    "ticket.updated": "Updated Ticket",
    "ticket.assigned": "Assigned Ticket",
    "ticket.opened": "Opened Ticket",
    "ticket.comment_created": "Added Ticket Comment",
    "ticket.attachment_created": "Added Ticket Attachment",
    "ticket.timer_paused": "Paused Ticket Timer",
    "ticket.timer_resumed": "Resumed Ticket Timer",
    "ticket.reopened": "Reopened Ticket",
    "ticket.resolution_confirmed": "Confirmed Resolution",
    "user.created": "Created User",
    "user.updated": "Updated User",
    "user.password_reset": "Reset User Password",
    "user.bulk_updated": "Updated Users",
    "user.bulk_created": "Created Users",
    "asset.created": "Created Asset",
    "asset.updated": "Updated Asset",
    "asset.archived": "Archived Asset",
    "asset.deleted": "Deleted Asset",
    "asset.bulk_updated": "Updated Assets",
    "asset.bulk_created": "Created Assets",
    "article.created": "Created Knowledge Article",
    "article.updated": "Updated Knowledge Article",
    "article.deleted": "Deleted Knowledge Article",
    "lookup.created": "Created Option",
    "lookup.restored": "Restored Option",
    "lookup.renamed": "Renamed Option",
    "lookup.deleted": "Deleted Option",
    "lookup_list.created": "Created Settings List",
    "lookup_list.deleted": "Deleted Settings List",
    "setting.updated": "Updated Setting",
  };
  if (names[actionKey]) return names[actionKey];
  return actionKey
    .replace(/[._-]+/g, " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function formatActivityDetails(log) {
  const actionKey = String(log?.action || "").toLowerCase();
  if (actionKey === "auth.login") return "Signed in to the system";
  if (actionKey === "auth.logout") return "Signed out of the system";
  if (actionKey === "auth.password_changed") return "Changed account password";
  const details = String(log?.details || "").replaceAll("_", " ").trim();
  if (!details) return formatActionName(log?.action);
  return details.charAt(0).toUpperCase() + details.slice(1);
}

function openTicketDialog() {
  const dialog = byId("ticketDialog");
  if (dialog.dataset.minimized === "true" && dialog.dataset.context === "ticket-new") return showDialog("ticketDialog", "ticket-new");
  clearDialogDraft(dialog);
  populateSelect("ticketCategory", state.lookups.category);
  populateSelect("ticketPriority", state.lookups.priority, "Medium");
  populateSelect("ticketImpact", state.lookups.impact, "Medium");
  populateSelect("ticketUrgency", state.lookups.urgency, "Medium");
  populateSelect("ticketTeam", allowedTeamsForTicket());
  populateSelect("ticketChannel", state.lookups.channel);
  byId("ticketTitle").value = "";
  byId("ticketDescription").value = "";
  clearSelectedTicketAttachment();
  byId("ticketCreateAttachmentField").hidden = !attachmentsEnabled;
  showDialog("ticketDialog", "ticket-new");
}

function renderSelectedTicketAttachment() {
  const file = byId("ticketCreateAttachment").files?.[0];
  byId("ticketCreateAttachmentPreview").classList.toggle("is-hidden", !file);
  byId("ticketCreateAttachmentName").textContent = file?.name || "";
  byId("ticketCreateAttachmentSize").textContent = file ? formatFileSize(file.size) : "";
}

function clearSelectedTicketAttachment() {
  byId("ticketCreateAttachment").value = "";
  renderSelectedTicketAttachment();
}

function allowedTeamsForTicket() {
  const user = currentUser();
  if (canManage()) return state.lookups.team;
  return [user.team];
}

async function saveTicket() {
  const title = byId("ticketTitle").value.trim();
  const description = byId("ticketDescription").value.trim();
  if (!title || !description) return notify("Title and description are required.");
  const attachment = byId("ticketCreateAttachment").files[0];
  try {
    const ticket = await apiRequest("/api/tickets", {
      method: "POST",
      body: JSON.stringify({
        title, description, team: byId("ticketTeam").value, category: byId("ticketCategory").value,
        priority: byId("ticketPriority").value, impact: byId("ticketImpact").value,
        urgency: byId("ticketUrgency").value, channel: byId("ticketChannel").value,
      }),
    });
    const attachmentUploaded = attachment ? await uploadAttachment(ticket.id, attachment, false) : true;
    state.activeTicketId = ticket.id;
    clearDialogDraft(byId("ticketDialog"));
    byId("ticketDialog").close();
    await hydrateFromBackend();
    switchView("tickets");
    if (!attachmentUploaded) notify("The ticket was created, but its attachment was not uploaded. Open the ticket and try Add Attachment again.");
  } catch (error) {
    notify(error.message);
  }
}

function autoAssignTicket(ticket) {
  const assignee = nextAvailableAdminForTicket();
  if (!assignee) {
    ticket.history.push(historyItem(nowText(), ticket.requesterId, "Entered assignment queue. No available Admin found."));
    return;
  }
  ticket.assignedToId = assignee.id;
  ticket.history.push(historyItem(nowText(), assignee.id, `Queue-based assignment to ${fullName(assignee)}. Category recorded as ${ticket.category}; priority is ${ticket.priority}.`));
}

function nextAvailableAdminForTicket() {
  const admins = state.people.filter((person) => person.active && !person.archived && person.role === "admin");
  if (!admins.length) return null;
  return admins
    .map((admin) => ({ admin, load: activeAdminTicketLoad(admin.id) }))
    .sort((a, b) => a.load - b.load || fullName(a.admin).localeCompare(fullName(b.admin)))[0].admin;
}

function activeAdminTicketLoad(adminId) {
  return state.tickets.filter((ticket) => ticket.assignedToId === adminId && isActiveTicket(ticket)).length;
}

function lookupOptionById(lookupId) {
  for (const [kind, options] of Object.entries(lookupOptions)) {
    const option = options.find((item) => item.id === lookupId);
    if (option) return { ...option, kind };
  }
  return null;
}

function selectedLookupId(kind) {
  return byId("lookupList").querySelector(`[data-lookup-select="${CSS.escape(kind)}"]`)?.value || "";
}

function openLookupDialog(lookupId = null, presetKind = "") {
  if (!canManage()) return notify("Only Super Admin and Admin can customize settings.");
  const dialog = byId("lookupDialog");
  const option = lookupId ? lookupOptionById(lookupId) : null;
  if (lookupId && !option) return notify("That dropdown option is no longer available.");
  const context = option ? `lookup-${option.id}` : "lookup-new";
  if (dialog.dataset.minimized === "true" && dialog.dataset.context === context) return showDialog("lookupDialog", context);
  clearDialogDraft(dialog);
  editingLookupId = option?.id || null;
  byId("lookupDialogTitle").textContent = option ? `Rename ${titleCase(option.kind)} Value` : "Add Option";
  const kinds = [...Object.keys(defaultState.lookups), ...lookupLists.map((item) => item.kind)].filter((kind) => kind !== "status");
  byId("lookupKind").innerHTML = kinds.map((kind) => {
    const custom = lookupLists.find((item) => item.kind === kind);
    return `<option value="${escapeAttribute(kind)}">${escapeHtml(custom?.label || titleCase(kind))}</option>`;
  }).join("");
  byId("lookupKind").value = option?.kind || presetKind || kinds[0] || "category";
  byId("lookupKind").disabled = Boolean(option);
  byId("lookupAction").value = "value";
  byId("lookupAction").disabled = Boolean(option) || Boolean(presetKind);
  byId("lookupActionLabel").classList.toggle("is-hidden", Boolean(option) || Boolean(presetKind));
  byId("lookupListName").value = "";
  byId("lookupValue").value = option?.value || "";
  updateLookupDialogFields();
  showDialog("lookupDialog", context);
}

function updateLookupDialogFields() {
  const creatingList = !editingLookupId && byId("lookupAction").value === "list";
  byId("lookupKindLabel").classList.toggle("is-hidden", creatingList);
  byId("lookupListNameLabel").classList.toggle("is-hidden", !creatingList);
  byId("lookupValueHint").textContent = creatingList ? "(optional first value)" : "";
}

async function saveLookup() {
  const kind = byId("lookupKind").value;
  const value = byId("lookupValue").value.trim();
  const creatingList = !editingLookupId && byId("lookupAction").value === "list";
  const listName = byId("lookupListName").value.trim();
  if (creatingList && !listName) return notify("Enter a name for the new list.");
  if (!creatingList && !value) return notify("Enter a value first.");
  try {
    if (creatingList) {
      await apiRequest("/api/lookup-lists", { method: "POST", body: JSON.stringify({ name: listName, initial_value: value || null }) });
    } else {
      await apiRequest(editingLookupId ? `/api/lookups/${encodeURIComponent(editingLookupId)}` : "/api/lookups", {
        method: editingLookupId ? "PATCH" : "POST",
        body: JSON.stringify(editingLookupId ? { value } : { kind, value }),
      });
    }
    editingLookupId = null;
    byId("lookupKind").disabled = false;
    byId("lookupAction").disabled = false;
    clearDialogDraft(byId("lookupDialog"));
    byId("lookupDialog").close();
    await hydrateFromBackend();
  } catch (error) { notify(error.message); }
}

async function deleteLookup(lookupId) {
  if (!lookupId) return notify("Select a value first.");
  const option = lookupOptionById(lookupId);
  if (!option) return notify("That dropdown option is no longer available.");
  if (!await confirmAppAction({ title: "Delete Option", message: `Delete the ${option.kind} option “${option.value}”? This is allowed only when no records use it.`, confirmLabel: "Delete", danger: true })) return;
  try {
    await apiRequest(`/api/lookups/${encodeURIComponent(lookupId)}`, { method: "DELETE" });
    await hydrateFromBackend();
  } catch (error) { notify(error.message); }
}

async function deleteLookupList(kind) {
  const list = lookupLists.find((item) => item.kind === kind);
  if (!list) return notify("That custom list is no longer available.");
  if (!await confirmAppAction({ title: "Delete Custom List", message: `Delete the entire “${list.label}” list and all of its values?`, confirmLabel: "Delete", danger: true })) return;
  try {
    await apiRequest(`/api/lookup-lists/${encodeURIComponent(kind)}`, { method: "DELETE" });
    await hydrateFromBackend();
  } catch (error) { notify(error.message); }
}

function openHistoryDialog(ticketId) {
  const dialog = byId("historyDialog");
  const context = `history-${ticketId}`;
  if (dialog.dataset.minimized === "true" && dialog.dataset.context === context) return showDialog("historyDialog", context);
  clearDialogDraft(dialog);
  state.activeHistoryTicketId = ticketId;
  const ticket = state.tickets.find((item) => item.id === ticketId);
  byId("historyDialogTitle").textContent = `${ticketLabel(ticket)} History`;
  byId("historyList").innerHTML = ticket.history
    .map((item, index) => `<article class="history-item"><strong>${index + 1}. ${escapeHtml(item.action)}</strong><p class="meta">${escapeHtml(formatDisplayDateTime(item.at))} | ${escapeHtml(item.actorName || personName(item.actorId))}</p></article>`)
    .join("");
  byId("editHistory").hidden = true;
  showDialog("historyDialog", context);
}

function editActiveHistory() {
  notify("Ticket history is append-only and cannot be edited.");
}

function downloadActiveHistory() {
  const ticket = state.tickets.find((item) => item.id === state.activeHistoryTicketId);
  downloadText(`${ticket.id}-history.txt`, ticketHistoryText(ticket));
  logActivity(currentUser().id, "history_downloaded", `Downloaded history for ${ticket.id}`);
  saveState();
}

function openMonthlyReportDialog() {
  const now = appNow();
  const firstDay = new Date(now.getFullYear(), now.getMonth(), 1);
  const lastDay = new Date(now.getFullYear(), now.getMonth() + 1, 0);
  const toDateInput = (date) => `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")}`;
  byId("monthlyReportFrom").value = toDateInput(firstDay);
  byId("monthlyReportTo").value = toDateInput(lastDay);
  byId("monthlyReportDialog").showModal();
}

function downloadMonthlyReport() {
  const selected = [...byId("monthlyReportDialog").querySelectorAll("[data-report-section]:checked")].map((input) => input.dataset.reportSection);
  if (!selected.length) return notify("Select at least one report section.");
  const fromValue = byId("monthlyReportFrom").value;
  const toValue = byId("monthlyReportTo").value;
  if (!fromValue || !toValue) return notify("Select both report dates.");
  const fromDate = new Date(`${fromValue}T00:00:00`);
  const toDate = new Date(`${toValue}T23:59:59.999`);
  if (fromDate > toDate) return notify("The report start date must be before the end date.");
  const isInRange = (value) => {
    const date = dateFromText(value);
    return date >= fromDate && date <= toDate;
  };
  const lines = [];
  const addSection = (name, headers, rows) => {
    if (lines.length) lines.push("");
    lines.push(csvEscape(name), headers.map(csvEscape).join(","), ...rows.map((row) => row.map(csvEscape).join(",")));
  };
  if (selected.includes("tickets")) addSection("Tickets", ["Ticket", "Title", "Requester", "Status", "Created"], state.tickets.filter((ticket) => isInRange(ticket.createdAt)).map((ticket) => [ticketLabel(ticket), ticket.title, personName(ticket.requesterId), ticket.status, formatDisplayDateTime(ticket.createdAt)]));
  if (selected.includes("users")) addSection("Users", ["Name", "Email", "Role", "Department", "Team"], visiblePeople().map((person) => [fullName(person), person.email, roles[person.role]?.label, person.department, person.team]));
  if (selected.includes("assets")) addSection("Assets", ["Device", "Model", "Serial", "Status", "User"], state.assets.map((asset) => [asset.device, asset.brandModel, asset.serialNumber, asset.status, asset.currentUser]));
  if (selected.includes("logs")) addSection("Activity Logs", ["User", "Date and Time", "Activity", "Details"], visibleActivityLogs().filter((log) => isInRange(log.at)).map((log) => [personName(log.actorId, "System"), formatDisplayDateTime(log.at), formatActionName(log.action), formatActivityDetails(log)]));
  if (selected.includes("knowledge")) addSection("Knowledge Base", ["Title", "Category", "Visibility", "Status"], state.articles.map(normalizeArticle).map((article) => [article.title, article.category, article.visibility, article.published === false ? "Archived" : "Published"]));
  downloadText(`buybetter-report-${fromValue}-to-${toValue}.csv`, lines.join("\n"));
  byId("monthlyReportDialog").close();
  notify("Monthly report downloaded.");
}

function downloadVisibleLogs() {
  const header = "Date,Actor,Action,Details";
  const rows = filteredActivityLogs().map((log) => [formatDisplayDateTime(log.at), personName(log.actorId), log.action, log.details].map(csvEscape).join(","));
  downloadText("activity-logs.csv", [header, ...rows].join("\n"));
}

function downloadText(filename, text) {
  const blob = new Blob([text], { type: "text/plain" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}

function logActivity(actorId, action, details, persist = true) {
  state.activityLogs.push({ id: `LOG-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`, at: nowText(), actorId, action, details });
  if (persist) saveState();
}

function addTicketHistory(ticket, action) {
  ticket.history.push(historyItem(nowText(), currentUser().id, action));
}

function populateSelect(id, values, selected = values[0]) {
  byId(id).innerHTML = values.map((value) => `<option value="${escapeAttribute(value)}">${escapeHtml(titleCase(value))}</option>`).join("");
  byId(id).value = values.includes(selected) ? selected : values[0];
}

function personById(id) {
  return state.people.find((person) => person.id === id) || null;
}

function personByName(name) {
  return state.people.find((person) => fullName(person) === name) || null;
}

function personByNameFromList(name, people) {
  return (people || []).find((person) => fullName(person) === name) || null;
}

function personName(id, fallback = "Unknown") {
  if (!id) return fallback;
  const person = personById(id);
  return person ? fullName(person) : fallback;
}

function fullName(person) {
  return person ? `${person.firstName} ${person.lastName}`.trim() : "";
}

function allowedRoleKeys() {
  return currentRole() === "super_admin" ? Object.keys(roles) : ["admin", "team_lead", "user"];
}

function roleKeyFromLabel(label) {
  return Object.entries(roles).find(([, role]) => role.label === label)?.[0] || "user";
}

function isTreated(ticket) {
  return ["Resolved", "Closed"].includes(ticket.status);
}

function ticketLabel(ticket) {
  return ticket?.displayId || ticket?.id || "Ticket";
}

function isLate(ticket) {
  return isActiveTicket(ticket) && !ticket.slaPaused && dateFromText(ticket.dueAt) < appNow();
}

function countdownLabel(ticket) {
  if (ticket.status === "Closed") return "Closed";
  if (ticket.status === "Resolved") return reopenWindowLabel(ticket);
  if (ticket.slaPaused) return `Paused | ${formatDuration(ticket.slaPausedRemainingMs || remainingMs(ticket))}`;
  const remaining = remainingMs(ticket);
  if (remaining <= 0) return "Late";
  return formatDuration(remaining);
}

function slaPillClass(ticket) {
  if (ticket.slaPaused) return "sla-paused";
  if (isLate(ticket)) return "late-flag";
  if (ticket.status === "Resolved") return "sla-resolved";
  if (ticket.status === "Closed") return "sla-closed";
  return "";
}

function slaStatusText(ticket) {
  if (ticket.status === "Closed") return "Closed";
  if (ticket.status === "Resolved") return `Resolved, awaiting requester confirmation until ${formatDisplayDateTime(ticket.reopenUntil)}`;
  if (ticket.slaPaused) return `Paused with ${formatDuration(ticket.slaPausedRemainingMs || remainingMs(ticket))} remaining`;
  if (isLate(ticket)) return "Late";
  return `Running with ${formatDuration(remainingMs(ticket))} remaining`;
}

function reopenWindowLabel(ticket) {
  const remaining = dateFromText(ticket.reopenUntil || addHours(ticket.resolvedAt || nowText(), REOPEN_HOURS)).getTime() - appNow().getTime();
  if (remaining <= 0) return "Closing";
  return `Confirm ${formatDuration(remaining)}`;
}

function remainingMs(ticket) {
  return dateFromText(ticket.dueAt).getTime() - appNow().getTime();
}

function formatDuration(milliseconds) {
  const value = Math.max(0, milliseconds);
  const hours = Math.floor(value / 3600000);
  const minutes = Math.floor((value % 3600000) / 60000);
  const seconds = Math.floor((value % 60000) / 1000);
  return `${String(hours).padStart(2, "0")}h ${String(minutes).padStart(2, "0")}m ${String(seconds).padStart(2, "0")}s`;
}

function processResolvedTicketClosures() {
  // Scheduled SLA transitions are performed by the backend, never by a browser.
}

function priorityClass(priority) {
  return `priority-${priority.toLowerCase()}`;
}

function addHours(value, hours) {
  const date = dateFromText(value);
  date.setHours(date.getHours() + hours);
  return formatDateTime(date);
}

function dateFromText(value) {
  const date = new Date(String(value || nowText()).replace(" ", "T"));
  return Number.isNaN(date.getTime()) ? new Date() : date;
}

function nowText() {
  return formatDateTime(appNow());
}

function appNow() {
  const settings = state.timeSettings || defaultState.timeSettings;
  if (!settings.manualEnabled || !settings.manualDateTime) return new Date();
  const manualStart = new Date(settings.manualDateTime);
  if (Number.isNaN(manualStart.getTime())) return new Date();
  const setAt = settings.manualSetAt ? new Date(settings.manualSetAt) : new Date();
  const elapsed = Date.now() - setAt.getTime();
  return new Date(manualStart.getTime() + Math.max(0, elapsed));
}

function formatDateTime(date) {
  const pad = (value) => String(value).padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())} ${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

function nextNumericId(ids) {
  return Math.max(...ids.map((id) => Number(String(id).split("-")[1]) || 0), 0) + 1;
}

function ticketHistoryText(ticket) {
  return [`${ticketLabel(ticket)} - ${ticket.title}`, "", ...ticket.history.map((item) => `${formatDisplayDateTime(item.at)} | ${item.actorName || personName(item.actorId)} | ${item.action}`)].join("\n");
}

function csvEscape(value) {
  return `"${String(value || "").replaceAll('"', '""')}"`;
}

function titleCase(value) {
  return String(value).replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function normalizeHeader(value) {
  return String(value || "").toLowerCase().replace(/[^a-z0-9]/g, "");
}

function emptyState(message) {
  return `<div class="activity-item"><span class="meta">${message}</span></div>`;
}

function openAppAction({ title, message = "", input = false, label = "", value = "", required = false, confirmLabel = "Confirm", danger = false }) {
  if (appActionResolver) settleAppAction(null);
  const dialog = byId("appActionDialog");
  const inputLabel = byId("appActionInputLabel");
  const confirmButton = byId("confirmAppAction");
  byId("appActionTitle").textContent = title;
  byId("appActionMessage").textContent = message;
  byId("appActionInputText").textContent = label;
  byId("appActionInput").value = value;
  byId("appActionError").textContent = "";
  inputLabel.classList.toggle("is-hidden", !input);
  dialog.dataset.input = String(input);
  dialog.dataset.required = String(required);
  confirmButton.textContent = confirmLabel;
  confirmButton.classList.toggle("primary-action", !danger);
  confirmButton.classList.toggle("danger-action", danger);
  return new Promise((resolve) => {
    appActionResolver = resolve;
    dialog.showModal();
    (input ? byId("appActionInput") : confirmButton).focus();
  });
}

function confirmCurrentAppAction() {
  const dialog = byId("appActionDialog");
  if (dialog.dataset.input !== "true") return settleAppAction(true);
  const value = byId("appActionInput").value.trim();
  if (dialog.dataset.required === "true" && !value) {
    byId("appActionError").textContent = "This field is required.";
    return byId("appActionInput").focus();
  }
  settleAppAction(value);
}

function settleAppAction(result) {
  const resolver = appActionResolver;
  appActionResolver = null;
  if (byId("appActionDialog").open) byId("appActionDialog").close();
  if (resolver) resolver(result);
}

async function confirmAppAction(options) {
  return await openAppAction(options) === true;
}

function requestAppText(options) {
  return openAppAction({ ...options, input: true });
}

function bindTooltips() {
  const tooltip = document.createElement("div");
  tooltip.className = "app-tooltip";
  tooltip.id = "appTooltip";
  tooltip.setAttribute("role", "tooltip");
  tooltip.setAttribute("popover", "manual");
  tooltip.hidden = true;
  document.body.appendChild(tooltip);
  let anchor = null;
  let previousDescription = null;

  function hide() {
    if (!anchor) return;
    if (previousDescription === null) anchor.removeAttribute("aria-describedby");
    else anchor.setAttribute("aria-describedby", previousDescription);
    tooltip.hidePopover?.();
    tooltip.hidden = true;
    anchor = null;
  }

  function show(event) {
    if (event.pointerType === "touch") return;
    const target = event.target.closest("[data-tooltip]");
    if (!target || target === anchor || !target.dataset.tooltip) return;
    hide();
    anchor = target;
    previousDescription = anchor.getAttribute("aria-describedby");
    anchor.setAttribute("aria-describedby", [previousDescription, tooltip.id].filter(Boolean).join(" "));
    tooltip.textContent = anchor.dataset.tooltip;
    tooltip.hidden = false;
    tooltip.showPopover?.();

    const gap = 8;
    const viewport = document.documentElement;
    const bounds = anchor.getBoundingClientRect();
    const { width, height } = tooltip.getBoundingClientRect();
    const left = bounds.left + (bounds.width - width) / 2;
    const above = bounds.top - height - gap;
    const below = bounds.bottom + gap;
    const top = above >= gap || bounds.top > viewport.clientHeight - bounds.bottom ? above : below;
    tooltip.style.left = `${Math.max(gap, Math.min(left, viewport.clientWidth - width - gap))}px`;
    tooltip.style.top = `${Math.max(gap, Math.min(top, viewport.clientHeight - height - gap))}px`;
  }

  function leave(event) {
    if (anchor?.contains(event.target) && !anchor.contains(event.relatedTarget)) hide();
  }

  document.addEventListener("pointerover", show);
  document.addEventListener("pointerout", leave);
  document.addEventListener("focusin", (event) => {
    if (event.target.matches(":focus-visible")) show(event);
  });
  document.addEventListener("focusout", leave);
  document.addEventListener("pointerdown", hide);
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") hide();
  });
  window.addEventListener("scroll", hide, { capture: true, passive: true });
  window.addEventListener("resize", hide);
}

function notify(message, type = "info", action) {
  const toast = document.createElement("div");
  toast.className = `app-toast ${type === "error" ? "error" : ""}`;
  toast.setAttribute("role", type === "error" ? "alert" : "status");
  toast.textContent = String(message || "Something went wrong.");
  let expiration;
  const expire = () => {
    window.clearTimeout(timeout);
    if (toast.isConnected) {
      toast.remove();
      expiration = action?.onExpire();
    }
    return expiration;
  };
  if (action) {
    toast.classList.add("app-toast-with-action");
    const button = document.createElement("button");
    button.type = "button";
    button.className = "secondary-action toast-action";
    button.textContent = action.label;
    button.addEventListener("click", () => {
      window.clearTimeout(timeout);
      toast.remove();
      action.onClick();
    });
    toast.appendChild(button);
  }
  byId("toastRegion").appendChild(toast);
  const timeout = window.setTimeout(expire, 5000);
  return expire;
}

init();
