// Expense logging: add, edit and delete expenses, one month at a time.
// Amounts are typed in rupees and sent to the API as whole paise.
// The list is set as a ledger, and each category carries its banknote colour.

import { FormEvent, useCallback, useEffect, useState } from "react";
import { api, ApiError, Expense } from "../api";
import { categoryColour } from "../categories";
import Icon from "../components/Icon";
import { formatINR, monthLabel, rupeesToPaise, shortDate, todayISO } from "../format";
import { useTitle } from "../hooks";
import { useToast } from "../toast";

const emptyForm = () => ({ amount: "", category: "Food", spentOn: todayISO(), note: "" });

/** "2026-11" moved by +1 or -1 month. */
function shiftMonth(month: string, by: number): string {
  const [year, monthNumber] = month.split("-").map(Number);
  const moved = new Date(year, monthNumber - 1 + by, 1);
  return `${moved.getFullYear()}-${String(moved.getMonth() + 1).padStart(2, "0")}`;
}

export default function Expenses() {
  useTitle("Expenses");
  const toast = useToast();
  const thisMonth = todayISO().slice(0, 7);
  const [month, setMonth] = useState(thisMonth); // "YYYY-MM"
  const [categories, setCategories] = useState<string[]>([]);
  const [expenses, setExpenses] = useState<Expense[] | null>(null);
  const [filter, setFilter] = useState<string | null>(null); // a category, or null for all
  const [form, setForm] = useState(emptyForm);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [confirmingId, setConfirmingId] = useState<number | null>(null); // row asking "Delete?"
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  const load = useCallback(() => {
    api.expenses(month).then(setExpenses).catch(() => setError("Your expenses could not be loaded. Reload the page to try again."));
  }, [month]);

  useEffect(load, [load]);
  useEffect(() => {
    api.categories().then(setCategories).catch(() => undefined);
  }, []);

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    const amountPaise = rupeesToPaise(form.amount);
    if (amountPaise === null) {
      setError("Enter the amount in rupees, for example 120 or 49.50.");
      return;
    }
    setError("");
    setSaving(true);
    const payload = { amount_paise: amountPaise, category: form.category, spent_on: form.spentOn, note: form.note };
    try {
      if (editingId === null) await api.addExpense(payload);
      else await api.editExpense(editingId, payload);
      toast(editingId === null ? "Expense added" : "Changes saved");
      setForm(emptyForm());
      setEditingId(null);
      setFilter(null);
      // Show the month the expense belongs to, so the student sees it appear.
      if (form.spentOn.slice(0, 7) === month) load();
      else setMonth(form.spentOn.slice(0, 7));
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : "The expense could not be saved. Try again.");
    } finally {
      setSaving(false);
    }
  };

  const startEdit = (expense: Expense) => {
    setEditingId(expense.id);
    setForm({
      amount: String(expense.amount_paise / 100),
      category: expense.category,
      spentOn: expense.spent_on,
      note: expense.note,
    });
    setError("");
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const cancelEdit = () => {
    setEditingId(null);
    setForm(emptyForm());
    setError("");
  };

  const remove = async (expense: Expense) => {
    setConfirmingId(null);
    try {
      await api.deleteExpense(expense.id);
      toast("Expense deleted");
      if (editingId === expense.id) cancelEdit();
      load();
    } catch {
      setError("The expense could not be deleted. Try again.");
    }
  };

  const all = expenses ?? [];
  const shown = filter ? all.filter((expense) => expense.category === filter) : all;
  const total = shown.reduce((sum, expense) => sum + expense.amount_paise, 0);
  const hasSample = all.some((expense) => expense.is_sample);
  const usedCategories = categories.filter((category) => all.some((expense) => expense.category === category));

  return (
    <div className="page">
      <div>
        <h1>Expenses</h1>
        <p className="lead">Log what you spend. The dashboard turns it into a chart and a few plain notes.</p>
      </div>

      <form className="panel" onSubmit={handleSubmit} data-testid="expense-form">
        <h2 style={{ marginBottom: 14 }}>{editingId === null ? "Add an expense" : "Edit expense"}</h2>
        <div className="form-grid">
          <label className="field">
            <span>Amount (₹)</span>
            <input
              type="text"
              inputMode="decimal"
              placeholder="120"
              value={form.amount}
              onChange={(e) => setForm({ ...form, amount: e.target.value })}
              required
            />
          </label>
          <label className="field">
            <span>Date</span>
            <input type="date" value={form.spentOn} max={todayISO()} onChange={(e) => setForm({ ...form, spentOn: e.target.value })} required />
          </label>
          <label className="field">
            <span>Category</span>
            <select value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })}>
              {(categories.length > 0 ? categories : [form.category]).map((category) => (
                <option key={category}>{category}</option>
              ))}
            </select>
          </label>
          <label className="field field-wide">
            <span>Note (optional)</span>
            <input
              type="text"
              placeholder="Canteen lunch"
              maxLength={200}
              value={form.note}
              onChange={(e) => setForm({ ...form, note: e.target.value })}
            />
          </label>
        </div>
        {error && <p className="form-error" role="alert">{error}</p>}
        <div className="button-row" style={{ marginTop: 2 }}>
          <button type="submit" className="btn btn-primary" disabled={saving}>
            {editingId === null ? "Add expense" : "Save changes"}
          </button>
          {editingId !== null && (
            <button type="button" className="btn btn-secondary" onClick={cancelEdit}>
              Cancel
            </button>
          )}
        </div>
      </form>

      <section>
        <div className="month-bar">
          <div className="month-switch">
            <button type="button" className="btn btn-quiet btn-icon" aria-label="Previous month" onClick={() => { setMonth(shiftMonth(month, -1)); setFilter(null); }}>
              <Icon name="left" />
            </button>
            <h2>{monthLabel(month)}</h2>
            <button
              type="button"
              className="btn btn-quiet btn-icon"
              aria-label="Next month"
              disabled={month >= thisMonth}
              onClick={() => { setMonth(shiftMonth(month, 1)); setFilter(null); }}
            >
              <Icon name="right" />
            </button>
          </div>
          <div className="month-total" data-testid="expense-total">
            <span className="figure">{formatINR(total)}</span>
            <span className="muted">
              {shown.length} {shown.length === 1 ? "expense" : "expenses"}
              {filter ? ` in ${filter}` : ""}
            </span>
          </div>
        </div>

        {usedCategories.length > 1 && (
          <div className="chips" role="group" aria-label="Show one category" style={{ margin: "16px 0 4px" }}>
            <button type="button" className={`chip ${filter === null ? "is-active" : ""}`} aria-pressed={filter === null} onClick={() => setFilter(null)}>
              All
            </button>
            {usedCategories.map((category) => (
              <button
                key={category}
                type="button"
                className={`chip ${filter === category ? "is-active" : ""}`}
                aria-pressed={filter === category}
                onClick={() => setFilter(filter === category ? null : category)}
              >
                <span className="chip-dot" style={{ background: categoryColour(category) }} />
                {category}
              </button>
            ))}
          </div>
        )}

        {hasSample && (
          <p className="notice" style={{ marginTop: 14 }}>
            Rows marked <span className="tag tag-sample">Sample data (illustrative)</span> were created by the demo seed
            script. They are not real spending.
          </p>
        )}

        <div style={{ marginTop: 16 }}>
          {expenses === null ? (
            <p className="muted">Loading…</p>
          ) : shown.length === 0 ? (
            <div className="empty">
              <strong>No expenses in {monthLabel(month)}</strong>
              Add one with the form above. It takes a few seconds.
            </div>
          ) : (
            <ul className="ledger expense-list">
              {shown.map((expense) => (
                <li key={expense.id} className={editingId === expense.id ? "is-editing" : ""}>
                  <span className="ledger-date">{shortDate(expense.spent_on)}</span>
                  <span className="ledger-main">
                    <span className="ledger-category">
                      <span className="chip-dot" style={{ background: categoryColour(expense.category) }} />
                      {expense.category}
                    </span>
                    <span className="muted">{expense.note}</span>
                    {expense.is_sample && <span className="tag tag-sample">Sample data (illustrative)</span>}
                  </span>
                  <span className="ledger-amount figure">{formatINR(expense.amount_paise)}</span>
                  {confirmingId === expense.id ? (
                    // Deleting cannot be undone, so ask once, right in the row.
                    <span className="ledger-actions">
                      <span className="muted">Delete?</span>
                      <button type="button" className="btn btn-quiet btn-danger" onClick={() => void remove(expense)}>
                        Yes, delete
                      </button>
                      <button type="button" className="btn btn-quiet" onClick={() => setConfirmingId(null)}>
                        Cancel
                      </button>
                    </span>
                  ) : (
                    <span className="ledger-actions">
                      <button type="button" className="btn btn-quiet" onClick={() => startEdit(expense)} aria-label={`Edit ${expense.category} ${formatINR(expense.amount_paise)}`}>
                        Edit
                      </button>
                      <button type="button" className="btn btn-quiet btn-danger" onClick={() => setConfirmingId(expense.id)} aria-label={`Delete ${expense.category} ${formatINR(expense.amount_paise)}`}>
                        Delete
                      </button>
                    </span>
                  )}
                </li>
              ))}
            </ul>
          )}
        </div>
      </section>
    </div>
  );
}
