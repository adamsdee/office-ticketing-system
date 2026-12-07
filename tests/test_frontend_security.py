import unittest
from pathlib import Path


class FrontendSecurityTests(unittest.TestCase):
  @classmethod
  def setUpClass(cls):
    root = Path(__file__).resolve().parent.parent
    cls.javascript = (root / "app.js").read_text(encoding="utf-8")
    cls.html = (root / "index.html").read_text(encoding="utf-8")
    cls.css = (root / "styles.css").read_text(encoding="utf-8")

  def test_ticket_list_uses_responsive_detail_drawer_without_scale_hover(self):
    self.assertIn('class="panel ticket-list-panel"', self.html)
    self.assertIn('id="ticketDetailLayer" class="ticket-detail-layer is-hidden"', self.html)
    self.assertIn('data-close-ticket-detail', self.html)
    self.assertIn("function closeTicketDetailLayer", self.javascript)
    self.assertIn('data-label="Ticket"', self.javascript)
    self.assertIn(".ticket-table td::before", self.css)
    self.assertIn(".ticket-detail-drawer", self.css)
    self.assertNotIn("transform: scale(", self.css)
    self.assertIn("animation: none !important", self.css)
    self.assertIn("transition: none !important", self.css)
    self.assertNotRegex(self.css, r"(?m)^\s*(?:animation|transition|transform)\s*:(?!\s*none\s*!important)")

  def test_backend_activity_details_use_the_ticket_drawer_pattern(self):
    self.assertIn('id="activityDetailLayer" class="ticket-detail-layer activity-detail-layer is-hidden"', self.html)
    self.assertIn('class="ticket-detail-drawer activity-detail-drawer"', self.html)
    self.assertIn("data-close-activity-detail", self.html)
    self.assertNotRegex(self.html, r'<div class="backend-layout">(?s:.*?)<section class="panel">(?s:.*?)<section class="panel">')
    self.assertIn("let activityDetailOpen = false", self.javascript)
    self.assertIn("function closeActivityDetailLayer", self.javascript)
    self.assertIn("activityDetailOpen = true", self.javascript)
    self.assertIn('byId("closeActivityDetail").focus()', self.javascript)
    self.assertRegex(self.css, r"\.backend-layout\s*\{[^}]*grid-template-columns:\s*1fr;")

  def test_ticket_detail_drawer_prioritizes_content_and_hides_inline_history(self):
    detail = self.javascript.split('byId("ticketDetail").innerHTML', 1)[1].split('byId("ticketDetail").querySelectorAll', 1)[0]
    self.assertLess(detail.index('class="ticket-summary"'), detail.index('class="ticket-content-focus"'))
    self.assertLess(detail.index('class="ticket-content-focus"'), detail.index("<h2>Comments</h2>"))
    self.assertNotIn("ticket.history.slice", detail)
    self.assertEqual(detail.count(">Open History</button>"), 1)
    self.assertIn("function formatDisplayDateTime(value)", self.javascript)
    self.assertIn('toLocaleDateString("en-GB"', self.javascript)
    self.assertIn("minmax(560px, min(900px, 52vw))", self.css)
    self.assertIn(".ticket-content-focus", self.css)
    self.assertRegex(self.css, r"\.ticket-meta-grid\s*\{[^}]*grid-template-columns:\s*repeat\(3,")
    self.assertRegex(self.css, r"\.ticket-meta-grid\s*\{[^}]*padding:\s*10px 12px;")

  def test_all_user_facing_timestamps_use_standard_display_format(self):
    self.assertIn("function formatDisplayDate(value)", self.javascript)
    self.assertIn("function formatDisplayTime(value)", self.javascript)
    self.assertIn("function formatDisplayDateTime(value)", self.javascript)
    self.assertIn('day: "2-digit", month: "2-digit", year: "numeric"', self.javascript)
    self.assertIn('hour: "2-digit", minute: "2-digit", hour12: true', self.javascript)
    self.assertIn("formatDisplayDateTime(log.at)", self.javascript)
    self.assertIn("formatDisplayDateTime(ticket.createdAt)", self.javascript)
    self.assertNotIn("escapeHtml(log.at)", self.javascript)

  def test_clock_updates_do_not_rerender_hovered_interface(self):
    clock_body = self.javascript.split("function startClock()", 1)[1].split("function stopClock()", 1)[0]
    self.assertIn("refreshTimeSensitiveUi()", clock_body)
    for renderer in ("renderTickets()", "renderDashboard()", "renderBackend()", "renderNotifications()"):
      self.assertNotIn(renderer, clock_body)
    self.assertIn('data-ticket-countdown=', self.javascript)
    self.assertNotRegex(self.css, r"(?s)\.primary-action:hover.*?box-shadow")

  def test_waiting_first_ticket_workflow_is_wired_to_the_detail_view(self):
    self.assertIn('status: ["Waiting", "Open", "Waiting for User", "Resolved", "Reopened", "Closed"]', self.javascript)
    self.assertIn("function openWaitingTicketForManager(ticketId)", self.javascript)
    self.assertIn("/open`", self.javascript)
    self.assertIn('ticket.status !== "Waiting"', self.javascript)
    self.assertIn('ticket.status === "Waiting" ? [] : allowed', self.javascript)

  def test_closed_tickets_can_be_reopened_only_during_24_hour_window(self):
    self.assertIn('!["Resolved", "Closed"].includes(ticket.status)', self.javascript)
    self.assertIn('ticket.status === "Closed" ? ticket.closedAt : ticket.resolvedAt', self.javascript)
    self.assertIn('data-reopen-ticket="${escapeAttribute(ticket.id)}"', self.javascript)
    self.assertIn('button.hidden = !canReopenTicket(ticket)', self.javascript)
    self.assertIn('"reopenUntil": reopen_until.isoformat() if reopen_until else None', (Path(__file__).resolve().parent.parent / "backend" / "main.py").read_text(encoding="utf-8"))

  def test_standard_user_dashboard_uses_personal_dashboard_data(self):
    self.assertIn("function dashboardMetricValues(tickets)", self.javascript)
    self.assertIn('waiting: tickets.filter((ticket) => ticket.status === "Waiting").length', self.javascript)
    self.assertIn('const metrics = currentRole() === "user"', self.javascript)
    self.assertIn('["waiting", "Waiting", values.waiting', self.javascript)
    self.assertIn('["open", "Open", values.open', self.javascript)
    self.assertIn('["assigned", "Assigned", values.assigned', self.javascript)
    self.assertIn('pending: tickets.filter((ticket) => !isTreated(ticket)).length', self.javascript)
    self.assertIn('ticket.requesterId === user?.id', self.javascript)
    self.assertIn('byId("usageLeaderboardTitle").textContent = "Assigned Assets"', self.javascript)

  def test_manager_dashboard_uses_live_ticket_asset_and_activity_data(self):
    for element_id in (
      "managerDashboard", "dashboardWelcome", "ticketGauge", "managerTicketLegend",
      "managerTimingMetrics", "usageLeaderboard", "dashboardAssetSummary", "activityFeed",
    ):
      self.assertIn(f'id="{element_id}"', self.html)
    self.assertIn("const managerMode = canManage()", self.javascript)
    self.assertIn("function dashboardTimingValues(tickets)", self.javascript)
    self.assertIn("function ticketPauseDuration(ticket)", self.javascript)
    self.assertIn("function renderDashboardActivityItem(log)", self.javascript)
    self.assertIn("state.assets.filter((asset) => !asset.archived)", self.javascript)
    self.assertIn("requesterCounts.set(ticket.requesterId", self.javascript)

  def test_manager_dashboard_global_search_covers_system_records(self):
    self.assertIn('id="globalSearch"', self.html)
    self.assertIn('id="globalSearchResults"', self.html)
    self.assertNotIn('class="manager-welcome-mark"', self.html)
    self.assertIn("function globalSearchResults(query)", self.javascript)
    for source in ("scopedTickets()", "visiblePeople()", "state.assets", "state.articles", "visibleActivityLogs()", "lookupOptions"):
      self.assertIn(source, self.javascript)
    self.assertIn('["dashboard", "backend", "tickets", "assets", "users", "knowledge", "settings"].includes(state.activeView)', self.javascript)

  def test_manager_dashboard_uses_compact_labels_and_plain_english_activity(self):
    for removed_text in (
      "Service desk overview", "Ticket status", "Performance", "Top requesters",
      "Assigned work", "Latest updates", "My Work Queue",
    ):
      self.assertNotIn(removed_text, self.html)
    self.assertIn("<h2>Tickets</h2>", self.html)
    self.assertIn('class="welcome-date-separator"', self.javascript)
    self.assertIn('"auth.login": "Login"', self.javascript)
    self.assertIn('"auth.password_changed": "Changed Password"', self.javascript)
    self.assertIn('"ticket.assigned": "Assigned Ticket"', self.javascript)
    self.assertIn("function formatActivityDetails(log)", self.javascript)

  def test_account_and_page_headers_omit_redundant_role_labels(self):
    self.assertNotIn("Signed in as", self.html)
    self.assertNotIn('id="eyebrow"', self.html)
    self.assertNotIn('byId("eyebrow")', self.javascript)
    self.assertIn('id="signedInName"', self.html)
    self.assertIn('id="signedInRole"', self.html)
    self.assertIn('id="pageTitle"', self.html)

  def test_mobile_navigation_footer_and_notifications_are_responsive(self):
    self.assertIn('id="mobileMenuToggle"', self.html)
    self.assertIn('id="mobileNotificationBell"', self.html)
    self.assertIn('id="mobileMenuPanel" class="sidebar-menu"', self.html)
    self.assertIn('class="mobile-footer"', self.html)
    self.assertIn('&copy; 2026 BuyBetter. IT Department.', self.html)
    self.assertIn("function toggleMobileMenu(event)", self.javascript)
    self.assertIn("function closeMobileMenuFromOutside(event)", self.javascript)
    self.assertIn('document.querySelectorAll("[data-notification-toggle]")', self.javascript)
    mobile_css = self.css.split("@media (max-width: 720px)", 1)[1]
    self.assertIn(".sidebar.mobile-menu-open .sidebar-menu", mobile_css)
    self.assertRegex(mobile_css, r"\.notification-dropdown\s*\{[^}]*position:\s*fixed;")
    self.assertRegex(mobile_css, r"\.notification-dropdown\s*\{[^}]*left:\s*12px;[^}]*right:\s*12px;")
    self.assertRegex(mobile_css, r"\.workspace\s*\{[^}]*display:\s*flex;[^}]*min-height:\s*calc\(100dvh - 62px\);")
    self.assertRegex(mobile_css, r"\.workspace > \.active-view\s*\{[^}]*flex:\s*1 0 auto;")

  def test_brand_logo_returns_to_dashboard(self):
    self.assertIn('id="brandHomeButton" class="brand" type="button"', self.html)
    self.assertIn('byId("brandHomeButton").addEventListener("click"', self.javascript)
    self.assertIn('switchView("dashboard")', self.javascript)
    self.assertRegex(self.css, r"\.brand\s*\{[^}]*cursor:\s*pointer;")

  def test_desktop_sidebar_is_viewport_fixed_with_bottom_logout(self):
    desktop_css = self.css.split("@media (max-width: 1180px)", 1)[0]
    tablet_css = self.css.split("@media (max-width: 1050px)", 1)[1].split("@media (max-width: 720px)", 1)[0]
    mobile_css = self.css.split("@media (max-width: 720px)", 1)[1]
    self.assertRegex(desktop_css, r"\.app-shell\s*\{[^}]*height:\s*100dvh;[^}]*overflow:\s*hidden;")
    self.assertRegex(desktop_css, r"\.sidebar\s*\{[^}]*height:\s*100dvh;[^}]*overflow:\s*hidden;")
    self.assertRegex(desktop_css, r"\.workspace\s*\{[^}]*height:\s*100dvh;[^}]*overflow-y:\s*auto;")
    self.assertRegex(desktop_css, r"\.nav\s*\{[^}]*overflow-y:\s*auto;")
    self.assertRegex(desktop_css, r"\.logout-button\s*\{[^}]*flex:\s*0 0 auto;[^}]*margin-top:\s*auto;")
    self.assertNotRegex(tablet_css, r"\.app-shell\s*\{[^}]*grid-template-columns:\s*1fr;")
    self.assertRegex(mobile_css, r"\.app-shell\s*\{[^}]*height:\s*auto;[^}]*overflow:\s*visible;")

  def test_user_content_rendering_uses_output_encoding(self):
    unsafe_fragments = [
      "${ticket.title}</", "${ticket.description}</", "${comment.body}<", "${asset.remark || \"-\"}<",
      "${person.email}<", "${article.title}</", "${article.content}</", "${log.details}</",
    ]
    for fragment in unsafe_fragments:
      self.assertNotIn(fragment, self.javascript, fragment)
    required_fragments = [
      "escapeHtml(ticket.title)", "escapeHtml(ticket.description)", "escapeHtml(comment.body)",
      "escapeHtml(asset.remark", "escapeHtml(person.email)", "escapeHtml(article.title)",
      "escapeHtml(paragraph.trim())", "escapeHtml(log.details)", "escapeAttribute(ticket.id)",
    ]
    for fragment in required_fragments:
      self.assertIn(fragment, self.javascript, fragment)

  def test_dialogs_have_accessible_names(self):
    self.assertNotIn("<dialog id=\"ticketDialog\">", self.html)
    for dialog_id in ("ticketDialog", "articleDialog", "passwordChangeDialog", "userDialog", "assetDialog", "historyDialog", "lookupDialog"):
      marker = f'<dialog id="{dialog_id}" aria-labelledby='
      self.assertIn(marker, self.html)

  def test_incremental_sync_prevents_overlapping_requests(self):
    self.assertIn("if (!backendAvailable || syncInFlight || !syncCursor) return", self.javascript)
    self.assertIn("/api/sync?since=", self.javascript)
    self.assertIn("syncInFlight = false", self.javascript)
    self.assertNotIn("setInterval(fetchRealtimeUpdates, 15000)", self.javascript)

  def test_login_screen_stops_stale_background_sync(self):
    self.assertIn("function stopRealtimeSync()", self.javascript)
    self.assertRegex(self.javascript, r"function showLogin\(\) \{\s*stopRealtimeSync\(\);")
    self.assertIn("syncTimer = null", self.javascript)
    self.assertIn('syncCursor = ""', self.javascript)

  def test_support_comments_distinguish_public_replies_from_internal_notes(self):
    self.assertIn(">Reply</button>", self.javascript)
    self.assertIn(">Add Internal Note</button>", self.javascript)
    self.assertIn("openTicketCommentComposer(ticket.id, false)", self.javascript)
    self.assertIn("openTicketCommentComposer(ticket.id, true)", self.javascript)
    self.assertIn("addComment(ticket.id, ticketCommentDraft.internal, ticketCommentDraft.body, file)", self.javascript)
    self.assertIn("JSON.stringify({ body, internal })", self.javascript)
    self.assertNotIn("JSON.stringify({ body, internal: canWorkTickets() })", self.javascript)
    self.assertIn("comment.authorName || personName(comment.authorId)", self.javascript)
    self.assertIn("item.actorName || personName(item.actorId)", self.javascript)

  def test_user_archive_and_delete_controls_are_state_aware(self):
    self.assertIn('data-toggle-user-archive=', self.javascript)
    self.assertIn('person.archived ? "Unarchive" : "Archive"', self.javascript)
    self.assertIn('canArchiveOrDeleteUser(person) && person.archived', self.javascript)
    self.assertIn('>Delete</button>', self.javascript)
    self.assertNotIn('data-archive-user=', self.javascript)
    self.assertNotIn('data-restore-user=', self.javascript)

  def test_backend_state_does_not_restore_prototype_records(self):
    self.assertIn("function normalizeState(savedState, includePrototypeData = true)", self.javascript)
    self.assertIn("}, false),", self.javascript)
    self.assertIn("}, false);", self.javascript)
    self.assertIn(": (savedState.people || [])", self.javascript)

  def test_structured_api_errors_are_human_readable(self):
    self.assertIn("function apiErrorMessage(detail)", self.javascript)
    self.assertIn("item?.msg", self.javascript)
    self.assertIn("throw new Error(apiErrorMessage(payload.detail))", self.javascript)

  def test_create_user_password_has_visibility_control(self):
    self.assertIn('id="showUserPassword" type="checkbox"', self.html)
    self.assertIn('id="userPassword" type="password" autocomplete="off" minlength="6"', self.html)
    self.assertIn('byId("showUserPassword").addEventListener("change", toggleUserPasswordVisibility)', self.javascript)
    self.assertIn('byId("userPassword").type = byId("showUserPassword").checked ? "text" : "password"', self.javascript)
    self.assertIn('byId("showUserPassword").checked = false', self.javascript)

  def test_login_password_has_visibility_control(self):
    self.assertIn('id="showLoginPassword" type="checkbox"', self.html)
    self.assertIn('byId("loginPassword").type = byId("showLoginPassword").checked ? "text" : "password"', self.javascript)
    self.assertIn('byId("showLoginPassword").checked = false', self.javascript)
    self.assertIn('byId("loginError").textContent = "Password is required."', self.javascript)

  def test_all_password_workflows_have_safe_controls(self):
    self.assertIn('id="showPasswordChange" type="checkbox"', self.html)
    self.assertIn('id="userPasswordLabel"', self.html)
    self.assertIn('"New temporary password (optional)"', self.javascript)
    self.assertIn('"Leave blank to keep the current password.', self.javascript)
    self.assertIn('/reset-password`', self.javascript)
    self.assertIn('JSON.stringify({ temporary_password: temporaryPassword })', self.javascript)

  def test_create_user_password_criteria_are_inline_and_live(self):
    self.assertIn('id="userPasswordCriteria" class="password-criteria" aria-live="polite"', self.html)
    self.assertIn("function userPasswordMeetsCriteria(password)", self.javascript)
    self.assertIn("password.length >= 6 && /\\d/.test(password)", self.javascript)
    self.assertIn('byId("userPassword").addEventListener("input", updateUserPasswordCriteria)', self.javascript)
    self.assertIn('criteria.classList.toggle("is-valid", valid)', self.javascript)
    self.assertNotIn('notify("A temporary password', self.javascript)

  def test_dropdown_options_have_add_rename_and_delete_controls(self):
    self.assertIn('data-add-lookup-value=', self.javascript)
    self.assertIn('data-rename-lookup-value=', self.javascript)
    self.assertIn('data-delete-lookup-value=', self.javascript)
    self.assertIn('data-delete-lookup-list=', self.javascript)
    self.assertIn('method: editingLookupId ? "PATCH" : "POST"', self.javascript)
    self.assertIn('method: "DELETE"', self.javascript)
    self.assertIn("Workflow controlled", self.javascript)
    self.assertIn('value="list">A new list', self.html)
    self.assertIn('await apiRequest("/api/lookup-lists"', self.javascript)

  def test_asset_menu_exposes_edit_archive_and_delete_without_clipping(self):
    self.assertIn('data-asset-action="edit"', self.javascript)
    self.assertIn('data-asset-action="archive"', self.javascript)
    self.assertIn('data-asset-action="delete"', self.javascript)
    self.assertIn('method: "POST"', self.javascript)
    self.assertIn('/archive`', self.javascript)
    self.assertIn("position: fixed", (Path(__file__).resolve().parent.parent / "styles.css").read_text(encoding="utf-8"))
    self.assertIn("list.style.top", self.javascript)

  def test_asset_menu_survives_noop_sync_and_closes_only_on_expected_actions(self):
    self.assertIn("const hasRenderableChanges = Boolean(", self.javascript)
    self.assertIn("if (!hasRenderableChanges) return", self.javascript)
    self.assertIn("let openAssetMenuId = null", self.javascript)
    self.assertIn('data-asset-menu-id=', self.javascript)
    self.assertIn('window.addEventListener("scroll", () => closeOtherAssetMenus()', self.javascript)
    self.assertIn('if (!event.target.closest?.(".row-action-menu")) closeOtherAssetMenus()', self.javascript)
    self.assertRegex(self.javascript, r"function toggleAssetFilters\(event\) \{\s*event\.stopPropagation\(\);\s*closeOtherAssetMenus\(\);")

  def test_asset_filter_and_view_controls_are_available(self):
    for element_id in (
      "assetFilterToggle", "assetDeviceFilter", "assetStatusFilter", "assetConditionFilter",
      "assetAssignmentFilter", "resetAssetFilters", "assetViewMode", "assetAlternativeView",
    ):
      self.assertIn(f'id="{element_id}"', self.html)
    self.assertIn("function assetMatchesFilters(asset)", self.javascript)
    self.assertIn("function updateAssetFilters()", self.javascript)
    self.assertIn('state.assetViewMode === "cards" ? assetCardMarkup(asset) : assetCompactMarkup(asset)', self.javascript)

  def test_people_detail_pane_is_wide_and_responsive(self):
    self.assertIn("width: clamp(560px, 44vw, 760px);", self.css)
    self.assertIn("max-width: 100vw;", self.css)
    mobile_css = self.css.split("@media (max-width: 720px)", 1)[1]
    self.assertRegex(mobile_css, r"\.people-detail-layer\s*\{[^}]*width:\s*100vw;")

  def test_people_detail_downloads_are_combined_into_one_action(self):
    detail_markup = self.javascript.split('byId("peopleDetailContent").innerHTML', 1)[1].split('byId("peopleDetailLayer").classList.remove', 1)[0]
    self.assertEqual(detail_markup.count("data-download-user"), 1)
    self.assertIn("Download All Details", detail_markup)
    self.assertIn("Send Password Reset", detail_markup)
    self.assertIn('const filename = `${person.username || person.id}-all-details.txt`', self.javascript)
    self.assertIn('const historyLines = ["", "Ticket History"', self.javascript)
    self.assertIn('const activityLines = ["", "Activity"', self.javascript)

  def test_mobile_metric_counters_use_dropdowns_beside_each_clock(self):
    mobile_css = self.css.split("@media (max-width: 720px)", 1)[1].split("@media (max-width: 480px)", 1)[0]
    self.assertEqual(self.html.count('class="metric-toggle"'), 2)
    self.assertIn('id="backendClock" class="manager-welcome-date backend-page-time"', self.html)
    self.assertIn('id="assetClock" class="dashboard-clock"', self.html)
    self.assertRegex(mobile_css, r"\.page-overview\s*\{[^}]*grid-template-columns:\s*minmax\(0,\s*1fr\) auto;")
    self.assertRegex(mobile_css, r"\.metric-dropdown \.metric-grid\s*\{[^}]*display:\s*none;")
    self.assertRegex(mobile_css, r"\.metric-dropdown\.is-open \.metric-grid\s*\{[^}]*display:\s*grid;")
    self.assertIn("function toggleMetricDropdown(event)", self.javascript)
    self.assertIn("function closeMetricDropdownsFromOutside(event)", self.javascript)

  def test_mobile_ticket_search_is_compact_and_has_search_button(self):
    desktop_css = self.css.split("@media (max-width: 1180px)", 1)[0]
    mobile_css = self.css.split("@media (max-width: 720px)", 1)[1].split("@media (max-width: 480px)", 1)[0]
    self.assertIn('id="ticketSearchButton"', self.html)
    self.assertIn('byId("ticketSearchButton").addEventListener("click", renderTickets)', self.javascript)
    self.assertRegex(mobile_css, r"\.ticket-search-controls\s*\{[^}]*flex:\s*none;")
    self.assertRegex(mobile_css, r"\.ticket-search-controls \.search-box input\s*\{[^}]*height:\s*38px;")
    self.assertRegex(desktop_css, r"\.ticket-search-controls\s*\{[^}]*width:\s*min\(600px,\s*100%\);[^}]*margin-left:\s*auto;")

  def test_asset_assignment_fields_and_conditional_return_date_are_required(self):
    for element_id in ("assetDevice", "assetBrandModel", "assetSerialNumber", "assetOs", "assetStatus", "assetCondition", "assetCurrentUser", "assetAssignedDate"):
      self.assertRegex(self.html, rf'id="{element_id}"[^>]*required')
    self.assertIn("function updateAssetRequiredState()", self.javascript)
    self.assertIn('status === "unassigned" && !returnedDateValue', self.javascript)
    self.assertIn("version: Number(asset.version || 1)", self.javascript)
    self.assertRegex(self.html, r'<select id="assetCurrentUser" required>')
    self.assertIn("function populateAssetUserOptions(asset = null)", self.javascript)
    self.assertIn("person.id === assignedUserId", self.javascript)

  def test_knowledge_articles_have_edit_archive_and_delete_actions(self):
    self.assertIn('data-article-action="edit"', self.javascript)
    self.assertIn('data-article-action="archive"', self.javascript)
    self.assertIn('data-article-action="delete"', self.javascript)
    self.assertIn('article.published === false ? "Unarchive" : "Archive"', self.javascript)
    self.assertIn('method: "DELETE"', self.javascript)

  def test_knowledge_article_create_and_edit_use_application_dialog(self):
    self.assertIn('id="articleDialog" aria-labelledby="articleDialogTitle"', self.html)
    for element_id in ("articleTitle", "articleCategory", "articleVisibility", "articleContent", "articleFormError", "saveArticle"):
      self.assertIn(f'id="{element_id}"', self.html)
    self.assertIn('byId("addArticle").addEventListener("click", createKnowledgeArticle)', self.javascript)
    self.assertIn('byId("saveArticle").addEventListener("click", saveKnowledgeArticle)', self.javascript)
    self.assertIn("function openKnowledgeArticleDialog(article = null)", self.javascript)
    self.assertIn("async function saveKnowledgeArticle()", self.javascript)
    self.assertNotIn('prompt("Article title"', self.javascript)
    self.assertNotIn('prompt("Article content"', self.javascript)

  def test_ticket_comments_use_inline_composer(self):
    self.assertIn("function ticketCommentControls(ticket)", self.javascript)
    self.assertIn('class="ticket-comment-composer"', self.javascript)
    self.assertIn("function openTicketCommentComposer(ticketId, internal)", self.javascript)
    self.assertIn('data-send-ticket-comment', self.javascript)
    self.assertIn('data-cancel-ticket-comment', self.javascript)
    self.assertIn('data-remove-comment-file', self.javascript)
    self.assertIn('function clearSelectedCommentAttachment()', self.javascript)
    self.assertIn('This reply will be visible to the requester.', self.javascript)
    self.assertIn('Visible only to support staff.', self.javascript)
    self.assertIn('class="internal-note-tag">Internal Note</span>', self.javascript)
    self.assertIn('internal-ticket-comment', self.javascript)
    self.assertIn('.internal-note-tag', self.css)

  def test_super_admin_destructive_controls_and_log_archiving_are_wired(self):
    self.assertIn('function canPermanentlyDelete()', self.javascript)
    self.assertIn('data-delete-ticket', self.javascript)
    self.assertIn('data-delete-attachment', self.javascript)
    self.assertIn('function deleteTicket(ticketId)', self.javascript)
    self.assertIn('function deleteTicketAttachment(ticketId, attachmentId)', self.javascript)
    self.assertIn('function archiveActivityLog(logId)', self.javascript)
    self.assertIn('/api/audit/${encodeURIComponent(logId)}/archive', self.javascript)

  def test_sla_logs_attachments_confirmation_and_reports_are_wired(self):
    backend = (Path(__file__).resolve().parent.parent / "backend" / "main.py").read_text(encoding="utf-8")
    attachments = (Path(__file__).resolve().parent.parent / "backend" / "attachments.py").read_text(encoding="utf-8")
    for element_id in ("slaTreatmentHours", "slaTreatmentMinutes", "activitySortOrder", "activityLogPagination", "ticketCreateAttachment", "ticketCreateAttachmentPreview", "removeTicketCreateAttachment", "monthlyReportCard", "monthlyReportDialog", "monthlyReportFrom", "monthlyReportTo", "downloadPeopleTemplate"):
      self.assertIn(f'id="{element_id}"', self.html)
    self.assertIn('backend: "Activity Log"', self.javascript)
    self.assertIn('sortOrder: "desc"', self.javascript)
    self.assertIn("function shortLogId(logId)", self.javascript)
    self.assertIn("function downloadMonthlyReport()", self.javascript)
    self.assertIn("function renderTicketAttachment(ticket, attachment)", self.javascript)
    self.assertIn('?view=true', self.javascript)
    self.assertIn("function clearSelectedTicketAttachment()", self.javascript)
    self.assertIn("data-confirm-resolution", self.javascript)
    self.assertIn('"slaPausedRemainingMs"', backend)
    self.assertIn('"slaSettings"', backend)
    self.assertIn('confirm-resolution', backend)
    self.assertIn('".csv": "text/csv"', attachments)

  def test_activity_log_uses_compact_two_column_layout(self):
    self.assertNotIn('id="backendMetrics"', self.html)
    self.assertIn('id="backendClock" class="manager-welcome-date backend-page-time"', self.html)
    self.assertIn('class="panel backend-logs-panel"', self.html)
    self.assertIn('class="panel operations-summary-panel"', self.html)
    self.assertIn('grid-template-columns: minmax(0, 1.85fr) minmax(260px, 0.72fr)', self.css)
    self.assertIn('["dashboard", "backend", "tickets", "assets", "users", "knowledge", "settings"].includes(state.activeView)', self.javascript)
    self.assertNotIn('byId("backendMetrics").innerHTML', self.javascript)
    self.assertIn('class="activity-log-heading-actions"', self.html)
    self.assertRegex(self.css, r"\.backend-layout\s*\{[^}]*height:\s*calc\(100dvh - 190px\)")
    self.assertRegex(self.css, r"\.workspace\s*\{[^}]*overflow-x:\s*hidden")
    self.assertIn(".workspace > .view", self.css)

  def test_ticket_labels_names_and_notification_sound_are_user_friendly(self):
    backend = (Path(__file__).resolve().parent.parent / "backend" / "main.py").read_text(encoding="utf-8")
    self.assertIn('ticket.display_number', backend)
    self.assertIn('class="ticket-list-title">${escapeHtml(ticket.title)}', self.javascript)
    self.assertIn('class="ticket-list-id">${escapeHtml(ticketLabel(ticket))}', self.javascript)
    self.assertIn('>${escapeHtml(fullName(person))}</option>', self.javascript)
    self.assertNotIn('${escapeHtml(roles[person.role].label)} - ${escapeHtml(fullName(person))}', self.javascript)
    self.assertIn('payload.notifications?.length', self.javascript)
    self.assertIn('newItems.length) playNotificationSound()', self.javascript)
    self.assertIn("function markTicketNotificationsRead(ticketId)", self.javascript)
    self.assertIn('markTicketNotificationsRead(row.dataset.ticket)', self.javascript)
    self.assertIn('markTicketNotificationsRead(ticketId)', self.javascript)
    self.assertIn('/api/notifications/ticket/${encodeURIComponent(ticketId)}/read', self.javascript)

  def test_ticket_list_shows_state_and_creation_date_newest_first(self):
    self.assertIn("return tickets.sort(ticketCreatedSort)", self.javascript)
    self.assertIn("dateFromText(b.createdAt).getTime() - dateFromText(a.createdAt).getTime()", self.javascript)
    self.assertIn('class="ticket-state-dot ${isActiveTicket(ticket) ? "active" : "inactive"}"', self.javascript)
    self.assertIn('Created ${escapeHtml(formatDisplayDateTime(ticket.createdAt))}', self.javascript)
    self.assertIn(".ticket-state-dot.active", self.css)
    self.assertIn(".ticket-state-dot.inactive", self.css)

  def test_native_browser_prompts_are_replaced_project_wide(self):
    self.assertNotRegex(self.javascript, r"\b(?:prompt|confirm|alert)\s*\(")
    for element_id in ("appActionDialog", "appActionTitle", "appActionInput", "confirmAppAction", "toastRegion"):
      self.assertIn(f'id="{element_id}"', self.html)
    self.assertIn("function confirmAppAction(options)", self.javascript)
    self.assertIn("function requestAppText(options)", self.javascript)
    self.assertIn("function settleAppAction(result)", self.javascript)
    self.assertIn('toast.className = `app-toast', self.javascript)
    self.assertRegex(self.css, r"\.toast-region\s*\{[^}]*position:\s*fixed;")

  def test_mobile_knowledge_base_uses_single_open_accordion(self):
    mobile_css = self.css.split("@media (max-width: 720px)", 1)[1].split("@media (max-width: 480px)", 1)[0]
    narrow_mobile_css = self.css.split("@media (max-width: 480px)", 1)[1]
    self.assertIn("let expandedKnowledgeArticleTitle = null", self.javascript)
    self.assertIn('window.matchMedia("(max-width: 720px)").matches', self.javascript)
    self.assertIn('expandedKnowledgeArticleTitle === title ? null : title', self.javascript)
    self.assertIn('class="knowledge-accordion-content ${expanded ? "is-expanded" : ""}"', self.javascript)
    self.assertRegex(mobile_css, r"\.knowledge-layout > \.knowledge-detail\s*\{[^}]*display:\s*none;")
    self.assertRegex(mobile_css, r"\.knowledge-accordion-content\.is-expanded\s*\{[^}]*display:\s*grid;")
    self.assertRegex(narrow_mobile_css, r"\.knowledge-topic-list\s*\{[^}]*max-height:\s*none;")
    self.assertNotRegex(narrow_mobile_css, r"\.knowledge-topic-list,\s*\.knowledge-detail")


if __name__ == "__main__":
  unittest.main()
