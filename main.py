# ============================================
# الملف الأول: main.py (الخادم الرئيسي والصفحة الرئيسية) - معدل لـ Render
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
from data_page import create_database_page
from algorithms_page import get_algorithms_data, create_algorithms_html
from risk_areas_page import create_risk_areas_page  # صفحة مناطق الخطر
import processed_data_page  # صفحة البيانات بعد المعالجة
warnings.filterwarnings('ignore')

# ============================================
# البحث عن منفذ فارغ (للإستخدام المحلي فقط)
# ============================================
def find_free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(('', 0))
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        return s.getsockname()[1]

# ============================================
# تحميل البيانات
# ============================================
DATA_FILE = 'sudan_conflict_data_final.csv'
df = None

encodings = ['utf-8-sig', 'utf-8', 'cp1256', 'windows-1256']
for enc in encodings:
    try:
        df = pd.read_csv(DATA_FILE, encoding=enc)
        print(f"✅ تم تحميل {len(df)} حدث من {DATA_FILE}")
        break
    except:
        continue

if df is None:
    print("❌ ملف البيانات غير موجود!")
    df = pd.DataFrame()

# ============================================
# قائمة المدن للخريطة
# ============================================
cities = {
    'الخرطوم': [15.55, 32.53],
    'بورتسودان': [19.61, 37.21],
    'عطبرة': [17.66, 33.98],
    'الفاشر': [13.63, 25.35],
    'كسلا': [15.45, 36.40],
    'ود مدني': [14.40, 33.52],
    'الأبيض': [13.18, 30.20],
    'قضارف': [14.03, 35.38],
    'نيالا': [12.05, 24.88],
    'الجنينة': [13.45, 22.44]
}

# ============================================
# إنشاء الخريطة
# ============================================
def generate_route(start, end, steps=25):
    route = []
    for i in range(steps + 1):
        fraction = i / steps
        lat = start[0] + (end[0] - start[0]) * fraction
        lon = start[1] + (end[1] - start[1]) * fraction
        route.append([lat, lon])
    return route

def create_map(start_city, end_city):
    start_coords = cities[start_city]
    end_coords = cities[end_city]
    
    center_lat = (start_coords[0] + end_coords[0]) / 2
    center_lon = (start_coords[1] + end_coords[1]) / 2
    
    route = generate_route(start_coords, end_coords)
    
    m = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=6,
        tiles='OpenStreetMap'
    )
    
    folium.PolyLine(
        locations=route,
        color='red',
        weight=6,
        opacity=1.0,
        tooltip=f"{start_city} → {end_city}"
    ).add_to(m)
    
    for i, point in enumerate(route):
        if i % 2 == 0:
            folium.CircleMarker(
                location=point,
                radius=3,
                color='red',
                fill=True
            ).add_to(m)
    
    folium.Marker(
        location=start_coords,
        popup=f"🚀 {start_city}",
        icon=folium.Icon(color='green')
    ).add_to(m)
    
    folium.Marker(
        location=end_coords,
        popup=f"🎯 {end_city}",
        icon=folium.Icon(color='red')
    ).add_to(m)
    
    for _, row in df.iterrows():
        if 'risk_level' in row:
            if row['risk_level'] == 'High':
                color = '#e74c3c'
                radius = 5000
                label = '🔴 خطر مرتفع'
            elif row['risk_level'] == 'Medium':
                color = '#f39c12'
                radius = 3500
                label = '🟠 خطر متوسط'
            else:
                color = '#2ecc71'
                radius = 1500
                label = '🟢 خطر منخفض'
        else:
            color = '#2ecc71'
            radius = 1500
            label = '🟢 خطر منخفض'
        
        popup_html = f"""
        <div dir="rtl" style="font-family: 'Segoe UI', sans-serif; padding: 8px;">
            <h3 style="color:{color}; margin:0 0 8px 0;">{label}</h3>
            <b>الحدث:</b> {row.get('event_type', 'غير معروف')}<br>
            <b>الوفيات:</b> {row.get('fatalities', 0)}<br>
            <b>المخاطر:</b> {row.get('risk_score', 0)}/30<br>
        </div>
        """
        
        if 'latitude' in row and 'longitude' in row:
            folium.Circle(
                location=[row['latitude'], row['longitude']],
                radius=radius,
                color=color,
                fill=True,
                fill_color=color,
                fill_opacity=0.3,
                popup=folium.Popup(popup_html, max_width=280)
            ).add_to(m)
    
    return m

# ============================================
# إنشاء الصفحة الرئيسية
# ============================================
def create_main_page(start_city, end_city):
    m = create_map(start_city, end_city)
    m.save("map_dump.html")
    
    with open("map_dump.html", "r", encoding="utf-8") as f:
        map_html = f.read()
    
    city_options = ''.join([f'<option value="{city}" {"selected" if city == start_city else ""}>{city}</option>' for city in cities.keys()])
    city_options_end = ''.join([f'<option value="{city}" {"selected" if city == end_city else ""}>{city}</option>' for city in cities.keys()])
    
    total_events = len(df)
    total_fatalities = df['fatalities'].sum() if 'fatalities' in df.columns else 0
    
    # الحصول على بيانات الخوارزميات
    algo_data = get_algorithms_data(df)
    
    html_content = f"""
    <!DOCTYPE html>
    <html lang="ar" dir="rtl">
    <head>
        <meta charset="UTF-8">
        <title>نموذج تقييم المخاطر - السودان</title>
        <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
        <style>
            * {{ margin:0; padding:0; box-sizing:border-box; }}
            body {{ font-family:'Segoe UI',Tahoma,sans-serif; background:#f0f2f5; padding:15px; }}
            .container {{ display:flex; flex-direction:row; gap:15px; height:95vh; }}
            .sidebar {{ width:48%; background:white; padding:22px; border-radius:12px; box-shadow:0 2px 10px rgba(0,0,0,0.1); overflow-y:auto; }}
            .map-container {{ width:52%; background:white; border-radius:12px; box-shadow:0 2px 10px rgba(0,0,0,0.1); overflow:hidden; }}
            .map-container iframe {{ width:100%; height:100%; border:none; }}
            
            h1 {{ color:#2c3e50; font-size:26px; border-bottom:3px solid #e74c3c; padding-bottom:12px; }}
            h2 {{ color:#2c3e50; font-size:18px; margin-top:15px; margin-bottom:10px; border-right:4px solid #e74c3c; padding-right:8px; }}
            
            .btn-database {{ display:block; background:#3498db; color:white; padding:14px 20px; border:none; border-radius:8px; font-size:16px; font-weight:bold; cursor:pointer; width:100%; margin:10px 0; text-align:center; text-decoration:none; }}
            .btn-database:hover {{ background:#2980b9; }}
            
            .btn-algorithms {{ display:block; background:#9b59b6; color:white; padding:14px 20px; border:none; border-radius:8px; font-size:16px; font-weight:bold; cursor:pointer; width:100%; margin:10px 0; text-align:center; text-decoration:none; }}
            .btn-algorithms:hover {{ background:#8e44ad; }}
            
            .btn-risk-areas {{ display:block; background:#e74c3c; color:white; padding:14px 20px; border:none; border-radius:8px; font-size:16px; font-weight:bold; cursor:pointer; width:100%; margin:10px 0; text-align:center; text-decoration:none; }}
            .btn-risk-areas:hover {{ background:#c0392b; }}
            
            .btn-processed-data {{ display:block; background:#2ecc71; color:white; padding:14px 20px; border:none; border-radius:8px; font-size:16px; font-weight:bold; cursor:pointer; width:100%; margin:10px 0; text-align:center; text-decoration:none; }}
            .btn-processed-data:hover {{ background:#27ae60; }}
              
            .btn-grid {{ display:grid; grid-template-columns:1fr 1fr; gap:10px; margin:10px 0; }}
            
            .metric-box {{ background:linear-gradient(135deg,#fde8e8,#fdd5d5); border-right:5px solid #e74c3c; padding:20px; border-radius:8px; margin-bottom:12px; }}
            .metric-title {{ font-size:15px; color:#7f8c8d; }}
            .metric-value {{ font-size:34px; font-weight:bold; color:#2c3e50; }}
            
            .selector {{ background:#f8f9fa; padding:18px; border-radius:8px; margin:10px 0; }}
            .selector label {{ display:block; font-weight:bold; margin-top:8px; font-size:15px; }}
            .selector select {{ padding:10px 14px; font-size:15px; border-radius:6px; border:1px solid #ddd; width:100%; margin:5px 0; }}
            .selector button {{ background:#e74c3c; color:white; padding:12px 20px; border:none; border-radius:6px; font-size:16px; cursor:pointer; width:100%; margin-top:10px; font-weight:bold; }}
            .selector button:hover {{ background:#c0392b; }}
            
            .route-info {{ background:#fff9e6; border-right:5px solid #e74c3c; padding:14px; border-radius:6px; margin:10px 0; font-size:18px; font-weight:bold; text-align:center; }}
            
            .data-stats {{ display:grid; grid-template-columns:repeat(3,1fr); gap:12px; margin:12px 0; }}
            .stat-card {{ background:#f8f9fa; padding:14px; border-radius:6px; text-align:center; }}
            .stat-number {{ font-size:28px; font-weight:bold; }}
            .stat-label {{ font-size:14px; color:#7f8c8d; }}
            
            .legend {{ display:flex; flex-wrap:wrap; gap:12px; padding:14px; background:#f8f9fa; border-radius:8px; margin:10px 0; }}
            .legend-item {{ display:flex; align-items:center; gap:6px; font-size:14px; }}
            .legend-color {{ width:24px; height:14px; border-radius:3px; }}
            
            .info-card {{ background:#fff9e6; border-right:5px solid #f1c40f; padding:14px; border-radius:6px; margin-bottom:10px; font-size:15px; }}
            
            @media (max-width:768px) {{ .container {{ flex-direction:column; height:auto; }} .sidebar {{ width:100%; }} .map-container {{ width:100%; height:400px; }} .btn-grid {{ grid-template-columns:1fr; }} }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="sidebar">
                <h1>🛡️ نموذج تقييم المخاطر</h1>
                <h1 style="font-size:18px; border-bottom:none; color:#7f8c8d;">السودان</h1>
                
                <a href="/database" class="btn-database"><i class="fas fa-database"></i> 📊 قاعدة بيانات الأحداث</a>
                <a href="/algorithms" class="btn-algorithms"><i class="fas fa-robot"></i> 🤖 الخوارزميات</a>
                
                <!-- الأزرار الجديدة -->
                <div class="btn-grid">
                    <a href="/risk-areas" class="btn-risk-areas"><i class="fas fa-exclamation-triangle"></i> 🗺️ مناطق الخطر</a>
                    <a href="/processed-data" class="btn-processed-data"><i class="fas fa-cogs"></i> ⚙️ البيانات بعد المعالجة</a>
                </div>
                
                <div class="selector">
                    <h2>🗺️ اختيار المسار</h2>
                    <form method="GET" action="">
                        <label>المدينة الأولى (الانطلاق):</label>
                        <select name="start_city">{city_options}</select>
                        <label>المدينة الثانية (الوصول):</label>
                        <select name="end_city">{city_options_end}</select>
                        <button type="submit"><i class="fas fa-route"></i> عرض المسار</button>
                    </form>
                </div>
                
                <div class="route-info">🛣️ {start_city} → {end_city}</div>
                
                <h2>📊 إحصائيات البيانات</h2>
                <div class="data-stats">
                    <div class="stat-card"><div class="stat-number" style="color:#2ecc71;">{total_events}</div><div class="stat-label">إجمالي الأحداث</div></div>
                    <div class="stat-card"><div class="stat-number" style="color:#e74c3c;">{total_fatalities}</div><div class="stat-label">إجمالي الوفيات</div></div>
                    <div class="stat-card"><div class="stat-number" style="color:#f39c12;">{len(df[df['risk_level'] == 'High']) if 'risk_level' in df.columns else 0}</div><div class="stat-label">خطورة عالية</div></div>
                </div>
                
                <div class="metric-box">
                    <div class="metric-title">🏆 أفضل خوارزمية</div>
                    <div class="metric-value">{algo_data['best_name'] if algo_data else 'غير محدد'}</div>
                </div>
                
                <div class="info-card">
                    <b>🔴 عالي:</b> {len(df[df['risk_level'] == 'High']) if 'risk_level' in df.columns else 0} | 
                    <b>🟠 متوسط:</b> {len(df[df['risk_level'] == 'Medium']) if 'risk_level' in df.columns else 0} | 
                    <b>🟢 منخفض:</b> {len(df[df['risk_level'] == 'Low']) if 'risk_level' in df.columns else 0}
                </div>
                
                <div class="legend">
                    <div class="legend-item"><span class="legend-color" style="background:#e74c3c;"></span> المسار</div>
                    <div class="legend-item"><span class="legend-color" style="background:#2ecc71;"></span> البداية</div>
                    <div class="legend-item"><span class="legend-color" style="background:#e74c3c;"></span> الوصول</div>
                    <div class="legend-item"><span class="legend-color" style="background:#e74c3c; opacity:0.5;"></span> خطر مرتفع</div>
                    <div class="legend-item"><span class="legend-color" style="background:#f39c12; opacity:0.5;"></span> خطر متوسط</div>
                    <div class="legend-item"><span class="legend-color" style="background:#2ecc71; opacity:0.5;"></span> خطر منخفض</div>
                </div>
            </div>
            <div class="map-container">
                <iframe srcdoc='{map_html.replace("'", "&#39;")}'></iframe>
            </div>
        </div>
    </body>
    </html>
    """
    
    return html_content

# ============================================
# خادم HTTP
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
        
        if parsed.path == '/algorithms':
            html = create_algorithms_html(df)
            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(html.encode('utf-8'))
            return
        
        # الصفحات الجديدة
        if parsed.path == '/risk-areas':
            html = create_risk_areas_page(df)
            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(html.encode('utf-8'))
            return
        
        if parsed.path == '/processed-data':
            html = processed_data_page.create_processed_data_page(df)
            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(html.encode('utf-8'))
            return
        
        params = urllib.parse.parse_qs(parsed.query)
        start_city = params.get('start_city', ['الخرطوم'])[0]
        end_city = params.get('end_city', ['الفاشر'])[0]
        
        if start_city not in cities:
            start_city = 'الخرطوم'
        if end_city not in cities:
            end_city = 'الفاشر'
        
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
                
                save_data = data.get('data', [])
                save_columns = data.get('columns', [])
                save_dropped = data.get('droppedColumns', [])
                
                new_df = pd.DataFrame(save_data)
                new_df.to_csv(DATA_FILE, index=False, encoding='utf-8-sig')
                
                globals()['df'] = new_df
                globals()['dropped_columns'] = save_dropped
                
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({'success': True}).encode('utf-8'))
                print(f"✅ تم حفظ {len(new_df)} سجل للأبد")
                
            except Exception as e:
                self.send_response(500)
                self.end_headers()
                self.wfile.write(json.dumps({'success': False, 'message': str(e)}).encode('utf-8'))
    
    def log_message(self, format, *args):
        pass

# ============================================
# تشغيل الخادم (معدل لـ Render)
# ============================================
def run_server():
    # استخدام المنفذ من متغير البيئة PORT (مهم لـ Render)
    port = int(os.environ.get('PORT', 8000))
    server = HTTPServer(('0.0.0.0', port), Handler)
    print(f"\n🌐 الخادم يعمل على: http://0.0.0.0:{port}")
    print("📊 الصفحة الرئيسية مع الخريطة")
    print("📋 قاعدة البيانات تحفظ التغييرات للأبد")
    print("🗺️ مناطق الخطر - صفحة جديدة")
    print("⚙️ البيانات بعد المعالجة - صفحة جديدة")
    print("🔴 اضغط Ctrl+C لإيقاف الخادم")
    
    # لا تفتح المتصفح تلقائياً في Render
    # webbrowser.open(f'http://localhost:{port}')
    
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n🛑 تم إيقاف الخادم")
        server.shutdown()

if __name__ == "__main__":
    run_server()
