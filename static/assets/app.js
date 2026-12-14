/* =============================================
   autoCRM - shared javascript (app.js)
   =============================================
   - navbar active link highlighting
   - table search/filter
   - sample data loader
   - form submit helper (posts to flask api)
   - load customers from backend
   ============================================= */

/* ---- navbar active link ---- */
(function highlightActiveNav() {
  const links = document.querySelectorAll(".navbar .nav-link");
  const path = window.location.pathname;
  links.forEach((link) => {
    const href = link.getAttribute("href");
    if (href && href !== "#" && (href === path || (href === "/" && path === "/"))) {
      link.classList.add("active");
    }
  });
})();

/* ---- table live search filter ---- */
function initTableSearch(inputId, tableId) {
  const input = document.getElementById(inputId);
  const table = document.getElementById(tableId);
  if (!input || !table) return;

  input.addEventListener("input", function () {
    const query = this.value.toLowerCase();
    const rows = table.querySelectorAll("tbody tr");
    rows.forEach((row) => {
      const text = row.textContent.toLowerCase();
      row.style.display = text.includes(query) ? "" : "none";
    });
  });
}

/* ---- sample data loader (still available for demo) ---- */
const sample_customers = [
  {
    id: "c001",
    name: "rahul sharma",
    phone: "+91 98765 43210",
    email: "rahul.sharma@example.com",
    model: "suv z",
    budget: "₹18,00,000",
    status: "hot",
    date: "10/01/2024",
  },
  {
    id: "c002",
    name: "priya patel",
    phone: "+91 91234 56789",
    email: "priya.patel@example.com",
    model: "sedan x",
    budget: "₹12,50,000",
    status: "warm",
    date: "14/01/2024",
  },
  {
    id: "c003",
    name: "amit verma",
    phone: "+91 70000 11223",
    email: "amit.verma@example.com",
    model: "hatchback a",
    budget: "₹7,80,000",
    status: "cold",
    date: "18/01/2024",
  },
];

const status_badge = {
  hot: "badge-hot",
  warm: "badge-warm",
  cold: "badge-cold",
};

function loadSampleData() {
  const tbody = document.getElementById("customer-tbody");
  const empty = document.getElementById("empty-state");
  const tableWrap = document.getElementById("table-wrap");
  const countEl = document.getElementById("customer-count");
  if (!tbody) return;

  tbody.innerHTML = "";
  sample_customers.forEach((c) => {
    const badgeClass = status_badge[c.status] || "";
    tbody.insertAdjacentHTML(
      "beforeend",
      `
      <tr>
        <td><code>${c.id}</code></td>
        <td><strong>${c.name}</strong></td>
        <td>${c.phone}</td>
        <td>${c.email}</td>
        <td>${c.model}</td>
        <td>${c.budget}</td>
        <td><span class="badge-status ${badgeClass}">${c.status}</span></td>
        <td>${c.date}</td>
      </tr>
    `
    );
  });

  if (empty) empty.style.display = "none";
  if (tableWrap) tableWrap.style.display = "block";
  if (countEl) {
    countEl.style.display = "block";
    countEl.textContent = `showing ${sample_customers.length} of ${sample_customers.length} customers`;
  }

  initTableSearch("search-input", "customer-table");
}

/* ---- alerts ---- */
function showAlert(alertEl) {
  if (!alertEl) return;
  alertEl.style.display = "flex";
  setTimeout(() => {
    alertEl.style.display = "none";
  }, 5000);
}

/* ---- form submit helper (posts to flask api) ---- */
function handleFormSubmit(formId, alertId) {
  const form = document.getElementById(formId);
  const alertEl = document.getElementById(alertId);
  if (!form) return;

  form.addEventListener("submit", async function (e) {
    e.preventDefault();

    // stop if required fields are invalid
    if (!form.checkValidity()) return;

    const data = Object.fromEntries(new FormData(form));

    // map form -> endpoint
    let url = "";
    if (formId === "enquiry-form") url = "/api/enquiry";
    else if (formId === "testdrive-form") url = "/api/testdrive";
    else if (formId === "feedback-form") url = "/api/feedback";
    else {
      console.error("unknown form:", formId);
      return;
    }

    // convert datetime-local to mysql datetime format
    if (formId === "testdrive-form" && data.scheduled_at) {
      data.scheduled_at = data.scheduled_at.replace("T", " ") + ":00";
    }

    // rating should be number
    if (formId === "feedback-form" && data.rating) {
      data.rating = Number(data.rating);
    }

    try {
      const res = await fetch(url, {
        method: "post",
        headers: { "content-type": "application/json" },
        body: JSON.stringify(data),
      });

      const out = await res.json();

      if (!res.ok) {
        alert(out.error || "request failed");
        return;
      }

      showAlert(alertEl);
      form.reset();

      // if we just added a customer and we're on customers page, refresh list
      if (formId === "enquiry-form") {
        // optional: redirect to customers page
        // window.location.href = "/customers";
      }
    } catch (err) {
      alert("network error: " + err);
    }
  });
}

/* ---- load customers from backend ---- */
async function loadCustomersFromBackend() {
  const tbody = document.getElementById("customer-tbody");
  const empty = document.getElementById("empty-state");
  const tableWrap = document.getElementById("table-wrap");
  const countEl = document.getElementById("customer-count");
  if (!tbody) return;

  try {
    const res = await fetch("/api/customers");
    const data = await res.json();

    tbody.innerHTML = "";

    if (!data.length) {
      if (empty) empty.style.display = "block";
      if (tableWrap) tableWrap.style.display = "none";
      return;
    }

    data.forEach((c) => {
      tbody.insertAdjacentHTML(
        "beforeend",
        `
        <tr>
          <td><code>${c.customer_id}</code></td>
          <td><strong>${c.name || ""}</strong></td>
          <td>${c.phone || ""}</td>
          <td>${c.email || ""}</td>
          <td>${c.car_model_interest || ""}</td>
          <td>${c.budget ?? ""}</td>
          <td>${c.lead_status || ""}</td>
          <td>${c.created_at ? new Date(c.created_at).toLocaleString() : ""}</td>
        </tr>
      `
      );
    });

    if (empty) empty.style.display = "none";
    if (tableWrap) tableWrap.style.display = "block";
    if (countEl) {
      countEl.style.display = "block";
      countEl.textContent = `showing ${data.length} customers`;
    }

    initTableSearch("search-input", "customer-table");
  } catch (err) {
    console.error(err);
  }
}

/* ---- auto-run per page ---- */
document.addEventListener("DOMContentLoaded", () => {
  // if we're on customers page, load real customers automatically
  if (document.getElementById("customer-tbody")) {
    loadCustomersFromBackend();
  }
});