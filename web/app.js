const API_BASE = "/api";

const searchForm = document.querySelector("#search-form");
const searchInput = document.querySelector("#search-input");
const searchButton = searchForm.querySelector("button");
const customerResults = document.querySelector("#customer-results");
const resultsTitle = document.querySelector("#results-title");
const resultCount = document.querySelector("#result-count");
const searchMessage = document.querySelector("#search-message");
const mainView = document.querySelector("#main-view");
const apiDot = document.querySelector("#api-dot");
const apiStatus = document.querySelector("#api-status");

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

async function apiGet(path) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { Accept: "application/json" },
  });
  let data;
  try {
    data = await response.json();
  } catch {
    throw new Error(`The server returned an invalid response (${response.status}).`);
  }
  if (!response.ok) {
    throw new Error(data.error || `The request failed (${response.status}).`);
  }
  return data;
}

function setSearchMessage(message = "", isError = false) {
  searchMessage.textContent = message;
  searchMessage.classList.toggle("error", isError);
}

function setApiStatus(online) {
  apiDot.classList.toggle("online", online);
  apiDot.classList.toggle("offline", !online);
  apiStatus.textContent = online ? "Support system connected" : "Support system unavailable";
}

function renderCustomers(customers) {
  customerResults.replaceChildren();
  resultCount.textContent = `${customers.length} ${customers.length === 1 ? "customer" : "customers"}`;

  if (customers.length === 0) {
    customerResults.append(element("li", "empty-list", "No customers found. Try another name or ID."));
    return;
  }

  for (const customer of customers) {
    const item = element("li");
    const button = element("button", "customer-result");
    button.type = "button";
    button.dataset.customerId = customer.customer_id;
    button.append(
      element("strong", "", customer.organisation_name),
      element("span", "", `${customer.customer_id} · ${customer.site}`),
    );
    button.addEventListener("click", () => openCustomer(customer.customer_id));
    item.append(button);
    customerResults.append(item);
  }
}

function setSelectedCustomer(customerId) {
  for (const button of customerResults.querySelectorAll(".customer-result")) {
    const selected = button.dataset.customerId === customerId;
    button.setAttribute("aria-current", selected ? "true" : "false");
  }
}

function section(title, count, rows) {
  const card = element("section", "section-card");
  const heading = element("div", "section-heading");
  heading.append(element("h3", "", title), element("span", "", `${count} ${count === 1 ? "record" : "records"}`));
  const list = element("div", "record-list");
  if (rows.length === 0) list.append(element("div", "empty-list", `No ${title.toLowerCase()} to show.`));
  else rows.forEach((row) => list.append(row));
  card.append(heading, list);
  return card;
}

function summaryCard(label, value) {
  const card = element("div", "summary-card");
  card.append(element("span", "", label), element("strong", "", value || "Not provided"));
  return card;
}

function statusLabel(status) {
  const labels = {
    active: "Active",
    in_repair: "In repair",
    retired: "Retired",
    open: "Open",
    resolved: "Resolved",
  };
  return labels[status] || status;
}

function formatDate(value) {
  if (!value) return "Date not available";
  const date = new Date(value);
  return Number.isNaN(date.getTime())
    ? value
    : new Intl.DateTimeFormat(undefined, { dateStyle: "medium" }).format(date);
}

function statusBadge(status) {
  const badge = element("span", `status-badge${status === "open" ? " open" : ""}`, statusLabel(status));
  return badge;
}

function renderAgreement(agreement) {
  const row = element("div", "list-row");
  const details = element("div", "list-row-main");
  const state = agreement.active ? "Active" : "Not currently active";
  const loan = agreement.loan_laptop ? "Loan laptop included" : "No loan laptop";
  details.append(
    element("strong", "", agreement.title),
    element("span", "", `${agreement.support_plan} plan · ${agreement.valid_from} to ${agreement.valid_until} · ${loan}`),
  );
  const badge = element("span", `status-badge${agreement.active ? "" : " inactive"}`, state);
  row.append(details, badge);
  return row;
}

function renderLaptopLink(laptop) {
  const row = element("button", "list-row");
  row.type = "button";
  const details = element("div", "list-row-main");
  details.append(
    element("strong", "", `${laptop.manufacturer} ${laptop.model}`),
    element("span", "", `${laptop.device_id} · ${laptop.site} · ${statusLabel(laptop.status)}`),
  );
  row.append(details, element("span", "list-row-arrow", "›"));
  row.addEventListener("click", () => openLaptop(laptop.device_id));
  return row;
}

function renderTicket(ticket) {
  const row = element("div", "list-row ticket-row");
  const details = element("div", "list-row-main");
  const title = ticket.device_id ? `${ticket.ticket_id} · ${ticket.title}` : ticket.title;
  details.append(
    element("strong", "", title),
    element("span", "", ticket.description),
  );
  row.append(details, statusBadge(ticket.status), element("span", "ticket-date", formatDate(ticket.opened_at)));
  return row;
}

function renderCustomer(customer) {
  setSelectedCustomer(customer.customer_id);
  mainView.replaceChildren();

  const record = element("div", "record");
  const header = element("header", "record-header");
  const titleGroup = element("div");
  titleGroup.append(
    element("p", "eyebrow", "CUSTOMER RECORD"),
    element("h2", "", customer.organisation_name),
    element("p", "record-subtitle", customer.site),
  );
  header.append(titleGroup, element("span", "record-id", customer.customer_id));

  const summary = element("div", "summary-grid");
  const email = summaryCard("SUPPORT EMAIL", customer.support_email);
  const emailValue = email.querySelector("strong");
  if (customer.support_email) {
    const link = element("a", "", customer.support_email);
    link.href = `mailto:${customer.support_email}`;
    link.style.color = "inherit";
    emailValue.replaceWith(link);
    link.style.fontSize = "12px";
    link.style.fontWeight = "700";
  }
  summary.append(
    email,
    summaryCard("REGISTERED LAPTOPS", String(customer.laptops.length)),
    summaryCard("SUPPORT TICKETS", String(customer.tickets.length)),
  );

  record.append(
    header,
    summary,
    section("Support agreements", customer.agreements.length, customer.agreements.map(renderAgreement)),
    section("Registered laptops", customer.laptops.length, customer.laptops.map(renderLaptopLink)),
    section("Recent tickets", customer.tickets.length, customer.tickets.map(renderTicket)),
  );
  mainView.append(record);
}

function renderLaptop(laptop, tickets) {
  mainView.replaceChildren();
  const record = element("div", "record");
  const header = element("header", "record-header");
  const titleGroup = element("div");
  titleGroup.append(
    element("p", "eyebrow", "LAPTOP RECORD"),
    element("h2", "", `${laptop.manufacturer} ${laptop.model}`),
    element("p", "record-subtitle", `${laptop.site} · ${laptop.operating_system}`),
  );
  header.append(titleGroup, element("span", "record-id", laptop.device_id));

  const ownerRow = element("div", "list-row");
  const ownerDetails = element("div", "list-row-main");
  ownerDetails.append(
    element("strong", "", laptop.owner.organisation_name),
    element("span", "", `${laptop.owner.customer_id} · ${laptop.owner.support_email}`),
  );
  const ownerLink = element("button", "text-link", "View customer");
  ownerLink.type = "button";
  ownerLink.addEventListener("click", () => openCustomer(laptop.owner.customer_id));
  const ownerAction = element("div");
  ownerAction.append(ownerLink);
  ownerRow.append(ownerDetails, ownerAction);

  const details = element("div", "summary-grid");
  details.append(
    summaryCard("OPERATING SYSTEM", laptop.operating_system),
    summaryCard("STATUS", statusLabel(laptop.status)),
    summaryCard("SERIAL NUMBER", laptop.serial_number),
  );
  record.append(
    header,
    section("Customer", 1, [ownerRow]),
    details,
    section("Ticket history", tickets.length, tickets.map(renderTicket)),
  );
  mainView.append(record);
}

function renderError(error) {
  mainView.replaceChildren();
  const card = element("div", "error-card");
  card.append(
    element("h2", "", "Could not load this record"),
    element("p", "", error.message),
  );
  mainView.append(card);
}

async function openCustomer(customerId) {
  setSelectedCustomer(customerId);
  mainView.replaceChildren(element("div", "empty-list", "Loading customer record…"));
  try {
    const customer = await apiGet(`/customers/${encodeURIComponent(customerId)}`);
    renderCustomer(customer);
  } catch (error) {
    renderError(error);
  }
}

async function openLaptop(deviceId) {
  mainView.replaceChildren(element("div", "empty-list", "Loading laptop record…"));
  try {
    const [laptop, tickets] = await Promise.all([
      apiGet(`/laptops/${encodeURIComponent(deviceId)}`),
      apiGet(`/laptops/${encodeURIComponent(deviceId)}/tickets`),
    ]);
    renderLaptop(laptop, tickets);
  } catch (error) {
    renderError(error);
  }
}

async function search(query) {
  const term = query.trim();
  setSearchMessage("");
  searchButton.disabled = true;
  searchButton.textContent = "…";

  try {
    if (term.toUpperCase().startsWith("LT-")) {
      resultsTitle.textContent = "Laptop lookup";
      resultCount.textContent = "";
      customerResults.replaceChildren();
      await openLaptop(term.toUpperCase());
      return;
    }

    resultsTitle.textContent = term ? "Search results" : "Customers";
    const customers = await apiGet(`/customers?q=${encodeURIComponent(term)}`);
    renderCustomers(customers);
    if (customers.length === 0) setSearchMessage("No matching customers.");
  } catch (error) {
    setSearchMessage(error.message, true);
    if (term.toUpperCase().startsWith("LT-")) renderError(error);
    else {
      customerResults.replaceChildren();
      resultCount.textContent = "";
    }
  } finally {
    searchButton.disabled = false;
    searchButton.textContent = "Search";
  }
}

searchForm.addEventListener("submit", (event) => {
  event.preventDefault();
  search(searchInput.value);
});

async function initialize() {
  try {
    const health = await apiGet("/health");
    setApiStatus(health.status === "ok");
  } catch {
    setApiStatus(false);
  }
  await search("");
}

initialize();
