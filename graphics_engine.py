# graphics_engine.py
import math
from config import format_time

class TelemetryGraphics:
    """Motor de renderização estático para os mapas e gráficos de telemetria."""
    
    @staticmethod
    def project_orthographic(lat_deg, lon_deg, lat0_deg, lon0_deg, R, cx, cy):
        """Projeta coordenadas esféricas para um plano 2D ortográfico simulando 3D."""
        lat = math.radians(lat_deg)
        lon = math.radians(lon_deg)
        lat0 = math.radians(lat0_deg)
        lon0 = math.radians(lon0_deg)
        
        # Verifica se o ponto está na "frente" do globo (visível) ou atrás
        cos_c = math.sin(lat0) * math.sin(lat) + math.cos(lat0) * math.cos(lat) * math.cos(lon - lon0)
        is_visible = cos_c >= 0
        
        # Calcula X e Y projetados
        x = R * math.cos(lat) * math.sin(lon - lon0)
        y = R * (math.cos(lat0) * math.sin(lat) - math.sin(lat0) * math.cos(lat) * math.cos(lon - lon0))
        
        return cx + x, cy - y, is_visible

    @staticmethod
    def draw_globe_grid(canvas, R, cx, cy, lat0, lon0):
        """Desenha a estrutura de wireframe do globo rotacionado."""
        canvas.delete("all")
        
        # Oceano / Fundo Escuro do Planeta
        canvas.create_oval(cx-R, cy-R, cx+R, cy+R, fill="#0d1821", outline="#34495e", width=2)
        
        # Meridianos e Paralelos (Graticules) para dar volume 3D
        for lat_line in range(-75, 90, 15):
            pts = []
            for l in range(-180, 185, 10):
                px, py, vis = TelemetryGraphics.project_orthographic(lat_line, l, lat0, lon0, R, cx, cy)
                if vis: pts.extend([px, py])
                else:
                    if len(pts) >= 4: canvas.create_line(pts, fill="#1a2b3c", smooth=True)
                    pts = []
            if len(pts) >= 4: canvas.create_line(pts, fill="#1a2b3c", smooth=True)
                
        for lon_line in range(-180, 180, 15):
            pts = []
            for l in range(-90, 95, 10):
                px, py, vis = TelemetryGraphics.project_orthographic(l, lon_line, lat0, lon0, R, cx, cy)
                if vis: pts.extend([px, py])
                else:
                    if len(pts) >= 4: canvas.create_line(pts, fill="#1a2b3c", smooth=True)
                    pts = []
            if len(pts) >= 4: canvas.create_line(pts, fill="#1a2b3c", smooth=True)

    @staticmethod
    def draw_spherical_line(canvas, lat_A, lon_A, lat_B, lon_B, lat0, lon0, R, cx, cy, color):
        """Desenha a rota curvada seguindo a superfície do globo."""
        pts = []
        segments = 30 # Resolução da curva
        
        # Correção para trajetos que cruzam a linha de data (antimeridiano)
        dlon = lon_B - lon_A
        if dlon > 180: dlon -= 360
        elif dlon < -180: dlon += 360
        
        for i in range(segments + 1):
            f = i / segments
            lat_i = lat_A + (lat_B - lat_A) * f
            lon_i = lon_A + dlon * f
            
            px, py, vis = TelemetryGraphics.project_orthographic(lat_i, lon_i, lat0, lon0, R, cx, cy)
            if vis:
                pts.extend([px, py])
            else:
                if len(pts) >= 4:
                    canvas.create_line(pts, fill=color, width=2, smooth=True)
                pts = []
        if len(pts) >= 4:
            canvas.create_line(pts, fill=color, width=2, smooth=True)

    @staticmethod
    def initialize_map_canvas(canvas):
        """Globo padrão em estado ocioso."""
        TelemetryGraphics.draw_globe_grid(canvas, R=95, cx=110, cy=110, lat0=0, lon0=0)
        canvas.create_text(110, 10, text="N", fill="#555", font=("Arial", 8, "bold"))
        canvas.create_text(110, 210, text="S", fill="#555", font=("Arial", 8, "bold"))

    @staticmethod
    def plot_mini_map(canvas, lat1, lon1, lat2, lon2, lat3=None, lon3=None):
        """Desenha a rota, automaticamente rotacionando o globo para focar na viagem."""
        R, cx, cy = 95, 110, 110
        
        # Calcula o "Centro do Globo" para a câmera focar na sua rota
        if lat3 is not None and lon3 is not None:
            lat0 = (lat1 + lat2 + lat3) / 3.0
            lon0 = (lon1 + lon2 + lon3) / 3.0
        else:
            lat0 = (lat1 + lat2) / 2.0
            lon0 = (lon1 + lon2) / 2.0

        # Desenha a grade com a câmera rotacionada
        TelemetryGraphics.draw_globe_grid(canvas, R, cx, cy, lat0, lon0)
        
        # Desenha as rotas curvadas
        if lat3 is not None and lon3 is not None:
            TelemetryGraphics.draw_spherical_line(canvas, lat1, lon1, lat3, lon3, lat0, lon0, R, cx, cy, "#98c379")
            TelemetryGraphics.draw_spherical_line(canvas, lat3, lon3, lat2, lon2, lat0, lon0, R, cx, cy, "#4facfe")
        else:
            TelemetryGraphics.draw_spherical_line(canvas, lat1, lon1, lat2, lon2, lat0, lon0, R, cx, cy, "#98c379")
            
        # Função interna para desenhar pontos (nós) visíveis
        def plot_point(lat, lon, color):
            px, py, vis = TelemetryGraphics.project_orthographic(lat, lon, lat0, lon0, R, cx, cy)
            if vis:
                canvas.create_oval(px-4, py-4, px+4, py+4, fill=color, outline="#111")
        
        plot_point(lat1, lon1, "#61afef") # Origem
        plot_point(lat2, lon2, "#e06c75") # Destino
        if lat3 is not None and lon3 is not None:
            plot_point(lat3, lon3, "#e5c07b") # Flyby
            
        canvas.create_text(110, 10, text="N", fill="#555", font=("Arial", 8, "bold"))
        canvas.create_text(110, 210, text="S", fill="#555", font=("Arial", 8, "bold"))

    @staticmethod
    def plot_waypoint_profile(canvas, waypoints, highlighted_wp_index):
        """O gráfico de rota horizontal se mantém idêntico, intocado."""
        canvas.delete("all")
        canvas.update_idletasks()
        width = canvas.winfo_width()
        if width <= 1: width = 600
        
        margin = 40; span = max(300, width - (margin*2)); y = 55 
        
        canvas.create_line(margin, y, margin + span, y, fill="#444444", width=4)
        canvas.create_text(margin, y-15, text="ORIGIN", fill="#61afef", font=("Consolas", 8))
        canvas.create_text(margin, y+15, text="T+ 0s", fill="#61afef", font=("Consolas", 7))
        
        for i, wp in enumerate(waypoints):
            cx = margin + ((i+1)/len(waypoints)) * span
            
            is_high = (highlighted_wp_index == i)
            color_node = "#e5c07b" if is_high else "#98c379"
            color_text = "#e5c07b" if is_high else "#e0e0e0"
            font_weight = "bold" if is_high else "normal"
            
            canvas.create_line(cx, y-8, cx, y+8, fill=color_node, width=3 if is_high else 2)
            canvas.create_text(cx, y-20, text=f"WP {wp['etapa']}", fill=color_node, font=("Consolas", 8, font_weight))
            canvas.create_text(cx, y+15, text=f"{wp['heading']}°", fill=color_text, font=("Consolas", 8, font_weight))
            canvas.create_text(cx, y+30, text=f"T+ {format_time(wp['t_plus'])}", fill="#e5c07b", font=("Consolas", 7, font_weight))
    @staticmethod
    def draw_vertical_fuel_bar(canvas, percentage, over_capacity=False):
        """Desenha a barra vertical de combustível segmentada."""
        canvas.delete("all")
        canvas.update_idletasks()
        
        w = canvas.winfo_width()
        h = canvas.winfo_height()
        if w <= 1: w = 35
        if h <= 1: h = 100
        
        margin = 4
        # Altera para vermelho caso o combustível necessário exceda a capacidade do tanque
        outline_color = "#e06c75" if over_capacity else "#ff9800" 
        canvas.create_rectangle(margin, margin, w-margin, h-margin, outline=outline_color, width=2)
        
        # O limite da barra é mantido entre 0.0 e 1.0
        percentage = max(0.0, min(1.0, percentage))
        fill_height = (h - 2 * margin) * percentage
        
        y_bottom = h - margin - 2
        y_top = h - margin - fill_height
        
        segment_h = 3
        gap = 2
        current_y = y_bottom - segment_h
        fill_color = "#e06c75" if over_capacity else "#e5c07b"
        
        # Desenha os segmentos amarelos simulando uma barra de carregamento
        while current_y >= y_top + 2:
            canvas.create_rectangle(margin+2, current_y, w-margin-2, current_y + segment_h, fill=fill_color, outline="")
            current_y -= (segment_h + gap)