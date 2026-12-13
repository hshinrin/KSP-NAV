# main_app.py
import tkinter as tk
from tkinter import ttk, messagebox
import math

from ksp_math import MissaoKSP, DadosDescida, NavegacaoOrbital
from config import KSP_PLANETS, WAYPOINT_INTERVAL_METERS, format_time
from graphics_engine import TelemetryGraphics
from ui_panels import CoordinatePanel, FlightConfigPanel, DescentPanel, FuelPanel

class KspNavigatorGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("FLIGHT NAVIGATION & TELEMETRY SYSTEM - KSP")
        self.root.geometry("1400x780")
        self.root.resizable(True, True)
        self.style = ttk.Style()
        self.style.theme_use("clam")
        
        self.data_validated = False
        self.loaded_mission = None
        self.calculated_distance = 0.0
        self.current_waypoints = []
        self.highlighted_wp_index = None
        
        self.create_components()
        self.adjust_initial_layout()
        
        # Registramos trackers para os novos painéis modularizados
        self.register_change_trackers(self.descent_panel)
        self.register_change_trackers(self.fuel_panel)

    def create_components(self):
        self.main_frame = ttk.Frame(self.root, padding="10")
        self.main_frame.pack(fill=tk.BOTH, expand=True)

        self.left_column = ttk.Frame(self.main_frame, width=460)
        self.left_column.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        self.left_column.pack_propagate(False)

        self.right_column = ttk.Frame(self.main_frame)
        self.right_column.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        # --- MODULAR UI COMPONENTS ---
        self.flight_config = FlightConfigPanel(self.left_column, self.invalidate_data)
        self.flight_config.pack(fill=tk.X, pady=2)

        self.origin_panel = CoordinatePanel(self.left_column, "ORIGIN COORDINATES", self.invalidate_data)
        self.origin_panel.pack(fill=tk.X, pady=2)

        self.frame_flyby = ttk.LabelFrame(self.left_column, text=" FLYBY PARAMETERS ", padding="5")
        self.frame_flyby.pack(fill=tk.X, pady=2)
        self.check_flyby_var = tk.BooleanVar(value=False)
        self.chk_flyby = ttk.Checkbutton(self.frame_flyby, text="Enable Flyby Waypoint", variable=self.check_flyby_var, command=self.toggle_flyby_panel)
        self.chk_flyby.pack(anchor=tk.W, pady=2)
        
        self.flyby_panel = CoordinatePanel(self.frame_flyby, "FLYBY COORDINATES", self.invalidate_data)

        self.dest_panel = CoordinatePanel(self.left_column, "DESTINATION COORDINATES", self.invalidate_data)
        self.dest_panel.pack(fill=tk.X, pady=2)

        self.descent_panel = DescentPanel(self.left_column, self.invalidate_data)
        self.descent_panel.pack(fill=tk.X, pady=2)

        self.fuel_panel = FuelPanel(self.left_column, self.invalidate_data)
        self.fuel_panel.pack(fill=tk.X, pady=2)

        # --- ACTION BUTTONS ---
        frame_buttons = ttk.Frame(self.left_column, padding=2)
        frame_buttons.pack(fill=tk.X, pady=(10, 0))
        
        self.btn_validate = ttk.Button(frame_buttons, text="VALIDATE DATA", command=self.execute_validation)
        self.btn_validate.grid(row=0, column=0, sticky=tk.EW, padx=2, pady=2)
        
        self.btn_generate = ttk.Button(frame_buttons, text="GENERATE PLAN", command=self.execute_plan_generation, state=tk.DISABLED)
        self.btn_generate.grid(row=0, column=1, sticky=tk.EW, padx=2, pady=2)
        
        self.btn_reset = ttk.Button(frame_buttons, text="RESET SYSTEM", command=self.reset_system)
        self.btn_reset.grid(row=1, column=0, columnspan=2, sticky=tk.EW, padx=2, pady=2)
        
        frame_buttons.columnconfigure(0, weight=1); frame_buttons.columnconfigure(1, weight=1)

        # --- VISUAL TELEMETRY PANELS (Right Column) ---
        self.build_right_column_telemetry()
        self.show_idle_status()

    def build_right_column_telemetry(self):
        self.frame_graphics = ttk.LabelFrame(self.right_column, text=" VISUAL TELEMETRY ", padding="10")
        self.frame_graphics.pack(fill=tk.X, pady=(0, 10))
        self.frame_graphics.columnconfigure(0, weight=0); self.frame_graphics.columnconfigure(1, weight=1)

        self.canvas_map = tk.Canvas(self.frame_graphics, width=220, height=220, bg="#1a1a1a", relief=tk.SOLID, borderwidth=1)
        self.canvas_map.grid(row=0, column=0, padx=(0, 15), sticky=tk.NW)
        TelemetryGraphics.initialize_map_canvas(self.canvas_map)

        self.frame_route_bar = ttk.Frame(self.frame_graphics)
        self.frame_route_bar.grid(row=0, column=1, sticky=tk.NSEW)
        ttk.Label(self.frame_route_bar, text="VERTICAL PROFILE").pack(anchor=tk.W)
        
        self.canvas_route = tk.Canvas(self.frame_route_bar, height=135, bg="#1a1a1a", relief=tk.SOLID, borderwidth=1)
        self.canvas_route.pack(fill=tk.X, pady=5)

        self.frame_wp_actions = ttk.Frame(self.frame_route_bar)
        self.frame_wp_actions.pack(fill=tk.X)
        
        self.btn_wp_prev = ttk.Button(self.frame_wp_actions, text="Previous", command=self.action_wp_previous, state=tk.DISABLED)
        self.btn_wp_prev.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 2))
        self.btn_wp_toggle = ttk.Button(self.frame_wp_actions, text="Toggle Waypoint", command=self.action_wp_toggle, state=tk.DISABLED)
        self.btn_wp_toggle.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=2)
        self.btn_wp_next = ttk.Button(self.frame_wp_actions, text="Next", command=self.action_wp_next, state=tk.DISABLED)
        self.btn_wp_next.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(2, 0))

        self.frame_terminals = ttk.Frame(self.right_column)
        self.frame_terminals.pack(fill=tk.BOTH, expand=True)

        lbl_frame_plan = ttk.LabelFrame(self.frame_terminals, text=" FLIGHT PLAN LOG ", padding="5")
        lbl_frame_plan.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
        
        self.txt_plan = tk.Text(lbl_frame_plan, font=("Consolas", 10), bg="#141414", fg="#e0e0e0", relief=tk.SOLID)
        self.txt_plan.pack(fill=tk.BOTH, expand=True)
        self.txt_plan.tag_config("yellow", foreground="#e5c07b"); self.txt_plan.tag_config("green", foreground="#98c379")
        self.txt_plan.tag_config("red", foreground="#e06c75"); self.txt_plan.tag_config("center", justify="center"); self.txt_plan.tag_config("white", foreground="#ffffff")

        self.frame_right_terminals = ttk.Frame(self.frame_terminals, width=340)
        self.frame_right_terminals.pack(side=tk.RIGHT, fill=tk.BOTH, expand=False)
        self.frame_right_terminals.pack_propagate(False)
        self.frame_right_terminals.columnconfigure(0, weight=1)
        self.frame_right_terminals.rowconfigure(0, weight=1); self.frame_right_terminals.rowconfigure(1, weight=1)

        lbl_frame_tod = ttk.LabelFrame(self.frame_right_terminals, text=" ToD DATA TELEMETRY ", padding="5")
        lbl_frame_tod.grid(row=0, column=0, sticky=tk.NSEW, pady=(0, 2))
        self.txt_tod = tk.Text(lbl_frame_tod, font=("Consolas", 10), bg="#141414", fg="#61afef", relief=tk.SOLID, height=1)
        self.txt_tod.pack(fill=tk.BOTH, expand=True)
        self.txt_tod.tag_config("center", justify="center"); self.txt_tod.tag_config("white", foreground="#ffffff")

        lbl_frame_fuel = ttk.LabelFrame(self.frame_right_terminals, text=" FUEL DATA TELEMETRY ", padding="5")
        lbl_frame_fuel.grid(row=1, column=0, sticky=tk.NSEW, pady=(2, 0))
        
        self.fuel_content_frame = ttk.Frame(lbl_frame_fuel)
        self.fuel_content_frame.pack(fill=tk.BOTH, expand=True)
        self.canvas_fuel_bar = tk.Canvas(self.fuel_content_frame, width=35, height=1, bg="#141414", relief=tk.SOLID, borderwidth=1)
        self.canvas_fuel_bar.pack(side=tk.RIGHT, fill=tk.Y, padx=(5, 0))
        self.txt_fuel = tk.Text(self.fuel_content_frame, font=("Consolas", 10), bg="#141414", fg="#ff9800", relief=tk.SOLID, height=1)
        self.txt_fuel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.txt_fuel.tag_config("center", justify="center"); self.txt_fuel.tag_config("white", foreground="#ffffff"); self.txt_fuel.tag_config("red", foreground="#e06c75") 

    # ========================== UI & EVENT LOGIC ==========================
    def adjust_initial_layout(self):
        self.origin_panel.update_fields(); self.dest_panel.update_fields(); self.flyby_panel.update_fields()
        self.descent_panel.toggle_panel(); self.fuel_panel.toggle_panel(); self.toggle_flyby_panel()

    def invalidate_data(self, event=None):
        if self.data_validated:
            self.data_validated = False
            self.btn_generate.config(state=tk.DISABLED); self.btn_wp_prev.config(state=tk.DISABLED)
            self.btn_wp_toggle.config(state=tk.DISABLED); self.btn_wp_next.config(state=tk.DISABLED)
            self.current_waypoints = []; self.highlighted_wp_index = None

            self.txt_plan.config(state=tk.NORMAL)
            self.txt_plan.insert(tk.END, "\n\n [!] PARAMETERS CHANGED. REVALIDATE DATA BEFORE GENERATING FLIGHT PLAN.", "red")
            self.txt_plan.see(tk.END); self.txt_plan.config(state=tk.DISABLED)

    def register_change_trackers(self, panel):
        for child in panel.winfo_children():
            if isinstance(child, (ttk.Entry, tk.Entry)): child.bind("<KeyRelease>", self.invalidate_data)
            elif isinstance(child, ttk.Combobox): child.bind("<<ComboboxSelected>>", self.invalidate_data, add="+")
            elif isinstance(child, (ttk.Radiobutton, ttk.Checkbutton)): child.bind("<ButtonRelease-1>", lambda e: self.root.after(50, self.invalidate_data))
            self.register_change_trackers(child)

    def show_idle_status(self):
        for txt_widget in [self.txt_plan, self.txt_tod, self.txt_fuel]:
            txt_widget.config(state=tk.NORMAL); txt_widget.delete("1.0", tk.END)
            txt_widget.insert("1.0", "\n\n\n\n\nFlight System Idle", ("center", "white")); txt_widget.config(state=tk.DISABLED)
        if hasattr(self, 'canvas_fuel_bar'): self.canvas_fuel_bar.delete("all")

    def toggle_flyby_panel(self):
        if self.check_flyby_var.get(): self.flyby_panel.pack(fill=tk.X, pady=1)
        else: self.flyby_panel.pack_forget()
        self.invalidate_data()

    def reset_system(self):
        self.flight_config.combo_planet.set("Kerbin")
        self.flight_config.entry_vel.delete(0, tk.END); self.flight_config.entry_vel.insert(0, "150.00")
        self.flight_config.entry_radius.delete(0, tk.END)
        
        self.origin_panel.clear(); self.dest_panel.clear(); self.flyby_panel.clear()
        self.descent_panel.clear(); self.fuel_panel.clear()

        self.check_flyby_var.set(False)
        self.adjust_initial_layout()
        TelemetryGraphics.initialize_map_canvas(self.canvas_map); self.canvas_route.delete("all")
        self.data_validated = False
        
        self.btn_generate.config(state=tk.DISABLED); self.btn_wp_prev.config(state=tk.DISABLED)
        self.btn_wp_toggle.config(state=tk.DISABLED); self.btn_wp_next.config(state=tk.DISABLED)
        self.current_waypoints = []; self.highlighted_wp_index = None
        self.show_idle_status()

    def action_wp_toggle(self):
        if not self.current_waypoints: return
        self.highlighted_wp_index = 0 if self.highlighted_wp_index is None else None
        TelemetryGraphics.plot_waypoint_profile(self.canvas_route, self.current_waypoints, self.highlighted_wp_index)

    def action_wp_next(self):
        if not self.current_waypoints: return
        if self.highlighted_wp_index is None: self.highlighted_wp_index = 0
        else: self.highlighted_wp_index = (self.highlighted_wp_index + 1) % len(self.current_waypoints)
        TelemetryGraphics.plot_waypoint_profile(self.canvas_route, self.current_waypoints, self.highlighted_wp_index)

    def action_wp_previous(self):
        if not self.current_waypoints: return
        if self.highlighted_wp_index is None: self.highlighted_wp_index = len(self.current_waypoints) - 1
        else: self.highlighted_wp_index = (self.highlighted_wp_index - 1) % len(self.current_waypoints)
        TelemetryGraphics.plot_waypoint_profile(self.canvas_route, self.current_waypoints, self.highlighted_wp_index)


    # ========================== MATH & VALIDATION ==========================
    def read_float_field(self, entry, field_name, min_val=None, max_val=None):
        try:
            val = float(entry.get().strip())
            if min_val is not None and val < min_val: raise ValueError()
            if max_val is not None and val > max_val: raise ValueError()
            entry.config(background="#ffffff")
            return val
        except ValueError:
            entry.config(background="#ffcccc")
            messagebox.showerror("Syntax Error", f"Invalid value in '{field_name}'.")
            return None

    def extract_axis_from_panel(self, type_str, widgets, field_name):
        if type_str == "1":
            lim = 90.0 if "Lat" in field_name else 180.0
            val_deg = self.read_float_field(widgets['dec'], field_name, -lim, lim)
            if val_deg is None: return None, None
            return math.radians(val_deg), f"{val_deg:.5f}°"
        else:
            dire = widgets['dir'].get()
            if not dire:
                messagebox.showerror("Error", f"Select cardinal direction for {field_name}.")
                return None, None
            g = self.read_float_field(widgets['g'], f"Degrees {field_name}", 0, 180)
            m = self.read_float_field(widgets['m'], f"Minutes {field_name}", 0, 59.99)
            s = self.read_float_field(widgets['s'], f"Seconds {field_name}", 0, 59.99)
            if None in [g, m, s]: return None, None
            dec = g + (m/60.0) + (s/3600.0)
            if dire in ["S", "W"]: dec = -dec
            return math.radians(dec), f"{dire} {int(g)}° {int(m)}' {s:.1f}\""

    def execute_validation(self):
        name_p = self.flight_config.combo_planet.get()
        radius = self.read_float_field(self.flight_config.entry_radius, "Radius", min_val=1) if name_p == "Custom/Mod" else KSP_PLANETS[name_p]
        vel = self.read_float_field(self.flight_config.entry_vel, "Cruise Speed", min_val=0.01)
        if None in [radius, vel]: return

        orig_data = self.origin_panel.get_data()
        lat1, txt_lat1 = self.extract_axis_from_panel(orig_data['type_lat'], orig_data['lat_w'], "Lat Origin")
        lon1, txt_lon1 = self.extract_axis_from_panel(orig_data['type_lon'], orig_data['lon_w'], "Lon Origin")
        
        dest_data = self.dest_panel.get_data()
        lat2, txt_lat2 = self.extract_axis_from_panel(dest_data['type_lat'], dest_data['lat_w'], "Lat Destination")
        lon2, txt_lon2 = self.extract_axis_from_panel(dest_data['type_lon'], dest_data['lon_w'], "Lon Destination")

        if None in [lat1, lon1, lat2, lon2]: return

        has_fb = self.check_flyby_var.get()
        lat3, lon3, txt_lat3, txt_lon3 = 0.0, 0.0, "", ""
        if has_fb:
            fb_data = self.flyby_panel.get_data()
            lat3_val, txt_lat3 = self.extract_axis_from_panel(fb_data['type_lat'], fb_data['lat_w'], "Lat Flyby")
            lon3_val, txt_lon3 = self.extract_axis_from_panel(fb_data['type_lon'], fb_data['lon_w'], "Lon Flyby")
            if None in [lat3_val, lon3_val]: return
            lat3, lon3 = lat3_val, lon3_val

        self.loaded_mission = MissaoKSP(planeta=name_p, raio=radius, lat1=lat1, lon1=lon1, lat2=lat2, lon2=lon2, vel=vel, has_flyby=has_fb, lat_fb=lat3, lon_fb=lon3)
        self.calculated_distance = NavegacaoOrbital.calcular_distancia_total(self.loaded_mission)

        out = [
            "================ PARAMETER REVIEW ================",
            f" Target Body     : {name_p.upper()}",
            f" Cruise Velocity : {vel:.1f} m/s",
            f" Origin Parsed   : Lat {txt_lat1} | Lon {txt_lon1}"
        ]
        if has_fb: out.append(f" Flyby Parsed    : Lat {txt_lat3} | Lon {txt_lon3}")
        out.append(f" Dest. Parsed    : Lat {txt_lat2} | Lon {txt_lon2}")
        out.append("==================================================")
        
        if math.degrees(abs(lat1)) > 80.0 or math.degrees(abs(lat2)) > 80.0 or (has_fb and math.degrees(abs(lat3)) > 80.0):
            out.extend(["\n [YELLOW WARNING] EXTREME POLAR NAVIGATION DETECTED ", " Latitude exceeds 80 degrees. High risk of Gimbal Lock and ", " severe NavBall/compass decalibration. Rely on optical vectors.", "=================================================="])

        out.extend(["\n [INFO] DATA SUCCESSFULLY VALIDATED.", " Click 'GENERATE FLIGHT PLAN' to clear the flight route."])

        self.txt_plan.config(state=tk.NORMAL); self.txt_plan.delete("1.0", tk.END)
        self.txt_plan.insert(tk.END, "\n".join(out), "yellow"); self.txt_plan.config(state=tk.DISABLED)
        
        self.txt_tod.config(state=tk.NORMAL); self.txt_tod.delete("1.0", tk.END); self.txt_tod.config(state=tk.DISABLED)
        self.txt_fuel.config(state=tk.NORMAL); self.txt_fuel.delete("1.0", tk.END); self.txt_fuel.config(state=tk.DISABLED)
        
        self.data_validated = True
        self.btn_generate.config(state=tk.NORMAL)

    def execute_plan_generation(self):
        if not self.data_validated: return
        mission = self.loaded_mission
        
        num_stages = max(1, math.ceil(self.calculated_distance / WAYPOINT_INTERVAL_METERS))
        if mission.has_flyby: waypoints = NavegacaoOrbital.gerar_cronograma_waypoints(mission)
        else: waypoints = NavegacaoOrbital.gerar_cronograma_waypoints(mission, num_trechos=num_stages)
            
        self.current_waypoints = waypoints
        self.highlighted_wp_index = None

        out_plan = []
        out_plan.append("================ APPROVED FLIGHT PLAN ================")
        out_plan.append(f" Linear Distance : {self.calculated_distance/1000:.3f} km")
        out_plan.append(f" Estimated ETE   : {format_time(self.calculated_distance/mission.vel)}")
        out_plan.append("======================================================\n")
        
        accumulated_time = 0.0
        for wp in waypoints:
            accumulated_time += wp['tempo_segundos']
            wp['t_plus'] = accumulated_time
            out_plan.append(f" [LEG {wp['etapa']}]\n  » Heading : {wp['heading']}° on NavBall\n  » Duration: {format_time(wp['tempo_segundos'])}\n  » Mark    : Completed at [T+ {format_time(accumulated_time)}]\n")
            
        self.txt_plan.config(state=tk.NORMAL); self.txt_plan.delete("1.0", tk.END)
        self.txt_plan.insert(tk.END, "\n".join(out_plan), "green"); self.txt_plan.config(state=tk.DISABLED)

        # ToD Telemetry output
        out_tod = []
        if self.descent_panel.is_enabled.get():
            entries = self.descent_panel.get_entries()
            alt_d = self.read_float_field(entries['dest'], "Terrain Alt")
            alt_v = self.read_float_field(entries['via'], "Cruise Alt")
            alt_s = self.read_float_field(entries['seg'], "Safety Alt")
            rate = self.read_float_field(entries['rate'], "Vertical Rate", min_val=0.1)
            
            if None not in [alt_d, alt_v, alt_s, rate]:
                d_descida = DadosDescida(alt_destino=alt_d, alt_viagem=alt_v, alt_chegada_desejada=alt_s, taxa_descida=rate)
                tod = NavegacaoOrbital.calcular_top_of_descent(mission, d_descida, self.calculated_distance)
                
                out_tod.append("--- DESCENT PROFILE (ToD) ---")
                if tod["status"] == "IMPOSSIVEL": out_tod.append(" INFEASIBLE PROFILE:\n Descent window exceeds\n total flight availability.")
                else:
                    out_tod.append(f" Descent ETE : {format_time(tod['tempo_descida'])}\n ToD Trigger : T+ {format_time(tod['gatilho_tempo_voo'])}")
                    t_stage = (self.calculated_distance/mission.vel)/max(1, len(waypoints))
                    stage_trigger = int(tod["gatilho_tempo_voo"] // t_stage) + 1
                    t_residual = tod["gatilho_tempo_voo"] % t_stage
                    out_tod.append(f"\n COCKPIT DIRECTIVE:\n  Cut thrust at Leg {stage_trigger}\n  exactly at {format_time(t_residual)}\n  into the sector.")
        else:
            out_tod.append(" ToD OFFLINE.")

        self.txt_tod.config(state=tk.NORMAL); self.txt_tod.delete("1.0", tk.END)
        self.txt_tod.insert(tk.END, "\n".join(out_tod)); self.txt_tod.config(state=tk.DISABLED)

        # Fuel Telemetry output
        out_fuel = []
        if self.fuel_panel.is_enabled.get():
            entries = self.fuel_panel.get_entries()
            avg_cons = self.read_float_field(entries['cons'], "Avg Cons")
            max_cap = self.read_float_field(entries['cap'], "Max Cap.", min_val=0.1)
            extra_t = self.read_float_field(entries['extra'], "Extra Time") if entries['extra'] else 0.0
            
            if None not in [avg_cons, max_cap, extra_t]:
                base_time = self.calculated_distance / mission.vel
                total_time = base_time + extra_t
                estimated_fuel = total_time * avg_cons
                total_with_reserve = estimated_fuel * 1.10
                
                percent_used = total_with_reserve / max_cap
                over_capacity = percent_used > 1.0
                
                out_fuel.append("--- FUEL ESTIMATION ---")
                out_fuel.append(f" Total Flight Time: {format_time(base_time)}")
                if extra_t > 0: out_fuel.append(f" Incl. Extra Margin: {format_time(extra_t)}")
                out_fuel.append(f" Est. Fuel Needed : {estimated_fuel:.2f} u\n Reserve (10%)    : {(estimated_fuel*0.1):.2f} u\n Total Fuel       : {total_with_reserve:.2f} u\n Max Capacity     : {max_cap:.2f} u\n Total mass (5k)  : {(total_with_reserve*5):.1f} kg")
                
                if over_capacity:
                    out_fuel.append("\n [!] WARNING: INSUFFICIENT FUEL CAPACITY.")
                    self.txt_fuel.config(state=tk.NORMAL)
                    self.txt_fuel.delete("1.0", tk.END)
                    self.txt_fuel.insert(tk.END, "\n".join(out_fuel))
                    
                    idx = self.txt_fuel.search("[!]", "1.0", tk.END)
                    if idx: self.txt_fuel.tag_add("red", idx, tk.END)
                    self.txt_fuel.config(state=tk.DISABLED)
                else:
                    self.txt_fuel.config(state=tk.NORMAL); self.txt_fuel.delete("1.0", tk.END)
                    self.txt_fuel.insert(tk.END, "\n".join(out_fuel)); self.txt_fuel.config(state=tk.DISABLED)
                
                # ==== CORREÇÃO DA BARRA ====
                # Forçamos o layout do Tkinter a ser atualizado primeiro! 
                # Isso impede que o Canvas calcule seu tamanho baseado em dimensões velhas (height 1).
                self.root.update_idletasks()
                
                # Desenhamos a barra gráfica chamando o método estático
                TelemetryGraphics.draw_vertical_fuel_bar(self.canvas_fuel_bar, percent_used, over_capacity)
        else:
            out_fuel.append(" FUEL SYSTEM OFFLINE.")
            self.txt_fuel.config(state=tk.NORMAL); self.txt_fuel.delete("1.0", tk.END)
            self.txt_fuel.insert(tk.END, "\n".join(out_fuel)); self.txt_fuel.config(state=tk.DISABLED)
            self.canvas_fuel_bar.delete("all")

        # Plot Maps usando o Engine Gráfico Separado
        lat3, lon3 = (math.degrees(mission.lat_fb), math.degrees(mission.lon_fb)) if mission.has_flyby else (None, None)
        TelemetryGraphics.plot_mini_map(
            self.canvas_map, 
            math.degrees(mission.lat1), math.degrees(mission.lon1), 
            math.degrees(mission.lat2), math.degrees(mission.lon2),
            lat3, lon3
        )
        TelemetryGraphics.plot_waypoint_profile(self.canvas_route, waypoints, self.highlighted_wp_index)
        
        self.btn_wp_prev.config(state=tk.NORMAL)
        self.btn_wp_toggle.config(state=tk.NORMAL)
        self.btn_wp_next.config(state=tk.NORMAL)

if __name__ == "__main__":
    root = tk.Tk()
    app = KspNavigatorGUI(root)
    root.mainloop()