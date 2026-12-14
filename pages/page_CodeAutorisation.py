import customtkinter as ctk
from tkinter import ttk, messagebox
import psycopg2
import json
import os
from resource_utils import get_config_path, safe_file_read
from log_utils import AppLogger, resolve_connected_user_id
from pages.authorization_codes import AUTH_TYPES


class PageCodeAutorisation(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent)
        
        # Variables de contrôle
        self.selected_id = None
        
        # --- Interface Graphique ---
        self.label_titre = ctk.CTkLabel(self, text="Gestion des Codes d'Autorisation", font=("Arial", 20, "bold"))
        self.label_titre.pack(pady=20)

        # Zone de saisie
        self.frame_form = ctk.CTkFrame(self)
        self.frame_form.pack(pady=10, padx=20, fill="x")

        self.lbl_code = ctk.CTkLabel(self.frame_form, text="Code :")
        self.lbl_code.grid(row=0, column=0, padx=10, pady=10)
        
        self.entry_code = ctk.CTkEntry(self.frame_form, width=200)
        self.entry_code.grid(row=0, column=1, padx=10, pady=10)

        self.lbl_type = ctk.CTkLabel(self.frame_form, text="Type :")
        self.lbl_type.grid(row=0, column=2, padx=10, pady=10)

        self.type_values = [label for _key, label in AUTH_TYPES]
        self.type_keys = {label: key for key, label in AUTH_TYPES}
        self.combo_type = ctk.CTkComboBox(
            self.frame_form,
            values=self.type_values,
            width=220,
            state="normal",
        )
        self.combo_type.grid(row=0, column=3, padx=10, pady=10)
        self.combo_type.set(self.type_values[0])
        self.combo_type.configure(state="disabled")

        # Boutons
        self.frame_buttons = ctk.CTkFrame(self)
        self.frame_buttons.pack(pady=10)

        self.btn_enregistrer = ctk.CTkButton(
            self.frame_buttons,
            text="Enregistrer",
            command=self.enregistrer_code,
            state="disabled",
        )
        self.btn_enregistrer.grid(row=0, column=0, padx=10)

        # Treeview (Tableau)
        self.style = ttk.Style()
        self.style.theme_use("default")
        self.style.configure("Treeview", background="#FFFFFF", foreground="#000000", fieldbackground="#FFFFFF", borderwidth=0, rowheight=22, font=('Segoe UI', 8))
        self.style.configure("Treeview.Heading", background="#E8E8E8", foreground="#000000", font=('Segoe UI', 8, 'bold'))
        self.style.map("Treeview", background=[('selected', '#1f538d')])

        self.tree = ttk.Treeview(
            self,
            columns=("ID", "Type", "Code", "Username"),
            show="headings",
        )
        self.tree.heading("ID", text="ID")
        self.tree.heading("Type", text="Type")
        self.tree.heading("Code", text="Code")
        self.tree.heading("Username", text="Utilisateur")

        self.tree.column("ID", width=50)
        self.tree.column("Type", width=190)
        self.tree.column("Code", width=150)
        self.tree.column("Username", width=150)
        
        self.tree.pack(pady=20, padx=20, fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", self.selectionner_item)

        self.session_data = getattr(parent, "session_data", None) or {}
        self._logger = AppLogger(session_data=self.session_data)

        # Charger les données au démarrage
        self.afficher_donnees()

    def connect_db(self):
        try:
            if not os.path.exists(get_config_path('config.json')):
                messagebox.showerror("Erreur de configuration", "Le fichier config.json est manquant.")
                return None
            with open(get_config_path('config.json')) as f:
                config = json.load(f)
                db_config = config['database']
            from pages.db_helper import connect_page_db
            return connect_page_db()
        except Exception as err:
            messagebox.showerror("Erreur", f"Erreur : {err}")
            return None

    def afficher_donnees(self):
        # On vide le treeview
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        conn = self.connect_db()
        if conn:
            try:
                cur = conn.cursor()
                iduser = resolve_connected_user_id(
                    master=self,
                    session_data=self.session_data,
                )
                cur.execute(
                    """
                    INSERT INTO tb_codeautorisation (
                        code, iduser, deleted, username, type_autorisation
                    )
                    SELECT '0000', u.iduser, 0, u.username, types.type_autorisation
                    FROM (
                        VALUES ('AVOIR'), ('CREDIT'), ('REMISE'), ('ANNULATION_FACTURE')
                    ) AS types(type_autorisation)
                    CROSS JOIN LATERAL (
                        SELECT iduser, username
                        FROM tb_users
                        ORDER BY iduser
                        LIMIT 1
                    ) AS u
                    ON CONFLICT (type_autorisation) WHERE deleted = 0 DO NOTHING
                    """
                )
                conn.commit()

                # Jointure pour récupérer le username de tb_users
                query = """
                    SELECT ca.id, ca.type_autorisation, ca.code, u.username
                    FROM tb_codeautorisation ca
                    JOIN tb_users u ON ca.iduser = u.iduser
                    WHERE ca.deleted = 0
                    ORDER BY ca.id DESC
                """
                cur.execute(query)
                labels = dict((key, label) for key, label in AUTH_TYPES)
                for row in cur.fetchall():
                    values = (row[0], labels.get(row[1], row[1]), row[2], row[3])
                    self.tree.insert("", "end", values=values)
                conn.close()
            except Exception as e:
                print(f"Erreur d'affichage : {e}")

    def enregistrer_code(self):
        if not self.selected_id:
            messagebox.showwarning("Sélection", "Veuillez sélectionner un type dans la liste.")
            return

        code = self.entry_code.get().strip()
        type_label = self.combo_type.get()
        type_key = self.type_keys.get(type_label)
        if not code:
            messagebox.showwarning("Champs vide", "Veuillez saisir un code.")
            return
        if not type_key:
            messagebox.showwarning("Type requis", "Veuillez sélectionner un type d'autorisation.")
            return

        conn = self.connect_db()
        if conn:
            try:
                cur = conn.cursor()
                iduser = resolve_connected_user_id(
                    master=self,
                    session_data=self.session_data,
                )
                cur.execute(
                    """
                    INSERT INTO tb_codeautorisation (
                        code, iduser, deleted, username, type_autorisation
                    )
                    SELECT %s, u.iduser, 0, u.username, %s
                    FROM tb_users u
                    WHERE u.iduser = %s
                    ON CONFLICT (type_autorisation) WHERE deleted = 0
                    DO UPDATE SET code = EXCLUDED.code, iduser = EXCLUDED.iduser,
                                  username = EXCLUDED.username, deleted = 0
                    """,
                    (code, type_key, iduser),
                )
                conn.commit()
                conn.close()
                messagebox.showinfo("Succès", "Code enregistré avec succès !")
                try:
                    self._logger.log(
                        action="Création code autorisation admin",
                        element=str(code),
                        details="Code d'autorisation admin enregistré",
                        value=str(code),
                    )
                except Exception:
                    pass
                self.entry_code.delete(0, 'end')
                self.combo_type.set(self.type_values[0])
                self.selected_id = None
                self.btn_enregistrer.configure(state="disabled")
                self.afficher_donnees()
            except Exception as e:
                messagebox.showerror("Erreur", f"Échec de l'enregistrement : {e}")

    def selectionner_item(self, event):
        selected = self.tree.focus()
        if selected:
            values = self.tree.item(selected, 'values')
            self.selected_id = values[0]
            self.combo_type.configure(state="normal")
            self.combo_type.set(values[1])
            self.combo_type.configure(state="disabled")
            self.entry_code.delete(0, 'end')
            self.entry_code.insert(0, values[2])
            self.btn_enregistrer.configure(state="normal")

if __name__ == "__main__":
    app = ctk.CTk()
    app.title("Test Page Code Autorisation")
    app.geometry("400x300")
    
    # Instance de votre page
    page = PageCodeAutorisation(app)
    page.pack(fill="both", expand=True)
    
    app.mainloop()
