import { useEffect, useState } from "react";
import { ArrowDownToLine, Building2, CalendarDays, CircleHelp, LayoutDashboard, Pencil, Plus, RefreshCw, Search, Settings2, UsersRound, WalletCards, X } from "lucide-react";
import { Badge } from "./components/ui/badge.jsx";
import { Button } from "./components/ui/button.jsx";
import { Card, CardContent, CardHeader, CardTitle } from "./components/ui/card.jsx";
import { apiFetch, useAuth } from "./auth.jsx";

const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8001";
const SAMPLE_MONTH = "2026-01";

function money(value) {
  return new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 0 }).format(value || 0);
}

function MetricCard({ label, amount, note, icon: Icon, tone = "blue" }) {
  const iconTone = tone === "green" ? "bg-emerald-50 text-emerald-700" : tone === "amber" ? "bg-amber-50 text-amber-700" : tone === "rose" ? "bg-rose-50 text-rose-700" : "bg-blue-50 text-blue-700";
  return (
    <Card>
      <CardContent className="flex items-start justify-between gap-3 p-5">
        <div>
          <p className="text-sm font-medium text-muted">{label}</p>
          <p className="mt-2 text-2xl font-bold tracking-tight text-ink">{money(amount)}</p>
          <p className="mt-1 text-xs text-slate-500">{note}</p>
        </div>
        <span className={`rounded-xl p-2.5 ${iconTone}`}><Icon size={19} /></span>
      </CardContent>
    </Card>
  );
}

export default function App() {
  const { enabled: authEnabled, signOut } = useAuth();
  const [month, setMonth] = useState(SAMPLE_MONTH);
  const [apartments, setApartments] = useState([]);
  const [apartmentId, setApartmentId] = useState("");
  const [dashboard, setDashboard] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [flats, setFlats] = useState([]);
  const [dialogMode, setDialogMode] = useState(null);
  const [chargeMonth, setChargeMonth] = useState(month);
  const [selectedFlatId, setSelectedFlatId] = useState("");
  const [chargeAmount, setChargeAmount] = useState("");
  const [amountReceived, setAmountReceived] = useState("0");
  const [remarks, setRemarks] = useState("");
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState("");
  const [notice, setNotice] = useState("");
  const [section, setSection] = useState("overview");
  const [ownerDialog, setOwnerDialog] = useState(null);
  const [ownerForm, setOwnerForm] = useState({ flatNumber: "", ownerName: "", email: "", phone: "", role: "OWNER", status: "ACTIVE" });
  const [ownerError, setOwnerError] = useState("");
  const [flatSearch, setFlatSearch] = useState("");
  const [apartmentDialog, setApartmentDialog] = useState(false);
  const [apartmentSaving, setApartmentSaving] = useState(false);
  const [apartmentError, setApartmentError] = useState("");
  const [apartmentForm, setApartmentForm] = useState({ name: "", flatNumber: "", ownerName: "", email: "", phone: "" });
  const [expenseDialog, setExpenseDialog] = useState(false);
  const [expenseSaving, setExpenseSaving] = useState(false);
  const [recalculating, setRecalculating] = useState(false);
  const [expenseError, setExpenseError] = useState("");
  const [expenseForm, setExpenseForm] = useState({ category: "", expenseDate: `${SAMPLE_MONTH}-10`, amount: "", fundingSource: "OWNER_FUNDED", notes: "" });

  async function loadDashboard(selectedMonth = month) {
    setLoading(true);
    setError("");
    try {
      if (!apartmentId) return;
      const response = await apiFetch(`${API_URL}/api/apartments/${apartmentId}/dashboard?month=${selectedMonth}`);
      if (!response.ok) throw new Error(`Dashboard request failed (${response.status})`);
      setDashboard(await response.json());
    } catch (requestError) {
      setError(authEnabled ? "Could not load apartment data. Refresh the page or contact your apartment administrator." : "Could not reach the local API. Start the Python API and DynamoDB Local, then try again.");
    } finally {
      setLoading(false);
    }
  }

  async function openAddCharge() {
    setFormError("");
    setNotice("");
    try {
      const response = await apiFetch(`${API_URL}/api/apartments/${apartmentId}/flats`);
      if (!response.ok) throw new Error("Could not load flats");
      const allFlats = await response.json();
      const existingIds = new Set((dashboard?.charges || []).map((charge) => charge.flatId));
      const available = allFlats.filter((flat) => flat.status === "ACTIVE" && !existingIds.has(flat.flatId));
      setFlats(available);
      setSelectedFlatId(available[0]?.flatId || "");
      setChargeMonth(month);
      setChargeAmount("");
      setAmountReceived("0");
      setRemarks("");
      setDialogMode("add");
    } catch {
      setError(authEnabled ? "Could not load flats. Refresh the page and try again." : "Could not load flats. Check that the local API and DynamoDB Local are running.");
    }
  }

  function openEditCharge(charge) {
    setNotice("");
    setFormError("");
    setSelectedFlatId(charge.flatId);
    setChargeMonth(charge.chargePeriod);
    setChargeAmount(String(charge.maintenanceCharge));
    setAmountReceived(String(charge.amountReceived));
    setRemarks(charge.remarks || "");
    setDialogMode("edit");
  }

  async function saveCharge(event) {
    event.preventDefault();
    setFormError("");
    const chargeValue = Number(chargeAmount);
    const receivedValue = Number(amountReceived);
    const isPartial = receivedValue > 0 && receivedValue < chargeValue;
    if (!selectedFlatId) {
      setFormError("Choose a flat.");
      return;
    }
    if (!Number.isInteger(chargeValue) || chargeValue <= 0 || !Number.isInteger(receivedValue) || receivedValue < 0) {
      setFormError("Enter whole-rupee amounts greater than zero for the charge and zero or more for received.");
      return;
    }
    if (receivedValue > chargeValue) {
      setFormError("Amount received cannot exceed the maintenance charge.");
      return;
    }
    if (isPartial && !remarks.trim()) {
      setFormError("Add a reason for a partial payment.");
      return;
    }

    setSaving(true);
    try {
      const response = await apiFetch(`${API_URL}/api/apartments/${apartmentId}/charges/${chargeMonth}/${selectedFlatId}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          maintenanceCharge: chargeValue,
          amountReceived: receivedValue,
          remarks: remarks.trim() || null,
        }),
      });
      const result = await response.json();
      if (!response.ok) {
        const detail = Array.isArray(result.detail) ? result.detail.map((item) => item.msg).join(". ") : result.detail;
        throw new Error(detail || "Could not save the maintenance charge.");
      }
      setDialogMode(null);
      setNotice(dialogMode === "add" ? "Monthly charge added." : "Charge and payment status updated.");
      await loadDashboard(month);
    } catch (saveError) {
      setFormError(saveError.message || "Could not save the maintenance charge.");
    } finally {
      setSaving(false);
    }
  }

  async function loadFlats() {
    const response = await apiFetch(`${API_URL}/api/apartments/${apartmentId}/flats`);
    if (!response.ok) throw new Error("Could not load flats.");
    setFlats(await response.json());
  }

  async function openFlats() {
    setSection("flats"); setNotice(""); setError("");
    try { await loadFlats(); } catch { setError(authEnabled ? "Could not load flats. Refresh the page and try again." : "Could not load flats. Check that the local API and DynamoDB Local are running."); }
  }

  function openOwnerForm(flat = null) {
    setOwnerError("");
    setOwnerForm(flat ? { flatNumber: flat.flatNumber, ownerName: flat.ownerName, email: flat.email || "", phone: flat.phone || "", role: flat.role || "OWNER", status: flat.status || "ACTIVE" } : { flatNumber: "", ownerName: "", email: "", phone: "", role: "OWNER", status: "ACTIVE" });
    setOwnerDialog(flat || "new");
  }

  async function saveOwner(event) {
    event.preventDefault(); setOwnerError("");
    const isNew = ownerDialog === "new";
    try {
      const response = await apiFetch(`${API_URL}/api/apartments/${apartmentId}/flats${isNew ? "" : `/${ownerDialog.flatId}`}`, {
        method: isNew ? "POST" : "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(ownerForm),
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.detail || "Could not save flat and owner.");
      setOwnerDialog(null); setNotice(isNew ? "Flat and owner added." : "Flat and owner updated."); await loadFlats();
    } catch (saveError) { setOwnerError(saveError.message || "Could not save flat and owner."); }
  }

  const visibleFlats = flats.filter((flat) => `${flat.flatNumber} ${flat.ownerName} ${flat.email} ${flat.phone}`.toLowerCase().includes(flatSearch.toLowerCase()));

  useEffect(() => {
    async function initialize() {
      setLoading(true);
      try {
        const response = await apiFetch(`${API_URL}/api/apartments`);
        if (!response.ok) throw new Error("Could not load apartments");
        const available = await response.json();
        setApartments(available);
        const initialId = available.some((item) => item.apartmentId === "1") ? "1" : (available[0]?.apartmentId || "");
        if (!initialId) {
          setError(authEnabled ? "No apartment is assigned to this account. Ask the application operator to provision an apartment and invite this email." : "No apartments are available. Load sample data or add an apartment first.");
          return;
        }
        setApartmentId(initialId);
        const dashboardResponse = await apiFetch(`${API_URL}/api/apartments/${initialId}/dashboard?month=${SAMPLE_MONTH}`);
        if (!dashboardResponse.ok) throw new Error("Could not load apartment dashboard");
        setDashboard(await dashboardResponse.json());
      } catch {
        setError(authEnabled ? "Could not load apartments. Refresh the page or contact your apartment administrator." : "Could not load apartments. Start the local API and DynamoDB Local, then check that apartment data is loaded.");
      } finally { setLoading(false); }
    }
    initialize();
  }, []);

  async function switchApartment(nextId) {
    setApartmentId(nextId); setFlats([]); setDashboard(null); setNotice(""); setError("");
    setLoading(true);
    try {
      const response = await apiFetch(`${API_URL}/api/apartments/${nextId}/dashboard?month=${month}`);
      if (!response.ok) throw new Error("Could not load this apartment");
      setDashboard(await response.json());
      if (section === "flats") {
        const flatsResponse = await apiFetch(`${API_URL}/api/apartments/${nextId}/flats`);
        if (!flatsResponse.ok) throw new Error("Could not load flats");
        setFlats(await flatsResponse.json());
      }
    } catch { setError("Could not load data for this apartment."); }
    finally { setLoading(false); }
  }

  async function saveApartment(event) {
    event.preventDefault(); setApartmentError(""); setApartmentSaving(true);
    try {
      const response = await apiFetch(`${API_URL}/api/apartments`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify(apartmentForm),
      });
      const result = await response.json();
      if (!response.ok) {
        const detail = Array.isArray(result.detail) ? result.detail.map((item) => item.msg).join(". ") : result.detail;
        throw new Error(detail || "Could not create apartment.");
      }
      setApartments((current) => [...current, result.apartment].sort((a, b) => a.name.localeCompare(b.name)));
      setApartmentDialog(false); setApartmentForm({ name: "", flatNumber: "", ownerName: "", email: "", phone: "" });
      setSection("overview"); setNotice("Apartment created with its first flat and admin owner.");
      await switchApartment(result.apartment.apartmentId);
    } catch (saveError) { setApartmentError(saveError.message || "Could not create apartment."); }
    finally { setApartmentSaving(false); }
  }

  function openExpenseForm() {
    setExpenseError("");
    setExpenseForm({ category: "", expenseDate: `${month}-10`, amount: "", fundingSource: "OWNER_FUNDED", notes: "" });
    setExpenseDialog(true);
  }

  async function saveExpense(event) {
    event.preventDefault(); setExpenseError("");
    const expenseAmount = Number(expenseForm.amount);
    if (!Number.isInteger(expenseAmount) || expenseAmount <= 0) {
      setExpenseError("Enter a whole-rupee amount greater than zero."); return;
    }
    setExpenseSaving(true);
    try {
      const response = await apiFetch(`${API_URL}/api/apartments/${apartmentId}/expenses`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ...expenseForm, amount: expenseAmount, category: expenseForm.category.trim(), notes: expenseForm.notes.trim() || null }),
      });
      const result = await response.json();
      if (!response.ok) {
        const detail = Array.isArray(result.detail) ? result.detail.map((item) => item.msg).join(". ") : result.detail;
        throw new Error(detail || "Could not save expense.");
      }
      const expenseMonth = expenseForm.expenseDate.slice(0, 7);
      setExpenseDialog(false);
      if (expenseForm.fundingSource === "OWNER_FUNDED") {
        const difference = result.allocation.totalAllocated - result.allocation.ownerFundedExpenseTotal;
        setNotice(`Expense saved. Monthly charges recalculated for ${result.allocation.flatCount} active flats${difference ? `; rounding difference ${money(difference)}` : ""}.`);
      } else {
        setNotice("Corpus-funded expense saved; owner charges were not changed.");
      }
      setMonth(expenseMonth);
      await loadDashboard(expenseMonth);
    } catch (saveError) { setExpenseError(saveError.message || "Could not save expense."); }
    finally { setExpenseSaving(false); }
  }

  async function recalculateCharges() {
    setRecalculating(true); setError(""); setNotice("");
    try {
      const response = await apiFetch(`${API_URL}/api/apartments/${apartmentId}/expenses/recalculate/${month}`, { method: "POST" });
      const result = await response.json();
      if (!response.ok) throw new Error(result.detail || "Could not recalculate monthly charges.");
      const difference = result.totalAllocated - result.ownerFundedExpenseTotal;
      setNotice(`Charges recalculated for ${result.flatCount} active flats${difference ? `; rounding difference ${money(difference)}` : ""}. Payments received were kept.`);
      await loadDashboard(month);
    } catch (recalculateError) { setError(recalculateError.message || "Could not recalculate monthly charges."); }
    finally { setRecalculating(false); }
  }

  const totals = dashboard?.totals || {};
  const charges = dashboard?.charges || [];
  const pastDueCharges = dashboard?.pastDueCharges || [];
  const activeApartment = apartments.find((item) => item.apartmentId === apartmentId);
  const canManage = !authEnabled || activeApartment?.currentUserRole === "ADMIN";

  return (
    <div className="min-h-screen bg-canvas text-ink">
      <aside className="fixed inset-y-0 left-0 hidden w-64 flex-col border-r border-slate-200 bg-white px-5 py-6 lg:flex">
        <div className="flex items-center gap-3 px-2">
          <div className="grid h-10 w-10 place-items-center rounded-xl bg-brand text-white"><Building2 size={21} /></div>
          <div><p className="font-bold text-ink">Apartment Desk</p><p className="text-xs text-muted">Management portal</p></div>
        </div>
        <div className="mt-10 px-3 text-[11px] font-bold uppercase tracking-[0.16em] text-slate-400">Workspace</div>
        <nav className="mt-3 space-y-1">
          <button onClick={() => setSection("overview")} className={`flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left text-sm font-semibold ${section === "overview" ? "bg-blue-50 text-brand" : "text-slate-600 hover:bg-slate-50"}`}><LayoutDashboard size={18} /> Overview</button>
          <button onClick={() => setSection("maintenance")} className={`flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left text-sm font-semibold ${section === "maintenance" ? "bg-blue-50 text-brand" : "text-slate-600 hover:bg-slate-50"}`}><WalletCards size={18} /> Maintenance charges</button>
          <button onClick={openFlats} className={`flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left text-sm font-semibold ${section === "flats" ? "bg-blue-50 text-brand" : "text-slate-600 hover:bg-slate-50"}`}><UsersRound size={18} /> Flats & owners</button>
          <button onClick={() => setSection("expenses")} className={`flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left text-sm font-semibold ${section === "expenses" ? "bg-blue-50 text-brand" : "text-slate-600 hover:bg-slate-50"}`}><Settings2 size={18} /> Expenses</button>
        </nav>
        <div className="mt-auto rounded-2xl bg-slate-50 p-4">
          <div className="flex items-center gap-2 text-sm font-semibold"><CircleHelp size={17} className="text-brand" /> Need a hand?</div>
          <p className="mt-2 text-xs leading-5 text-slate-500">Review monthly charges, payments, owners, and expenses for your apartment.</p>
        </div>
      </aside>

      <main className="lg:pl-64">
        <header className="sticky top-0 z-10 border-b border-slate-200 bg-white/90 backdrop-blur">
          <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-4 py-4 sm:px-8">
            <div className="flex items-center gap-3 lg:hidden"><Building2 className="text-brand" /><span className="font-bold">Apartment Desk</span></div>
            <div className="hidden text-sm text-slate-500 lg:block">{activeApartment?.name || "Apartment"} <span className="mx-2 text-slate-300">/</span> {canManage ? "Admin workspace" : "Read-only owner view"}</div>
            <div className="ml-auto flex items-center gap-3">
              <label className="sr-only" htmlFor="apartment-picker">Select apartment</label>
              <select id="apartment-picker" aria-label="Select apartment" value={apartmentId} onChange={(event) => switchApartment(event.target.value)} disabled={loading || apartments.length < 2} className="h-10 max-w-48 rounded-xl border border-slate-200 bg-white px-3 text-sm font-medium text-slate-700 disabled:opacity-70">
                {apartments.map((apartment) => <option key={apartment.apartmentId} value={apartment.apartmentId}>{apartment.name}</option>)}
              </select>
              {!authEnabled && <Button variant="outline" className="h-10 px-3" onClick={() => { setApartmentError(""); setApartmentDialog(true); }}><Plus size={15} /><span className="hidden sm:inline">Add apartment</span><span className="sm:hidden">Apartment</span></Button>}
              <div className="relative hidden sm:block"><Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" /><input aria-label="Search" placeholder="Search flats..." className="h-10 w-52 rounded-xl border border-slate-200 bg-slate-50 pl-9 pr-3 text-sm outline-none focus:border-blue-400" /></div>
              <div className="grid h-9 w-9 place-items-center rounded-full bg-indigo-100 text-sm font-bold text-indigo-700">N</div>
              {authEnabled && <Button variant="outline" className="h-9 px-3" onClick={async () => { await signOut(); window.location.reload(); }}>Sign out</Button>}
            </div>
          </div>
          <div className="flex gap-2 overflow-x-auto border-t border-slate-100 px-4 py-2 lg:hidden">
            <button onClick={() => setSection("overview")} className={`whitespace-nowrap rounded-lg px-3 py-2 text-xs font-semibold ${section === "overview" ? "bg-blue-50 text-brand" : "text-slate-600"}`}>Overview</button>
            <button onClick={() => setSection("maintenance")} className={`whitespace-nowrap rounded-lg px-3 py-2 text-xs font-semibold ${section === "maintenance" ? "bg-blue-50 text-brand" : "text-slate-600"}`}>Maintenance</button>
            <button onClick={openFlats} className={`whitespace-nowrap rounded-lg px-3 py-2 text-xs font-semibold ${section === "flats" ? "bg-blue-50 text-brand" : "text-slate-600"}`}>Flats & owners</button>
            <button onClick={() => setSection("expenses")} className={`whitespace-nowrap rounded-lg px-3 py-2 text-xs font-semibold ${section === "expenses" ? "bg-blue-50 text-brand" : "text-slate-600"}`}>Expenses</button>
          </div>
        </header>

        <div className="mx-auto max-w-7xl px-4 py-7 sm:px-8 sm:py-9">
          {section === "flats" ? (
            <>
              <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
                <div><p className="text-sm font-semibold text-brand">APARTMENT DIRECTORY</p><h1 className="mt-1 text-2xl font-bold tracking-tight sm:text-3xl">Flats & owners</h1><p className="mt-2 text-sm text-muted">Manage flat numbers, owner contact details, and admin access.</p></div>
                {canManage && <Button onClick={() => openOwnerForm()}><Plus size={16} /> Add flat</Button>}
              </div>
              {error && <div role="alert" className="mt-6 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">{error}</div>}
              {notice && <div role="status" className="mt-5 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">{notice}</div>}
              <Card className="mt-6 overflow-hidden">
                <div className="flex flex-col gap-3 border-b border-slate-100 p-4 sm:flex-row sm:items-center sm:justify-between sm:px-6">
                  <div><CardTitle className="text-lg">Apartment flats</CardTitle><p className="mt-1 text-sm text-muted">{flats.length} {flats.length === 1 ? "flat" : "flats"} registered</p></div>
                  <div className="relative"><Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" /><input aria-label="Search flats and owners" placeholder="Search flats or owners" value={flatSearch} onChange={(event) => setFlatSearch(event.target.value)} className="h-10 w-full rounded-xl border border-slate-200 bg-white pl-9 pr-3 text-sm outline-none focus:border-blue-400 sm:w-64" /></div>
                </div>
                {flats.length === 0 ? <p className="p-8 text-center text-sm text-muted">No flats found. Add the first flat to get started.</p> : visibleFlats.length === 0 ? <p className="p-8 text-center text-sm text-muted">No flats match that search.</p> : (
                <div className="overflow-x-auto"><table className="w-full min-w-[760px] text-left text-sm"><thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-500"><tr><th className="px-6 py-3">Flat</th><th className="px-4 py-3">Owner</th><th className="px-4 py-3">Contact</th><th className="px-4 py-3">Access</th><th className="px-4 py-3">Status</th><th className="px-6 py-3 text-right">Action</th></tr></thead><tbody className="divide-y divide-slate-100">{visibleFlats.map((flat) => <tr key={flat.flatId} className="hover:bg-slate-50/70"><td className="px-6 py-4 font-semibold">{flat.flatNumber}</td><td className="px-4 py-4">{flat.ownerName}</td><td className="px-4 py-4 text-slate-600">{flat.email}<div className="mt-1 text-xs text-slate-500">{flat.phone}</div></td><td className="px-4 py-4"><Badge status={flat.role === "ADMIN" ? "ADMIN" : "OWNER"} /></td><td className="px-4 py-4"><Badge status={flat.status} /></td><td className="px-6 py-3 text-right">{canManage && <Button variant="outline" className="h-9 px-3" onClick={() => openOwnerForm(flat)}><Pencil size={14} /> Edit</Button>}</td></tr>)}</tbody></table></div>
                )}
              </Card>
              <p className="mt-5 text-xs text-slate-400">Changing owner details here updates the current owner profile. Existing monthly charge records keep their saved owner details.</p>
            </>
          ) : section === "expenses" ? (
            <>
              <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
                <div><p className="text-sm font-semibold text-brand">APARTMENT SPENDING</p><h1 className="mt-1 text-2xl font-bold tracking-tight sm:text-3xl">Expenses</h1><p className="mt-2 text-sm text-muted">Owner-funded expenses update this month’s flat charges. Corpus-funded expenses do not.</p></div>
                <div className="flex flex-wrap items-center gap-2"><label className="flex h-10 items-center gap-2 rounded-xl border border-slate-200 bg-white px-3 text-sm text-slate-600"><CalendarDays size={16} className="text-slate-400" /><input aria-label="Expense month" type="month" value={month} onChange={(event) => { setMonth(event.target.value); loadDashboard(event.target.value); }} className="bg-transparent outline-none" /></label><Button variant="outline" onClick={() => loadDashboard()} disabled={loading}><RefreshCw size={15} className={loading ? "animate-spin" : ""} /> Refresh</Button>{canManage && <><Button variant="outline" onClick={recalculateCharges} disabled={loading || recalculating}><RefreshCw size={15} className={recalculating ? "animate-spin" : ""} /> Recalculate charges</Button><Button onClick={openExpenseForm} disabled={loading}><Plus size={16} /> Add expense</Button></>}</div>
              </div>
              {error && <div role="alert" className="mt-6 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">{error}</div>}
              {notice && <div role="status" className="mt-5 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">{notice}</div>}
              <div className="mt-6 grid gap-4 sm:grid-cols-3"><MetricCard label="Total expenses" amount={totals.expenseAmount} note={`${dashboard?.expenses?.length || 0} entries in ${month}`} icon={WalletCards} /><MetricCard label="Owner-funded" amount={totals.ownerFundedExpenseAmount} note="Included in flat charges" icon={UsersRound} tone="blue" /><MetricCard label="Rounding difference" amount={totals.roundingVariance} note="Charges minus owner-funded expenses; may be + or −" icon={ArrowDownToLine} tone="amber" /></div>
              <Card className="mt-6 overflow-hidden"><CardHeader className="border-b border-slate-100 px-5 py-4 sm:px-6"><CardTitle className="text-lg">Expense register</CardTitle><p className="mt-1 text-sm text-muted">{month} expenses and their funding source.</p></CardHeader><CardContent className="p-0">{loading ? <p className="p-6 text-sm text-muted">Loading expenses…</p> : (dashboard?.expenses || []).length === 0 ? <p className="p-8 text-center text-sm text-muted">No expenses recorded for {month}.</p> : <div className="overflow-x-auto"><table className="w-full min-w-[650px] text-left text-sm"><thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-500"><tr><th className="px-6 py-3">Date</th><th className="px-4 py-3">Category</th><th className="px-4 py-3">Amount</th><th className="px-4 py-3">Funded by</th><th className="px-6 py-3">Notes</th></tr></thead><tbody className="divide-y divide-slate-100">{dashboard.expenses.map((expense) => <tr key={expense.expenseKey}><td className="px-6 py-4">{expense.date}</td><td className="px-4 py-4 font-medium">{expense.category}</td><td className="px-4 py-4">{money(expense.amount)}</td><td className="px-4 py-4">{expense.fundingSource === "CORPUS" ? "Corpus fund" : "Owners"}</td><td className="px-6 py-4 text-slate-600">{expense.notes || "—"}</td></tr>)}</tbody></table></div>}</CardContent></Card>
            </>
          ) : section === "maintenance" ? (
            <>
              <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
                <div><p className="text-sm font-semibold text-brand">PAYMENTS & DUES</p><h1 className="mt-1 text-2xl font-bold tracking-tight sm:text-3xl">Maintenance charges</h1><p className="mt-2 text-sm text-muted">Manage each flat’s monthly charge, payments received, and outstanding balances.</p></div>
                <div className="flex flex-wrap items-center gap-2"><label className="flex h-10 items-center gap-2 rounded-xl border border-slate-200 bg-white px-3 text-sm text-slate-600"><CalendarDays size={16} className="text-slate-400" /><input aria-label="Billing month" type="month" value={month} onChange={(event) => { setMonth(event.target.value); loadDashboard(event.target.value); }} className="bg-transparent outline-none" /></label><Button variant="outline" onClick={() => loadDashboard()} disabled={loading}><RefreshCw size={15} className={loading ? "animate-spin" : ""} /> Refresh</Button>{canManage && <Button onClick={openAddCharge} disabled={loading}><Plus size={16} /> Add charge</Button>}</div>
              </div>
              {error && <div role="alert" className="mt-6 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">{error}</div>}
              {notice && <div role="status" className="mt-5 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">{notice}</div>}
              <div className="mt-6 grid gap-4 sm:grid-cols-3"><MetricCard label="Charges" amount={totals.maintenanceCharges} note={`${totals.flatCount || 0} flats charged this month`} icon={Building2} /><MetricCard label="Received" amount={totals.amountReceived} note={`For ${month}`} icon={ArrowDownToLine} tone="green" /><MetricCard label="Outstanding" amount={totals.totalOutstanding} note={`${money(totals.due)} current · ${money(totals.pastDue)} previous`} icon={WalletCards} tone="rose" /></div>
              <Card className="mt-6 overflow-hidden"><CardHeader className="border-b border-slate-100 px-5 py-4 sm:px-6"><CardTitle className="text-lg">Flat-wise payment status</CardTitle><p className="mt-1 text-sm text-muted">Current charges for {month}; update the received amount to recalculate the due.</p></CardHeader><CardContent className="p-0">{loading ? <p className="p-6 text-sm text-muted">Loading monthly records…</p> : charges.length === 0 ? <p className="p-8 text-center text-sm text-muted">No charge records for {month}. Use Add charge to enter a flat’s charge and payment.</p> : <div className="overflow-x-auto"><table className="w-full min-w-[720px] text-left text-sm"><thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-500"><tr><th className="px-6 py-3">Flat / owner</th><th className="px-4 py-3">Charge</th><th className="px-4 py-3">Received</th><th className="px-4 py-3">Due</th><th className="px-4 py-3">Status</th><th className="px-6 py-3 text-right">Action</th></tr></thead><tbody className="divide-y divide-slate-100">{charges.map((charge) => <tr key={charge.chargeKey}><td className="px-6 py-4"><div className="font-semibold">Flat {charge.flatNumber}</div><div className="mt-0.5 text-xs text-slate-500">{charge.ownerName}</div></td><td className="px-4 py-4">{money(charge.maintenanceCharge)}</td><td className="px-4 py-4">{money(charge.amountReceived)}</td><td className="px-4 py-4 font-semibold text-rose-600">{money(charge.due)}</td><td className="px-4 py-4"><Badge status={charge.paymentStatus} /></td><td className="px-6 py-3 text-right"><Button variant="outline" className="h-9 px-3" disabled={!canManage} onClick={() => openEditCharge(charge)}><Pencil size={14} /> Update</Button></td></tr>)}</tbody></table></div>}</CardContent></Card>
              {pastDueCharges.length > 0 && <Card className="mt-6 overflow-hidden"><CardHeader className="border-b border-slate-100 px-5 py-4 sm:px-6"><CardTitle className="text-lg">Previous unpaid charges</CardTitle><p className="mt-1 text-sm text-muted">Earlier unpaid months remain visible and can be updated separately.</p></CardHeader><CardContent className="p-0"><div className="overflow-x-auto"><table className="w-full min-w-[650px] text-left text-sm"><thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-500"><tr><th className="px-6 py-3">Month</th><th className="px-4 py-3">Flat / owner</th><th className="px-4 py-3">Due</th><th className="px-4 py-3">Remarks</th><th className="px-6 py-3 text-right">Action</th></tr></thead><tbody className="divide-y divide-slate-100">{pastDueCharges.map((charge) => <tr key={charge.chargeKey}><td className="px-6 py-4">{charge.chargePeriod}</td><td className="px-4 py-4">Flat {charge.flatNumber} · {charge.ownerName}</td><td className="px-4 py-4 font-semibold text-rose-600">{money(charge.due)}</td><td className="px-4 py-4">{charge.remarks || "—"}</td><td className="px-6 py-3 text-right"><Button variant="outline" className="h-9 px-3" disabled={!canManage} onClick={() => openEditCharge(charge)}><Pencil size={14} /> Update</Button></td></tr>)}</tbody></table></div></CardContent></Card>}
            </>
          ) : <>
          <div className="flex flex-col justify-between gap-5 sm:flex-row sm:items-end">
            <div><p className="text-sm font-semibold text-brand">APARTMENT OVERVIEW</p><h1 className="mt-1 text-2xl font-bold tracking-tight sm:text-3xl">Good morning, Naresh</h1><p className="mt-2 text-sm text-muted">Here’s the maintenance and collection summary for your apartment.</p></div>
            <div className="flex flex-wrap items-center gap-2">
              <label className="flex h-10 items-center gap-2 rounded-xl border border-slate-200 bg-white px-3 text-sm text-slate-600"><CalendarDays size={16} className="text-slate-400" /><input aria-label="Billing month" type="month" value={month} onChange={(event) => { setMonth(event.target.value); loadDashboard(event.target.value); }} className="bg-transparent outline-none" /></label>
              <Button variant="outline" onClick={() => loadDashboard()} disabled={loading}><RefreshCw size={15} className={loading ? "animate-spin" : ""} /> Refresh</Button>
              <Button variant="outline" disabled title="Excel export is planned for a later phase"><ArrowDownToLine size={15} /> Export</Button>
            </div>
          </div>

          {error && <div role="alert" className="mt-6 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">{error}</div>}

          <div className="mt-7 grid gap-4 sm:grid-cols-2 xl:grid-cols-5">
            <MetricCard label="Monthly expenses" amount={totals.expenseAmount} note={`${dashboard?.expenses?.length || 0} expense entries`} icon={WalletCards} />
            <MetricCard label="Maintenance charges" amount={totals.maintenanceCharges} note={`${totals.flatCount || 0} flats charged`} icon={Building2} />
            <MetricCard label="Amount received" amount={totals.amountReceived} note="Recorded for selected month" icon={ArrowDownToLine} tone="green" />
            <MetricCard label="Past dues" amount={totals.pastDue} note={`${pastDueCharges.length} unpaid prior-month charges`} icon={WalletCards} tone="amber" />
            <MetricCard label="Total outstanding" amount={totals.totalOutstanding} note={`${money(totals.due)} current month`} icon={WalletCards} tone="rose" />
          </div>

          <Card className="mt-7 overflow-hidden">
            <CardHeader className="flex-row items-center justify-between border-b border-slate-100 px-5 py-4 sm:px-6">
              <div><CardTitle className="text-lg">Maintenance status</CardTitle><p className="mt-1 text-sm text-muted">Flat-wise charges and payments for {month}</p></div>
              {canManage && <Button onClick={openAddCharge} disabled={loading}><Plus size={16} /> Add charge</Button>}
            </CardHeader>
            <CardContent className="p-0">
              {notice && <div role="status" className="m-5 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">{notice}</div>}
              {loading && <p className="p-6 text-sm text-muted">Loading monthly records…</p>}
              {!loading && !error && charges.length === 0 && <p className="p-8 text-center text-sm text-muted">No charge records found for this month.</p>}
              {!loading && charges.length > 0 && (
                <div className="overflow-x-auto">
                  <table className="w-full min-w-[720px] text-left text-sm">
                    <thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-500"><tr><th className="px-6 py-3 font-semibold">Flat / owner</th><th className="px-4 py-3 font-semibold">Maintenance charge</th><th className="px-4 py-3 font-semibold">Received</th><th className="px-4 py-3 font-semibold">Due</th><th className="px-6 py-3 font-semibold">Status</th><th className="px-6 py-3 text-right font-semibold">Action</th></tr></thead>
                    <tbody className="divide-y divide-slate-100">{charges.map((charge) => (
                      <tr key={charge.chargeKey} className="hover:bg-slate-50/70"><td className="px-6 py-4"><div className="font-semibold text-slate-800">Flat {charge.flatNumber}</div><div className="mt-0.5 text-xs text-slate-500">{charge.ownerName}</div></td><td className="px-4 py-4 font-medium">{money(charge.maintenanceCharge)}</td><td className="px-4 py-4">{money(charge.amountReceived)}</td><td className={`px-4 py-4 font-semibold ${charge.due ? "text-rose-600" : "text-slate-400"}`}>{money(charge.due)}</td><td className="px-6 py-4"><Badge status={charge.paymentStatus} /></td><td className="px-6 py-3 text-right">{canManage && <Button variant="outline" className="h-9 px-3" disabled={!canManage} onClick={() => openEditCharge(charge)}><Pencil size={14} /><span className="hidden sm:inline">Update</span></Button>}</td></tr>
                    ))}</tbody>
                  </table>
                </div>
              )}
            </CardContent>
          </Card>

          {pastDueCharges.length > 0 && (
            <Card className="mt-6 overflow-hidden">
              <CardHeader className="border-b border-slate-100 px-5 py-4 sm:px-6">
                <CardTitle className="text-lg">Past unpaid charges</CardTitle>
                <p className="mt-1 text-sm text-muted">Earlier monthly balances are shown separately from {month}.</p>
              </CardHeader>
              <CardContent className="p-0">
                <div className="overflow-x-auto">
                  <table className="w-full min-w-[700px] text-left text-sm">
                    <thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-500"><tr><th className="px-6 py-3 font-semibold">Month</th><th className="px-4 py-3 font-semibold">Flat / owner</th><th className="px-4 py-3 font-semibold">Outstanding</th><th className="px-6 py-3 font-semibold">Remarks</th><th className="px-6 py-3 text-right font-semibold">Action</th></tr></thead>
                    <tbody className="divide-y divide-slate-100">{pastDueCharges.map((charge) => (
                      <tr key={charge.chargeKey} className="hover:bg-slate-50/70"><td className="px-6 py-4 font-medium">{charge.chargePeriod}</td><td className="px-4 py-4"><div className="font-semibold text-slate-800">Flat {charge.flatNumber}</div><div className="mt-0.5 text-xs text-slate-500">{charge.ownerName}</div></td><td className="px-4 py-4 font-semibold text-rose-600">{money(charge.due)}</td><td className="px-6 py-4 text-slate-600">{charge.remarks || "—"}</td><td className="px-6 py-3 text-right"><Button variant="outline" className="h-9 px-3" disabled={!canManage} onClick={() => openEditCharge(charge)}><Pencil size={14} /><span className="hidden sm:inline">Update</span></Button></td></tr>
                    ))}</tbody>
                  </table>
                </div>
              </CardContent>
            </Card>
          )}
          <p className="mt-5 text-center text-xs text-slate-400">{authEnabled ? (canManage ? "Administrator access" : "Read-only owner access") : "Local development mode"} · Excel export is planned for a later phase.</p>
          </>}
        </div>
      </main>

      {expenseDialog && (
        <div className="fixed inset-0 z-40 grid place-items-center overflow-y-auto bg-slate-950/40 p-4" onMouseDown={(event) => { if (event.target === event.currentTarget && !expenseSaving) setExpenseDialog(false); }}>
          <section role="dialog" aria-modal="true" aria-labelledby="expense-dialog-title" className="my-auto w-full max-w-lg rounded-2xl bg-white shadow-2xl">
            <div className="border-b border-slate-100 px-5 py-4 sm:px-6"><h2 id="expense-dialog-title" className="text-lg font-bold text-ink">Add apartment expense</h2><p className="mt-1 text-sm text-muted">Owner-funded expenses recalculate the monthly charge for each active flat.</p></div>
            <form onSubmit={saveExpense} className="space-y-4 p-5 sm:p-6">
              <label className="block text-sm font-medium text-slate-700">Expense category<input autoFocus value={expenseForm.category} onChange={(event) => setExpenseForm({ ...expenseForm, category: event.target.value })} maxLength={80} placeholder="e.g. Security, cleaning, repairs" className="mt-1.5 h-11 w-full rounded-xl border border-slate-200 px-3 outline-none focus:border-blue-400" required /></label>
              <div className="grid gap-4 sm:grid-cols-2"><label className="block text-sm font-medium text-slate-700">Date<input type="date" value={expenseForm.expenseDate} onChange={(event) => setExpenseForm({ ...expenseForm, expenseDate: event.target.value })} className="mt-1.5 h-11 w-full rounded-xl border border-slate-200 px-3 outline-none focus:border-blue-400" required /></label><label className="block text-sm font-medium text-slate-700">Amount (₹)<input type="number" min="1" step="1" inputMode="numeric" value={expenseForm.amount} onChange={(event) => setExpenseForm({ ...expenseForm, amount: event.target.value })} className="mt-1.5 h-11 w-full rounded-xl border border-slate-200 px-3 outline-none focus:border-blue-400" required /></label></div>
              <label className="block text-sm font-medium text-slate-700">Funding source<select value={expenseForm.fundingSource} onChange={(event) => setExpenseForm({ ...expenseForm, fundingSource: event.target.value })} className="mt-1.5 h-11 w-full rounded-xl border border-slate-200 bg-white px-3"><option value="OWNER_FUNDED">Recover from flat owners</option><option value="CORPUS">Corpus fund</option></select></label>
              <label className="block text-sm font-medium text-slate-700">Notes <span className="font-normal text-slate-400">(optional)</span><textarea value={expenseForm.notes} onChange={(event) => setExpenseForm({ ...expenseForm, notes: event.target.value })} maxLength={500} rows={3} className="mt-1.5 w-full resize-y rounded-xl border border-slate-200 px-3 py-2 outline-none focus:border-blue-400" /></label>
              {expenseError && <div role="alert" className="rounded-xl border border-rose-200 bg-rose-50 px-3 py-2.5 text-sm text-rose-700">{expenseError}</div>}
              <div className="flex justify-end gap-2 border-t border-slate-100 pt-4"><Button type="button" variant="outline" disabled={expenseSaving} onClick={() => setExpenseDialog(false)}>Cancel</Button><Button type="submit" disabled={expenseSaving}>{expenseSaving ? "Saving…" : "Save expense"}</Button></div>
            </form>
          </section>
        </div>
      )}

      {apartmentDialog && (
        <div className="fixed inset-0 z-40 grid place-items-center overflow-y-auto bg-slate-950/40 p-4" onMouseDown={(event) => { if (event.target === event.currentTarget && !apartmentSaving) setApartmentDialog(false); }}>
          <section role="dialog" aria-modal="true" aria-labelledby="apartment-dialog-title" className="my-auto w-full max-w-lg rounded-2xl bg-white shadow-2xl">
            <div className="border-b border-slate-100 px-5 py-4 sm:px-6"><h2 id="apartment-dialog-title" className="text-lg font-bold text-ink">Add apartment</h2><p className="mt-1 text-sm text-muted">We’ll create its first flat and set that flat’s owner as an admin.</p></div>
            <form onSubmit={saveApartment} className="space-y-4 p-5 sm:p-6">
              <label className="block text-sm font-medium text-slate-700">Apartment name<input autoFocus value={apartmentForm.name} onChange={(event) => setApartmentForm({ ...apartmentForm, name: event.target.value })} maxLength={120} className="mt-1.5 h-11 w-full rounded-xl border border-slate-200 px-3 outline-none focus:border-blue-400" required /></label>
              <label className="block text-sm font-medium text-slate-700">First flat number<input value={apartmentForm.flatNumber} onChange={(event) => setApartmentForm({ ...apartmentForm, flatNumber: event.target.value })} maxLength={30} className="mt-1.5 h-11 w-full rounded-xl border border-slate-200 px-3 outline-none focus:border-blue-400" required /></label>
              <div className="border-t border-slate-100 pt-4"><p className="mb-3 text-sm font-semibold text-slate-800">Admin owner details</p><div className="space-y-4"><label className="block text-sm font-medium text-slate-700">Owner name<input value={apartmentForm.ownerName} onChange={(event) => setApartmentForm({ ...apartmentForm, ownerName: event.target.value })} maxLength={120} className="mt-1.5 h-11 w-full rounded-xl border border-slate-200 px-3 outline-none focus:border-blue-400" required /></label><div className="grid gap-4 sm:grid-cols-2"><label className="block text-sm font-medium text-slate-700">Email<input type="email" value={apartmentForm.email} onChange={(event) => setApartmentForm({ ...apartmentForm, email: event.target.value })} maxLength={254} className="mt-1.5 h-11 w-full rounded-xl border border-slate-200 px-3 outline-none focus:border-blue-400" required /></label><label className="block text-sm font-medium text-slate-700">Phone<input type="tel" value={apartmentForm.phone} onChange={(event) => setApartmentForm({ ...apartmentForm, phone: event.target.value })} maxLength={30} className="mt-1.5 h-11 w-full rounded-xl border border-slate-200 px-3 outline-none focus:border-blue-400" required /></label></div></div></div>
              {apartmentError && <div role="alert" className="rounded-xl border border-rose-200 bg-rose-50 px-3 py-2.5 text-sm text-rose-700">{apartmentError}</div>}
              <div className="flex justify-end gap-2 border-t border-slate-100 pt-4"><Button type="button" variant="outline" disabled={apartmentSaving} onClick={() => setApartmentDialog(false)}>Cancel</Button><Button type="submit" disabled={apartmentSaving}>{apartmentSaving ? "Creating…" : "Create apartment"}</Button></div>
            </form>
          </section>
        </div>
      )}

      {ownerDialog && (
        <div className="fixed inset-0 z-30 grid place-items-center bg-slate-950/40 p-4" onMouseDown={(event) => { if (event.target === event.currentTarget) setOwnerDialog(null); }}>
          <section role="dialog" aria-modal="true" aria-labelledby="owner-dialog-title" className="w-full max-w-lg rounded-2xl bg-white shadow-2xl">
            <div className="flex items-start justify-between border-b border-slate-100 px-5 py-4 sm:px-6"><div><h2 id="owner-dialog-title" className="text-lg font-bold text-ink">{ownerDialog === "new" ? "Add flat and owner" : "Edit flat and owner"}</h2><p className="mt-1 text-sm text-muted">Manage the current flat record and access role.</p></div><Button type="button" variant="ghost" className="h-9 w-9 px-0" aria-label="Close" onClick={() => setOwnerDialog(null)}><X size={18} /></Button></div>
            <form onSubmit={saveOwner} className="space-y-4 p-5 sm:p-6">
              <label className="block text-sm font-medium text-slate-700">Flat number<input value={ownerForm.flatNumber} onChange={(event) => setOwnerForm({ ...ownerForm, flatNumber: event.target.value })} maxLength={30} className="mt-1.5 h-11 w-full rounded-xl border border-slate-200 px-3 outline-none focus:border-blue-400" required /></label>
              <label className="block text-sm font-medium text-slate-700">Owner name<input value={ownerForm.ownerName} onChange={(event) => setOwnerForm({ ...ownerForm, ownerName: event.target.value })} maxLength={120} className="mt-1.5 h-11 w-full rounded-xl border border-slate-200 px-3 outline-none focus:border-blue-400" required /></label>
              <div className="grid gap-4 sm:grid-cols-2"><label className="block text-sm font-medium text-slate-700">Email<input type="email" value={ownerForm.email} onChange={(event) => setOwnerForm({ ...ownerForm, email: event.target.value })} maxLength={254} className="mt-1.5 h-11 w-full rounded-xl border border-slate-200 px-3 outline-none focus:border-blue-400" required /></label><label className="block text-sm font-medium text-slate-700">Phone<input type="tel" value={ownerForm.phone} onChange={(event) => setOwnerForm({ ...ownerForm, phone: event.target.value })} maxLength={30} className="mt-1.5 h-11 w-full rounded-xl border border-slate-200 px-3 outline-none focus:border-blue-400" required /></label></div>
              <div className="grid gap-4 sm:grid-cols-2"><label className="block text-sm font-medium text-slate-700">Access role<select value={ownerForm.role} onChange={(event) => setOwnerForm({ ...ownerForm, role: event.target.value })} className="mt-1.5 h-11 w-full rounded-xl border border-slate-200 bg-white px-3"><option value="OWNER">Owner</option><option value="ADMIN">Admin</option></select></label>{ownerDialog !== "new" && <label className="block text-sm font-medium text-slate-700">Flat status<select value={ownerForm.status} onChange={(event) => setOwnerForm({ ...ownerForm, status: event.target.value })} className="mt-1.5 h-11 w-full rounded-xl border border-slate-200 bg-white px-3"><option value="ACTIVE">Active</option><option value="INACTIVE">Inactive</option></select></label>}</div>
              {ownerError && <div role="alert" className="rounded-xl border border-rose-200 bg-rose-50 px-3 py-2.5 text-sm text-rose-700">{ownerError}</div>}
              <div className="flex justify-end gap-2 border-t border-slate-100 pt-4"><Button type="button" variant="outline" onClick={() => setOwnerDialog(null)}>Cancel</Button><Button type="submit">Save flat</Button></div>
            </form>
          </section>
        </div>
      )}

      {dialogMode && (
        <div className="fixed inset-0 z-30 grid place-items-center bg-slate-950/40 p-4" onMouseDown={(event) => { if (event.target === event.currentTarget && !saving) setDialogMode(null); }}>
          <section role="dialog" aria-modal="true" aria-labelledby="charge-dialog-title" className="w-full max-w-lg rounded-2xl bg-white shadow-2xl">
            <div className="flex items-start justify-between border-b border-slate-100 px-5 py-4 sm:px-6">
              <div><h2 id="charge-dialog-title" className="text-lg font-bold text-ink">{dialogMode === "add" ? "Add monthly charge" : "Update charge and payment"}</h2><p className="mt-1 text-sm text-muted">Billing month: {chargeMonth}</p></div>
              <Button type="button" variant="ghost" className="h-9 w-9 px-0" aria-label="Close" onClick={() => !saving && setDialogMode(null)}><X size={18} /></Button>
            </div>
            <form onSubmit={saveCharge} className="space-y-4 p-5 sm:p-6">
              {dialogMode === "add" ? (
                <label className="block text-sm font-medium text-slate-700">Flat
                  <select value={selectedFlatId} onChange={(event) => setSelectedFlatId(event.target.value)} className="mt-1.5 h-11 w-full rounded-xl border border-slate-200 bg-white px-3 outline-none focus:border-blue-400" required>
                    {flats.length === 0 && <option value="">All active flats already have a charge</option>}
                    {flats.map((flat) => <option key={flat.flatId} value={flat.flatId}>Flat {flat.flatNumber} — {flat.ownerName}</option>)}
                  </select>
                </label>
              ) : (
                <div className="rounded-xl bg-slate-50 px-4 py-3 text-sm"><span className="font-semibold">Flat {charges.find((item) => item.flatId === selectedFlatId)?.flatNumber}</span><span className="ml-2 text-slate-500">{charges.find((item) => item.flatId === selectedFlatId)?.ownerName}</span></div>
              )}
              <label className="block text-sm font-medium text-slate-700">Total maintenance charge (₹)
                <input type="number" min="1" step="1" inputMode="numeric" value={chargeAmount} onChange={(event) => setChargeAmount(event.target.value)} className="mt-1.5 h-11 w-full rounded-xl border border-slate-200 px-3 outline-none focus:border-blue-400" required />
              </label>
              <label className="block text-sm font-medium text-slate-700">Amount received (₹)
                <input type="number" min="0" step="1" inputMode="numeric" value={amountReceived} onChange={(event) => setAmountReceived(event.target.value)} className="mt-1.5 h-11 w-full rounded-xl border border-slate-200 px-3 outline-none focus:border-blue-400" required />
              </label>
              {Number(amountReceived) > 0 && Number(amountReceived) < Number(chargeAmount) && (
                <label className="block text-sm font-medium text-slate-700">Reason for partial payment <span className="text-rose-600">*</span>
                  <textarea value={remarks} onChange={(event) => setRemarks(event.target.value)} maxLength={500} rows={3} className="mt-1.5 w-full resize-y rounded-xl border border-slate-200 px-3 py-2 outline-none focus:border-blue-400" placeholder="Enter the reason" required />
                </label>
              )}
              {formError && <div role="alert" className="rounded-xl border border-rose-200 bg-rose-50 px-3 py-2.5 text-sm text-rose-700">{formError}</div>}
              <div className="flex justify-end gap-2 border-t border-slate-100 pt-4">
                <Button type="button" variant="outline" disabled={saving} onClick={() => setDialogMode(null)}>Cancel</Button>
                <Button type="submit" disabled={saving || (dialogMode === "add" && flats.length === 0)}>{saving ? "Saving…" : "Save charge"}</Button>
              </div>
            </form>
          </section>
        </div>
      )}
    </div>
  );
}
