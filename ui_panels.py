# ui_panels.py
import tkinter as tk
from tkinter import ttk
from config import KSP_PLANETS
from ui_components import ToolTip

class CoordinatePanel(ttk.LabelFrame):
    """Componente reutilizável para inserir coordenadas (Dec ou DMS)."""
    def __init__(self, parent, title, change_callback, **kwargs):
        super().__init__(parent, text=f" {title} ", padding="5", **kwargs)
        self.change_callback = change_callback
        
        self.type_lat = tk.StringVar(value="1")
        self.type_lon = tk.StringVar(value="1")
        
        self.f_lat, self.cont_lat, self.lat_widgets = self._create_row("Lat:", self.type_lat, "lat")
        self.f_lon, self.cont_lon, self.lon_widgets = self._create_row("Lon:", self.type_lon, "lon")

    def _create_row(self, label_text, var_type, axis):
        f = ttk.Frame(self)
        f.pack(fill=tk.X, pady=1)
        
        ttk.Label(f, text=label_text, width=4).pack(side=tk.LEFT)
        ttk.Radiobutton(f, text="Dec", variable=var_type, value="1", command=self.update_fields).pack(side=tk.LEFT)
        ttk.Radiobutton(f, text="DMS", variable=var_type, value="2", command=self.update_fields).pack(side=tk.LEFT, padx=(0,8))
        
        cont = ttk.Frame(f)
        cont.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        # Cria e guarda os widgets internamente
        widgets = {
            'dec': tk.Entry(cont, width=12),
            'dir': ttk.Combobox(cont, values=(["N", "S"] if axis == "lat" else ["E", "W"]), width=3, state="readonly"),
            'g': tk.Entry(cont, width=4),
            'm': tk.Entry(cont, width=4),
            's': tk.Entry(cont, width=5)
        }
        
        # Bindings para o callback de invalidação
        for w in widgets.values():
            if isinstance(w, tk.Entry):
                w.bind("<KeyRelease>", lambda e: self.change_callback())
            elif isinstance(w, ttk.Combobox):
                w.bind("<<ComboboxSelected>>", lambda e: self.change_callback())
                
        return f, cont, widgets

    def update_fields(self):
        """Alterna a visualização entre Decimal e DMS."""
        for cont, var_type, w in [(self.cont_lat, self.type_lat, self.lat_widgets), 
                                  (self.cont_lon, self.type_lon, self.lon_widgets)]:
            for child in cont.winfo_children(): 
                child.pack_forget()
                
            if var_type.get() == "1":
                w['dec'].pack(side=tk.LEFT)
            else:
                w['dir'].pack(side=tk.LEFT, padx=1)
                w['g'].pack(side=tk.LEFT, padx=1)
                w['m'].pack(side=tk.LEFT, padx=1)
                w['s'].pack(side=tk.LEFT, padx=1)

    def get_data(self):
        """Retorna os widgets organizados para o main_app ler os valores."""
        return {
            'type_lat': self.type_lat.get(), 'lat_w': self.lat_widgets,
            'type_lon': self.type_lon.get(), 'lon_w': self.lon_widgets
        }
        
    def clear(self):
        """Limpa todos os campos do painel."""
        for w_dict in [self.lat_widgets, self.lon_widgets]:
            for key in ['dec', 'g', 'm', 's']:
                w_dict[key].delete(0, tk.END)

class FlightConfigPanel(ttk.LabelFrame):
    """Painel de configuração de voo e planeta."""
    def __init__(self, parent, change_callback, **kwargs):
        super().__init__(parent, text=" FLIGHT & CELESTIAL PARAMETERS ", padding="5", **kwargs)
        
        ttk.Label(self, text="Celestial Body:").grid(row=0, column=0, sticky=tk.W, padx=5, pady=2)
        self.combo_planet = ttk.Combobox(self, values=list(KSP_PLANETS.keys()), state="readonly", width=18)
        self.combo_planet.set("Kerbin")
        self.combo_planet.grid(row=0, column=1, padx=5, pady=2, sticky=tk.W)
        self.combo_planet.bind("<<ComboboxSelected>>", self.on_planet_change)
        self.combo_planet.bind("<<ComboboxSelected>>", lambda e: change_callback(), add="+")

        self.lbl_radius = ttk.Label(self, text="Radius (m):")
        self.entry_radius = tk.Entry(self, width=12)
        self.entry_radius.bind("<KeyRelease>", lambda e: change_callback())
        
        lbl_vel = ttk.Label(self, text="Cruise Speed (m/s):")
        lbl_vel.grid(row=1, column=0, sticky=tk.W, padx=5, pady=2)
        self.entry_vel = tk.Entry(self, width=12)
        self.entry_vel.insert(0, "150.0")
        self.entry_vel.grid(row=1, column=1, padx=5, pady=2, sticky=tk.W)
        self.entry_vel.bind("<KeyRelease>", lambda e: change_callback())
        ToolTip(lbl_vel, "Target horizontal speed maintained during the cruise phase.")

    def on_planet_change(self, event):
        if self.combo_planet.get() == "Custom/Mod":
            self.lbl_radius.grid(row=0, column=2, padx=5, pady=2, sticky=tk.W)
            self.entry_radius.grid(row=0, column=3, padx=5, pady=2, sticky=tk.W)
        else:
            self.lbl_radius.grid_forget()
            self.entry_radius.grid_forget()
class DescentPanel(ttk.LabelFrame):
    def __init__(self, parent, invalidate_callback):
        super().__init__(parent, text=" DESCENT ASSISTANT ", padding="5")
        self.invalidate_callback = invalidate_callback
        self.is_enabled = tk.BooleanVar(value=False)
        
        self.chk_descent = ttk.Checkbutton(self, text="Enable Top of Descent (ToD) Analysis", variable=self.is_enabled, command=self.toggle_panel)
        self.chk_descent.grid(row=0, column=0, columnspan=4, sticky=tk.W, pady=2)

        self.lbl_alt_dest = ttk.Label(self, text="Terrain Alt (m):")
        self.entry_alt_dest = tk.Entry(self, width=8)
        
        self.lbl_alt_via = ttk.Label(self, text="Cruise Alt (m):")
        self.entry_alt_via = tk.Entry(self, width=8)
        
        self.lbl_alt_seg = ttk.Label(self, text="Safety Alt (m):")
        self.entry_alt_seg = tk.Entry(self, width=8)
        
        self.lbl_rate = ttk.Label(self, text="Vertical Rate:")
        self.entry_rate = tk.Entry(self, width=8)

    def toggle_panel(self):
        if self.is_enabled.get():
            self.lbl_alt_dest.grid(row=1, column=0, sticky=tk.W, pady=2)
            self.entry_alt_dest.grid(row=1, column=1, padx=2, pady=2)
            self.lbl_alt_via.grid(row=1, column=2, sticky=tk.W, pady=2)
            self.entry_alt_via.grid(row=1, column=3, padx=2, pady=2)
            self.lbl_alt_seg.grid(row=2, column=0, sticky=tk.W, pady=2)
            self.entry_alt_seg.grid(row=2, column=1, padx=2, pady=2)
            self.lbl_rate.grid(row=2, column=2, sticky=tk.W, pady=2)
            self.entry_rate.grid(row=2, column=3, padx=2, pady=2)
        else:
            for w in [self.lbl_alt_dest, self.entry_alt_dest, self.lbl_alt_via, self.entry_alt_via, self.lbl_alt_seg, self.entry_alt_seg, self.lbl_rate, self.entry_rate]: 
                w.grid_forget()
        self.invalidate_callback()

    def get_entries(self):
        return {
            'dest': self.entry_alt_dest,
            'via': self.entry_alt_via,
            'seg': self.entry_alt_seg,
            'rate': self.entry_rate
        }

    def clear(self):
        self.entry_alt_dest.delete(0, tk.END)
        self.entry_alt_via.delete(0, tk.END)
        self.entry_alt_seg.delete(0, tk.END)
        self.entry_rate.delete(0, tk.END)
        self.is_enabled.set(False)
        self.toggle_panel()

class FuelPanel(ttk.LabelFrame):
    def __init__(self, parent, invalidate_callback):
        super().__init__(parent, text=" FUEL ANALYSIS ASSISTANT ", padding="5")
        self.invalidate_callback = invalidate_callback
        self.is_enabled = tk.BooleanVar(value=False)
        self.is_extra_time_enabled = tk.BooleanVar(value=False)
        
        self.chk_fuel = ttk.Checkbutton(self, text="Enable Fuel Estimation", variable=self.is_enabled, command=self.toggle_panel)
        self.chk_fuel.grid(row=0, column=0, columnspan=4, sticky=tk.W, pady=2)

        self.lbl_fuel_cons = ttk.Label(self, text="Avg Cons (u/s):")
        self.entry_fuel_cons = tk.Entry(self, width=8)
        self.entry_fuel_cons.insert(0, "0.02")
        
        self.lbl_capacity = ttk.Label(self, text="Max Cap. (u):")
        self.entry_capacity = tk.Entry(self, width=8)
        self.entry_capacity.insert(0, "4000.0")
        
        self.chk_extra_time = ttk.Checkbutton(self, text="Include Extra Flight Time", variable=self.is_extra_time_enabled, command=self.toggle_fields)
        self.lbl_extra_time = ttk.Label(self, text="Extra Time (s):")
        self.entry_extra_time = tk.Entry(self, width=8)
        self.entry_extra_time.insert(0, "400")

    def toggle_panel(self):
        if self.is_enabled.get():
            self.lbl_fuel_cons.grid(row=1, column=0, sticky=tk.W, pady=2)
            self.entry_fuel_cons.grid(row=1, column=1, padx=2, pady=2)
            self.lbl_capacity.grid(row=1, column=2, sticky=tk.W, pady=2)
            self.entry_capacity.grid(row=1, column=3, padx=2, pady=2)
            self.chk_extra_time.grid(row=2, column=0, columnspan=4, sticky=tk.W, pady=2)
            self.toggle_fields()
        else:
            for w in [self.lbl_fuel_cons, self.entry_fuel_cons, self.lbl_capacity, self.entry_capacity, self.chk_extra_time, self.lbl_extra_time, self.entry_extra_time]: 
                w.grid_forget()
        self.invalidate_callback()

    def toggle_fields(self):
        if self.is_enabled.get() and self.is_extra_time_enabled.get():
            self.lbl_extra_time.grid(row=3, column=0, sticky=tk.W, pady=2)
            self.entry_extra_time.grid(row=3, column=1, padx=2, pady=2)
        else:
            self.lbl_extra_time.grid_forget()
            self.entry_extra_time.grid_forget()
        self.invalidate_callback()

    def get_entries(self):
        return {
            'cons': self.entry_fuel_cons,
            'cap': self.entry_capacity,
            'extra': self.entry_extra_time if self.is_extra_time_enabled.get() else None
        }

    def clear(self):
        self.entry_fuel_cons.delete(0, tk.END)
        self.entry_fuel_cons.insert(0, "0.02")
        self.entry_capacity.delete(0, tk.END)
        self.entry_capacity.insert(0, "4000.0")
        self.entry_extra_time.delete(0, tk.END)
        self.entry_extra_time.insert(0, "400")
        
        self.is_enabled.set(False)
        self.is_extra_time_enabled.set(False)
        self.toggle_panel()