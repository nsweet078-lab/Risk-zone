# ============================================
# main.py - Risk Assessment Dashboard (نسخة مبسطة مع Dijkstra)
# ============================================
import pandas as pd
import numpy as np
import folium
import webbrowser
import os
from http.server import HTTPServer, BaseHTTPRequestHandler
import urllib.parse
import socket
import json
import warnings
import importlib
from data_page import create_database_page
from algorithms_page import get_algorithms_data, create_algorithms_html

# محاولة استيراد scipy (إذا لم تكن موجودة، استخدم المسار المستقيم)
try:
    from scipy.sparse.csgraph import dijkstra
    from scipy.sparse import csr_matrix
    SCIPY_AVAILABLE = True
except ImportError:
    SCIPY_AVAILABLE = False
    print("⚠️ scipy غير مثبتة، سيتم استخدام المسار المستقيم بدلاً من Dijkstra")

warnings.filterwarnings('ignore')

# ============================================
# Find available port
# ============================================
def find_free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(('', 0))
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        return s.getsockname()[1]

# ============================================
# Load data
# ============================================
DATA_FILE = 'sudan_conflict_data_final.csv'
df = None

encodings = ['utf-8-sig', 'utf-8', 'cp1256', 'windows-1256']
for enc in encodings:
    try:
        df = pd.read_csv(DATA_FILE, encoding=enc)
        print(f"Loaded {len(df)} events from {DATA_FILE}")
        break
    except:
        continue

if df is None:
    print("Data file not found!")
    df = pd.DataFrame()

# ============================================
# City coordinates
# ============================================
cities = {
    'Khartoum': [15.55, 32.53],
    'Port Sudan': [19.61, 37.21],
    'Atbara': [17.66, 33.98],
    'El Fasher': [13.63, 25.35],
    'Kassala': [15.45, 36.40],
    'Wad Madani': [14.40, 33.52],
    'El Obeid': [13.18, 30.20],
    'Gedaref': [14.03, 35.38],
    'Nyala': [12.05, 24.88],
    'El Geneina': [13.45, 22.44]
}

# ============================================
# Generate route (المسار المستقيم - احتياطي)
# ============================================
def generate_route(start, end, steps=25):
    route = []
    for i in range(steps + 1):
        fraction = i / steps
        lat = start[0] + (end[0] - start[0]) * fraction
        lon = start[1] + (end[1] - start[1]) * fraction
        route.append([lat, lon])
    return route

# ============================================
# حساب معامل الخطر
# ============================================
def calculate_risk_weight(lat, lon):
    if df.empty:
        return 1.0
    
    min_dist = float('inf')
    for _, row in df.iterrows():
        if 'latitude' in row and 'longitude' in row:
            try:
                d = np.sqrt((lat - row['latitude'])**2 + (lon - row['longitude'])**2)
                if d < min_dist:
                    min_dist = d
            except:
                continue
    
    if min_dist < 0.5:
        return 10.0
    elif min_dist < 1.0:
        return 7.0
    elif min_dist < 2.0:
        return 4.0
    else:
        return 1.0

# ============================================
# توليد نقاط الشبكة
# ============================================
def generate_grid_points():
    points = []
    for lat in np.linspace(10, 22, 10):
        for lon in np.linspace(22, 38, 10):
            points.append([lat, lon])
    return points

grid_points = generate_grid_points()

# ============================================
# Dijkstra للمسار الأقل خطورة (إذا كانت scipy متوفرة)
# ============================================
def find_safest_path_dijkstra(start_coords, end_coords):
    """إيجاد المسار الأقل خطورة باستخدام Dijkstra"""
    all_points = [start_coords] + grid_points + [end_coords]
    n = len(all_points)
    
    # بناء مصفوفة التكلفة
    cost_matrix = np.full((n, n), np.inf)
    
    for i in range(n):
        for j in range(i+1, n):
            dist = np.sqrt((all_points[i][0] - all_points[j][0])**2 + 
                          (all_points[i][1] - all_points[j][1])**2)
            
            if dist < 2.0:  # ربط النقاط القريبة فقط
                w1 = calculate_risk_weight(all_points[i][0], all_points[i][1])
                w2 = calculate_risk_weight(all_points[j][0], all_points[j][1])
                cost = dist * (w1 + w2) / 2
                cost_matrix[i][j] = cost
                cost_matrix[j][i] = cost
    
    try:
        dist_matrix = csr_matrix(cost_matrix)
        dist_matrix.data = np.nan_to_num(dist_matrix.data, nan=np.inf, posinf=np.inf)
        
        dist, predecessors = dijkstra(
            dist_matrix, 
            directed=False, 
            indices=0, 
            return_predecessors=True
        )
        
        path = []
        current = n - 1
        while current != -9999 and current != 0:
            path.append(current)
            current = predecessors[current]
        path.append(0)
        path.reverse()
        
        route_coords = [all_points[i] for i in path]
        return route_coords, dist[n-1]
        
    except Exception as e:
        print(f"Dijkstra error: {e}")
        return None, None

# ============================================
# Create map
# ============================================
def create_map(start_city, end_city):
    start_coords = cities[start_city]
    end_coords = cities[end_city]
    
    center_lat = (start_coords[0] + end_coords[0]) / 2
    center_lon = (start_coords[1] + end_coords[1]) / 2
    
    m = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=6,
        tiles='OpenStreetMap'
    )
    
    # ===== حساب المسار =====
    route_points = None
    total_cost = None
    route_color = '#e74c3c'
    route_label = '📏 مسار مستقيم (افتراضي)'
    
    if SCIPY_AVAILABLE:
        try:
            route_points, total_cost = find_safest_path_dijkstra(start_coords, end_coords)
            if route_points and len(route_points) > 1:
                route_color = '#2ecc71'
                route_label = f'🛡️ المسار الأقل خطورة (Dijkstra) - التكلفة: {total_cost:.2f}'
            else:
                route_points = generate_route(start_coords, end_coords)
                route_label = '📏 مسار مستقيم (Dijkstra فشل)'
        except:
            route_points = generate_route(start_coords, end_coords)
            route_label = '📏 مسار مستقيم (خطأ في Dijkstra)'
    else:
        route_points = generate_route(start_coords, end_coords)
        route_label = '📏 مسار مستقيم (scipy غير مثبتة)'
    
    # رسم المسار
    folium.PolyLine(
        locations=route_points,
        color=route_color,
        weight=6,
        opacity=1.0,
        tooltip=route_label
    ).add_to(m)
    
    # نقاط المسار
    for i, point in enumerate(route_points):
        if i % 3 == 0:
            folium.CircleMarker(
                location=point,
                radius=2,
                color=route_color,
                fill=True,
                fill_color=route_color
            ).add_to(m)
    
    # نقاط البداية والنهاية
    folium.Marker(
        location=start_coords,
        popup=f"🚀 {start_city} (البداية)",
        icon=folium.Icon(color='green')
    ).add_to(m)
    
    folium.Marker(
        location=end_coords,
        popup=f"🎯 {end_city} (الوصول)",
        icon=folium.Icon(color='red')
    ).add_to(m)
    
    # عرض نقاط الخطر
    for _, row in df.iterrows():
        if 'risk_level' in row:
            if row['risk_level'] == 'High':
                color = '#e74c3c'
                radius = 5000
                label = '🔴 High Risk'
            elif row['risk_level'] == 'Medium':
                color = '#f39c12'
                radius = 3500
                label = '🟠 Medium Risk'
            else:
                color = '#2ecc71'
                radius = 1500
                label = '🟢 Low Risk'
        else:
            color = '#2ecc71'
            radius = 1500
            label = '🟢 Low Risk'
        
        if 'latitude' in row and 'longitude' in row:
            try:
                folium.Circle(
                    location=[row['latitude'], row['longitude']],
                    radius=radius,
                    color=color,
                    fill=True,
                    fill_color=color,
                    fill_opacity=0.3,
                    popup=f"<b>{label}</b><br>{row.get('event_type', 'Unknown')}<br>Fatalities: {row.get('fatalities', 0)}"
                ).add_to(m)
            except:
                continue
    
    return m, route_label

# ============================================
# Create main page
# ============================================
def create_main_page(start_city, end_city):
    m, route_label = create_map(start_city, end_city)
    m.save("map_dump.html")
    
    with open("map_dump.html", "r", encoding="utf-8") as f:
        map_html = f.read()
    
    city_options = ''.join([f'<option value="{city}" {"selected" if city == start_city else ""}>{city}</option>' for city in cities.keys()])
    city_options_end = ''.join([f'<option value="{city}" {"selected" if city == end_city else ""}>{city}</option>' for city in cities.keys()])
    
    html_content = f"""
    <!DOCTYPE html>
    <html lang="en" dir="ltr">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Risk Assessment Dashboard - Sudan</title>
        <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap" rel="stylesheet">
        <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
        <style>
            * {{ margin:0; padding:0; box-sizing:border-box; }}
            body {{ font-family:'Inter','Segoe UI',sans-serif; background:linear-gradient(135deg,#f5f7fa 0%,#e9edf5 100%); min-height:100vh; padding:24px; }}
            .dashboard {{ max-width:1440px; margin:0 auto; }}
            .header {{ background:rgba(255,255,255,0.85); backdrop-filter:blur(20px); border-radius:20px; padding:24px 32px; margin-bottom:24px; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:16px; border:1px solid rgba(255,255,255,0.3); }}
            .header-title h1 {{ font-size:22px; font-weight:700; color:#1a1a2e; background:linear-gradient(135deg,#2c3e50 0%,#e74c3c 100%); -webkit-background-clip:text; -webkit-text-fill-color:transparent; }}
            .header-title p {{ font-size:13px; color:#6b7280; }}
            .header-actions {{ display:flex; gap:12px; flex-wrap:wrap; }}
            .btn {{ padding:10px 24px; border:none; border-radius:12px; font-size:14px; font-weight:600; cursor:pointer; transition:all 0.25s ease; text-decoration:none; display:inline-flex; align-items:center; gap:8px; font-family:'Inter',sans-serif; }}
            .btn-primary {{ background:linear-gradient(135deg,#3498db,#2980b9); color:white; }}
            .btn-primary:hover {{ transform:translateY(-2px); box-shadow:0 8px 24px rgba(52,152,219,0.4); }}
            .btn-secondary {{ background:linear-gradient(135deg,#9b59b6,#8e44ad); color:white; }}
            .btn-secondary:hover {{ transform:translateY(-2px); box-shadow:0 8px 24px rgba(155,89,182,0.4); }}
            .btn-danger {{ background:linear-gradient(135deg,#e74c3c,#c0392b); color:white; }}
            .btn-danger:hover {{ transform:translateY(-2px); box-shadow:0 8px 24px rgba(231,76,60,0.4); }}
            .btn-purple {{ background:linear-gradient(135deg,#8e44ad,#6c3483); color:white; }}
            .btn-purple:hover {{ transform:translateY(-2px); box-shadow:0 8px 24px rgba(142,68,173,0.4); }}
            .btn-success {{ background:linear-gradient(135deg,#2ecc71,#27ae60); color:white; }}
            .btn-success:hover {{ transform:translateY(-2px); box-shadow:0 8px 24px rgba(46,204,113,0.4); }}
            .map-wrapper {{ background:white; border-radius:20px; overflow:hidden; height:70vh; position:relative; border:1px solid rgba(255,255,255,0.2); }}
            .map-wrapper iframe {{ width:100%; height:100%; border:none; }}
            .controls-overlay {{ position:absolute; top:20px; left:50%; transform:translateX(-50%); background:rgba(255,255,255,0.92); backdrop-filter:blur(16px); border-radius:16px; padding:16px 24px; display:flex; align-items:center; gap:16px; flex-wrap:wrap; z-index:1000; min-width:60%; justify-content:center; border:1px solid rgba(255,255,255,0.3); }}
            .controls-overlay select {{ padding:8px 16px; border-radius:10px; border:1.5px solid #e5e7eb; font-size:13px; font-weight:500; background:white; min-width:140px; font-family:'Inter',sans-serif; }}
            .controls-overlay select:focus {{ outline:none; border-color:#3498db; }}
            .controls-overlay .btn {{ padding:8px 20px; font-size:13px; }}
            .route-label {{ font-weight:600; font-size:13px; color:#1a1a2e; padding:4px 16px; background:rgba(46,204,113,0.15); border-radius:8px; border:1px solid rgba(46,204,113,0.2); }}
            .divider {{ width:1px; height:28px; background:#e5e7eb; }}
            .legend {{ position:absolute; bottom:24px; right:24px; background:rgba(255,255,255,0.92); border-radius:12px; padding:14px 18px; z-index:1000; border:1px solid rgba(255,255,255,0.2); }}
            .legend-item {{ display:flex; align-items:center; gap:8px; font-size:12px; font-weight:500; color:#1a1a2e; padding:3px 0; }}
            .legend-color {{ width:20px; height:10px; border-radius:4px; }}
            @media (max-width:900px) {{ .header {{ flex-direction:column; }} .header-actions {{ justify-content:center; }} .controls-overlay {{ min-width:90%; flex-direction:column; }} .controls-overlay select {{ width:100%; }} .divider {{ display:none; }} }}
            @media (max-width:480px) {{ body {{ padding:12px; }} .header-title h1 {{ font-size:18px; }} .btn {{ padding:8px 16px; font-size:12px; }} .controls-overlay select {{ font-size:12px; padding:6px 12px; }} .map-wrapper {{ height:50vh; }} }}
        </style>
    </head>
    <body>
        <div class="dashboard">
            <header class="header">
                <div class="header-title">
                    <h1>Geospatial Risk Assessment · Sudan</h1>
                    <p>Data-driven conflict zone analysis</p>
                </div>
                <div class="header-actions">
                    <a href="/database" class="btn btn-primary"><i class="fas fa-database"></i> Database</a>
                    <a href="/processed_data" class="btn btn-secondary"><i class="fas fa-cogs"></i> Processed Data</a>
                    <a href="/risk_zones" class="btn btn-danger"><i class="fas fa-exclamation-triangle"></i> Risk Zones</a>
                    <a href="/algorithms" class="btn btn-purple"><i class="fas fa-robot"></i> Algorithms</a>
                </div>
            </header>
            <div class="map-wrapper">
                <iframe srcdoc='{map_html.replace("'", "&#39;")}'></iframe>
                <div class="controls-overlay">
                    <form method="GET" action="" style="display:flex; align-items:center; gap:12px; flex-wrap:wrap; justify-content:center;">
                        <select name="start_city">{city_options}</select>
                        <span style="color:#6b7280;">to</span>
                        <select name="end_city">{city_options_end}</select>
                        <button type="submit" class="btn btn-success"><i class="fas fa-route"></i> Find Safest Route</button>
                    </form>
                    <div class="divider"></div>
                    <span class="route-label">{start_city} → {end_city}<br><span style="font-weight:400;font-size:11px;">{route_label}</span></span>
                </div>
                <div class="legend">
                    <div class="legend-item"><span class="legend-color" style="background:#2ecc71;"></span> Safest Route</div>
                    <div class="legend-item"><span class="legend-color" style="background:#2ecc71;"></span> Origin</div>
                    <div class="legend-item"><span class="legend-color" style="background:#e74c3c;"></span> Destination</div>
                    <div class="legend-item"><span class="legend-color" style="background:#e74c3c; opacity:0.5;"></span> High Risk</div>
                    <div class="legend-item"><span class="legend-color" style="background:#f39c12; opacity:0.5;"></span> Medium Risk</div>
                    <div class="legend-item"><span class="legend-color" style="background:#2ecc71; opacity:0.5;"></span> Low Risk</div>
                </div>
            </div>
        </div>
    </body>
    </html>
    """
    
    return html_content

# ============================================
# HTTP Server
# ============================================
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        
        if parsed.path == '/database':
            html = create_database_page(df, DATA_FILE)
            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(html.encode('utf-8'))
            return
        
        if parsed.path == '/processed_data':
            try:
                from processed_data_page import create_processed_data_page
                html = create_processed_data_page(df)
            except:
                html = "<h1>Processed Data - Coming Soon</h1><a href='/'>Back</a>"
            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(html.encode('utf-8'))
            return
        
        if parsed.path == '/risk_zones':
            try:
                risk_module = importlib.import_module('risk_areas_page')
                html = risk_module.create_risk_areas_page(df)
            except Exception as e:
                html = f"<h1>Error: {e}</h1><a href='/'>Back</a>"
            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(html.encode('utf-8'))
            return
        
        if parsed.path == '/algorithms':
            html = create_algorithms_html(df)
            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(html.encode('utf-8'))
            return
        
        params = urllib.parse.parse_qs(parsed.query)
        start_city = params.get('start_city', ['Khartoum'])[0]
        end_city = params.get('end_city', ['El Fasher'])[0]
        
        if start_city not in cities:
            start_city = 'Khartoum'
        if end_city not in cities:
            end_city = 'El Fasher'
        
        html = create_main_page(start_city, end_city)
        self.send_response(200)
        self.send_header('Content-type', 'text/html; charset=utf-8')
        self.end_headers()
        self.wfile.write(html.encode('utf-8'))
    
    def do_POST(self):
        if self.path == '/save_database':
            try:
                content_length = int(self.headers['Content-Length'])
                post_data = self.rfile.read(content_length)
                data = json.loads(post_data)
                new_df = pd.DataFrame(data.get('data', []))
                new_df.to_csv(DATA_FILE, index=False, encoding='utf-8-sig')
                globals()['df'] = new_df
                self.send_response(200)
                self.end_headers()
                self.wfile.write(json.dumps({'success': True}).encode('utf-8'))
            except Exception as e:
                self.send_response(500)
                self.end_headers()
                self.wfile.write(json.dumps({'success': False, 'message': str(e)}).encode('utf-8'))
    
    def log_message(self, format, *args):
        pass

# ============================================
# Run server
# ============================================
def run_server():
    port = find_free_port()
    server = HTTPServer(('localhost', port), Handler)
    print(f"\nServer running at: http://localhost:{port}")
    print("Geospatial Risk Assessment Dashboard")
    print("Press Ctrl+C to stop")
    webbrowser.open(f'http://localhost:{port}')
    server.serve_forever()

if __name__ == "__main__":
    run_server()