import tkinter as tk
from tkinter import ttk, messagebox
import json
import os
import datetime
from collections import defaultdict
import matplotlib
matplotlib.use('TkAgg')
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import glob

class FamilyBillManager:
    def __init__(self, root):
        self.root = root
        self.root.title("Gestionnaire de Factures Familiales")
        self.root.geometry("1050x750")

        # Data
        self.current_date = datetime.date.today()
        self.profiles = {}  # {name: annual_salary}
        self.bills = []     # [{name, amount, type, payer, owner}]
        
        # State
        self.editing_profile_old_name = None
        self.editing_bill_index = None

        # UI Setup
        self.setup_top_bar()
        
        self.notebook = ttk.Notebook(root)
        self.notebook.pack(expand=True, fill='both', padx=10, pady=10)

        self.setup_profiles_tab()
        self.setup_bills_tab()
        self.setup_report_tab()
        
        # Initial Load
        self.load_data()

    def setup_top_bar(self):
        frame_top = ttk.Frame(self.root)
        frame_top.pack(fill='x', padx=10, pady=10)
        
        ttk.Label(frame_top, text="Mois:").pack(side='left', padx=5)
        self.combo_month = ttk.Combobox(frame_top, values=[str(i).zfill(2) for i in range(1, 13)], width=5)
        self.combo_month.set(self.current_date.strftime('%m'))
        self.combo_month.pack(side='left', padx=5)

        ttk.Label(frame_top, text="Année:").pack(side='left', padx=5)
        self.entry_year = ttk.Entry(frame_top, width=6)
        self.entry_year.insert(0, self.current_date.strftime('%Y'))
        self.entry_year.pack(side='left', padx=5)
        
        ttk.Button(frame_top, text="Charger / Créer Mois", command=self.load_data).pack(side='left', padx=10)

    def load_data(self):
        month = self.combo_month.get()
        year = self.entry_year.get()
        
        # Reset editing states
        self.cancel_edit_profile()
        self.cancel_edit_bill()

        self.data_file = f"{year}-{month}.json"
        
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.profiles = data.get('profiles', {})
                    self.bills = data.get('bills', [])
            except Exception as e:
                messagebox.showerror("Erreur", f"Impossible de lire le fichier de données: {e}")
        else:
            self.profiles = {}
            self.bills = []
            
        # Refresh UI
        if hasattr(self, 'tree_profiles'): self.refresh_profiles_list()
        if hasattr(self, 'tree_bills'): self.refresh_bills_list()
        if hasattr(self, 'combo_payer'): self.refresh_combos()
        if hasattr(self, 'report_scroll_frame'): self._clear_frame(self.report_scroll_frame)

    def cancel_edit_profile(self):
        self.editing_profile_old_name = None
        if hasattr(self, 'entry_name'):
            self.entry_name.delete(0, tk.END)
            self.entry_salary.delete(0, tk.END)
            self.btn_save_profile.config(text="Ajouter Profil")

    def cancel_edit_bill(self):
        self.editing_bill_index = None
        if hasattr(self, 'entry_bill_name'):
            self.entry_bill_name.delete(0, tk.END)
            self.entry_bill_amount.delete(0, tk.END)
            self.combo_payer.set('')
            self.bill_type_var.set("Commune")
            self.toggle_owner_combo()
            self.btn_save_bill.config(text="Ajouter Facture")

    def save_data(self):
        data = {
            'profiles': self.profiles,
            'bills': self.bills
        }
        try:
            with open(self.data_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
        except Exception as e:
            messagebox.showerror("Erreur", f"Impossible de sauvegarder: {e}")

    def setup_profiles_tab(self):
        self.tab_profiles = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_profiles, text="Profils")

        # Input Frame
        frame_input = ttk.LabelFrame(self.tab_profiles, text="Ajouter / Modifier un Profil")
        frame_input.pack(fill='x', padx=10, pady=10)

        ttk.Label(frame_input, text="Nom:").grid(row=0, column=0, padx=5, pady=5)
        self.entry_name = ttk.Entry(frame_input)
        self.entry_name.grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(frame_input, text="Salaire Annuel Net (CHF):").grid(row=0, column=2, padx=5, pady=5)
        self.entry_salary = ttk.Entry(frame_input)
        self.entry_salary.grid(row=0, column=3, padx=5, pady=5)

        self.btn_save_profile = ttk.Button(frame_input, text="Ajouter Profil", command=self.add_profile)
        self.btn_save_profile.grid(row=0, column=4, padx=5, pady=5)
        
        ttk.Button(frame_input, text="Annuler", command=self.cancel_edit_profile).grid(row=0, column=5, padx=5, pady=5)

        # List Frame
        self.tree_profiles = ttk.Treeview(self.tab_profiles, columns=('Nom', 'Salaire Annuel', 'Salaire Mensuel'), show='headings')
        self.tree_profiles.heading('Nom', text='Nom')
        self.tree_profiles.heading('Salaire Annuel', text='Salaire Annuel (CHF)')
        self.tree_profiles.heading('Salaire Mensuel', text='Salaire Mensuel (~CHF)')
        self.tree_profiles.pack(expand=True, fill='both', padx=10, pady=10)
        
        # Buttons Frame
        frame_btns = ttk.Frame(self.tab_profiles)
        frame_btns.pack(pady=5)
        ttk.Button(frame_btns, text="Modifier Profil Sélectionné", command=self.edit_profile).pack(side='left', padx=5)
        ttk.Button(frame_btns, text="Supprimer Profil Sélectionné", command=self.delete_profile).pack(side='left', padx=5)

        # self.refresh_profiles_list() # called in load_data

    def edit_profile(self):
        selected = self.tree_profiles.selection()
        if not selected:
            return
        item = self.tree_profiles.item(selected[0])
        name = item['values'][0]
        salary = self.profiles[name]
        
        self.editing_profile_old_name = name
        self.entry_name.delete(0, tk.END)
        self.entry_name.insert(0, name)
        self.entry_salary.delete(0, tk.END)
        self.entry_salary.insert(0, str(salary))
        
        self.btn_save_profile.config(text="Mettre à jour")

    def add_profile(self):
        name = self.entry_name.get().strip()
        salary_str = self.entry_salary.get().strip()

        if not name or not salary_str:
            messagebox.showwarning("Attention", "Veuillez remplir tous les champs.")
            return

        try:
            salary = float(salary_str)
            
            # If editing and name changed, update bills referencing old name
            if self.editing_profile_old_name:
                old_name = self.editing_profile_old_name
                if old_name in self.profiles:
                    del self.profiles[old_name]
                if old_name != name:
                    for bill in self.bills:
                        if bill['payer'] == old_name:
                            bill['payer'] = name
                        if bill['owner'] == old_name:
                            bill['owner'] = name
            
            self.profiles[name] = salary
            self.save_data()
            self.refresh_profiles_list()
            self.refresh_combos()
            
            self.cancel_edit_profile()
            
        except ValueError:
            messagebox.showerror("Erreur", "Le salaire doit être un nombre valide.")

    def delete_profile(self):
        selected = self.tree_profiles.selection()
        if not selected:
            return
        item = self.tree_profiles.item(selected[0])
        name = item['values'][0]
        # Check if bills reference this profile
        bills_with_profile = [b for b in self.bills if b['payer'] == name or b['owner'] == name]
        msg = f"Supprimer le profil '{name}' ?"
        if bills_with_profile:
            msg += f"\n\nAttention : {len(bills_with_profile)} facture(s) référencent ce profil et seront aussi supprimées."
        if messagebox.askyesno("Confirmation", msg):
            del self.profiles[name]
            self.bills = [b for b in self.bills if b['payer'] != name and b['owner'] != name]
            self.save_data()
            self.refresh_profiles_list()
            self.refresh_bills_list()
            self.refresh_combos()

    def refresh_profiles_list(self):
        for item in self.tree_profiles.get_children():
            self.tree_profiles.delete(item)
        for name, salary in self.profiles.items():
            monthly = salary / 12
            self.tree_profiles.insert('', 'end', values=(name, f"{salary:.2f}", f"{monthly:.2f}"))

    def setup_bills_tab(self):
        self.tab_bills = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_bills, text="Factures")

        # Input Frame
        frame_input = ttk.LabelFrame(self.tab_bills, text="Ajouter / Modifier une Facture")
        frame_input.pack(fill='x', padx=10, pady=10)

        # Row 1
        ttk.Label(frame_input, text="Nom de la facture:").grid(row=0, column=0, padx=5, pady=5)
        self.entry_bill_name = ttk.Entry(frame_input)
        self.entry_bill_name.grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(frame_input, text="Montant (CHF):").grid(row=0, column=2, padx=5, pady=5)
        self.entry_bill_amount = ttk.Entry(frame_input)
        self.entry_bill_amount.grid(row=0, column=3, padx=5, pady=5)

        # Row 2
        ttk.Label(frame_input, text="Payé par:").grid(row=1, column=0, padx=5, pady=5)
        self.combo_payer = ttk.Combobox(frame_input, state="readonly")
        self.combo_payer.grid(row=1, column=1, padx=5, pady=5)

        ttk.Label(frame_input, text="Type:").grid(row=1, column=2, padx=5, pady=5)
        self.bill_type_var = tk.StringVar(value="Commune")
        
        frame_type = ttk.Frame(frame_input)
        frame_type.grid(row=1, column=3, padx=5, pady=5)
        rb1 = ttk.Radiobutton(frame_type, text="Commune", variable=self.bill_type_var, value="Commune", command=self.toggle_owner_combo)
        rb1.pack(side='left')
        rb2 = ttk.Radiobutton(frame_type, text="Individuelle", variable=self.bill_type_var, value="Individuelle", command=self.toggle_owner_combo)
        rb2.pack(side='left')

        # Row 3
        self.label_owner = ttk.Label(frame_input, text="Pour qui (si Indiv.):")
        self.label_owner.grid(row=2, column=0, padx=5, pady=5)
        self.combo_owner = ttk.Combobox(frame_input, state="readonly")
        self.combo_owner.grid(row=2, column=1, padx=5, pady=5)

        self.btn_save_bill = ttk.Button(frame_input, text="Ajouter Facture", command=self.add_bill)
        self.btn_save_bill.grid(row=2, column=3, padx=5, pady=5)
        
        ttk.Button(frame_input, text="Annuler", command=self.cancel_edit_bill).grid(row=2, column=4, padx=5, pady=5)

        # List Frame
        self.tree_bills = ttk.Treeview(self.tab_bills, columns=('Nom', 'Montant', 'Payé Par', 'Type', 'Concerne'), show='headings')
        self.tree_bills.heading('Nom', text='Nom')
        self.tree_bills.heading('Montant', text='Montant (CHF)')
        self.tree_bills.heading('Payé Par', text='Payé Par')
        self.tree_bills.heading('Type', text='Type')
        self.tree_bills.heading('Concerne', text='Concerne')
        self.tree_bills.pack(expand=True, fill='both', padx=10, pady=10)

        # Buttons Frame
        frame_btns = ttk.Frame(self.tab_bills)
        frame_btns.pack(pady=5)
        ttk.Button(frame_btns, text="Modifier Facture Sélectionnée", command=self.edit_bill).pack(side='left', padx=5)
        ttk.Button(frame_btns, text="Supprimer Facture Sélectionnée", command=self.delete_bill).pack(side='left', padx=5)

        self.toggle_owner_combo()
        # self.refresh_bills_list() # called in load_data

    def toggle_owner_combo(self):
        if self.bill_type_var.get() == "Individuelle":
            self.combo_owner.config(state="readonly")
        else:
            self.combo_owner.set('')
            self.combo_owner.config(state="disabled")

    def refresh_combos(self):
        names = list(self.profiles.keys())
        self.combo_payer['values'] = names
        self.combo_owner['values'] = names

    def edit_bill(self):
        selected = self.tree_bills.selection()
        if not selected:
            return
        idx = self.tree_bills.index(selected[0])
        bill = self.bills[idx]
        
        self.editing_bill_index = idx
        self.entry_bill_name.delete(0, tk.END)
        self.entry_bill_name.insert(0, bill['name'])
        
        self.entry_bill_amount.delete(0, tk.END)
        self.entry_bill_amount.insert(0, str(bill['amount']))
        
        self.combo_payer.set(bill['payer'])
        self.bill_type_var.set(bill['type'])
        self.toggle_owner_combo()
        if bill['type'] == 'Individuelle':
            self.combo_owner.set(bill['owner'])
        
        self.btn_save_bill.config(text="Mettre à jour")

    def add_bill(self):
        name = self.entry_bill_name.get().strip()
        amount_str = self.entry_bill_amount.get().strip()
        payer = self.combo_payer.get()
        b_type = self.bill_type_var.get()
        owner = self.combo_owner.get()

        if not name or not amount_str or not payer:
            messagebox.showwarning("Attention", "Veuillez remplir les champs obligatoires.")
            return

        if b_type == "Individuelle" and not owner:
            messagebox.showwarning("Attention", "Veuillez préciser pour qui est la facture individuelle.")
            return

        try:
            amount = float(amount_str)
            if amount <= 0:
                messagebox.showwarning("Attention", "Le montant doit être supérieur à 0.")
                return
            bill = {
                'name': name,
                'amount': amount,
                'payer': payer,
                'type': b_type,
                'owner': owner if b_type == "Individuelle" else "Tous"
            }
            
            if self.editing_bill_index is not None:
                self.bills[self.editing_bill_index] = bill
            else:
                self.bills.append(bill)
            
            self.save_data()
            self.refresh_bills_list()
            
            self.cancel_edit_bill()
            
        except ValueError:
            messagebox.showerror("Erreur", "Le montant doit être un nombre valide.")

    def delete_bill(self):
        selected = self.tree_bills.selection()
        if not selected:
            return
        idx = self.tree_bills.index(selected[0])
        if messagebox.askyesno("Confirmation", "Supprimer cette facture ?"):
            del self.bills[idx]
            # Reset edit state to avoid stale index
            self.cancel_edit_bill()
            self.save_data()
            self.refresh_bills_list()

    def refresh_bills_list(self):
        for item in self.tree_bills.get_children():
            self.tree_bills.delete(item)
        for bill in self.bills:
            self.tree_bills.insert('', 'end', values=(
                bill['name'], 
                f"{bill['amount']:.2f}", 
                bill['payer'], 
                bill['type'], 
                bill['owner']
            ))

    def setup_report_tab(self):
        self.tab_report = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_report, text="Bilan Mensuel")

        # Controls frame
        frame_controls = ttk.Frame(self.tab_report)
        frame_controls.pack(fill='x', padx=10, pady=5)
        
        ttk.Button(frame_controls, text="Générer / Actualiser le Bilan Mensuel", command=self.generate_report).pack(side='left', padx=5)

        # Scrollable content area
        self.report_canvas = tk.Canvas(self.tab_report)
        report_scrollbar = ttk.Scrollbar(self.tab_report, orient='vertical', command=self.report_canvas.yview)
        self.report_scroll_frame = ttk.Frame(self.report_canvas)

        self.report_scroll_frame.bind('<Configure>', lambda e: self.report_canvas.configure(scrollregion=self.report_canvas.bbox('all')))
        self.report_canvas.create_window((0, 0), window=self.report_scroll_frame, anchor='nw')
        self.report_canvas.configure(yscrollcommand=report_scrollbar.set)

        self.report_canvas.pack(side='left', fill='both', expand=True, padx=10, pady=5)
        report_scrollbar.pack(side='right', fill='y')

        # Bind mousewheel
        self.report_canvas.bind('<Enter>', lambda e: self.report_canvas.bind_all('<MouseWheel>', lambda ev: self.report_canvas.yview_scroll(int(-1*(ev.delta/120)), 'units')))
        self.report_canvas.bind('<Leave>', lambda e: self.report_canvas.unbind_all('<MouseWheel>'))

        # --- Yearly Report Tab ---
        self.tab_yearly = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_yearly, text="Bilan Annuel")

        frame_yearly_controls = ttk.Frame(self.tab_yearly)
        frame_yearly_controls.pack(fill='x', padx=10, pady=5)

        ttk.Label(frame_yearly_controls, text="Année:").pack(side='left', padx=5)
        self.yearly_year_entry = ttk.Entry(frame_yearly_controls, width=6)
        self.yearly_year_entry.insert(0, self.current_date.strftime('%Y'))
        self.yearly_year_entry.pack(side='left', padx=5)
        ttk.Button(frame_yearly_controls, text="Générer Bilan Annuel", command=self.generate_yearly_report).pack(side='left', padx=10)

        # Scrollable content for yearly
        self.yearly_canvas = tk.Canvas(self.tab_yearly)
        yearly_scrollbar = ttk.Scrollbar(self.tab_yearly, orient='vertical', command=self.yearly_canvas.yview)
        self.yearly_scroll_frame = ttk.Frame(self.yearly_canvas)

        self.yearly_scroll_frame.bind('<Configure>', lambda e: self.yearly_canvas.configure(scrollregion=self.yearly_canvas.bbox('all')))
        self.yearly_canvas.create_window((0, 0), window=self.yearly_scroll_frame, anchor='nw')
        self.yearly_canvas.configure(yscrollcommand=yearly_scrollbar.set)

        self.yearly_canvas.pack(side='left', fill='both', expand=True, padx=10, pady=5)
        yearly_scrollbar.pack(side='right', fill='y')

        self.yearly_canvas.bind('<Enter>', lambda e: self.yearly_canvas.bind_all('<MouseWheel>', lambda ev: self.yearly_canvas.yview_scroll(int(-1*(ev.delta/120)), 'units')))
        self.yearly_canvas.bind('<Leave>', lambda e: self.yearly_canvas.unbind_all('<MouseWheel>'))

    def _clear_frame(self, frame):
        """Remove all widgets from a frame."""
        for widget in frame.winfo_children():
            widget.destroy()

    def _compute_balances(self, profiles, bills):
        """Compute all balance data from profiles and bills. Returns a dict with all report data."""
        total_income = sum(profiles.values())
        if total_income == 0:
            return None

        ratios = {name: salary / total_income for name, salary in profiles.items()}

        common_total_paid = 0
        common_paid_by_person = defaultdict(float)
        indiv_paid_by_person = defaultdict(float)
        indiv_cost_for_person = defaultdict(float)

        for bill in bills:
            amt = bill['amount']
            payer = bill['payer']
            if bill['type'] == 'Individuelle':
                owner = bill['owner']
                indiv_paid_by_person[payer] += amt
                indiv_cost_for_person[owner] += amt
            else:
                common_total_paid += amt
                common_paid_by_person[payer] += amt

        target_common_share = {name: common_total_paid * ratios[name] for name in profiles}

        net_balances = {}
        debtors = []
        creditors = []
        for name in profiles:
            bal_common = common_paid_by_person[name] - target_common_share[name]
            bal_indiv = indiv_paid_by_person[name] - indiv_cost_for_person[name]
            total_net = bal_common + bal_indiv
            net_balances[name] = total_net
            if total_net < -0.01:
                debtors.append({'name': name, 'amount': -total_net})
            elif total_net > 0.01:
                creditors.append({'name': name, 'amount': total_net})

        return {
            'total_income': total_income,
            'ratios': ratios,
            'common_total': common_total_paid,
            'common_paid': dict(common_paid_by_person),
            'common_share': target_common_share,
            'indiv_paid': dict(indiv_paid_by_person),
            'indiv_cost': dict(indiv_cost_for_person),
            'net_balances': net_balances,
            'debtors': debtors,
            'creditors': creditors,
        }

    def _build_report_ui(self, parent_frame, title, profiles, data):
        """Build the visual report with charts inside the given frame."""
        COLORS = ['#4e79a7', '#f28e2b', '#e15759', '#76b7b2', '#59a14f',
                  '#edc948', '#b07aa1', '#ff9da7', '#9c755f', '#bab0ac']

        # --- Title ---
        lbl_title = tk.Label(parent_frame, text=title, font=('Segoe UI', 14, 'bold'), anchor='w')
        lbl_title.pack(fill='x', padx=10, pady=(10, 5))

        lbl_income = tk.Label(parent_frame, text=f"Revenu Foyer : {data['total_income']:,.2f} CHF", font=('Segoe UI', 11), anchor='w')
        lbl_income.pack(fill='x', padx=10)

        ttk.Separator(parent_frame, orient='horizontal').pack(fill='x', padx=10, pady=5)

        # --- Charts Row ---
        charts_frame = ttk.Frame(parent_frame)
        charts_frame.pack(fill='x', padx=10, pady=5)

        names = list(profiles.keys())
        colors = COLORS[:len(names)]

        # Pie chart: Income ratio
        fig1 = Figure(figsize=(3.5, 2.8), dpi=90, facecolor='#f0f0f0')
        ax1 = fig1.add_subplot(111)
        ax1.pie(
            [profiles[n] for n in names],
            labels=[f"{n}\n{data['ratios'][n]*100:.1f}%" for n in names],
            colors=colors, autopct='', startangle=90,
            textprops={'fontsize': 9}
        )
        ax1.set_title("Répartition Revenus", fontsize=10, fontweight='bold')
        canvas1 = FigureCanvasTkAgg(fig1, master=charts_frame)
        canvas1.draw()
        canvas1.get_tk_widget().pack(side='left', padx=5)

        # Bar chart: Common bills (share vs paid)
        if data['common_total'] > 0:
            fig2 = Figure(figsize=(3.5, 2.8), dpi=90, facecolor='#f0f0f0')
            ax2 = fig2.add_subplot(111)
            x = range(len(names))
            bar_width = 0.35
            shares = [data['common_share'][n] for n in names]
            paid = [data['common_paid'].get(n, 0) for n in names]
            bars1 = ax2.bar([i - bar_width/2 for i in x], shares, bar_width, label='À payer', color='#a0c4ff')
            bars2 = ax2.bar([i + bar_width/2 for i in x], paid, bar_width, label='Payé', color='#4e79a7')
            ax2.set_xticks(list(x))
            ax2.set_xticklabels(names, fontsize=9)
            ax2.set_ylabel('CHF', fontsize=9)
            ax2.set_title("Factures Communes", fontsize=10, fontweight='bold')
            ax2.legend(fontsize=8)
            ax2.tick_params(axis='y', labelsize=8)
            fig2.tight_layout()
            canvas2 = FigureCanvasTkAgg(fig2, master=charts_frame)
            canvas2.draw()
            canvas2.get_tk_widget().pack(side='left', padx=5)

        # Pie chart: Expense distribution by type
        total_common = data['common_total']
        total_indiv = sum(data['indiv_cost'].get(n, 0) for n in names)
        if total_common > 0 or total_indiv > 0:
            fig3 = Figure(figsize=(3.5, 2.8), dpi=90, facecolor='#f0f0f0')
            ax3 = fig3.add_subplot(111)
            type_vals = []
            type_labels = []
            type_colors = []
            if total_common > 0:
                type_vals.append(total_common)
                type_labels.append(f"Communes\n{total_common:,.0f}")
                type_colors.append('#76b7b2')
            if total_indiv > 0:
                type_vals.append(total_indiv)
                type_labels.append(f"Individuelles\n{total_indiv:,.0f}")
                type_colors.append('#f28e2b')
            ax3.pie(type_vals, labels=type_labels, colors=type_colors,
                    autopct='%1.0f%%', startangle=90, textprops={'fontsize': 9})
            ax3.set_title("Types de Dépenses", fontsize=10, fontweight='bold')
            canvas3 = FigureCanvasTkAgg(fig3, master=charts_frame)
            canvas3.draw()
            canvas3.get_tk_widget().pack(side='left', padx=5)

        ttk.Separator(parent_frame, orient='horizontal').pack(fill='x', padx=10, pady=5)

        # --- Data Table: Common Bills ---
        lbl_common = tk.Label(parent_frame, text=f"Factures Communes — Total : {data['common_total']:,.2f} CHF",
                              font=('Segoe UI', 11, 'bold'), anchor='w')
        lbl_common.pack(fill='x', padx=10, pady=(5, 2))

        tree_common = ttk.Treeview(parent_frame, columns=('Nom', 'Revenu', 'Ratio', 'À Payer', 'Payé', 'Diff'), show='headings', height=len(names))
        for col, w in [('Nom', 100), ('Revenu', 100), ('Ratio', 70), ('À Payer', 100), ('Payé', 100), ('Diff', 100)]:
            tree_common.heading(col, text=col)
            tree_common.column(col, width=w, anchor='e' if col != 'Nom' else 'w')
        for name in names:
            inc = profiles[name]
            rat = data['ratios'][name]
            share = data['common_share'][name]
            paid = data['common_paid'].get(name, 0)
            diff = paid - share
            tree_common.insert('', 'end', values=(
                name, f"{inc:,.0f}", f"{rat*100:.1f}%", f"{share:,.2f}", f"{paid:,.2f}", f"{diff:+,.2f}"
            ))
        tree_common.pack(fill='x', padx=10, pady=2)

        # --- Data Table: Individual Bills ---
        has_indiv = any(data['indiv_paid'].get(n, 0) != 0 or data['indiv_cost'].get(n, 0) != 0 for n in names)
        if has_indiv:
            lbl_indiv = tk.Label(parent_frame, text="Factures Individuelles",
                                 font=('Segoe UI', 11, 'bold'), anchor='w')
            lbl_indiv.pack(fill='x', padx=10, pady=(10, 2))

            tree_indiv = ttk.Treeview(parent_frame, columns=('Nom', 'A Payé', 'Pour Lui/Elle', 'Avance'), show='headings', height=len(names))
            for col, w in [('Nom', 100), ('A Payé', 120), ('Pour Lui/Elle', 120), ('Avance', 120)]:
                tree_indiv.heading(col, text=col)
                tree_indiv.column(col, width=w, anchor='e' if col != 'Nom' else 'w')
            for name in names:
                paid = data['indiv_paid'].get(name, 0)
                cost = data['indiv_cost'].get(name, 0)
                avance = paid - cost
                if paid != 0 or cost != 0:
                    tree_indiv.insert('', 'end', values=(
                        name, f"{paid:,.2f}", f"{cost:,.2f}", f"{avance:+,.2f}"
                    ))
            tree_indiv.pack(fill='x', padx=10, pady=2)

        ttk.Separator(parent_frame, orient='horizontal').pack(fill='x', padx=10, pady=5)

        # --- Synthesis: Who owes who ---
        lbl_synth = tk.Label(parent_frame, text="Synthèse — Qui doit à qui",
                             font=('Segoe UI', 12, 'bold'), anchor='w', fg='#333')
        lbl_synth.pack(fill='x', padx=10, pady=(5, 5))

        debtors = [d.copy() for d in data['debtors']]
        creditors = [c.copy() for c in data['creditors']]

        if not debtors and not creditors:
            lbl_eq = tk.Label(parent_frame, text="✓ Tout est parfaitement équilibré (0.00 CHF)",
                              font=('Segoe UI', 11), fg='#2d8a4e', anchor='w')
            lbl_eq.pack(fill='x', padx=20, pady=5)
        else:
            d_idx = 0
            c_idx = 0
            while d_idx < len(debtors) and c_idx < len(creditors):
                d = debtors[d_idx]
                c = creditors[c_idx]
                amount = min(d['amount'], c['amount'])

                transfer_frame = ttk.Frame(parent_frame)
                transfer_frame.pack(fill='x', padx=20, pady=3)
                tk.Label(transfer_frame, text="→", font=('Segoe UI', 14, 'bold'), fg='#e15759').pack(side='left', padx=(0, 8))
                tk.Label(transfer_frame,
                         text=f"{d['name']} doit verser {amount:,.2f} CHF à {c['name']}",
                         font=('Segoe UI', 11, 'bold'), fg='#333').pack(side='left')

                d['amount'] -= amount
                c['amount'] -= amount
                if d['amount'] < 0.01: d_idx += 1
                if c['amount'] < 0.01: c_idx += 1

        # Bottom padding
        ttk.Frame(parent_frame).pack(pady=10)

    def generate_report(self):
        self._clear_frame(self.report_scroll_frame)

        if not self.profiles:
            tk.Label(self.report_scroll_frame, text="Veuillez d'abord ajouter des profils.",
                     font=('Segoe UI', 11), fg='red').pack(padx=20, pady=20)
            return

        data = self._compute_balances(self.profiles, self.bills)
        if data is None:
            tk.Label(self.report_scroll_frame, text="Revenu total nul.",
                     font=('Segoe UI', 11), fg='red').pack(padx=20, pady=20)
            return

        title = f"Bilan Mensuel — {self.data_file.replace('.json', '')}"
        self._build_report_ui(self.report_scroll_frame, title, self.profiles, data)
        self.report_canvas.yview_moveto(0)

    def _load_month_data(self, filepath):
        """Load profiles and bills from a monthly JSON file."""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                d = json.load(f)
                return d.get('profiles', {}), d.get('bills', [])
        except Exception:
            return {}, []

    def generate_yearly_report(self):
        self._clear_frame(self.yearly_scroll_frame)

        year = self.yearly_year_entry.get().strip()
        if not year.isdigit():
            tk.Label(self.yearly_scroll_frame, text="Veuillez entrer une année valide.",
                     font=('Segoe UI', 11), fg='red').pack(padx=20, pady=20)
            return

        # Find all monthly files for this year
        pattern = f"{year}-*.json"
        files = sorted(glob.glob(pattern))

        if not files:
            tk.Label(self.yearly_scroll_frame, text=f"Aucun fichier trouvé pour l'année {year}.",
                     font=('Segoe UI', 11), fg='red').pack(padx=20, pady=20)
            return

        # Aggregate data across all months
        all_profiles = {}
        all_bills = []
        months_found = []

        for filepath in files:
            basename = os.path.basename(filepath)
            month_str = basename.replace('.json', '')
            months_found.append(month_str)

            profiles, bills = self._load_month_data(filepath)
            # Merge profiles (keep highest salary seen — most recent data)
            for name, salary in profiles.items():
                all_profiles[name] = salary
            all_bills.extend(bills)

        if not all_profiles:
            tk.Label(self.yearly_scroll_frame, text=f"Aucun profil trouvé dans les fichiers de {year}.",
                     font=('Segoe UI', 11), fg='red').pack(padx=20, pady=20)
            return

        data = self._compute_balances(all_profiles, all_bills)
        if data is None:
            tk.Label(self.yearly_scroll_frame, text="Revenu total nul.",
                     font=('Segoe UI', 11), fg='red').pack(padx=20, pady=20)
            return

        title = f"Bilan Annuel — {year} ({len(files)} mois : {', '.join(m.split('-')[1] for m in months_found)})"
        self._build_report_ui(self.yearly_scroll_frame, title, all_profiles, data)
        self.yearly_canvas.yview_moveto(0)


if __name__ == "__main__":
    root = tk.Tk()
    app = FamilyBillManager(root)
    root.mainloop()
