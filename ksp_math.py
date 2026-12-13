import math
from dataclasses import dataclass

@dataclass
class MissaoKSP:
    """Mantém o estado da missão. Coordenadas armazenadas estritamente em radianos."""
    planeta: str
    raio: float  # em metros
    lat1: float  # Radianos
    lon1: float  # Radianos
    lat2: float  # Radianos
    lon2: float  # Radianos
    vel: float   # m/s (Deve ser > 0)
    has_flyby: bool = False
    lat_fb: float = 0.0
    lon_fb: float = 0.0

@dataclass
class DadosDescida:
    alt_destino: float
    alt_viagem: float
    alt_chegada_desejada: float
    taxa_descida: float  # m/s vertical (Deve ser > 0)

class NavegacaoOrbital:
    @staticmethod
    def calcular_distancia_entre_pontos(raio: float, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calcula a distância ortodrômica na superfície curva entre dois pontos quaisquer."""
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        a = math.sin(dlat / 2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2)**2
        return raio * (2 * math.atan2(math.sqrt(a), math.sqrt(1 - a)))

    @classmethod
    def calcular_distancia_total(cls, m: MissaoKSP) -> float:
        """Calcula a distância total considerando ou não a perna intermediária de Flyby."""
        if not m.has_flyby:
            return cls.calcular_distancia_entre_pontos(m.raio, m.lat1, m.lon1, m.lat2, m.lon2)
        else:
            d1 = cls.calcular_distancia_entre_pontos(m.raio, m.lat1, m.lon1, m.lat_fb, m.lon_fb)
            d2 = cls.calcular_distancia_entre_pontos(m.raio, m.lat_fb, m.lon_fb, m.lat2, m.lon2)
            return d1 + d2

    @staticmethod
    def calcular_azimute(lat1: float, lon1: float, lat2: float, lon2: float) -> int:
        """Retorna o rumo (Heading) em graus inteiros [0, 359]."""
        d_lon = lon2 - lon1
        y = math.sin(d_lon) * math.cos(lat2)
        x = math.cos(lat1) * math.sin(lat2) - math.sin(lat1) * math.cos(lat2) * math.cos(d_lon)
        return round(math.degrees(math.atan2(y, x)) + 360) % 360

    @staticmethod
    def obter_ponto_intermediario(lat1: float, lon1: float, lat2: float, lon2: float, fracao: float, angulo_central: float) -> tuple:
        """Calcula coordenadas geográficas para uma fração da rota total."""
        if angulo_central == 0:
            return lat1, lon1
        a = math.sin((1 - fracao) * angulo_central) / math.sin(angulo_central)
        b = math.sin(fracao * angulo_central) / math.sin(angulo_central)
        x = a * math.cos(lat1) * math.cos(lon1) + b * math.cos(lat2) * math.cos(lon2)
        y = a * math.cos(lat1) * math.sin(lon1) + b * math.cos(lat2) * math.sin(lon2)
        z = a * math.sin(lat1) + b * math.sin(lat2)
        return math.atan2(z, math.sqrt(x**2 + y**2)), math.atan2(y, x)

    @classmethod
    def gerar_cronograma_waypoints(cls, m: MissaoKSP, num_trechos: int = 3) -> list:
        """Gera N etapas de viagem dinamicamente com suporte a Flyby limitado a 10 sub-rotas."""
        if not m.has_flyby:
            dist_total = cls.calcular_distancia_total(m)
            if dist_total == 0:
                return []
                
            angulo_central = dist_total / m.raio
            dist_trecho = dist_total / num_trechos
            tempo_trecho = dist_trecho / m.vel
            
            waypoints = []
            lat_atual, lon_atual = m.lat1, m.lon1
            
            for i in range(1, num_trechos + 1):
                fracao = i / num_trechos
                lat_prox, lon_prox = cls.obter_ponto_intermediario(m.lat1, m.lon1, m.lat2, m.lon2, fracao, angulo_central)
                rumo = cls.calcular_azimute(lat_atual, lon_atual, lat_prox, lon_prox)
                
                waypoints.append({
                    "etapa": i,
                    "heading": rumo,
                    "tempo_segundos": tempo_trecho
                })
                lat_atual, lon_atual = lat_prox, lon_prox
                
            return waypoints
        else:
            d1 = cls.calcular_distancia_entre_pontos(m.raio, m.lat1, m.lon1, m.lat_fb, m.lon_fb)
            d2 = cls.calcular_distancia_entre_pontos(m.raio, m.lat_fb, m.lon_fb, m.lat2, m.lon2)
            
            # Cálculo de Waypoints dinâmicos limitando a no máximo 10 estágios totais
            WAYPOINT_INTERVAL_METERS = 100000.0
            stages_1 = max(1, math.ceil(d1 / WAYPOINT_INTERVAL_METERS)) if d1 > 0 else 0
            stages_2 = max(1, math.ceil(d2 / WAYPOINT_INTERVAL_METERS)) if d2 > 0 else 0
            total_stages = stages_1 + stages_2
            
            if total_stages > 10:
                stages_1 = max(1, round(10 * (d1 / (d1 + d2))))
                stages_2 = max(1, 10 - stages_1)
            
            waypoints = []
            
            # Perna 1: Origem até o Flyby
            if d1 > 0 and stages_1 > 0:
                angulo_c1 = d1 / m.raio
                dist_trecho1 = d1 / stages_1
                tempo_trecho1 = dist_trecho1 / m.vel
                lat_atual, lon_atual = m.lat1, m.lon1
                for i in range(1, stages_1 + 1):
                    fracao = i / stages_1
                    lat_prox, lon_prox = cls.obter_ponto_intermediario(m.lat1, m.lon1, m.lat_fb, m.lon_fb, fracao, angulo_c1)
                    rumo = cls.calcular_azimute(lat_atual, lon_atual, lat_prox, lon_prox)
                    waypoints.append({
                        "etapa": len(waypoints) + 1,
                        "heading": rumo,
                        "tempo_segundos": tempo_trecho1
                    })
                    lat_atual, lon_atual = lat_prox, lon_prox
            
            # Perna 2: Flyby até o Destino
            if d2 > 0 and stages_2 > 0:
                angulo_c2 = d2 / m.raio
                dist_trecho2 = d2 / stages_2
                tempo_trecho2 = dist_trecho2 / m.vel
                lat_atual, lon_atual = m.lat_fb, m.lon_fb
                for i in range(1, stages_2 + 1):
                    fracao = i / stages_2
                    lat_prox, lon_prox = cls.obter_ponto_intermediario(m.lat_fb, m.lon_fb, m.lat2, m.lon2, fracao, angulo_c2)
                    rumo = cls.calcular_azimute(lat_atual, lon_atual, lat_prox, lon_prox)
                    waypoints.append({
                        "etapa": len(waypoints) + 1,
                        "heading": rumo,
                        "tempo_segundos": tempo_trecho2
                    })
                    lat_atual, lon_atual = lat_prox, lon_prox
                    
            return waypoints

    @staticmethod
    def calcular_top_of_descent(m: MissaoKSP, d: DadosDescida, dist_total: float) -> dict:
        """Gerencia os cálculos físicos de tempo e posicionamento da descida."""
        tempo_total_voo = dist_total / m.vel
        altitude_para_perder = d.alt_viagem - (d.alt_destino + d.alt_chegada_desejada)
        
        if altitude_para_perder <= 0:
            return {"status": "ALERTA_ABAIXO"}
            
        tempo_descida = altitude_para_perder / d.taxa_descida
        
        if tempo_descida > tempo_total_voo:
            return {"status": "IMPOSSIVEL", "tempo_necessario": tempo_descida}
            
        return {
            "status": "OK",
            "tempo_descida": tempo_descida,
            "gatilho_tempo_voo": tempo_total_voo - tempo_descida
        }