# BillManager - Copilot Instructions

## Project Overview
Single-file Tkinter application for family expense management with income-proportional bill splitting. Data persists in monthly JSON files (e.g., `2026-02.json`). All UI text and messages are in **French**.

## Architecture

### Single-Class Design
- `FamilyBillManager` class contains entire application logic
- Three-tab interface: Profils (profiles), Factures (bills), Bilan (report)
- Data model:
  ```python
  self.profiles = {}  # {name: annual_salary}
  self.bills = []     # [{name, amount, type, payer, owner}]
  ```

### Data Persistence
- **File naming:** `{year}-{month}.json` (e.g., `2026-02.json`)
- **Loading:** `load_data()` reads/creates monthly files on demand
- **Saving:** `save_data()` writes after every add/edit/delete operation
- Files are created lazily - only when first bill/profile is added

### Financial Model
Two bill types with distinct calculation logic:

1. **"Commune" (shared bills):**
   - Split by income ratio: `ratio = person_salary / total_household_income`
   - Each person's share: `common_total * ratio`
   
2. **"Individuelle" (individual bills):**
   - One person pays, another person benefits
   - Creates cross-debt when payer ≠ beneficiary

**Balance calculation:**
```python
net = (common_paid - common_share) + (indiv_paid - indiv_cost)
# net > 0: person is owed money
# net < 0: person owes money
```

## Key Patterns

### Edit-in-Place Pattern
- State tracking: `editing_profile_old_name`, `editing_bill_index`
- Button text changes: "Ajouter" → "Mettre à jour"
- Cancel operations reset state and clear form
- Used in both profiles and bills tabs

### UI Refresh Pattern
Separate refresh methods maintain UI state:
- `refresh_profiles_list()` - rebuilds profile TreeView
- `refresh_bills_list()` - rebuilds bills TreeView
- `refresh_combos()` - updates payer/owner dropdowns
- Call after every data mutation

### Dynamic UI Controls
`toggle_owner_combo()` enables/disables "Pour qui" dropdown based on bill type:
- "Commune" → disabled
- "Individuelle" → enabled (required)

## Development Workflow

### Running the Application
```bash
python main.py
```
No dependencies beyond Python stdlib (tkinter, json, os, datetime, collections).

### Documentation Standards
**Minimalistic approach:** Maintain only `README.md` - do not create additional documentation files. All user-facing instructions stay in README.md (French). Code should be self-documenting with clear variable names and concise comments only when business logic is complex.

### Common Operations

**Adding features:**
- Tab-based: add new tab with `setup_{name}_tab()` method
- Always pair data changes with `save_data()` and relevant `refresh_*()` calls

**Modifying calculations:**
- Report generation logic in `generate_report()` method
- Uses `defaultdict(float)` for accumulating balances
- Debt matching algorithm simplifies cross-payments

**UI changes:**
- All labels/messages must be in French
- Use CHF for currency
- Follow existing ttk widgets: `LabelFrame`, `Treeview`, `Combobox`

## Common Pitfalls

1. **Forgetting to refresh:** Always call `refresh_*()` after modifying `self.profiles` or `self.bills`
2. **Edit state leaks:** Reset edit state when switching months (`load_data()` calls `cancel_edit_*()`)
3. **Owner validation:** Individual bills require an owner - validate in `add_bill()`
4. **Float formatting:** Use `:.2f` for all currency displays
5. **Treeview indexing:** Use `tree.index(selected[0])` to get list index from selection

## File Structure
```
main.py              # Entire application (512 lines)
{YYYY-MM}.json       # Monthly data files (auto-created)
README.md            # User documentation (French)
```

## Testing
No automated tests. Manual testing workflow:
1. Create profiles with different salaries
2. Add both "Commune" and "Individuelle" bills
3. Switch months to verify data isolation
4. Generate report to verify calculations
5. Test edit/delete operations maintain data integrity
